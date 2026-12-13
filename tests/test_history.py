"""What the board days say about each other, worked out at build time from the lists the files hold
(AndrewGodlewsky/RisingRepos#199): each board day's history.json, which an opened row reads, and what is New.

The history follows a repository by its GitHub id, which a rename or a transfer keeps, so its boards stay whole. New
goes by name: a repository whose name, in any case, was on no earlier board is new, so a renamed one is new under its
new name and still lists the boards it was on before. The site computes no score and no rank: it compares lists, and
words each figure as the page's own cells word it."""

import re
import shutil
import unittest

from helpers import FORMULA_2, BuildTest, read_json, write_json

from sitebuild import (
    BOARD,
    HISTORY_WINDOW,
    MINUS,
    History,
    biggest_day,
    board_day_page,
    day_name,
    figure,
    formula_2,
    formula_3,
    gain_class,
    history_file,
    licence_label,
    month_words,
    per_day,
    rounded,
    short_date,
    times,
)

NEWEST, OLDER = "2026-11-09", "2026-11-08"


class Boards(BuildTest):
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


def formula_2_rows() -> list[dict]:
    """The rows of the example's newest board as formula 2 ranked it, which a board day of site-data/ still holds
    until every board day is published again with formula 3 (#428)."""
    return read_json(FORMULA_2)["rows"]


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

    def test_each_row_gives_its_facts_its_sum_and_the_words_and_numbers_of_its_drawings_from_the_file(self):
        """The script places what the file words and writes no figure of its own, so an opened row says what the
        board says, in its words. `pace` is what a formula 3 row's drawing is drawn from: its usual pace a day and its
        stars above its own trend, each to two places, and its recent days, and the file names formula 3, so that the
        script draws it as formula 3's. Its facts give its pace for size and the forks it gained after its multiple
        (#428)."""
        self.build_pages()
        self.assertEqual(self.history()["formula"], 3)
        rows, entries = self.newest_rows(), self.history()["rows"]
        self.assertEqual(
            entries[0]["facts"],
            [
                ["Multiple", "74\N{MULTIPLICATION SIGN}"],
                ["Pace for size", "0.551"],
                ["Forks gained", "6 in 2 days"],
                ["Gained in 7 days", "+97"],
                ["Gained in 30 days", "Not known"],
                ["Language", "TypeScript"],
                ["Licence", "MIT"],
                ["Star band", "200\N{EN DASH}1k"],
                ["Created", "18 Oct 2026"],
                ["Last pushed", "9 Nov 2026"],
                ["First on a board", "This board"],
                ["On the last 2 boards", "1 of 2"],
                ["Best rank in them", "1"],
            ],
        )
        self.assertEqual(
            entries[0]["said"],
            [
                "+95 above its own trend",
                "At its usual pace: +1.3",
                "Usual pace, 0.65 a day",
                "Its usual pace is 0.65 stars a day. Over its last 2 days it gained 96 new stars, where that pace would"
                " have given 1.3: 95 above its own trend.",
                "Its stars, day by day, where a gap is a day with no count. The dashed line is its usual pace over its"
                " last 2 days, carried on from its count where they start.",
                "16 days before",
                "The last 2 days",
            ],
        )
        for row, entry in zip(rows, entries, strict=True):
            with self.subTest(row["full_name"]):
                self.assertEqual(
                    entry["pace"],
                    [float(rounded(row["divided_by"], 2)), float(rounded(row["excess"], 2)), row["recent_days"]],
                )
                self.assertEqual(entry["sum"], formula_3.why(row)["detail"])
                self.assertEqual(entry["stars"], row["star_history"])
                self.assertEqual(len(entry["stars"]), 31)
                self.assertEqual(told(entry)["Multiple"], formula_3.growth(row)["multiple"])
                self.assertEqual(told(entry)["Pace for size"], figure(row["pace_for_size"], 3))
                self.assertEqual(told(entry)["Forks gained"], f"{row['recent_forks']} in {row['recent_days']} days")
                self.assertEqual(told(entry)["Licence"], licence_label(row["license"]))
                self.assertIn(f"Usual pace, {figure(row['divided_by'], 2)} a day", entry["said"])
        # Under formula 3 every row's stars above its own trend are what its drawing labels its gain with.
        self.assertTrue(all(entry["said"][0].endswith("above its own trend") for entry in entries))

    def test_a_formula_3_rows_drawing_starts_from_where_its_recent_days_start_or_from_a_higher_count_before(self):
        """Its dashed line ends as far under the board day's count as its stars above its own trend, so it starts from
        its count where its recent days start, or, where its count had stood higher in the 14 days before them, from
        that high, which the note says. A row read over three days runs over 17 days (#428)."""
        self.build_pages()
        entries = self.history()["rows"]
        notes = [entry["said"][4].rsplit("carried on from ", 1)[1] for entry in entries]
        high = "its highest count in the 14 days before them, since only the stars above it are new."
        start = "its count where they start."
        self.assertEqual(notes, [start, start, start, high, high])
        self.assertEqual([entry["said"][5:] for entry in entries][3], ["17 days before", "The last 3 days"])

    def test_the_agent_copys_pace_and_the_opened_table_write_a_rows_paces_alike(self):
        """The agent copy gives a row's usual pace as its opened drawing does and its recent pace as the table of days
        and the growth column write stars a day, whole from 10. The row's own cell wrote them so too, until its stars
        over 30 days took its place (#477)."""
        rows = self.newest_rows()
        self.build_pages()
        copy = read_json(self.out / board_day_page(NEWEST).replace("index.html", "board.json"))
        entries = self.history()["rows"]
        self.assertEqual(
            [row["pace"] for row in copy["rows"]],
            [f"Usual {figure(row['divided_by'], 2)} a day, then {per_day(row).lstrip('+')} a day" for row in rows],
        )
        self.assertEqual(
            [entry["said"][2] for entry in entries],
            [f"Usual pace, {figure(row['divided_by'], 2)} a day" for row in rows],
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

    def test_a_falling_pace_is_written_with_the_true_minus_and_its_own_pace_takes_no_plus(self):
        """AndrewGodlewsky/RisingRepos#199: every figure below 0 takes the true minus. Only formula 2 gave a falling
        baseline, which formula 3 takes as 0, so a formula 2 row holds it (#428)."""
        (row,) = [row for row in formula_2_rows() if row["baseline"] < 0]
        pace, said = formula_2.drawing_words(row)
        usual, own = figure(-pace[0], 2), times(-pace[2] * pace[0])
        self.assertEqual(said[1:3], [f"At its own pace: {MINUS}{own}", f"Usual pace, {MINUS}{usual} a day"])
        self.assertIn(f"its usual pace was {MINUS}{usual} stars a day", said[3])
        self.assertTrue(said[3].endswith(f"would have given {MINUS}{own}."), said[3])
        _, said = formula_2.drawing_words({**row, "recent_stars": -13})
        self.assertEqual(said[0], f"{MINUS}13 in {row['recent_days']} days")
        self.assertIn(f"it gained {MINUS}13,", said[3])

    def test_a_one_day_row_whose_day_before_was_set_aside_words_that_loss_for_its_drawings_note(self):
        """#267: the ranking set aside the day before the board day, which lost 563 stars, and kept the board day's
        216, as it did for deeplethe/sandstorm on the board of 27 November 2026. The drawing's note names that loss,
        worded by the build as every figure is, so a loss of 1,938, as Orkas-AI/Orkas's that day, parts its
        thousands."""
        (row,) = [row for row in formula_2_rows() if row["recent_days"] == 1]
        for before, kept, loss in ((6111, 216, "563"), (20000, 332, "1,938")):
            fell = before - int(loss.replace(",", ""))
            counts = [*row["star_history"][:28], before, fell, fell + kept]
            with self.subTest(loss=loss):
                said = formula_2.drawing_words({**row, "baseline": 1.42, "recent_stars": kept, "star_history": counts})[
                    1
                ]
                self.assertEqual(
                    said[4:],
                    [f"The loss of {loss} the day before was set aside as bad data, so the line runs flat across it."],
                )

    def test_a_day_with_no_count_adds_nothing_to_the_change(self):
        """#329: the data contract lets a count of `star_history` be empty, as for a day RisingRepos missed. A one-day
        row with no count on the day before the board day, or on the day before that, gives no step to tell which day
        was set aside, so its drawing is worded as it was, with no clause, and the build does not fail."""
        (row,) = [row for row in formula_2_rows() if row["recent_days"] == 1]
        for empty in (28, 29):
            counts = list(row["star_history"])
            counts[empty] = None
            with self.subTest(empty=empty):
                self.assertEqual(len(formula_2.drawing_words({**row, "star_history": counts})[1]), 4)

    def test_a_two_day_row_and_a_one_day_row_whose_loss_was_on_the_board_day_add_no_clause(self):
        """#267: only a row whose ranking set aside the day before the board day names a loss under its drawing. The
        formula 2 example's one-day row lost its stars on the board day, and kept the day before, so it and every
        two-day row give the four words of a drawing as they did."""
        for row in formula_2_rows():
            with self.subTest(row["full_name"], days=row["recent_days"]):
                self.assertEqual(len(formula_2.drawing_words(row)[1]), 4)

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
        the first that listed it, and its best rank on any board up to this one. The board at 1 is the one shown: the
        newer board at 0 gave it a better rank than any, which this board cannot have known, and the board at 30 is
        the window's first, so it is in the table and not in the line."""
        ranks = {0: 1, 1: 5, 3: 3, 30: 9, 31: 8, 35: 4, 38: 6}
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
        self.assertEqual(words["weekdays"], ["M", "T", "W", "T", "F", "S", "S"])
        self.assertEqual(words["labels"], ["Commits", "PRs merged", "Issues opened", "Issues closed"])
        self.assertEqual((len(words["legends"]), len(words["nothing"])), (5, 5))
        self.assertIn("UTC days, 10 Oct to 8 Nov", words["key"])


if __name__ == "__main__":
    unittest.main()
