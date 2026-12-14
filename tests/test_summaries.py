"""Repository summaries and canonical taxonomy groups in the contract, `/summaries/<hex>.json` buckets, `history.json`
`br` pointers, and opened rows (AndrewGodlewsky/RisingRepos#374, #387).

Validates optional loading when `site-data/summaries/` is absent (P18), strict schema and cross-field validation
when present (P19), resolution of canonical group identifiers to human-readable paths in `/summaries/<hex>.json`
buckets referenced from `history.json`, and safe plain-text rendering in opened rows at phone and desktop widths
(P5, P6, P15).
"""

import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import BuildTest, read_json, write_json

import sitebuild
from sitebuild import board_day_page, summary_bucket_path
from sitebuild.contract import DataError, summaries
from sitework.layout import chrome, published, served

NEWEST = "2026-11-09"
PHONE, DESKTOP = 390, 1440


SUMMARISED = re.compile(r'<td class=de role=cell dir=auto data-d=(?:"([^"]*)"|([^\s">]+))>[^<]*</td>')
"""The line under the name of a row whose summary's headline stands in place of its own description, which the line
keeps in its data-d (#487)."""


def unsummarised(html: str) -> str:
    """A page as it is without summaries: each row's line its own description, as the line's data-d holds it."""
    return SUMMARISED.sub(lambda line: f"<td class=de role=cell dir=auto>{line[1] or line[2]}</td>", html)


