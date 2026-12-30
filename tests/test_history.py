"""What the board days say about each other, worked out at build time from the lists the files hold
(AndrewGodlewsky/RisingRepos#199): each board day's history.json, which an opened row reads, and what is New.

The history follows a repository by its GitHub id, which a rename or a transfer keeps, so its boards stay whole. New
goes by name: a repository whose name, in any case, was on no earlier board is new, so a renamed one is new under its
new name and still lists the boards it was on before. The site computes no score and no rank: it compares lists, and
words each figure as the page's own cells word it."""

import re
import shutil
import unittest

from helpers import BuildTest, every_file, read_json, write_json

from sitebuild import (
    BOARD,
    HISTORY_WINDOW,
    History,
    biggest_day,
    board_day_page,
    day_name,
    figure,
    formula_3,
    gain_class,
    history_file,
    licence_label,
    month_words,
    per_day,
    short_date,
)

NEWEST, OLDER = "2026-11-09", "2026-11-08"
SPOON = 1300192
"""octocat/Spoon-Knife's id, a row of the example with a summary."""


class Boards(BuildTest):
    @property
    def november(self):
        return self.data / "summaries" / "months" / "2026-11" / "summaries.json"

    def newest_rows(self) -> list[dict]:
        return read_json(self.board_file())["rows"]

    def earlier(self, rows: list[dict], **fields) -> None:
        """Make the example's older board, empty in the example, a board that lists `rows`, ranked in their order."""
        board = read_json(self.board_file(OLDER))
        ranked = [{**row, "rank": rank} for rank, row in enumerate(rows, start=1)]
        self.write_board({**board, "state": "rows", **fields, "rows": ranked})

    def history(self, day: str = NEWEST) -> dict:
        return read_json(self.out / board_day_page(day).replace("index.html", "history.json"))

    def new_marks(self, page) -> list[str]:
        """The repositories the board marks New, by name."""
        return [row.all("a")[0].text() for row in page.rows() if any("new" in mark.classes() for mark in row.all("b"))]


def told(entry: dict) -> dict[str, str]:
    """An opened row's facts, by their terms."""
    return {fact[0]: fact[1] for fact in entry["facts"]}


