"""The catalogue the query service searches, `/catalogue/index.json` and its parts, in format 4 (#612, #613, #614,
#616, #647, #659).

Its format is a contract with the service, AndrewGodlewsky/rising-repos-api#25, #34, and #40, which refuses the whole
refresh for one bad part, repeated id, or line it cannot read, so these hold what that contract says: the manifest,
the two opening lines and 37 fields of every part, the fields a board's row and an established repository's give,
one line for each repository across all parts, and bounded content-hashed parts. They build the example, with the
summaries and the established list each case needs.
"""

import hashlib
import json
import re
from unittest.mock import patch

from helpers import BuildTest, read_json, write_json
from test_established import LIBRARY, LIST, SPOON, repository, summary

from sitebuild.repo_list import CATALOGUE_INDEX, CATALOGUE_MAX_PARTS, catalogue_parts

HEADER = (
    "# rising-repos catalogue, format 4\n"
    "full_name\tlanguage\tstars\tlast_board_day\tlast_rank\thistory\tdescription\tgithub_id\theadline\ttopics\t"
    "license\tpushed_at\tgained_1_day\trecent_forks\twhat_it_is\tcreated_at\tstar_band\tsource\tarchived\t"
    "readme_language\tkind\tplatforms\talternatives_to\tsearch_phrases\thow\t"
    "ai_addon\tai_clients\tllm_providers\tintegrates_with\tbuilt_on\trequirements\tdata_locality\t"
    "commercial_model\tpaper_implementation\tmaturity\tmodalities\taudience\n"
)
"""The catalogue's first two lines, as the service's README gives them for format 4."""

PLUGS_INTO = {
    "ai_addon": "mcp-server",
    "ai_clients": ["cursor", "any-mcp-client"],
    "llm_providers": ["ollama"],
    "integrates_with": ["GitHub", "Café <b>Notes</b>"],
    "built_on": ["FFmpeg"],
    "requirements": ["api-key", "gpu"],
    "data_locality": "local-optional",
    "commercial_model": "open-core",
    "paper_implementation": "official",
    "maturity": "beta",
    "modalities": {"inputs": ["text", "image"], "outputs": []},
    "audience": ["developers"],
}
"""Every field that format 4 adds, as a summary gives it (#659)."""

PART_PATH = re.compile(r"^/catalogue/[A-Za-z0-9_-]{1,64}\.tsv$")
"""What AndrewGodlewsky/rising-repos-api#34 holds every manifest part path to."""

NEWEST = "2026-11-09"
BOARD_FIELDS = ("last_board_day", "last_rank", "history", "gained_1_day", "recent_forks")


