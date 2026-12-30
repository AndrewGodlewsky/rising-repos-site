"""The build reads the data files only as RisingRepos's data contract (version 1) defines them, and checks
each one against the schema that is shipped with it."""

import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import EXAMPLE, BuildTest, read_json, write_json

import sitebuild
from sitebuild import BOARD, INITIAL_ROWS, SEARCH, board_day_more_page, board_day_page
from sitebuild.contract import SCHEMA_VERSION_NEEDED, DataError, latest_board

COPIED = {
    "contract/daily.schema.json": "4dbf3a662275e3e7e98f1425f1799d970ae62a05f14a1124f072bd4fab95b628",
    "contract/index.schema.json": "e2f3f9467a029962f69c10d9560a710a4aeb0eefa690a537faf75641d6898815",
    "contract/taxonomy.schema.json": "7de344cc10ba79b0198f5de1c9a31d873490e2a431d6d04ca6f2d5683e0ddf14",
    "contract/summaries.schema.json": "15af8d0c71b62f692ad0af6a20b8fe3fb06e4675b2f568d26e71184e81d6d8df",
    "contract/established-repositories.schema.json": "b748623fe67c89fd708b03bd471f548c66d412e538e285f209369aef469dd971",
    "contract/established-summaries.schema.json": "137af872db627b3595cb7e752263adaf68d5c438d7ecb805595d73ed51266dd0",
    "boards/index.json": "e748551f487ba07f4bfa048eba037fe9e19209eddcd28b84a24c5bca9e6ae523",
    "boards/days/2026-11-09/daily.json": "2bc5da3ad1b43211c6c0e2c793f3598bf1c83aeac0dd46a9ac4fe702d7a76bcd",
    "boards/days/2026-11-08/daily.json": "ead49d03abc3e41f0311f73029aa5d7b1fea788a9519bdee88f3075e34f9b88f",
    "summaries/taxonomy.json": "06b9579a803f842ff423d9d2dee4760ebf5de59c3ff9a2bc89f3ee18ded26955",
    "summaries/months/2026-11/summaries.json": "39e2dd4b09be69a2c88b92b0d0154db4f533bd2c179b408bf9c318066cc13a4f",
}
"""The SHA-256 of each file the example copies, by its path under site-data/: the schemas and the example in
RisingRepos's src/risingrepos/publishing/contract/ at a1d0114c4a06ce5cb82995e443ceac8439c83b95, the merge of
AndrewGodlewsky/RisingRepos#409, which gives a board the start time of the update behind it (RisingRepos#51), the number
of the formula that ranked it (RisingRepos#47), for each row, its score and the figures behind it
(AndrewGodlewsky/RisingRepos#49), and the board's state, the star bands it holds back with the counts its own day's
snapshot missed, and the earlier days its ranking lacked (AndrewGodlewsky/RisingRepos#13). For the redesign
(AndrewGodlewsky/RisingRepos#192) it also gives the star bands, and for each row its star history, its gains over 1, 7,
and 30 days, its license, and when its repository was created and last pushed to; since AndrewGodlewsky/RisingRepos#339,
each row's pace for size and the forks it gained, with both board days ranked by formula 3 (#428); since
AndrewGodlewsky/RisingRepos#373 and AndrewGodlewsky/RisingRepos#382, the two-level canonical taxonomy and monthly
repository summary shards; since AndrewGodlewsky/RisingRepos#405, each row's activity on GitHub over the 30 days
before its board day, with each day's level; and since AndrewGodlewsky/RisingRepos#426, whose merge
823ddac0882311a5b3699d45814149d563148c55 the daily schema and the example of 2026-11-09 are copied from, whether an
organisation owns each row's repository and how many people committed to it; and since AndrewGodlewsky/RisingRepos#505,
whose branch's commit d79a8b154611462f8b99b7d0afc3a49a66d0b070 the daily schema and both board days' examples are copied
from, and which RisingRepos's main holds unchanged at 2bcd790a4311b21d42ce45208be002b93ad6e0de, the two sections beside
a board, Climbing steadily and Just launched, which 2026-11-09 lists one item in each of and 2026-11-08 none (#619). The
site takes a field before RisingRepos publishes it, so the summaries schema also gives `readme_language` (#487) and the
optional `kind`, `platforms`, `alternatives_to`, and `search_phrases` (#613, #614), and the schema of the established
list is the site's own, for AndrewGodlewsky/RisingRepos#503 to publish (#612). Both summaries schemas, a board's and the
established repositories', are as RisingRepos published them on 24 December 2026, with the twelve optional fields from
`ai_addon` to `audience` (#659). Since AndrewGodlewsky/RisingRepos#427, each row also gives the share of its
repository's last commits that name an AI coding agent, and those agents. The daily schema and the example of
2026-11-09 are copied from AndrewGodlewsky/RisingRepos#625 at c91be872758e827dac5cc9735a8356876a643d4d. A change to
the contract reaches this copy by a pull request here that changes these too."""