class TheHistoryFile(Boards):
    def test_it_lists_its_board_days_oldest_first_ending_with_its_own_and_each_row_the_boards_that_listed_it(self):
        """Each board that listed a row gives [the day's place in `days`, its rank, its stars, its stars a day over its
        recent days, the class that colours those, its multiple], each worded as that board's own cells word it."""
        rows = self.newest_rows()
        self.earlier(rows[1:3])
        self.build_pages()
        history = self.history()
        self.assertEqual(history["days"], [OLDER, NEWEST])
        self.assertEqual(history["dates"], [["8 Nov", "8 Nov 2026"], ["9 Nov", "9 Nov 2026"]])
        firsts = [told(entry)["First on a board"] for entry in history["rows"]]
        self.assertEqual(firsts, ["This board", "8 Nov 2026", "8 Nov 2026", "This board", "This board"])
        spoon_knife = history["rows"][2]
        self.assertEqual(
            spoon_knife["on"],
            [
                [0, 2, "13,250", "+320", "", "25\N{MULTIPLICATION SIGN}"],
                [1, 3, "13,250", "+320", "", "25\N{MULTIPLICATION SIGN}"],
            ],
        )
        for row, entry in zip(rows, history["rows"], strict=True):
            with self.subTest(row["full_name"]):
                pace = row["recent_stars"] / row["recent_days"]
                self.assertEqual(
                    entry["on"][-1],
                    [
                        1,
                        row["rank"],
                        f"{row['stars']:,}",
                        per_day(row),
                        gain_class(pace).strip(),
                        formula_3.growth(row)["multiple"] or "\N{EM DASH}",
                    ],
                )
                self.assertNotIn("Listed before as", told(entry))

    def test_each_row_gives_its_facts_and_its_stars_from_the_file(self):
        """The script places what the file words and writes no figure of its own, so an opened row says what the
        board says, in its words. Its facts give its pace for size and the forks it gained after its multiple (#428),
        and its stars are the 31 counts its candles are drawn from (#487)."""
        self.build_pages()
        rows, entries = self.newest_rows(), self.history()["rows"]
        self.assertEqual(
            entries[0]["facts"],
            [
                ["Multiple", "74×"],
                ["Pace for size", "0.551"],
                ["Forks gained", "6 in 2 days"],
                ["Gained in 7 days", "+97"],
                ["Gained in 30 days", "+482 since created"],
                ["Language", "TypeScript"],
                ["Licence", "MIT"],
                ["Star band", "200–1k"],
                ["Owner", "An organisation"],
                ["Contributors", "14 people"],
                ["AI-signed commits", "37 of last 100"],
                ["Signed by", "Claude, Copilot"],
                ["Created", "18 Oct 2026"],
                ["Last pushed", "9 Nov 2026"],
                ["First on a board", "This board"],
                ["On the last 2 boards", "1 of 2"],
                ["Best board rank", "1", "", "on 9 Nov 2026"],
            ],
        )
        for row, entry in zip(rows, entries, strict=True):
            with self.subTest(row["full_name"]):
                self.assertEqual(entry["stars"], row["star_history"])
                self.assertEqual(len(entry["stars"]), 31)
                self.assertEqual(told(entry)["Multiple"], formula_3.growth(row)["multiple"])
                self.assertEqual(told(entry)["Pace for size"], figure(row["pace_for_size"], 3))
                self.assertEqual(told(entry)["Forks gained"], f"{row['recent_forks']} in {row['recent_days']} days")
                self.assertEqual(told(entry)["Licence"], licence_label(row["license"]))
                self.assertFalse({"sum", "pace", "said"} & set(entry))
        self.assertNotIn("formula", self.history())

    def test_an_opened_row_says_who_owns_it_and_how_many_contributed_and_nothing_where_neither_was_read(self):
        """AndrewGodlewsky/RisingRepos#426: an opened row says whether an organisation or one person owns its
        repository, and how many people committed to its default branch, in words short enough for half a line
        (AndrewGodlewsky/RisingRepos#432). A row read with no count says it was not counted, never 0, and a row the
        file gives no reading of says neither."""
        self.build_pages()
        rows, entries = self.newest_rows(), self.history()["rows"]
        by_name = {row["full_name"]: told(entry) for row, entry in zip(rows, entries, strict=True)}
        uncounted = by_name["rising-repos-example/no-description"]
        self.assertEqual((uncounted["Owner"], uncounted["Contributors"]), ("One person", "Not counted"))
        unread = by_name["octocat/Hello-World"]
        self.assertFalse({"Owner", "Contributors"} & set(unread))

    def test_a_row_with_a_count_and_no_owner_shows_the_count_alone_with_its_thousands_parted(self):
        """AndrewGodlewsky/RisingRepos#426: GitHub can give an owner of neither kind, whose row carries a count and no
        owner. The count is still a reading, so the row shows it, with its thousands parted (P6), and says nothing of
        an owner it was not given."""
        board = read_json(self.board_file())
        board["rows"][0] |= {"owned_by_organisation": None, "contributors": 3345}
        write_json(self.board_file(), board)
        self.build_pages()
        first = told(self.history()["rows"][0])
        self.assertNotIn("Owner", first)
        self.assertEqual(first["Contributors"], "3,345 people")

    def test_an_opened_row_says_how_many_of_its_last_commits_ai_agents_signed_and_which_and_nothing_unread(self):
        """AndrewGodlewsky/RisingRepos#427: an opened row gives how many of its repository's last commits an AI agent
        signed, of how many read, and the agents that signed them, with its thousands parted (P6). A row read with none
        signed says 0 and names no agent, and a row the file gives no reading of says neither."""
        board = read_json(self.board_file())
        board["rows"][0]["agent_signed"] = {"commits_read": 100, "commits_signed": 1, "agents": ["Devin"]}
        write_json(self.board_file(), board)
        self.build_pages()
        rows, entries = self.newest_rows(), self.history()["rows"]
        by_name = {row["full_name"]: told(entry) for row, entry in zip(rows, entries, strict=True)}
        signed = by_name[rows[0]["full_name"]]
        self.assertEqual((signed["AI-signed commits"], signed["Signed by"]), ("1 of last 100", "Devin"))
        none_signed = by_name["rising-repos-example/no-description"]
        self.assertEqual(none_signed["AI-signed commits"], "0 of last 12")
        self.assertNotIn("Signed by", none_signed)
        unread = by_name["octocat/Hello-World"]
        self.assertFalse({"AI-signed commits", "Signed by"} & set(unread))

    def test_a_row_whose_summary_gives_its_readmes_language_shows_it_after_its_language(self):
        """#487: the language its README is written in follows the language it is written in, where its summary gives
        it, and a row whose summary does not give it has no such fact."""
        shard_path = self.data / "summaries" / "months" / "2026-11" / "summaries.json"
        shard = read_json(shard_path)
        rows = self.newest_rows()
        ids = {row["github_id"] for row in rows}
        given, other = [item for item in shard["summaries"] if item["github_id"] in ids][:2]
        given["readme_language"] = "English"
        write_json(shard_path, shard)
        self.build_pages()
        by_id = dict(zip((row["github_id"] for row in rows), self.history()["rows"], strict=True))
        terms = [fact[0] for fact in by_id[given["github_id"]]["facts"]]
        self.assertEqual(terms[terms.index("Language") + 1], "README language")
        self.assertEqual(told(by_id[given["github_id"]])["README language"], "English")
        self.assertNotIn("README language", told(by_id[other["github_id"]]))

    def spoon_at(self, maturity: str) -> None:
        """Give the summary of octocat/Spoon-Knife the stage `maturity`."""
        shard = read_json(self.november)
        next(item for item in shard["summaries"] if item["github_id"] == SPOON)["maturity"] = maturity
        write_json(self.november, shard)

    def test_a_row_whose_readme_gives_its_stage_says_it_in_plain_words_after_its_licence_and_no_page_changes(self):
        """#659: each stage the contract names has words a reader understands, and beside them that AI read it, since it
        can be wrong. A row whose summary gives none says nothing. They are in history.json alone, which a row fetches
        as it opens, so no page and no closed row grows. A stage RisingRepos adds before the site has words for it is
        left out, and the build goes on, since a publish goes straight to `main`."""
        words = {
            "announced": "Not fully released",
            "experimental": "Experimental",
            "beta": "Beta",
            "stable": "Stable",
            "unmaintained": "Unmaintained",
            "moved": "Moved elsewhere",
        }
        contract = self.data / "contract" / "summaries.schema.json"
        schema = read_json(contract)
        stages = schema["properties"]["summaries"]["items"]["properties"]["maturity"]["enum"]
        self.assertEqual(sorted(words), sorted(stages))
        self.build_pages("--no-share-images")
        without = every_file(self.out)
        at = [row["github_id"] for row in self.newest_rows()].index(SPOON)
        for maturity, said in words.items():
            with self.subTest(maturity):
                self.spoon_at(maturity)
                shutil.rmtree(self.out)
                self.build_pages("--no-share-images")
                entries = self.history()["rows"]
                facts = entries[at]["facts"]
                after = [fact[0] for fact in facts].index("Licence") + 1
                self.assertEqual(facts[after], ["Stage in its README", said, "", "(read\u00a0by\u00a0AI)"])
                self.assertFalse(any("Stage in its README" in told(e) for n, e in enumerate(entries) if n != at))
        written = every_file(self.out)
        changed = {name for name in written.keys() | without.keys() if written.get(name) != without.get(name)}
        self.assertEqual(
            {name for name in changed if not name.startswith("catalogue/")},
            {board_day_page(NEWEST).replace("index.html", "history.json")},
        )
        stages.append("hibernating")
        write_json(contract, schema)
        self.spoon_at("hibernating")
        shutil.rmtree(self.out)
        self.build_pages("--no-share-images")
        self.assertNotIn("Stage in its README", told(self.history()["rows"][at]))

    def test_the_file_names_each_of_the_31_days_of_a_rows_stars_for_its_candles(self):
        """#487: an opened row's candles give, for a day a reader points at, its date, so the file names the 31 days
        its stars are counted on, oldest first, ending on the board day, once for every row."""
        self.build_pages()
        spans = self.history()["spans"]
        self.assertEqual(len(spans), 31)
        self.assertEqual((spans[0], spans[-2], spans[-1]), ("Sat 10 Oct", "Sun 8 Nov", "Mon 9 Nov"))

    def test_the_agent_copys_pace_and_the_opened_table_write_a_rows_paces_alike(self):
        """The agent copy gives a row's recent pace as the table of days and the growth column write stars a day, whole
        from 10. The row's own cell wrote them so too, until its stars over 30 days took its place (#477), and its
        opened drawing wrote its usual pace so, until the redesign took the drawing out (#487)."""
        rows = self.newest_rows()
        self.build_pages()
        copy = read_json(self.out / board_day_page(NEWEST).replace("index.html", "board.json"))
        entries = self.history()["rows"]
        self.assertEqual(
            [row["pace"] for row in copy["rows"]],
            [f"Usual {figure(row['divided_by'], 2)} a day, then {per_day(row).lstrip('+')} a day" for row in rows],
        )
        self.assertEqual([entry["on"][-1][3] for entry in entries], [per_day(row) for row in rows])

    def test_a_rows_line_and_its_opened_line_give_its_first_and_last_counts_and_its_gain_alike(self):
        """STANDARDS.md P20 (#477): a row's line of its stars over 30 days and its opened row's line of the same counts
        write its first and last counts one way, and what the row shows it gained over the days drawn is, for a row
        counted all 30 days, its opened row's "Gained in 30 days"."""
        rows = self.newest_rows()
        page = self.build_pages()[BOARD]
        cells = [[cell for cell in row.all("td") if "mo" in cell.classes()][0] for row in page.rows()]
        entries = self.history()["rows"]
        self.assertTrue(any(row["star_history"][0] is not None for row in rows))
        for row, cell, entry in zip(rows, cells, entries, strict=True):
            with self.subTest(row["full_name"]):
                (said,) = [span.text() for span in cell.all("span") if "sr" in span.classes()]
                ends = re.fullmatch(r"From ([\d,]+) to ([\d,]+) stars over \d+ days?", said).groups()
                self.assertEqual(ends, tuple(label.split(": ")[1] for label in entry["month"][:2]))
                if row["star_history"][0] is not None:
                    self.assertEqual(cell.all("p")[0].text(), told(entry)["Gained in 30 days"] + " in 30 days")

    def test_noassertion_licence_is_plain_prose_and_missing_language_uses_sentence_case(self):
        """#239: NOASSERTION becomes plain prose and missing Language matches sentence-case fallbacks."""
        rows = self.newest_rows()
        rows[0] = {**rows[0], "language": None, "license": "NOASSERTION"}
        rows[1] = {**rows[1], "license": None}
        rows[2] = {**rows[2], "license": "MIT"}
        board = read_json(self.board_file())
        self.write_board({**board, "rows": rows})
        self.build_pages()
        entries = self.history()["rows"]
        self.assertEqual(told(entries[0])["Language"], "Not given")
        self.assertEqual(told(entries[0])["Licence"], "Other (not identified)")
        self.assertEqual(told(entries[1])["Licence"], "None given")
        self.assertEqual(told(entries[2])["Licence"], "MIT")

    def test_a_row_gives_the_words_of_its_line_of_stars_over_a_month_and_none_without_two_counts(self):
        counts = [None] * 10 + [380, 381] + [None] + list(range(382, 400))
        self.assertEqual(len(counts), 31)
        self.assertEqual(
            month_words(counts, NEWEST),
            [
                "20 Oct: 380",
                "9 Nov: 399",
                "From 380 stars on 20 Oct 2026 to 399 on 9 Nov 2026, with 11 days uncounted.",
            ],
        )
        self.assertEqual(month_words([None] * 30 + [5], NEWEST), None)
        self.assertEqual(month_words(list(range(31)), NEWEST)[2], "From 0 stars on 10 Oct 2026 to 30 on 9 Nov 2026.")

    def test_a_row_renamed_since_an_earlier_board_gives_the_name_it_was_listed_under_and_keeps_its_boards(self):
        rows = self.newest_rows()
        self.earlier([{**rows[1], "full_name": "octocat/Spork-Knife"}])
        self.build_pages()
        entry = self.history()["rows"][1]
        self.assertEqual(told(entry)["Listed before as"], "octocat/Spork-Knife")
        self.assertEqual([on[0] for on in entry["on"]], [0, 1])
        self.assertEqual(told(entry)["First on a board"], "8 Nov 2026")

    def test_a_rename_older_than_the_thirty_board_days_is_still_named(self):
        """A renamed repository is New, and its opened row gives the name it had before, however long ago
        (AndrewGodlewsky/RisingRepos#199). Of the 125 renames across site-data/'s boards on 21 November 2026, 67 came
        back more than 29 boards after the name before."""
        boards = [
            {
                "board_day": f"2026-{10 + (40 - number) // 31:02d}-{(40 - number) % 31 + 1:02d}",
                "rows": [{"rank": 1, "github_id": 7, "full_name": "o/new" if number < 5 else "o/old", "stars": 500}]
                if number in (0, 1, 38)
                else [],
            }
            for number in range(40)
        ]
        history = History(boards)
        (entry,) = history_file(boards, history, 0)["rows"]
        self.assertEqual(told(entry)["Listed before as"], "o/old")
        self.assertEqual([on[0] for on in entry["on"]], [28, 29])  # the boards in the window, by its id
        self.assertEqual(told(entry)["First on a board"], day_name(boards[38]["board_day"]))
        (entry,) = history_file(boards, history, 1)["rows"]
        self.assertEqual(told(entry)["Listed before as"], "o/old")
        self.assertIsNone(history.was(38, boards[38]["rows"][0]))

    def test_it_covers_the_last_thirty_board_days_and_a_row_off_a_board_has_no_entry_for_it(self):
        """So the chart leaves a gap, never a zero. A listing without a score gives a dash for what that board did
        not give, in the second ink."""
        boards = [
            {
                "board_day": f"2026-{10 + (40 - number) // 31:02d}-{(40 - number) % 31 + 1:02d}",
                "rows": [{"rank": 1, "github_id": 7, "full_name": "o/r", "stars": 500 + number}]
                if number % 2 == 0
                else [],
            }
            for number in range(40)
        ]
        file = history_file(boards, History(boards), 0)
        self.assertEqual(HISTORY_WINDOW, 30)
        self.assertEqual(file["days"], [board["board_day"] for board in reversed(boards[:30])])
        self.assertEqual(file["dates"], [[short_date(day), day_name(day)] for day in file["days"]])
        (entry,) = file["rows"]
        self.assertEqual([on[0] for on in entry["on"]], list(range(1, 30, 2)))
        self.assertEqual(entry["on"][-1], [29, 1, "500", "\N{EM DASH}", "nil", "\N{EM DASH}"])
        self.assertEqual(
            told(entry)["First on a board"], day_name(boards[38]["board_day"])
        )  # by its id, before the window
        self.assertEqual(told(entry)["On the last 30 boards"], "15 of 30")
        self.assertNotIn("sum", entry)

    def test_a_row_on_boards_before_the_window_says_how_many_the_first_and_its_best_rank_on_any_board(self):
        """#221: the table lists the last 30 board days alone, so a row on boards older than those says how many,
        the first that listed it, and its best rank on any board. The board at 1 is the one shown, and the board at 30
        is the window's first, so it is in the table and not in the line."""
        ranks = {0: 7, 1: 5, 3: 3, 30: 9, 31: 8, 35: 4, 38: 6}
        boards = [
            {
                "board_day": f"2026-{10 + (40 - number) // 31:02d}-{(40 - number) % 31 + 1:02d}",
                "rows": [{"rank": ranks[number], "github_id": 7, "full_name": "o/r", "stars": 500}]
                if number in ranks
                else [],
            }
            for number in range(40)
        ]
        (entry,) = history_file(boards, History(boards), 1)["rows"]
        self.assertEqual(
            entry["before"], "And 3 boards before 11 Oct, the first on 3 Oct 2026. Its best rank on any board: 3."
        )

    def test_a_rows_best_board_rank_is_its_best_on_any_board_with_the_first_day_it_had_it(self):
        """#576: the board at 1 is the one shown. The repository was at 2 on the board at 35, before the window, and at
        2 again on the newer board at 0, so the first of the two is its day, as the README card gives it. The other
        did better on the newer board than on any before it, which its card gives as well."""
        ranks = {7: {0: 2, 1: 5, 3: 4, 35: 2, 38: 6}, 8: {0: 1, 1: 9, 36: 3}}
        boards = [
            {
                "board_day": f"2026-{10 + (40 - number) // 31:02d}-{(40 - number) % 31 + 1:02d}",
                "rows": [
                    {"rank": given[number], "github_id": github_id, "full_name": f"o/r{github_id}", "stars": 500}
                    for github_id, given in ranks.items()
                    if number in given
                ],
            }
            for number in range(40)
        ]
        entries = history_file(boards, History(boards), 1)["rows"]
        self.assertEqual(
            [entry["facts"][-1] for entry in entries],
            [["Best board rank", "2", "", "on 6 Oct 2026"], ["Best board rank", "1", "", "on 10 Nov 2026"]],
        )

    def test_the_line_of_earlier_boards_gives_the_day_of_a_best_rank_that_its_table_does_not_list(self):
        """#576: the board at 1 is the one shown. The first row's best came on the newer board, which nothing above the
        line tells of, and the second's on a board before the window. The third's is in the table, with its day."""
        ranks = {7: {0: 2, 1: 5, 38: 6}, 8: {1: 9, 35: 3, 38: 8}, 9: {1: 4, 4: 1, 38: 7}}
        boards = [
            {
                "board_day": f"2026-{10 + (40 - number) // 31:02d}-{(40 - number) % 31 + 1:02d}",
                "rows": [
                    {"rank": given[number], "github_id": github_id, "full_name": f"o/r{github_id}", "stars": 500}
                    for github_id, given in ranks.items()
                    if number in given
                ],
            }
            for number in range(40)
        ]
        lines = [entry["before"] for entry in history_file(boards, History(boards), 1)["rows"]]
        self.assertEqual(
            [line[line.index("Its best") :] for line in lines],
            [
                "Its best rank on any board: 2, on 10 Nov 2026.",
                "Its best rank on any board: 3, on 6 Oct 2026.",
                "Its best rank on any board: 1.",
            ],
        )

    def test_a_row_on_one_board_before_the_window_says_so_in_the_singular(self):
        """#221: one board before the window is "1 board", with no "the first", since there is no other."""
        ranks = {0: 2, 33: 7}
        boards = [
            {
                "board_day": f"2026-{10 + (40 - number) // 31:02d}-{(40 - number) % 31 + 1:02d}",
                "rows": [{"rank": ranks[number], "github_id": 7, "full_name": "o/r", "stars": 500}]
                if number in ranks
                else [],
            }
            for number in range(40)
        ]
        (entry,) = history_file(boards, History(boards), 0)["rows"]
        self.assertEqual(entry["before"], "And 1 board before 12 Oct, on 8 Oct 2026. Its best rank on any board: 2.")

    def test_a_row_on_no_board_before_the_window_gives_no_line(self):
        """#221: a row whose boards are all in the window, the window's first among them, gives nothing for the line,
        and so does every row of a board with fewer than 29 boards before it, whose window holds every board."""
        boards = [
            {
                "board_day": f"2026-{10 + (40 - number) // 31:02d}-{(40 - number) % 31 + 1:02d}",
                "rows": [{"rank": 1, "github_id": 7, "full_name": "o/r", "stars": 500}] if number in (0, 29) else [],
            }
            for number in range(40)
        ]
        (entry,) = history_file(boards, History(boards), 0)["rows"]
        self.assertNotIn("before", entry)
        few = [
            {
                "board_day": f"2026-10-{30 - number:02d}",
                "rows": [{"rank": 1, "github_id": 7, "full_name": "o/r", "stars": 1}],
            }
            for number in range(20)
        ]
        (entry,) = history_file(few, History(few), 0)["rows"]
        self.assertNotIn("before", entry)