class TheCatalogue(BuildTest):
    @property
    def november(self):
        return self.data / "summaries" / "months" / "2026-11" / "summaries.json"

    def built_parts(self) -> tuple[dict, list[tuple[str, str]]]:
        """Build the site and return the manifest plus each listed part's manifest path and UTF-8 text."""
        self.build_pages("--no-share-images")
        self.assertFalse((self.out / "catalogue.tsv").exists(), "monolithic catalogue.tsv is no longer written")
        manifest = read_json(self.out / CATALOGUE_INDEX)
        parts = [(path, (self.out / path.lstrip("/")).read_text(encoding="utf-8")) for path in manifest["parts"]]
        return manifest, parts

    def catalogue(self) -> str:
        """The example's built catalogue, which fits in one part."""
        _, parts = self.built_parts()
        self.assertEqual(len(parts), 1)
        return parts[0][1]

    def lines(self) -> list[dict[str, str]]:
        """Each line of the built catalogue after the two opening ones, as its fields by their names."""
        lines = self.catalogue().split("\n")
        names = lines[1].split("\t")
        return [dict(zip(names, line.split("\t"), strict=True)) for line in lines[2:] if line]

    def rows(self) -> dict[str, dict[str, str]]:
        """The lines of the built catalogue by each one's name."""
        return {row["full_name"]: row for row in self.lines()}

    def summarise(self, github_id: int, **fields) -> None:
        """Give the board summary of `github_id` in the example's November file `fields` besides its own."""
        shard = read_json(self.november)
        for item in shard["summaries"]:
            if item["github_id"] == github_id:
                item.update(fields)
        write_json(self.november, shard)

    def establish(self, *repositories: dict, summaries: tuple[dict, ...] = ()) -> None:
        """Write the established list with `repositories`, and its December summaries with `summaries`."""
        folder = self.data / "established"
        write_json(
            folder / "repositories.json",
            {"schema_version": 1, "least_stars": 10000, "repositories": list(repositories)},
        )
        if summaries:
            write_json(
                folder / "summaries" / "2026-12.json",
                {"schema_version": 1, "month": "2026-12", "summaries": list(summaries)},
            )

    def test_the_catalogue_opens_with_format_4_and_its_37_field_names_and_every_line_has_37_fields(self):
        self.establish(repository(LIBRARY, "established-example/library", 10000))
        text = self.catalogue()
        self.assertTrue(text.startswith(HEADER), text[: len(HEADER)])
        lines = text.split("\n")
        self.assertEqual(lines[-1], "", "the file ends with a line feed")
        self.assertNotIn("\r", text)
        self.assertEqual(len(lines[2:-1]), 6, "the example's five rows and the established library")
        for line in lines[2:-1]:
            with self.subTest(line.split("\t")[0]):
                self.assertEqual(len(line.split("\t")), 37)

    def test_a_board_row_gives_its_summarys_kind_platforms_alternatives_phrases_and_how_and_its_board_band(self):
        """A board's row keeps the board's figures and adds, from its summary, what format 3 adds, each list as one
        line of JSON. Its band is the one of its board's star bands that its stars that day fall in, as the board's
        filter labels it."""
        self.summarise(
            SPOON,
            readme_language="English",
            kind="template",
            platforms=["browser", "linux"],
            alternatives_to=["Bitbucket", "Café Forks"],
            search_phrases=["practise forking a repository"],
            how="It is a page and a stylesheet to fork.",
        )
        row = self.rows()["octocat/Spoon-Knife"]
        self.assertEqual(row["source"], "board")
        self.assertEqual(row["stars"], "13250")
        self.assertEqual(row["last_board_day"], NEWEST)
        self.assertEqual(row["created_at"], "2011-01-27T19:30:43Z")
        self.assertEqual(row["star_band"], "10k–30k")
        self.assertEqual(row["readme_language"], "English")
        self.assertEqual(row["kind"], "template")
        self.assertEqual(row["platforms"], '["browser","linux"]')
        self.assertEqual(row["alternatives_to"], '["Bitbucket","Café Forks"]')
        self.assertEqual(row["search_phrases"], '["practise forking a repository"]')
        self.assertEqual(row["how"], "It is a page and a stylesheet to fork.")
        self.assertEqual(row["archived"], "")

    def test_a_row_gives_what_its_summary_says_it_plugs_into_and_needs_and_keeps_an_empty_list_from_no_answer(self):
        """#659: a field with one value is its plain text, a list is one line of JSON, and `modalities` is a JSON object
        of its two lists. An empty list stays `[]`, since for `requirements` it says that the README names none, and a
        field the summary leaves out is empty, since it says nothing. A summary of a board and an established
        repository's are written alike."""
        self.summarise(SPOON, **PLUGS_INTO)
        none = ("ai_clients", "llm_providers", "integrates_with", "built_on", "requirements")
        self.establish(
            repository(LIBRARY, "established-example/library", 10000),
            summaries=(summary(LIBRARY, ["none_fit"], maturity="moved", **{field: [] for field in none}),),
        )
        rows = self.rows()
        self.assertEqual(
            {field: rows["octocat/Spoon-Knife"][field] for field in PLUGS_INTO},
            {
                "ai_addon": "mcp-server",
                "ai_clients": '["cursor","any-mcp-client"]',
                "llm_providers": '["ollama"]',
                "integrates_with": '["GitHub","Café <b>Notes</b>"]',
                "built_on": '["FFmpeg"]',
                "requirements": '["api-key","gpu"]',
                "data_locality": "local-optional",
                "commercial_model": "open-core",
                "paper_implementation": "official",
                "maturity": "beta",
                "modalities": '{"inputs":["text","image"],"outputs":[]}',
                "audience": '["developers"]',
            },
        )
        self.assertEqual(
            {field: rows["established-example/library"][field] for field in PLUGS_INTO},
            {**dict.fromkeys(PLUGS_INTO, ""), **dict.fromkeys(none, "[]"), "maturity": "moved"},
        )

    def test_an_established_repository_never_on_a_board_leaves_every_board_field_empty_and_is_listed_once(self):
        """#612: one never on a board has no board day, rank, history, gain, or forks, and its band is the newest
        board's band for its stars. One that was on a board is listed once, as the board's, with the board's figures
        and history, and takes only `archived` from the established list."""
        self.establish(
            repository(SPOON, "octocat/Spoon-Knife", 13000, archived=True),
            repository(LIBRARY, "established-example/library", 10000),
            repository(
                LIST,
                "established-example/awesome-list",
                250000,
                language=None,
                description=None,
                license=None,
                pushed_at=None,
                created_at=None,
                archived=True,
            ),
            summaries=(
                summary(LIBRARY, ["api-tools/api-clients"], kind="library", alternatives_to=["Postman"]),
                summary(LIST, ["none_fit"]),
            ),
        )
        lines = self.lines()
        self.assertEqual([row["github_id"] for row in lines].count(str(SPOON)), 1)
        rows = {row["full_name"]: row for row in lines}
        spoon = rows["octocat/Spoon-Knife"]
        self.assertEqual(
            (spoon["source"], spoon["stars"], spoon["history"], spoon["archived"]),
            ("board", "13250", f"{NEWEST}:3", "1"),
        )
        library = rows["established-example/library"]
        self.assertEqual([library[field] for field in BOARD_FIELDS], [""] * 5)
        self.assertEqual(library["source"], "established")
        self.assertEqual(library["stars"], "10000")
        self.assertEqual(library["github_id"], str(LIBRARY))
        self.assertEqual(library["star_band"], "10k–30k")
        self.assertEqual(library["archived"], "0")
        self.assertEqual(library["topics"], '["API Tools > API Clients"]')
        self.assertEqual(library["headline"], f"Headline of {LIBRARY}.")
        self.assertEqual(library["how"], "The README does not explain how it works.")
        self.assertEqual(
            (library["kind"], library["alternatives_to"], library["platforms"]), ("library", '["Postman"]', "")
        )
        self.assertEqual(library["license"], "MIT")
        self.assertEqual(library["pushed_at"], "2026-12-20T08:01:02Z")
        self.assertEqual(library["created_at"], "2014-03-04T05:06:07Z")
        listed = rows["established-example/awesome-list"]
        self.assertEqual([listed[field] for field in BOARD_FIELDS], [""] * 5)
        self.assertEqual((listed["star_band"], listed["archived"], listed["topics"]), ("30k+", "1", "[]"))
        self.assertEqual([listed[field] for field in ("language", "description", "license", "created_at")], [""] * 4)

    def test_owner_and_model_text_with_a_tab_or_a_line_break_stays_on_its_own_line_in_its_own_field(self):
        """P5: a tab, a line break, or a character that ends a line, in an owner's description or a generated text,
        is made a space, so that it cannot add a field or start a line the service would read as a repository."""
        self.summarise(SPOON, how="One\ttwo\nthree\u2028four", headline="Head\rline", integrates_with=["Git\u2028Hub"])
        self.establish(
            repository(LIBRARY, "established-example/library", 10000, description="Owner\twrote\r\nthis"),
            summaries=(summary(LIBRARY, ["none_fit"], what_it_is="What\x85it is"),),
        )
        rows = self.rows()
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows["octocat/Spoon-Knife"]["how"], "One two three four")
        self.assertEqual(rows["octocat/Spoon-Knife"]["headline"], "Head line")
        self.assertEqual(rows["octocat/Spoon-Knife"]["integrates_with"], '["Git Hub"]')
        self.assertEqual(rows["established-example/library"]["description"], "Owner wrote  this")
        self.assertEqual(rows["established-example/library"]["what_it_is"], "What it is")

    def test_a_build_without_the_established_list_or_the_newer_summary_fields_writes_board_rows_with_them_empty(self):
        """P18: the example has no established folder, and its summaries give none of the newer fields, so each row
        is a board's, with `archived` and the summary's newer fields empty and its `how` from its summary. A data
        folder from before `star_bands` gives no band, and its rows leave `star_band` empty."""
        self.drop_fields("star_bands")
        rows = self.rows()
        self.assertEqual({row["source"] for row in rows.values()}, {"board"})
        for name, row in rows.items():
            with self.subTest(name):
                for field in ("star_band", "archived", "readme_language", "kind", "platforms", "alternatives_to"):
                    self.assertEqual(row[field], "", field)
                self.assertEqual(row["search_phrases"], "")
                self.assertEqual({row[field] for field in PLUGS_INTO}, {""})
        summarised = read_json(self.november)["summaries"]
        spoon = next(item for item in summarised if item["github_id"] == SPOON)
        self.assertEqual(rows["octocat/Spoon-Knife"]["how"], spoon["how"])
        self.assertEqual(rows["octocat/Hello-World"]["how"], "")

    def test_the_catalogue_splits_into_content_hashed_parts_under_the_limit_listed_in_index_json(self):
        """#647: when rows outgrow `CATALOGUE_PART_BYTES`, the build writes multiple standalone format 4 parts under
        `catalogue/`, each named with its SHA-256 prefix, listed in order in `catalogue/index.json`, with every
        repository present once and no monolithic `catalogue.tsv`."""
        self.establish(repository(LIBRARY, "established-example/library", 10000))
        limit = 1_500
        with patch("sitebuild.repo_list.CATALOGUE_PART_BYTES", limit):
            manifest, parts = self.built_parts()
        self.assertIs(type(manifest["format"]), int)
        self.assertEqual(manifest["format"], 4)
        self.assertGreater(len(parts), 1)
        self.assertEqual(len(manifest["parts"]), len(set(manifest["parts"])))
        seen_ids: list[str] = []
        for index, (path, text) in enumerate(parts, 1):
            self.assertRegex(path, PART_PATH)
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]
            self.assertEqual(path, f"/catalogue/part-{index:02d}-{digest}.tsv")
            self.assertTrue(text.startswith(HEADER))
            self.assertLessEqual(len(text.encode("utf-8")), limit)
            rows = text.split("\n")[2:-1]
            self.assertTrue(rows)
            for row in rows:
                fields = row.split("\t")
                self.assertEqual(len(fields), 37)
                seen_ids.append(fields[7])
        self.assertEqual(len(seen_ids), 6)
        self.assertEqual(len(seen_ids), len(set(seen_ids)))

    def test_an_empty_catalogue_still_writes_one_part_with_its_header_in_index_json(self):
        """AndrewGodlewsky/rising-repos-api#34 requires 1 to 20 parts in the manifest, so an empty catalogue still
        writes one valid header-only part."""
        files = catalogue_parts([], {}, {})
        manifest = json.loads(files[CATALOGUE_INDEX])
        self.assertEqual(manifest["format"], 4)
        self.assertEqual(len(manifest["parts"]), 1)
        part_path = manifest["parts"][0]
        self.assertRegex(part_path, PART_PATH)
        self.assertEqual(files[part_path.lstrip("/")], HEADER)

    def test_catalogue_parts_refuses_to_exceed_the_manifests_part_limit(self):
        """#647: exceeding `CATALOGUE_MAX_PARTS` fails the build rather than emitting a manifest the service rejects."""
        established = [
            repository(1000 + i, f"established-example/repo-{i}", 10000 + i) for i in range(CATALOGUE_MAX_PARTS + 1)
        ]
        with self.assertRaisesRegex(ValueError, str(CATALOGUE_MAX_PARTS)):
            catalogue_parts([], {}, {}, established, part_bytes=1)