class TheSummaryContract(BuildTest):
    @property
    def taxonomy_file(self) -> Path:
        return self.data / "summaries" / "taxonomy.json"

    @property
    def shard_file(self) -> Path:
        return self.data / "summaries" / "months" / "2026-11" / "summaries.json"

    @property
    def taxonomy_schema(self) -> Path:
        return self.data / "contract" / "taxonomy.schema.json"

    @property
    def summaries_schema(self) -> Path:
        return self.data / "contract" / "summaries.schema.json"

    def history(self) -> dict:
        self.build_pages()
        return read_json(self.out / board_day_page(NEWEST).replace("index.html", "history.json"))

    def summary_for(self, entry: dict) -> dict | None:
        ref = entry.get("br")
        if ref is None:
            return None
        bucket, repo_id = ref
        return read_json(self.out / summary_bucket_path(bucket))[repo_id]

    def test_a_site_without_summaries_builds_unchanged_and_omits_summary_from_history(self):
        """P18: a site with summaries writes bucketed /summaries/<hex>.json files and slim `br` references in
        history.json; removing summaries/ and its schemas builds the same HTML pages but for the line under a
        summarised row's name, which is then its own description (#487), with no `br` key or buckets."""
        headlines = {summary["headline"] for summary in summaries(self.data).values()}
        with_pages = {path: page.html for path, page in self.build_pages().items()}
        with_history = read_json(self.out / board_day_page(NEWEST).replace("index.html", "history.json"))
        self.assertTrue(any("br" in entry for entry in with_history["rows"]))
        self.assertTrue(all("summary" not in entry for entry in with_history["rows"]))
        self.assertTrue((self.out / "summaries").is_dir())
        shutil.rmtree(self.out)
        shutil.rmtree(self.data / "summaries")
        self.taxonomy_schema.unlink()
        self.summaries_schema.unlink()
        without_pages = {path: page.html for path, page in self.build_pages().items()}
        self.assertTrue(any(headline in html for html in with_pages.values() for headline in headlines))
        with_pages = {path: unsummarised(html) for path, html in with_pages.items()}
        without_history = read_json(self.out / board_day_page(NEWEST).replace("index.html", "history.json"))
        self.assertEqual(without_pages, with_pages)
        self.assertTrue(all("br" not in entry and "summary" not in entry for entry in without_history["rows"]))
        self.assertFalse((self.out / "summaries").exists())

    def test_example_summaries_attach_to_history_with_resolved_group_paths_and_omit_none_fit(self):
        """Canonical group ids resolve to taxonomy paths in summary buckets, none_fit omits groups, and unsummarised
        rows omit `br`."""
        history = self.history()
        rows = read_json(self.board_file())["rows"]
        by_name = {row["full_name"]: entry for row, entry in zip(rows, history["rows"], strict=True)}

        spoon = self.summary_for(by_name["octocat/Spoon-Knife"])
        self.assertIn("practising fork and pull-request workflows", spoon["headline"])
        self.assertIn("trying out GitHub forks, branches, and pull requests", spoon["what_it_is"])
        self.assertIn("clone your fork locally", spoon["how"])
        self.assertEqual(spoon["groups"], ["Git Tools > Git TUIs", "Education > Coding Tutorials"])

        markup = self.summary_for(by_name["rising-repos-example/markup-in-description"])
        self.assertIn('<script>alert("rr")</script>', markup["headline"])
        self.assertIn("<img src=x onerror=alert(1)>", markup["what_it_is"])
        self.assertIn('<script>alert("how")</script>', markup["how"])
        self.assertEqual(markup["groups"], ["API Tools > API Clients"])

        utf8 = self.summary_for(by_name["rising-repos-example/text-beyond-ascii"])
        self.assertIn("日本語", utf8["headline"])
        self.assertIn("UTF-8 text beyond ASCII", utf8["what_it_is"])
        self.assertIn("Build from source with Cargo", utf8["how"])
        self.assertNotIn("groups", utf8)

        self.assertNotIn("br", by_name["octocat/Hello-World"])
        self.assertNotIn("br", by_name["rising-repos-example/no-description"])

    def test_invalid_summary_shard_or_taxonomy_fails_the_build_and_names_the_file(self):
        """P19: schema violations and cross-field contract errors fail before writing any page."""
        cases = [
            ("unknown group id", lambda s: s["summaries"][0].__setitem__("groups", ["api-tools/nonexistent"])),
            (
                "none_fit mixed with canonical group",
                lambda s: s["summaries"][0].__setitem__("groups", ["none_fit", "api-tools/api-clients"]),
            ),
            (
                "unsorted github_id",
                lambda s: s.__setitem__("summaries", list(reversed(s["summaries"]))),
            ),
            (
                "board_day outside shard month",
                lambda s: s["summaries"][0].__setitem__("board_day", "2026-10-31"),
            ),
            (
                "folder month mismatch",
                lambda s: s.__setitem__("month", "2026-10"),
            ),
            (
                "schema violation",
                lambda s: s["summaries"][0].__setitem__("extra_field", True),
            ),
        ]
        original = self.shard_file.read_bytes()
        for label, mutate in cases:
            with self.subTest(label):
                shard = read_json(self.shard_file)
                mutate(shard)
                write_json(self.shard_file, shard)
                self.assertBuildFails(str(self.shard_file))
                self.shard_file.write_bytes(original)

        # Unsorted or mismatched taxonomy.json fails naming taxonomy.json.
        tax_original = self.taxonomy_file.read_bytes()
        tax = read_json(self.taxonomy_file)
        tax["domains"] = list(reversed(tax["domains"]))
        write_json(self.taxonomy_file, tax)
        self.assertBuildFails(str(self.taxonomy_file), "sorted")
        self.taxonomy_file.write_bytes(tax_original)

    def test_a_summary_may_give_its_readmes_language_or_null_and_only_a_given_one_is_kept(self):
        """#487: RisingRepos records the language a README is written in as `readme_language`, and the site takes it
        before RisingRepos publishes it, as an optional field that may be null, so that the file is not refused
        (RisingRepos#416). A given language reaches the summary; a null or a missing one leaves no key; a value that is
        not a string fails the build and names the file."""
        shard = read_json(self.shard_file)
        first, second = shard["summaries"][0], shard["summaries"][1]
        first["readme_language"] = "English"
        second["readme_language"] = None
        write_json(self.shard_file, shard)
        rows = read_json(self.board_file())["rows"]
        history = self.history()
        by_id = {row["github_id"]: entry for row, entry in zip(rows, history["rows"], strict=True)}
        self.assertEqual(self.summary_for(by_id[first["github_id"]])["readme_language"], "English")
        self.assertNotIn("readme_language", self.summary_for(by_id[second["github_id"]]))
        missing = [item for item in shard["summaries"][2:] if item["github_id"] in by_id]
        self.assertTrue(missing)
        self.assertNotIn("readme_language", self.summary_for(by_id[missing[0]["github_id"]]))

        first["readme_language"] = 3
        write_json(self.shard_file, shard)
        shutil.rmtree(self.out)
        self.assertBuildFails(str(self.shard_file))

    def test_duplicate_github_id_across_monthly_shards_fails_the_build(self):
        """A repository may appear in only one monthly summary shard."""
        shard = read_json(self.shard_file)
        oct_shard = self.data / "summaries" / "months" / "2026-10" / "summaries.json"
        duplicate = {**shard["summaries"][0], "board_day": "2026-10-15"}
        write_json(oct_shard, {"schema_version": 1, "month": "2026-10", "summaries": [duplicate]})
        self.assertBuildFails(str(self.shard_file), "more than once")

    def test_summary_schemas_refuse_remote_references_without_fetching(self):
        """A remote $ref in taxonomy.schema.json or summaries.schema.json is refused before compilation."""
        for schema_path in (self.taxonomy_schema, self.summaries_schema):
            with self.subTest(schema=schema_path.name):
                original = schema_path.read_bytes()
                value = read_json(schema_path)
                value["definitions"] = {"remote": {"$ref": "https://example.invalid/other.schema.json"}}
                write_json(schema_path, value)
                out = Path(self.enterContext(tempfile.TemporaryDirectory())) / "dist"
                with mock.patch("urllib.request.urlopen") as urlopen:
                    with self.assertRaises(DataError) as refused:
                        sitebuild.build(out, data=self.data, noindex=False)
                urlopen.assert_not_called()
                self.assertIn(str(schema_path), str(refused.exception))
                schema_path.write_bytes(original)