class New(Boards):
    def test_a_repository_whose_name_was_on_no_earlier_board_is_new_and_the_board_counts_them(self):
        rows = self.newest_rows()
        self.earlier(rows[1:3])
        page = self.build_pages()[BOARD]
        new = [row["full_name"] for row in rows if row not in rows[1:3]]
        self.assertEqual(self.new_marks(page), new)
        (count,) = [span for span in page.all("span") if span.attrs.get("id") == "count-new"]
        self.assertEqual(count.text(), "3")
        (button,) = [button for button in page.all("button") if button.attrs.get("data-kind") == "new"]
        self.assertEqual(button.attrs["aria-describedby"], "new-means")
        (means,) = [p for p in page.all("p") if p.attrs.get("id") == "new-means"]
        self.assertEqual(
            means.text(),
            "3 new. New means under a name on none of the boards before this one, back to the first on 8 November "
            "2026. A repository renamed or moved since counts as new, and its opened row still lists the boards it "
            "was on before.",
        )

    def test_new_goes_by_name_so_a_renamed_repository_is_new_and_a_name_seen_in_another_case_is_not(self):
        rows = self.newest_rows()
        self.earlier([{**rows[1], "full_name": "octocat/Spork-Knife"}, {**rows[3], "full_name": "OCTOCAT/hello-world"}])
        page = self.build_pages()[BOARD]
        self.assertIn("octocat/Spoon-Knife", self.new_marks(page))
        self.assertNotIn("octocat/Hello-World", self.new_marks(page))

    def test_a_name_another_repository_held_is_not_new_and_the_history_does_not_join_the_two(self):
        rows = self.newest_rows()
        self.earlier([{**rows[0], "github_id": 42}])
        page = self.build_pages()[BOARD]
        self.assertNotIn(rows[0]["full_name"], self.new_marks(page))
        entry = self.history()["rows"][0]
        self.assertEqual([on[0] for on in entry["on"]], [1])
        self.assertNotIn("Listed before as", told(entry))

    def test_what_is_new_cannot_be_told_after_a_board_that_held_a_band_or_listed_nothing_or_on_the_first(self):
        """The example's older board is empty. A held board left whole bands off, so a repository missing from it
        may have been kept off. The first board has no board before it at all."""
        rows = self.newest_rows()
        for case, change in (("empty", None), ("held", True)):
            with self.subTest(case):
                if change:
                    board = read_json(self.board_file())
                    self.earlier(rows[1:2], holds=board["holds"], missed_stars=board["missed_stars"], state="held")
                pages = self.build_pages()
                page = pages[BOARD]
                self.assertEqual(self.new_marks(page), [])
                self.assertEqual(
                    [button for button in page.all("button") if button.attrs.get("data-kind") == "new"], []
                )
                (means,) = [p for p in page.all("p") if p.attrs.get("id") == "new-means"]
                self.assertTrue(means.text().startswith("What is new on this board cannot be told"), means.text())
                self.out.rename(self.out.with_name(f"dist-{case}"))
        first = self.build_pages()[board_day_page(OLDER)]
        self.assertEqual([p for p in first.all("p") if p.attrs.get("id") == "new-means"], [])

    def test_a_rows_count_of_recent_boards_is_by_its_id_for_the_most_often_order(self):
        rows = self.newest_rows()
        self.earlier([{**rows[1], "full_name": "octocat/Spork-Knife"}, rows[2]])
        page = self.build_pages()[BOARD]
        self.assertEqual([row.attrs["data-o"] for row in page.rows()], ["1", "2", "2", "1", "1"])


