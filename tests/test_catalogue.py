"""The catalogue the query service searches, `/catalogue.tsv`, in format 3 (#612, #613, #614, #616).

Its format is a contract with the service, AndrewGodlewsky/rising-repos-api#25, which refuses the whole file for one
line it cannot read, so these hold what that contract says: the two opening lines, the 25 fields of every line, the
fields a board's row and an established repository's give, and one line for each repository. They build the
example, with the summaries and the established list each case needs.
"""

from helpers import BuildTest, read_json, write_json
from test_established import LIBRARY, LIST, SPOON, repository, summary

HEADER = (
    "# rising-repos catalogue, format 3\n"
    "full_name\tlanguage\tstars\tlast_board_day\tlast_rank\thistory\tdescription\tgithub_id\theadline\ttopics\t"
    "license\tpushed_at\tgained_1_day\trecent_forks\twhat_it_is\tcreated_at\tstar_band\tsource\tarchived\t"
    "readme_language\tkind\tplatforms\talternatives_to\tsearch_phrases\thow\n"
)
"""The catalogue's first two lines, as the service's README gives them for format 3."""

NEWEST = "2026-11-09"
BOARD_FIELDS = ("last_board_day", "last_rank", "history", "gained_1_day", "recent_forks")


class TheCatalogue(BuildTest):
    @property
    def november(self):
        return self.data / "summaries" / "months" / "2026-11" / "summaries.json"

    def catalogue(self) -> str:
        self.build_pages("--no-share-images")
        return (self.out / "catalogue.tsv").read_text(encoding="utf-8")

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

    def test_the_catalogue_opens_with_format_3_and_its_25_field_names_and_every_line_has_25_fields(self):
        self.establish(repository(LIBRARY, "established-example/library", 10000))
        text = self.catalogue()
        self.assertTrue(text.startswith(HEADER), text[: len(HEADER)])
        lines = text.split("\n")
        self.assertEqual(lines[-1], "", "the file ends with a line feed")
        self.assertNotIn("\r", text)
        self.assertEqual(len(lines[2:-1]), 6, "the example's five rows and the established library")
        for line in lines[2:-1]:
            with self.subTest(line.split("\t")[0]):
                self.assertEqual(len(line.split("\t")), 25)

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
        self.summarise(SPOON, how="One\ttwo\nthree\u2028four", headline="Head\rline")
        self.establish(
            repository(LIBRARY, "established-example/library", 10000, description="Owner\twrote\r\nthis"),
            summaries=(summary(LIBRARY, ["none_fit"], what_it_is="What\x85it is"),),
        )
        rows = self.rows()
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows["octocat/Spoon-Knife"]["how"], "One two three four")
        self.assertEqual(rows["octocat/Spoon-Knife"]["headline"], "Head line")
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
        summarised = read_json(self.november)["summaries"]
        spoon = next(item for item in summarised if item["github_id"] == SPOON)
        self.assertEqual(rows["octocat/Spoon-Knife"]["how"], spoon["how"])
        self.assertEqual(rows["octocat/Hello-World"]["how"], "")