class OpenedRowSummaries(BuildTest):
    """Browser checks for opened-row summaries and groups at phone and desktop widths (P5, P6, P15)."""

    def open_row_named(self, page, full_name: str):
        row = page.locator(
            "table.chart > tbody > tr", has=page.locator(f"th.re a[href='https://github.com/{full_name}']")
        )
        row.locator("summary").first.click()
        row.locator(".op table").wait_for()
        return row

    def test_opened_rows_render_summary_groups_plain_text_markup_and_omit_none_fit_or_missing(self):
        """Verifies plain-text rendering of untrusted summary HTML, resolved group pills, none_fit omission,
        absent-summary omission, and zero horizontal overflow on phone (390 px) and desktop (1440 px)."""
        # Mutate the copied fixture's Spoon-Knife `how` into two paragraphs so browser checks cover `\n\n` splitting.
        shard = read_json(self.data / "summaries" / "months" / "2026-11" / "summaries.json")
        shard["summaries"][0]["how"] = (
            "Fork the repository on GitHub and clone it locally.\n\nMake a small edit and open a pull request."
        )
        write_json(self.data / "summaries" / "months" / "2026-11" / "summaries.json", shard)
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            for width in (PHONE, DESKTOP):
                with self.subTest(width=width):
                    page = browser.new_page(viewport={"width": width, "height": 900})
                    page.clock.set_fixed_time(published(self.out))
                    page.goto(site, wait_until="load")
                    page.evaluate("document.fonts.ready.then(() => true)")

                    # 1. Row with summary, multi-paragraph `how`, and two canonical groups.
                    spoon = self.open_row_named(page, "octocat/Spoon-Knife")
                    brief = spoon.locator(".op .brief")
                    self.assertEqual(brief.count(), 1)
                    self.assertEqual(brief.locator(".part-title").all_text_contents(), ["Summary", "How it works"])
                    self.assertIn(
                        "practising fork and pull-request workflows", brief.locator(".brief-head").text_content()
                    )
                    paragraphs = brief.locator("p:not(.part-title):not(.brief-head)").all_text_contents()
                    self.assertEqual(len(paragraphs), 3)
                    self.assertIn("trying out GitHub forks, branches, and pull requests", paragraphs[0])
                    self.assertEqual(paragraphs[1], "Fork the repository on GitHub and clone it locally.")
                    self.assertEqual(paragraphs[2], "Make a small edit and open a pull request.")
                    self.assertEqual(
                        brief.locator(".brief-tags li").all_text_contents(),
                        ["Git Tools > Git TUIs", "Education > Coding Tutorials"],
                    )
                    self.assertEqual(brief.locator("a").count(), 0)

                    # 2. Row with hostile HTML/JS markup in headline, what_it_is, and how renders verbatim as text.
                    markup = self.open_row_named(page, "rising-repos-example/markup-in-description")
                    m_brief = markup.locator(".op .brief")
                    self.assertEqual(m_brief.locator(".part-title").all_text_contents(), ["Summary", "How it works"])
                    self.assertIn('<script>alert("rr")</script>', m_brief.locator(".brief-head").text_content())
                    self.assertIn("<img src=x onerror=alert(1)>", m_brief.text_content())
                    self.assertIn('<script>alert("how")</script>', m_brief.text_content())
                    self.assertEqual(m_brief.locator("script, img, b, a").count(), 0)

                    # 3. Row with none_fit renders UTF-8 summary and omits group list completely.
                    utf8 = self.open_row_named(page, "rising-repos-example/text-beyond-ascii")
                    u_brief = utf8.locator(".op .brief")
                    self.assertIn("日本語", u_brief.locator(".brief-head").text_content())
                    self.assertIn("Build from source with Cargo", u_brief.text_content())
                    self.assertEqual(u_brief.locator(".brief-tags").count(), 0)
                    self.assertEqual(u_brief.locator("ul, li").count(), 0)

                    # 4. Row with no summary renders no .brief section.
                    plain = self.open_row_named(page, "octocat/Hello-World")
                    self.assertEqual(plain.locator(".op .brief").count(), 0)

                    # 5. No horizontal overflow at this viewport width.
                    wider = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
                    self.assertFalse(wider, f"page overflowed horizontally at {width} px")
                    page.close()


if __name__ == "__main__":
    unittest.main()