OLDEST = "2026-11-07"


def made_up_moves(test: BuildTest, newest: dict | None = None, **older) -> list[dict]:
    """Write the made-up boards of a move (#309) into `test`'s copy of the example, and give the newest board's rows,
    which keep their ranks: on the oldest board, 7 November, Spoon-Knife is first and Hello-World second; on the board
    before the newest, 8 November, text-beyond-ascii is first, Spoon-Knife second, and markup-in-description third,
    with `older` for any other field of that board. So on the newest board markup-in-description climbed from #3 to
    #1, Spoon-Knife kept #2, text-beyond-ascii fell from #1 to #3, Hello-World is back after a gap, and
    no-description is New; and on 8 November Spoon-Knife fell from #1 to #2. The example's newest board holds a band
    back, and a move is told only between two boards that ranked every band, so the newest here holds none, unless
    `newest` gives it other fields."""
    board = read_json(test.board_file())
    rows = board["rows"]
    test.write_board({**board, "state": "rows", "holds": [], "missed_stars": [], **(newest or {})})
    template = read_json(test.board_file(OLDER))
    for day, published, listed, fields in (
        (OLDEST, "2026-11-08T00:38:52Z", [rows[1], rows[3]], {"state": "rows"}),
        (OLDER, template["published_at"], [rows[2], rows[1], rows[0]], {"state": "rows", **older}),
    ):
        ranked = [{**row, "rank": rank} for rank, row in enumerate(listed, start=1)]
        write_json(
            test.board_file(day),
            {**template, "board_day": day, "published_at": published, **fields, "rows": ranked},
        )
    entries = [{"board_day": NEWEST, "row_count": 5}, {"board_day": OLDER, "row_count": 3}]
    entries.append({"board_day": OLDEST, "row_count": 2})
    write_json(test.index, {**read_json(test.index), "board_days": entries})
    return rows