REDESIGN_FIELDS = ("star_bands",)
"""The field of a board day that AndrewGodlewsky/RisingRepos#196 added for the redesign (#192 there)."""

REDESIGN_ROW_FIELDS = (
    "star_history",
    "gained_1_day",
    "gained_7_days",
    "gained_30_days",
    "license",
    "created_at",
    "pushed_at",
)
"""The fields of a row that AndrewGodlewsky/RisingRepos#193, #194, #195, and #197 added for the redesign."""


class TheExample(unittest.TestCase):
    def test_the_tests_build_from_the_contracts_example_and_schemas_byte_for_byte(self):
        files = sorted(path.relative_to(EXAMPLE).as_posix() for path in EXAMPLE.rglob("*") if path.is_file())
        self.assertEqual(files, sorted(COPIED))
        for name, digest in COPIED.items():
            with self.subTest(name):
                self.assertEqual(hashlib.sha256((EXAMPLE / name).read_bytes()).hexdigest(), digest)


class TheDataFiles(BuildTest):
    def test_an_index_that_does_not_match_its_schema_fails_the_build_and_names_the_file(self):
        write_json(self.index, {"schema_version": 1, "board_days": []})
        self.assertBuildFails(str(self.index), "board_days")

    def test_a_board_day_file_that_does_not_match_its_schema_fails_the_build_and_names_the_file(self):
        board = read_json(self.board_file())
        board["rows"][1]["stars"] = "many"
        write_json(self.board_file(), board)
        self.assertBuildFails(str(self.board_file()), "stars")

    def test_a_file_that_is_not_json_fails_the_build_and_names_the_file(self):
        self.board_file().write_text("{", encoding="utf-8")
        self.assertBuildFails(str(self.board_file()))

    def test_a_missing_board_day_file_fails_the_build_and_names_it(self):
        self.board_file().unlink()
        self.assertBuildFails(str(self.board_file()))

    def test_a_board_day_file_whose_board_day_is_not_its_folders_fails_the_build(self):
        board = read_json(self.board_file())
        write_json(self.board_file(), {**board, "board_day": "2026-11-07"})
        self.assertBuildFails(str(self.board_file()), "2026-11-07", "2026-11-09")

    def test_the_build_states_the_lowest_schema_version_its_pages_need_and_fails_on_a_file_below_it(self):
        self.assertEqual(SCHEMA_VERSION_NEEDED, 1)
        below = SCHEMA_VERSION_NEEDED - 1
        schema = read_json(self.daily_schema)
        schema["properties"]["schema_version"]["const"] = below
        write_json(self.daily_schema, schema)
        write_json(self.board_file(), {**read_json(self.board_file()), "schema_version": below})
        self.assertBuildFails(str(self.board_file()), f"version {below}", f"version {SCHEMA_VERSION_NEEDED}")

    def test_a_field_the_pages_do_not_read_added_to_a_row_and_to_the_schema_is_ignored(self):
        # As RisingRepos adds a field: to the schema it ships, as a required field, and to every file. The field was
        # named forks until How it works came to say that formula 3 counts a repository's forks (#428).
        schema = read_json(self.daily_schema)
        row = schema["properties"]["rows"]["items"]
        row["properties"]["open_issues"] = {"description": "A field the pages do not read.", "type": "integer"}
        row["required"].append("open_issues")
        write_json(self.daily_schema, schema)
        board = read_json(self.board_file())
        for row in board["rows"]:
            row["open_issues"] = 31337
        write_json(self.board_file(), board)
        pages = self.build_pages()
        self.assertEqual(len(pages[BOARD].rows()), len(board["rows"]))
        for path, page in pages.items():
            with self.subTest(path):
                self.assertNotIn("31337", page.html)
                self.assertNotIn("open_issues", page.html)

    def test_a_board_day_file_from_before_the_fields_for_the_redesign_builds_and_changes_only_what_reads_them(self):
        """AndrewGodlewsky/RisingRepos#192: every board day in site-data/ has been published again with them, and a
        file written before them still builds. Its board gives the stars a day for the day's gain and offers no band
        filter (tests/test_build.py), its history leaves out the star counts, their line and its biggest day (#419), the
        gains, the band, and the facts of the repository, and every page that reads none of them is the same as one
        built with them, but for the page that gives the newest board's marks, which say what its file gives (#178),
        How it works, whose diagram lists the newest board's star bands (#214), and Search, whose menus give the
        bands and licences that the boards name (#603). A file without them is one that formula 2 ranked, since
        formula 3's files have always carried them, so the board is formula 2's (#428)."""
        self.as_formula_2()
        history = self.out / "days" / "2026-11-09" / "history.json"
        with_them = self.build_pages()
        history_with_them = read_json(history)
        shutil.rmtree(self.out)
        self.drop_fields(*REDESIGN_FIELDS)
        self.drop_row_fields(*REDESIGN_ROW_FIELDS)
        self.assertNotIn("star_history", self.daily_schema.read_text(encoding="utf-8"))
        self.assertNotIn("star_history", self.board_file().read_text(encoding="utf-8"))
        without = self.build_pages()
        self.assertEqual(set(without), set(with_them))
        self.assertEqual(
            {path for path in without if without[path].html != with_them[path].html},
            {BOARD, SEARCH, "days/2026-11-09/index.html", "for-agents/index.html", "how-it-works/index.html"},
        )
        for key, known in (
            ("band", ["200–1k", "1k–3k", "3k–10k", "10k–30k", "30k+"]),
            ("license", ["MIT", "NOASSERTION"]),
        ):
            for pages, values in ((with_them, known), (without, [])):
                (menu,) = [m for m in pages[SEARCH].all("select") if m.attrs.get("id") == "archive-" + key]
                self.assertEqual([o.attrs["value"] for o in menu.all("option")], ["", *values, "unknown"])
        unread = ("stars", "month", "best")
        untold = {"Gained in 7 days", "Gained in 30 days", "Licence", "Star band", "Created", "Last pushed"}

        def without_them(entry: dict) -> dict:
            kept = {key: value for key, value in entry.items() if key not in unread}
            return {**kept, "facts": [fact for fact in entry["facts"] if fact[0] not in untold]}

        # Nor does it name the days the star counts are counted on, which only the counts need (#487).
        self.assertEqual(
            read_json(history),
            {
                **{key: value for key, value in history_with_them.items() if key != "spans"},
                "rows": [without_them(entry) for entry in history_with_them["rows"]],
            },
        )
        self.assertTrue(all("stars" in entry for entry in history_with_them["rows"]))
        self.assertEqual({fact[0] for entry in history_with_them["rows"] for fact in entry["facts"]} & untold, untold)

    def test_a_long_board_day_file_from_before_the_fields_for_the_redesign_builds_and_its_later_rows_show_no_line(self):
        """#477: a board from a file with no `star_history` builds, and its rows show no line and no figure. A board
        longer than `INITIAL_ROWS` also writes its later rows into its continuation page and into more-rows.json, for
        the script to draw, so those give no row a line either, and more-rows.json gives no box to draw one in."""
        self.as_formula_2()
        board = read_json(self.board_file())
        first = board["rows"]
        rows = [
            {
                **first[(rank - 1) % len(first)],
                "rank": rank,
                "github_id": 990000000 + rank,
                "full_name": f"example-org/before-{rank:03d}",
            }
            for rank in range(1, INITIAL_ROWS + 11)
        ]
        self.write_board({**board, "rows": rows})
        self.drop_fields(*REDESIGN_FIELDS)
        self.drop_row_fields(*REDESIGN_ROW_FIELDS)
        self.assertNotIn("star_history", self.board_file().read_text(encoding="utf-8"))
        day = board["board_day"]
        pages = self.build_pages()
        more = read_json(self.out / board_day_page(day).replace("index.html", "more-rows.json"))
        self.assertEqual(len(more["rows"]), 10)
        self.assertNotIn("box", more)
        for item in more["rows"]:
            self.assertEqual({"ml", "mf", "mt", "mg", "md"} & set(item), set(), item["r"])
        later = pages[board_day_more_page(day)].rows()
        self.assertEqual(len(later), 10)
        for row in later:
            cell = row.all("td")[-2]
            self.assertEqual((cell.all("svg"), cell.all("p")), ([], []), row.all("td")[0].text())

    def test_every_board_days_file_is_checked_and_an_older_one_that_does_not_match_fails_the_build(self):
        board = read_json(self.board_file("2026-11-08"))
        write_json(self.board_file("2026-11-08"), {**board, "score_provisional": "yes"})
        self.assertBuildFails(str(self.board_file("2026-11-08")), "score_provisional")

    def test_a_board_day_in_the_index_without_its_file_fails_the_build_and_names_the_file(self):
        self.board_file("2026-11-08").unlink()
        self.assertBuildFails(str(self.board_file("2026-11-08")))

    def test_an_index_that_does_not_list_each_board_day_once_newest_first_fails_the_build(self):
        # A board day listed twice with two row counts: the schema's uniqueItems compares whole entries.
        for days in (["2026-11-08", "2026-11-09"], ["2026-11-09", "2026-11-09", "2026-11-08"]):
            with self.subTest(days):
                entries = [{"board_day": day, "row_count": count} for count, day in enumerate(days)]
                write_json(self.index, {"schema_version": 1, "board_days": entries})
                self.assertBuildFails(str(self.index), "newest first")

    def test_an_index_that_lists_a_day_that_is_not_a_date_fails_the_build(self):
        index = read_json(self.index)
        write_json(
            self.index, {**index, "board_days": [*index["board_days"], {"board_day": "2026-02-30", "row_count": 0}]}
        )
        self.assertBuildFails(str(self.index), "'2026-02-30', which is not a date")

    def test_an_index_whose_row_count_differs_from_its_board_days_file_fails_the_build_and_names_both(self):
        """RisingRepos#115. The example's older board has no rows, and its newer one five."""
        index = read_json(self.index)
        for day, wrong, held in (("2026-11-08", 3, 0), ("2026-11-09", 4, 5)):
            with self.subTest(day):
                entries = [
                    {**entry, "row_count": wrong} if entry["board_day"] == day else entry
                    for entry in index["board_days"]
                ]
                write_json(self.index, {**index, "board_days": entries})
                stderr = self.assertBuildFails(str(self.index), day)
                self.assertIn(f"gives {day} {wrong} rows, and its file holds {held}", stderr)

    def test_an_index_without_row_count_fails_the_build_even_where_its_schema_lets_it(self):
        # As site-data/ held it before RisingRepos#43: the schema and the index without row_count. The schema
        # the publish ships has required it since, so only a schema from before then would let the index in.
        schema = read_json(self.index_schema)
        entry = schema["properties"]["board_days"]["items"]
        del entry["properties"]["row_count"]
        entry["required"].remove("row_count")
        write_json(self.index_schema, schema)
        index = read_json(self.index)
        write_json(
            self.index, {**index, "board_days": [{"board_day": entry["board_day"]} for entry in index["board_days"]]}
        )
        self.assertBuildFails(str(self.index), "lists 2026-11-09 without its row_count")

    def test_the_example_index_gives_each_board_day_the_rows_its_file_holds_and_builds(self):
        index = read_json(self.index)
        self.assertEqual(
            [entry["row_count"] for entry in index["board_days"]],
            [len(read_json(self.board_file(entry["board_day"]))["rows"]) for entry in index["board_days"]],
        )
        self.assertEqual(len(self.build_pages()[BOARD].rows()), index["board_days"][0]["row_count"])

    def test_the_latest_board_is_the_first_in_the_index_and_fails_wherever_the_build_does(self):
        # The site eval reads it to know which board day the site should state.
        self.assertEqual(latest_board(self.data)["board_day"], read_json(self.index)["board_days"][0]["board_day"])
        self.board_file("2026-11-08").unlink()
        with self.assertRaises(DataError) as raised:
            latest_board(self.data)
        self.assertIn(str(self.board_file("2026-11-08")), str(raised.exception))

    def test_a_field_added_to_a_row_but_not_to_the_schema_fails_the_build(self):
        board = read_json(self.board_file())
        board["rows"][0]["homepage"] = "https://example.com/"
        write_json(self.board_file(), board)
        self.assertBuildFails(str(self.board_file()), "homepage")


