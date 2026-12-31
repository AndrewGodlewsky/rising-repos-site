"""Repository summaries and canonical taxonomy groups in the contract, `/summaries/<hex>.json` buckets, `history.json`
`br` pointers, and opened rows (AndrewGodlewsky/RisingRepos#374, #387).

Validates optional loading when `site-data/summaries/` is absent (P18), strict schema and cross-field validation
when present (P19), resolution of canonical group identifiers to human-readable paths in `/summaries/<hex>.json`
buckets referenced from `history.json`, and safe plain-text rendering in opened rows at phone and desktop widths
(P5, P6, P15).
"""

import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import BuildTest, every_file, read_json, write_json
from jinja2.utils import htmlsafe_json_dumps
from test_catalogue import PLUGS_INTO

import sitebuild
from sitebuild import board_day_page, summary_bucket_path
from sitebuild.contract import DataError, summaries
from sitework.layout import chrome, published, served

NEWEST = "2026-11-09"
SPOON = 1300192
"""octocat/Spoon-Knife's id, a row of the example with a summary of two groups."""
PHONE, DESKTOP = 390, 1440


SUMMARISED = re.compile(r'<td class=de role=cell dir=auto data-d=(?:"([^"]*)"|([^\s">]+))>[^<]*</td>')
"""The line under the name of a row whose summary's headline stands in place of its own description, which the line
keeps in its data-d (#487)."""