def moved(entry: dict) -> list | None:
    """An opened row's move since the board day before, as its fact gives it, or None when it gives none."""
    return next((fact for fact in entry["facts"] if fact[0].startswith("Since ")), None)


class Moves(Boards):
    """How each row moved since the board day before, which an opened row says first among its facts (#309)."""

    def test_each_move_is_told_from_the_ranks_of_this_board_and_the_board_day_before(self):
        """A climb and a fall give the places and the rank before, a row on the same rank says it kept its place,
        and one that was off the board before but on an earlier one is back, with the last board day that listed it.
        The move is the first fact, and its term names the board day before."""
        made_up_moves(self)
        self.build_pages()
        entries = self.history()["rows"]
        self.assertEqual(
            [entry["facts"][0] for entry in entries[:4]],
            [
                ["Since 8 Nov 2026", "Up 2 places, from #3", "gain"],
                ["Since 8 Nov 2026", "Kept its place"],
                ["Since 8 Nov 2026", "Down 2 places, from #1", "loss"],
                ["Since 8 Nov 2026", "Back after a gap, last listed 7 Nov 2026"],
            ],
        )

    def test_a_new_row_says_nothing_of_a_move_once_opened(self):
        """no-description is New on the newest board, and markup-in-description and text-beyond-ascii were New on
        8 November: the New mark says what they are, and their facts add no move."""
        made_up_moves(self)
        self.build_pages()
        self.assertIsNone(moved(self.history()["rows"][4]))
        earlier = self.history(OLDER)["rows"]
        self.assertEqual([moved(earlier[0]), moved(earlier[2])], [None, None])

    def test_an_earlier_board_tells_its_moves_against_its_own_board_day_before(self):
        made_up_moves(self)
        self.build_pages()
        self.assertEqual(moved(self.history(OLDER)["rows"][1]), ["Since 7 Nov 2026", "Down 1 place, from #1", "loss"])

    def test_the_first_board_and_a_board_after_one_that_listed_nothing_tell_no_move(self):
        """The example's board before the newest lists nothing, so no row of the newest was on it; and the first
        board day has no board before it at all."""
        self.build_pages()
        self.assertEqual([moved(entry) for entry in self.history()["rows"]], [None] * 5)
        self.out.rename(self.out.with_name("dist-empty"))
        made_up_moves(self)
        self.build_pages()
        self.assertEqual([moved(entry) for entry in self.history(OLDEST)["rows"]], [None, None])

    def test_a_row_missing_from_a_board_before_that_held_a_band_back_tells_no_move(self):
        """A held board left whole bands off, so Hello-World, missing from it, may have been kept off rather than
        off the board, and is not told back, as New is not told there."""
        board = read_json(self.board_file())
        made_up_moves(self, state="held", holds=board["holds"], missed_stars=board["missed_stars"])
        self.build_pages()
        self.assertIsNone(moved(self.history()["rows"][3]))

    def test_a_row_on_both_boards_tells_no_climb_or_fall_when_the_board_before_held_a_band_back(self):
        """A held board ranked only the rows of the bands it kept, so its ranks run over fewer rows than the board
        after it ranks, and a rank on one set against a rank on the other would read the hold as a rise or a fall
        (B3). Spoon-Knife, on both, says no move, and neither do the rows that would have climbed or fallen."""
        board = read_json(self.board_file())
        made_up_moves(self, state="held", holds=board["holds"], missed_stars=board["missed_stars"])
        self.build_pages()
        self.assertEqual([moved(entry) for entry in self.history()["rows"][:3]], [None, None, None])

    def test_a_board_that_holds_a_band_back_tells_no_climb_fall_or_kept_place(self):
        """The same, the other way round: the newest board holds a band back, so its ranks run over fewer rows than
        those of the board before, which held none."""
        board = read_json(self.board_file())
        made_up_moves(self, {"state": "held", "holds": board["holds"], "missed_stars": board["missed_stars"]})
        self.build_pages()
        self.assertEqual([moved(entry) for entry in self.history()["rows"][:3]], [None, None, None])