class TheSchemas(BuildTest):
    """A schema is code to fastjsonschema, and it arrives with the data. It may refer only within itself."""

    def test_a_schema_with_a_ref_that_does_not_start_with_a_hash_fails_the_build_and_names_the_schema(self):
        for ref in ("https://example.invalid/row.schema.json", "row.schema.json", "file:///row.schema.json"):
            for schema in (self.daily_schema, self.index_schema):
                with self.subTest(ref=ref, schema=schema.name):
                    original = schema.read_bytes()
                    value = read_json(schema)
                    value["definitions"] = {"elsewhere": {"$ref": ref}}
                    write_json(schema, value)
                    # Refused by the build's own check, before fastjsonschema compiles anything.
                    self.assertBuildFails(str(schema), repr(ref), "A schema may refer only within itself")
                    schema.write_bytes(original)

    def test_a_ref_that_sits_in_a_list_of_a_schema_is_refused_as_one_anywhere_else_is(self):
        # A schema holds lists, as `anyOf` and `required` are, and a reference in one is a reference all the same.
        # With the list never looked into, no test failed (#47's report, `sitebuild/contract.py:124`).
        ref = "https://example.invalid/row.schema.json"
        for schema in (self.daily_schema, self.index_schema):
            with self.subTest(schema=schema.name):
                original = schema.read_bytes()
                value = read_json(schema)
                value["definitions"] = {"elsewhere": {"anyOf": [{"type": "string"}, {"$ref": ref}]}}
                write_json(schema, value)
                self.assertBuildFails(str(schema), repr(ref), "A schema may refer only within itself")
                schema.write_bytes(original)

    def test_a_schema_never_makes_the_build_fetch_a_reference(self):
        # Every $ref starts with '#', but the $id's fragment keeps the schema itself out of fastjsonschema's store
        # of known documents, so it resolves the reference as a remote document: with urllib, unless the build
        # passes handlers that refuse it.
        value = read_json(self.daily_schema)
        value["$id"] = "https://example.invalid/daily.schema.json#board"
        value["definitions"] = {"stars": {"type": "integer", "minimum": 0}}
        value["properties"]["rows"]["items"]["properties"]["stars"] = {"$ref": "#/definitions/stars"}
        write_json(self.daily_schema, value)
        out = Path(self.enterContext(tempfile.TemporaryDirectory())) / "dist"
        with mock.patch("urllib.request.urlopen") as urlopen:
            with self.assertRaises(DataError) as refused:
                sitebuild.build(out, data=self.data, noindex=False)
        urlopen.assert_not_called()
        self.assertIn(str(self.daily_schema), str(refused.exception))
        self.assertIn("https://example.invalid/daily.schema.json", str(refused.exception))


if __name__ == "__main__":
    unittest.main()