def unsummarised(html: str, descriptions: dict) -> str:
    """Without summaries a board shows its own descriptions, and Search has no subjects, topic ids or pairs of topics
    and its first page gives the owners' descriptions (#487, #601, #605, #828)."""

    def opening(match):
        page = json.loads(match[1])
        page["children"] = {"Game Development": []}
        page["uncategorised"] = page["total"]
        for row in page["results"]:
            row["topics"] = []
            row["generated_headline"] = row["generated_summary"] = descriptions[row["github_id"]] or ""
            row["generated_how"] = ""
        return f"<template id=opening-rows>{htmlsafe_json_dumps(page, sort_keys=True)}</template>"

    html = re.sub(r"<template id=opening-rows>([^<]+)</template>", opening, html)
    subject = r"^<li data-topic=[^>]+><span>[^<]+</span> <span class=num>[\d,]+</span></li>\n"
    html = re.sub(subject, "", html, flags=re.M)
    html = re.sub(r"(<ul id=archive-topics) data-ids='[^']+'", r"\1", html)
    none = """data-pairs='{"": [], "30": [], "7": [], "90": []}'"""
    html = re.sub(r"data-pairs='[^']+'", none, html)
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
        summarised row's name and what Search takes from topics (#487, #601, #605), with no `br` key or buckets."""
        headlines = {summary["headline"] for summary in summaries(self.data).values()}
        with_pages = {path: page.html for path, page in self.build_pages("--no-share-images").items()}
        with_history = read_json(self.out / board_day_page(NEWEST).replace("index.html", "history.json"))
        self.assertTrue(any("br" in entry for entry in with_history["rows"]))
        self.assertTrue(all("summary" not in entry for entry in with_history["rows"]))
        self.assertTrue((self.out / "summaries").is_dir())
        shutil.rmtree(self.out)
        shutil.rmtree(self.data / "summaries")
        self.taxonomy_schema.unlink()
        self.summaries_schema.unlink()
        without_pages = {path: page.html for path, page in self.build_pages("--no-share-images").items()}
        self.assertTrue(any(headline in html for html in with_pages.values() for headline in headlines))
        descriptions = {row["github_id"]: row.get("description") for row in read_json(self.board_file())["rows"]}
        with_pages = {path: unsummarised(html, descriptions) for path, html in with_pages.items()}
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

    def test_a_summary_may_give_its_kind_platforms_alternatives_and_search_phrases_and_only_the_catalogue_changes(
        self,
    ):
        """#613, #614, #659: the site takes `kind`, `platforms`, `alternatives_to`, `search_phrases`, and eleven of the
        twelve fields of format 4 as optional ones, so a shard that gives them is not refused and one without them
        builds as before (P18). Only the catalogue reads these, so every other file of the build is the same, byte for
        byte, with them or without them (C20, #612): the pages, `history.json`, and the summary buckets do not carry
        them. The twelfth, `maturity`, is in an opened row too, and `tests/test_history.py` holds where it goes."""
        self.build_pages("--no-share-images")
        without = every_file(self.out)
        shutil.rmtree(self.out)
        shard = read_json(self.shard_file)
        first, second = shard["summaries"][0], shard["summaries"][1]
        first["kind"] = "self-hosted-app"
        first["platforms"] = ["docker", "linux", "macos", "windows", "single-binary"]
        first["alternatives_to"] = ["Google Photos", "Apple Photos", "日本語の写真", "A" * 60, "<b>Notion</b>"]
        first["search_phrases"] = ["self-hosted photo library", "B" * 100, "a", "b", "c"]
        first.update({field: value for field, value in PLUGS_INTO.items() if field != "maturity"})
        second["kind"] = "other"
        second["platforms"] = second["alternatives_to"] = second["search_phrases"] = []
        write_json(self.shard_file, shard)
        self.build_pages("--no-share-images")
        written = every_file(self.out)
        written_catalogue = {k: written.pop(k) for k in list(written) if k.startswith("catalogue/")}
        without_catalogue = {k: without.pop(k) for k in list(without) if k.startswith("catalogue/")}
        self.assertNotEqual(written_catalogue, without_catalogue)
        self.assertEqual(written, without)

    def test_each_new_summary_field_is_read_within_its_bounds_and_refused_past_them_naming_the_file(self):
        """#613, #614: `kind` is one of its forms, `platforms` up to 5 of its ways each once, and `alternatives_to`
        and `search_phrases` up to 5 single lines each once, of at most 60 and 100 characters. A value at a bound is
        read, and one past it fails and names the file (P19)."""
        cases = [
            ("kind outside its forms", "kind", "plugin-or-extension", "plugin"),
            (
                "six platforms",
                "platforms",
                ["docker", "linux", "macos", "windows", "ios"],
                ["docker", "linux", "macos", "windows", "ios", "android"],
            ),
            ("a platform twice", "platforms", ["docker"], ["docker", "docker"]),
            ("a platform outside its ways", "platforms", ["go-module"], ["freebsd"]),
            ("an alternative past 60 characters", "alternatives_to", ["x" * 60], ["x" * 61]),
            ("six alternatives", "alternatives_to", list("abcde"), list("abcdef")),
            ("an alternative twice", "alternatives_to", ["Notion"], ["Notion", "Notion"]),
            ("an empty alternative", "alternatives_to", ["Notion"], [""]),
            ("an alternative of two lines", "alternatives_to", ["Notion"], ["Notion\n"]),
            ("a search phrase past 100 characters", "search_phrases", ["y" * 100], ["y" * 101]),
            ("six search phrases", "search_phrases", list("abcde"), list("abcdef")),
            ("a search phrase with a tab", "search_phrases", ["remove windows bloatware"], ["remove\twindows"]),
            ("a list where one is expected", "search_phrases", [], "remove windows bloatware"),
        ]
        original = self.shard_file.read_bytes()
        for label, field, within, past in cases:
            with self.subTest(label):
                shard = read_json(self.shard_file)
                try:
                    shard["summaries"][0][field] = within
                    write_json(self.shard_file, shard)
                    summaries(self.data)
                    shard["summaries"][0][field] = past
                    write_json(self.shard_file, shard)
                    with self.assertRaises(DataError) as refused:
                        summaries(self.data)
                    self.assertIn(str(self.shard_file), str(refused.exception))
                finally:
                    self.shard_file.write_bytes(original)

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

    def open_board(self, browser, site: str, width: int):
        page = browser.new_page(viewport={"width": width, "height": 900})
        page.clock.set_fixed_time(published(self.out))
        page.goto(site, wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        return page

    def test_an_opened_row_pairs_how_it_works_with_its_boards_below_the_stars_where_they_fit(self):
        """#487, #534: the summary and candles take the full measure. The prose and boards share the next
        line on a wide screen and stack on a narrow one. The summary stays plain text (P5, P6)."""
        shard_path = self.data / "summaries" / "months" / "2026-11" / "summaries.json"
        shard = read_json(shard_path)
        (spoon,) = [item for item in shard["summaries"] if item["github_id"] == SPOON]
        spoon["how"] = (
            "Fork the repository on GitHub and clone it locally.\n\nMake a small edit and open a pull request."
        )
        write_json(shard_path, shard)
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            for width in (PHONE, 768, 1024, 1140, DESKTOP):
                with self.subTest(width=width):
                    page = self.open_board(browser, site, width)
                    row = self.open_row_named(page, "octocat/Spoon-Knife")
                    parts = row.locator(".op .lt > *").evaluate_all("parts => parts.map(part => part.className)")
                    self.assertEqual(parts, ["brief", "candles", "how", "more-days-wrap"])
                    # Opening the row can scroll it into view. Compare all six boxes in the same frame (#357).
                    boxes = row.locator(".op .lt > *, .op .run, .op .activity")
                    brief, stars, how, boards, strip, activity = boxes.evaluate_all(
                        "parts => parts.map(part => part.getBoundingClientRect().toJSON())"
                    )
                    self.assertAlmostEqual(brief["width"], stars["width"], delta=1)
                    self.assertGreater(how["top"], stars["bottom"])
                    if width >= 1140:
                        self.assertAlmostEqual(how["top"], boards["top"], delta=1)
                        self.assertGreater(boards["left"], how["right"])
                    else:
                        self.assertGreater(boards["top"], how["bottom"])
                    self.assertAlmostEqual(boards["right"], stars["right"], delta=1)
                    self.assertGreater(strip["top"], boards["bottom"])
                    self.assertGreater(activity["top"], strip["bottom"])
                    self.assertAlmostEqual(strip["right"], activity["right"], delta=1)
                    if width == DESKTOP:
                        self.assertAlmostEqual(strip["right"], stars["right"], delta=1)
                        self.assertLess(strip["top"] - boards["bottom"], 32)
                    elif width >= 768:
                        self.assertGreater(strip["right"], stars["right"])
                    self.assertFalse(row.locator(".more-days-wrap").evaluate("w => w.scrollWidth > w.clientWidth"))
                    self.assertEqual(row.locator(".op .brief").inner_text().strip(), spoon["what_it_is"])
                    self.assertEqual(
                        row.locator(".op .how p").all_inner_texts(),
                        [
                            "How it works",
                            "Fork the repository on GitHub and clone it locally.",
                            "Make a small edit and open a pull request.",
                        ],
                    )
                    self.assertNotIn(spoon["headline"], row.locator(".op").inner_text())
                    markup = self.open_row_named(page, "rising-repos-example/markup-in-description")
                    self.assertIn("<img src=x onerror=alert(1)>", markup.locator(".op .brief").text_content())
                    self.assertIn('<script>alert("how")</script>', markup.locator(".op .how").text_content())
                    self.assertEqual(markup.locator(".op .brief, .op .how").locator("script, img, b, a").count(), 0)
                    wider = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
                    self.assertFalse(wider, f"page overflowed horizontally at {width} px")
                    page.close()

    def test_the_facts_start_with_each_domain_once_and_its_labels_under_it(self):
        """#487: the domains and labels of a summary's groups head the column of facts, each domain once, by its
        name, with the labels of its groups under it, in the order the summary gives them."""
        taxonomy = read_json(self.data / "summaries" / "taxonomy.json")
        git = [group for group in taxonomy["groups"] if group["domain"] == "git-tools"][:2]
        shard_path = self.data / "summaries" / "months" / "2026-11" / "summaries.json"
        shard = read_json(shard_path)
        (spoon,) = [item for item in shard["summaries"] if item["github_id"] == SPOON]
        spoon["groups"] = [git[0]["id"], "education/coding-tutorials", git[1]["id"]]
        write_json(shard_path, shard)
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            page = self.open_board(browser, site, DESKTOP)
            row = self.open_row_named(page, "octocat/Spoon-Knife")
            domains = row.locator(".op .side .dm")
            self.assertEqual(domains.get_attribute("aria-label"), "Domains and labels")
            self.assertEqual(domains.locator(".part-title").inner_text(), "Domains and labels")
            self.assertEqual(domains.locator("p.dn").all_inner_texts(), ["Git Tools", "Education"])
            self.assertEqual(
                domains.locator("ul").evaluate_all(
                    "lists => lists.map(list => [...list.children].map(i => i.innerText))"
                ),
                [[git[0]["name"], git[1]["name"]], ["Coding Tutorials"]],
            )
            side = row.locator(".op .side > *").evaluate_all("parts => parts.map(part => part.className)")
            self.assertEqual(side, ["readme-preview", "dm", "fa"])
            topics = row.locator(".fa > div").evaluate_all(
                """groups => groups.map(g => [g.getAttribute('aria-label'),
                   [...g.querySelectorAll('dt')].map(t => t.textContent)])"""
            )
            names = ["Board history", "Growth", "Repository"]
            self.assertEqual([name for name, _ in topics], names)
            self.assertEqual(row.locator(".fa .part-title").all_inner_texts(), names)
            self.assertEqual(topics[0][1], ["Best board rank", "On the last 2 boards", "First on a board"])
            self.assertEqual(
                topics[1][1],
                ["Multiple", "Pace for size", "Forks gained", "Star band", "Gained in 7 days", "Gained in 30 days"],
            )
            for term in ("Language", "Licence", "Created", "Last pushed"):
                self.assertIn(term, topics[2][1])
            for label, neighbour in (
                ("Best board rank", "On the last 2 boards"),
                ("Multiple", "Pace for size"),
                ("Language", "Licence"),
            ):
                left, right = row.locator(".fa dt").evaluate_all(
                    "(terms, names) => names.map(n => terms.find(t => t.textContent === n)"
                    ".getBoundingClientRect().toJSON())",
                    [label, neighbour],
                )
                self.assertAlmostEqual(left["top"], right["top"], delta=1)
                self.assertLess(left["right"], right["left"])
            history = read_json(self.out / board_day_page(NEWEST).replace("index.html", "history.json"))
            shown = row.locator(".fa dl > div").evaluate_all(
                "pairs => pairs.map(p => [p.querySelector('dt').textContent, p.querySelector('dd').textContent])"
            )
            entry = next(r for r in history["rows"] if r.get("br") and r["br"][1] == str(SPOON))
            # The best board rank's day, its fourth part, is read after it (#576).
            self.assertCountEqual(shown, [[fact[0], " ".join([fact[1], *fact[3:]])] for fact in entry["facts"]])
            plain = self.open_row_named(page, "rising-repos-example/text-beyond-ascii")
            self.assertEqual(plain.locator(".op .dm").count(), 0)
            page.close()

    def test_a_row_without_a_summary_shows_no_card_no_how_and_no_domains(self):
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            page = self.open_board(browser, site, DESKTOP)
            row = self.open_row_named(page, "octocat/Hello-World")
            parts = row.locator(".op .lt > *").evaluate_all("parts => parts.map(part => part.className)")
            self.assertEqual(parts, ["candles", "more-days-wrap"])
            self.assertEqual(row.locator(".op .dm").count(), 0)
            self.assertTrue(row.locator(".op .fa").is_visible())
            self.assertTrue(row.locator(".op .run + .activity").is_visible())
            page.close()

    def test_a_row_whose_summary_cannot_be_had_still_draws_its_candles_facts_and_activity(self):
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            page = browser.new_page(viewport={"width": DESKTOP, "height": 900})
            page.clock.set_fixed_time(published(self.out))
            page.route("**/summaries/*.json", lambda route: route.fulfill(status=404, body="gone"))
            page.goto(site, wait_until="load")
            row = self.open_row_named(page, "octocat/Spoon-Knife")
            parts = row.locator(".op .lt > *").evaluate_all("parts => parts.map(part => part.className)")
            self.assertEqual(parts, ["candles", "more-days-wrap"])
            self.assertTrue(row.locator(".op .fa").is_visible())
            self.assertTrue(row.locator(".op .run + .activity").is_visible())
            page.close()


if __name__ == "__main__":
    unittest.main()