VERONICA = [288, 402, 481, 836, 910, 1008, 1020, 1031, 1034, 1039, 1044, 1051, 1054, 1054, 1052, 1053, 1052, 1054]
VERONICA += [1052, 1051, 1049, 1047, 1046, 1045, 1044, 1043, 1040, 1039, 1067, 1067, 1350]
"""The star counts of namannn04/veronica, first on the board of 2 December 2026, as its file gives them (#419)."""

STEADY = [1000 + 2 * day for day in range(31)]
"""A row that gained two stars every day of the 31, to the board day of `NEWEST`."""


class TheBiggestDay(unittest.TestCase):
    """The day of an opened row's 30-day line on which it gained the most stars, and what is said of it (#419): its
    place among the 31 counts, its label beside the dot, the sentence under the line, and what a screen reader hears
    of it after the line's own words."""

    def test_a_biggest_day_before_the_recent_two_gives_its_label_and_the_second_surge_sentence(self):
        sentence = (
            "Its biggest day in the 30 was 5 Nov, +355, more than the +283 of this board day: a second surge, not its "
            "first."
        )
        self.assertEqual(
            biggest_day({"star_history": VERONICA, "gained_1_day": 283}, "2026-12-02"),
            [3, "+355 on 5 Nov, its biggest day", sentence],
        )

    def test_a_biggest_day_on_the_board_day_or_the_day_before_says_this_board_day_brought_it(self):
        said = "This board day brought its biggest gain of the 30."
        on_the_day = [*STEADY[:30], STEADY[29] + 1500]
        self.assertEqual(
            biggest_day({"star_history": on_the_day, "gained_1_day": 1500}, NEWEST),
            [
                30,
                "+1,500 on 9 Nov, its biggest day",
                said,
                "This board day brought its biggest gain of the 30, +1,500 on 9 Nov.",
            ],
        )
        the_day_before = [*STEADY[:29], STEADY[28] + 90, STEADY[28] + 92]
        self.assertEqual(
            biggest_day({"star_history": the_day_before, "gained_1_day": 2}, NEWEST),
            [
                29,
                "+90 on 8 Nov, its biggest day",
                said,
                "This board day brought its biggest gain of the 30, +90 on 8 Nov.",
            ],
        )

    def test_a_gain_is_counted_only_between_two_days_with_a_count_and_a_tie_takes_the_later(self):
        """Days 5 and 20 each gained 40, and the 40 gained across day 26, which has no count, would be the latest
        of the three, were it counted as a day's."""
        counts = list(STEADY)
        counts[5], counts[6] = counts[4] + 40, counts[4] + 42
        counts[20] = counts[19] + 40
        counts[21:] = [counts[20] + 2 * day for day in range(1, 11)]
        counts[26], counts[27] = None, counts[25] + 40
        counts[28:] = [counts[27] + 2 * day for day in range(1, 4)]
        row = {"star_history": counts, "gained_1_day": 2}
        self.assertEqual(biggest_day(row, NEWEST)[:2], [20, "+40 on 30 Oct, its biggest day"])

    def test_days_with_no_count_that_gained_more_than_every_counted_day_leave_the_biggest_day_untold(self):
        """#419's review: a run of days with no count that gained more than the largest gain of a counted day held
        a day that could have gained more, so the line's biggest day is not known. trypost/trypost, rank 16 on the
        board of 19 November 2026, gained 32 on 16 Nov and 513 over the board day and the day before, which had no
        count, as the first of these does. The second has no count on a day in the middle of the 30."""
        recent = [*STEADY[:26], STEADY[25] + 32, STEADY[25] + 34, STEADY[25] + 36, None, STEADY[25] + 36 + 513]
        earlier = list(STEADY)
        earlier[10], earlier[11:20] = None, [earlier[9] + 100 + 2 * day for day in range(9)]
        earlier[20:] = [earlier[19] + 32 + 2 * day for day in range(11)]
        for counts in (recent, earlier):
            with self.subTest(counts=counts):
                self.assertEqual(biggest_day({"star_history": counts, "gained_1_day": None}, NEWEST), None)

    def test_a_line_whose_largest_gain_is_0_or_below_or_has_no_two_days_in_a_row_marks_no_day(self):
        flat = [1000] * 31
        losing = [1000 - day for day in range(31)]
        apart = [None if day % 2 else 1000 + 50 * day for day in range(31)]
        for counts in (flat, losing, apart, [None] * 30 + [5]):
            with self.subTest(counts=counts):
                self.assertEqual(biggest_day({"star_history": counts, "gained_1_day": None}, NEWEST), None)

    def test_with_no_count_the_day_before_the_board_day_the_sentence_makes_no_comparison(self):
        counts = [*VERONICA[:29], None, VERONICA[30]]
        sentence = "Its biggest day in the 30 was 5 Nov, +355: a second surge, not its first."
        self.assertEqual(
            biggest_day({"star_history": counts, "gained_1_day": None}, "2026-12-02"),
            [3, "+355 on 5 Nov, its biggest day", sentence],
        )


class TheActivity(Boards):
    """AndrewGodlewsky/RisingRepos#405: an opened row's activity calendar of its last 30 days, which the build
    carries in history.json so that the board page itself carries none of it."""

    def test_a_row_carries_its_five_arrays_in_order(self):
        self.build_pages()
        read = self.newest_rows()[0]["activity"]
        names = ("level", "commits", "prs_merged", "issues_opened", "issues_closed")
        self.assertEqual(self.history()["rows"][0]["act"], [read[name] for name in names])

    def test_a_row_whose_activity_is_null_carries_null(self):
        self.build_pages()
        nulls = [n for n, row in enumerate(self.newest_rows()) if row["activity"] is None]
        self.assertTrue(nulls)
        for n in nulls:
            self.assertIn("act", self.history()["rows"][n])
            self.assertIsNone(self.history()["rows"][n]["act"])
            self.assertNotIn("act_said", self.history()["rows"][n])

    def test_each_day_is_worded_by_the_build_with_every_count_github_gave_and_its_thousands_parted(self):
        """P6 and P12: the build words each day, with each count's thousands parted by a comma and its name for one or
        for more than one, and leaves out a measure GitHub gave no counts for."""
        board = read_json(self.board_file())
        board["rows"][0]["activity"]["commits"][2] = 2144
        write_json(self.board_file(), board)
        self.build_pages()
        rows = self.history()["rows"]
        self.assertEqual(len(rows[0]["act_said"]), 30)
        self.assertEqual(
            rows[0]["act_said"][:3],
            [
                "Sat 10 Oct: 0 commits, 0 pull requests merged, 1 issue opened, 0 issues closed",
                "Sun 11 Oct: 1 commit, 0 pull requests merged, 0 issues opened, 0 issues closed",
                "Mon 12 Oct: 2,144 commits, 2 pull requests merged, 3 issues opened, 1 issue closed",
            ],
        )
        self.assertEqual(rows[1]["act_said"][0], "Sat 10 Oct: 0 commits, 0 pull requests merged")  # issues turned off

    def test_a_row_with_no_count_of_any_measure_is_not_worded(self):
        board = read_json(self.board_file())
        board["rows"][1]["activity"] = {name: [None] * 30 for name in board["rows"][1]["activity"]}
        write_json(self.board_file(), board)
        self.build_pages()
        entry = self.history()["rows"][1]
        self.assertEqual(entry["act"], [[None] * 30] * 5)
        self.assertNotIn("act_said", entry)

    def test_the_words_come_with_a_board_whose_rows_carry_activity_and_not_with_one_whose_rows_do_not(self):
        """A board day published before RisingRepos read activity has no `activity` on its rows: the site reads
        it, and its history.json gives no row an `act` and the board no words, so that no activity calendar is drawn."""
        self.build_pages()
        self.assertIn("activity", self.history())
        shutil.rmtree(self.out)
        self.drop_row_fields("activity")
        self.build_pages()
        history = self.history()
        self.assertNotIn("activity", history)
        self.assertFalse([entry for entry in history["rows"] if "act" in entry])

    def test_a_board_on_which_no_row_was_read_carries_only_the_words_its_rows_say(self):
        """P4: a board day published again with `activity` null on every row, as each before the stage ran was,
        carries the activity calendar's title and its note alone, which is all its opened rows draw."""
        board = read_json(self.board_file())
        for row in board["rows"]:
            row["activity"] = None
        write_json(self.board_file(), board)
        self.build_pages()
        self.assertEqual(sorted(self.history()["activity"]), ["none", "title"])

    def test_the_words_name_the_windows_utc_days_from_its_first_weekday_and_each_view(self):
        self.build_pages()
        words = self.history()["activity"]
        self.assertEqual(words["first"], 5)  # 10 Oct 2026, the first of the 30 days before 9 Nov, is a Saturday
        self.assertEqual(words["weekdays"], ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
        self.assertEqual(words["labels"], ["All activity", "Commits", "PRs merged", "Issues opened", "Issues closed"])
        self.assertEqual(words["views"], ["Shade", "Count"])
        self.assertEqual(len(words["nothing"]), 5)

    def test_each_view_says_in_its_own_words_that_github_gave_no_counts_of_it(self):
        """#475: each measure's words are held in one record with its field and its label, so that a view never
        says another's reason for having no counts."""
        self.build_pages()
        self.assertEqual(
            self.history()["activity"]["nothing"],
            [
                "No counts to shade: GitHub gave none for it.",
                "No commits to count: the repository is empty or has no default branch.",
                "No merged pull requests to count: the repository is empty or has no default branch.",
                "No issues to count: the repository has issues turned off.",
                "No issues to count: the repository has issues turned off.",
            ],
        )

    def test_each_day_is_named_by_its_day_of_the_month_and_the_first_day_and_each_1st_by_its_month_as_well(self):
        """#495: each box of the activity calendar shows its day of the month in a corner, and the first box and any
        1st of a month name the month too, so that a reader can tell which line is which week."""
        self.build_pages()
        dates = self.history()["activity"]["dates"]
        # The 30 days before 9 Nov 2026: 10 to 31 October, then 1 to 8 November.
        self.assertEqual(dates, ["10 Oct", *map(str, range(11, 32)), "1 Nov", *map(str, range(2, 9))])

    def test_the_words_give_the_keys_two_ends_and_the_30_utc_days_it_covers(self):
        """#495, in the place of the key the owner took out in #487: a key under the days runs from Less to More
        across the shades, and says which 30 days the activity calendar covers, and that they are UTC days."""
        self.build_pages()
        self.assertEqual(
            self.history()["activity"]["key"],
            ["Less", "More", "Sat 10 Oct – Sun 8 Nov, the 30 days before this board (UTC)"],
        )


if __name__ == "__main__":
    unittest.main()
