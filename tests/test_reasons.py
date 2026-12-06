"""A row explains its place on the board with figures that anyone can set against its star count, and opens on its
score and the sum behind it; a page explains in plain sentences how a board is ranked (AndrewGodlewsky/RisingRepos#49).
Since AndrewGodlewsky/RisingRepos#199 the page holds each row's line, in the disclosure that opens it, and the sum
comes with the rest of what an opened row shows, in its board day's history.json.

The example's newest board is ranked by formula 3, and has one row for each way the page words one of its rows: an own
pace before the recent days under the usual pace, no count before them, three recent days, and a count that had stood
higher before them. A board ranked by formula 2 keeps formula 2's words, from the example's newest board as it was under
formula 2 (#428).
"""

import shutil
import unittest

from helpers import BuildTest, read_json, shipped, write_json

from sitebuild import BOARD, DESCRIBED_FORMULA, HOW_IT_WORKS, board_day_page, figure, formula_2, formula_3, times

NUMBERS = ("baseline", "divided_by", "excess", "recent_days", "recent_stars", "days_left_out", "score")
"""The fields a row's reason is read from, as the data contract names them."""

EXAMPLE_REASONS = {
    "rising-repos-example/markup-in-description": (
        "+95 above its own trend · 74× its usual pace",
        "That multiple is its score: 96 new stars ÷ 2 days ÷ its usual 0.65 a day. Its usual pace blends its own 0.29"
        " a day before those 2 days with the higher pace expected of a repository of its size.",
    ),
    "rising-repos-example/no-description": (
        "+43 above its own trend · 19× its usual pace",
        "That multiple is its score: 45 new stars ÷ 2 days ÷ its usual 1.2 a day. It has no count in the 14 days before"
        " those 2 days, so its usual pace is the pace expected of a repository of its size.",
    ),
    "octocat/Spoon-Knife": (
        "+614 above its own trend · 25× its usual pace",
        "That multiple is its score: 640 new stars ÷ 2 days ÷ its usual 12.82 a day. Its usual pace blends its own"
        " 12.43 a day before those 2 days with the higher pace expected of a repository of its size.",
    ),
    "rising-repos-example/text-beyond-ascii": (
        "+123 above its own trend · 15× its usual pace",
        "That multiple is its score: 132 new stars ÷ 3 days ÷ its usual 2.91 a day. It is read over 3 days, not 2,"
        " since it has no count on one of the 2 days before the board day. It had stood higher in the 14 days before"
        " those 3 days, and only its stars above that high are new. Its usual pace blends its own 1.86 a day before"
        " those 3 days with the higher pace expected of a repository of its size.",
    ),
    "octocat/Hello-World": (
        "+18 above its own trend · 7.9× its usual pace",
        "That multiple is its score: 21 new stars ÷ 2 days ÷ its usual 1.33 a day. It had stood higher in the 14 days"
        " before those 2 days, and only its stars above that high are new. Its usual pace blends its own pace before"
        " those 2 days, which gained it no stars, with the higher pace expected of a repository of its size.",
    ),
}
"""What each row of the example's newest board says, by its name: its line, and the sum its opened view adds. Each
figure is the row's own, as formula 3 gave it (AndrewGodlewsky/RisingRepos#339): `excess`, `score`, `recent_stars`,
`recent_days`, `divided_by`, and `baseline`, rounded. Which sentences follow the sum is read from its star history: no
count in the 14 days before its recent days, a count on its recent days' first day under one in those days, and a
missing day that makes them three."""

FORMULA_2_REASONS = {
    "rising-repos-example/markup-in-description": (
        "+96 above its own trend · its usual pace was under 1 star a day",
        "Score 48 = 96 stars ÷ 2 days ÷ 1: its usual 0.25 a day counts as 1 star a day.",
    ),
    "octocat/Spoon-Knife": (
        "+615 above its own trend · 26× its usual pace",
        "That multiple is its score: 640 stars ÷ 2 days ÷ its usual 12.5 a day.",
    ),
    "rising-repos-example/text-beyond-ascii": (
        "+150 in 1 day · 20× its usual pace",
        "That multiple is its score: 150 stars ÷ 1 day ÷ its usual 7.5 a day. A recent day that lost too many stars to"
        " be believed is left out.",
    ),
    "octocat/Hello-World": (
        "+30 in 2 days · it had been losing stars",
        "Score 15 = 30 stars ÷ 2 days ÷ 1: it lost 0.5 a day before, which counts as 1 star a day.",
    ),
    "rising-repos-example/no-description": (
        "+11 above its own trend · 4× its usual pace",
        "That multiple is its score: 14 stars ÷ 2 days ÷ its usual 1.75 a day.",
    ),
}
"""What each row of the example's newest board said while formula 2 ranked it, as a board day that formula 2 ranked
still says it: a usual pace at the floor or over it, one under the floor, a falling one, and a recent pace that kept
one day."""

FORMULA_2_WORDS = ("floor", "losing stars", "left out", "12 days", "15 days", "the last 2 days", "counts as 1")
"""What formula 2 said of a row that formula 3 has no rule for: a floor under the usual pace, a pace that fell, the
loss rule's day left out, and its fixed days of history."""


def reasons(page, history: dict) -> dict[str, tuple[str, str]]:
    """Each row's reason, by the repository's name: the text of its line, which the page holds, and the sum behind
    it, which the board day's history gives the opened row."""
    found = {}
    for row, entry in zip(page.rows(), history["rows"], strict=True):
        (link,) = row.all("a")
        (line,) = [p for p in row.all("p") if "ln" in p.classes()]
        found[link.text()] = (line.text(), entry["sum"])
    return found


class TheReason(BuildTest):
    def newest(self) -> dict:
        return read_json(self.board_file())

    def shown(self, path: str = BOARD) -> dict[str, tuple[str, str]]:
        """Build, and read each row's reason on the page at `path`, a page of the newest board."""
        page = self.build_pages()[path]
        return reasons(page, read_json(self.out / board_day_page("2026-11-09").replace("index.html", "history.json")))

    def with_numbers(self, numbers: dict) -> dict:
        """The example's newest board with its first row given `numbers`, written as its file."""
        board = self.newest()
        board["rows"][0].update(numbers)
        self.write_board(board)
        return board

    def test_the_example_is_ranked_by_formula_3_and_holds_a_row_of_each_kind_its_rows_are_worded_by(self):
        board = self.newest()
        self.assertEqual(board["formula_version"], 3)
        self.assertEqual({row["full_name"] for row in board["rows"]}, set(EXAMPLE_REASONS))

        def kinds(row: dict) -> set[str]:
            counts = row["star_history"]
            start = 30 - row["recent_days"]
            before = counts[start - 14 : start]
            found = {"three days"} if row["recent_days"] == 3 else set()
            if all(count is None for count in before):
                return found | {"no count before"}
            if any(count is not None and count > counts[start] for count in before):
                found.add("stood higher")
            return found | {"own pace under its usual" if row["baseline"] < row["divided_by"] else "own pace over it"}

        found = set().union(*(kinds(row) for row in board["rows"]))
        self.assertEqual(found, {"three days", "no count before", "stood higher", "own pace under its usual"})

    def test_each_row_says_why_it_is_on_the_board_and_opens_on_its_score_and_the_sum_behind_it(self):
        """Under formula 3 every row's score is a multiple of its usual pace, the divisor the file gives, so the line
        gives the stars above its own trend and that multiple. Each opens on the sum that gives its score from its new
        stars and its recent days, naming the multiple as the score, and then on what its usual pace was made of: its
        own pace before its recent days blended with the pace expected of its size, or that pace alone where it has no
        count before them (#428)."""
        self.assertEqual(self.shown(), EXAMPLE_REASONS)

    def test_each_board_days_page_gives_the_same_reasons_as_the_root(self):
        self.assertEqual(self.shown(board_day_page("2026-11-09")), EXAMPLE_REASONS)

    def test_a_formula_3_row_states_no_rule_that_only_formula_2_had(self):
        """No floor, no falling pace, no day left out, and no fixed days of history: formula 3 has none of them
        (#428)."""
        for line, opened in self.shown().values():
            for word in FORMULA_2_WORDS:
                with self.subTest(line=line, word=word):
                    self.assertNotIn(word, line + opened)

    def test_a_row_whose_own_pace_is_over_its_usual_pace_says_the_pace_for_its_size_is_lower(self):
        """Its usual pace is its own pace blended with the pace expected of its size, so it lies between the two: under
        its own pace when the pace for its size is the lower one (#428)."""
        self.with_numbers({"baseline": 2.5, "divided_by": 1.9})
        _, opened = self.shown()["rising-repos-example/markup-in-description"]
        self.assertTrue(
            opened.endswith(
                "Its usual pace blends its own 2.5 a day before those 2 days with the lower pace expected of a"
                " repository of its size."
            ),
            opened,
        )

    def test_closed_rows_carry_the_score_multiple_on_the_pace_cell(self):
        """#236: closed scored rows carry data-m matching growth(row)['multiple'], which every formula 3 row has."""
        rows = self.newest()["rows"]
        actual = pace_multiples(self.build_pages()[BOARD])
        self.assertEqual(actual, [formula_3.growth(row)["multiple"] for row in rows])
        self.assertTrue(all(value and value.endswith("\N{MULTIPLICATION SIGN}") for value in actual))

    def test_the_line_opens_without_a_script_and_from_the_keyboard(self):
        """A <details> opens on its <summary>, a control a browser gives a keyboard and assistive technology itself,
        named for its row. Without the script it opens on the line; the script adds the rest once its file is in."""
        for row in self.build_pages()[BOARD].rows():
            (cell,) = [cell for cell in row.all("td") if "wy" in cell.classes()]
            self.assertEqual(cell.attrs["role"], "cell")
            (details,) = cell.all("details")
            self.assertEqual(details.children[0].tag, "summary")
            self.assertEqual(details.children[0].text(), f"More on {row.all('a')[0].text()}")
            self.assertNotIn("open", details.attrs)
            self.assertEqual(len([p for p in details.all("p") if "ln" in p.classes()]), 1)

    def test_a_large_multiple_is_given_in_full_without_a_cap(self):
        """The highest score of formula 2 to 14 November 2026, on 5 October, as a formula 3 row would carry it."""
        self.with_numbers(
            {
                "score": 1285.909090909091,
                "recent_stars": 4715,
                "recent_days": 2,
                "baseline": 1.8333333333333333,
                "divided_by": 1.8333333333333333,
                "excess": 4711.333333333333,
            }
        )
        line, opened = self.shown()["rising-repos-example/markup-in-description"]
        self.assertEqual(line, "+4,711 above its own trend · 1,286× its usual pace")
        self.assertTrue(
            opened.startswith("That multiple is its score: 4,715 new stars ÷ 2 days ÷ its usual 1.83 a day.")
        )

    def test_the_page_works_out_no_score_and_shows_the_numbers_its_file_gives(self):
        """A score the file gives that its stars do not give is shown as the file gives it: the site only rounds."""
        self.with_numbers({"score": 99.25, "excess": 1234.5})
        line, opened = self.shown()["rising-repos-example/markup-in-description"]
        self.assertEqual(line, "+1,235 above its own trend · 99× its usual pace")
        self.assertTrue(opened.startswith("That multiple is its score: 96 new stars ÷ 2 days ÷ its usual 0.65 a day."))

    def test_a_board_whose_file_predates_the_rows_numbers_builds_and_gives_no_row_a_reason(self):
        """As site-data/ holds its files until RisingRepos's publish writes every board day with the numbers."""
        schema = read_json(self.daily_schema)
        row = schema["properties"]["rows"]["items"]
        for name in NUMBERS:
            del row["properties"][name]
            row["required"].remove(name)
        write_json(self.daily_schema, schema)
        board = self.newest()
        for row in board["rows"]:
            for name in NUMBERS:
                del row[name]
        self.write_board(board)
        page = self.build_pages()[BOARD]
        self.assertEqual(len(page.rows()), len(board["rows"]))
        self.assertEqual(page.all("details"), [])
        self.assertEqual([cell for cell in page.all("td") if "wy" in cell.classes()], [])
        self.assertEqual([heading.text() for heading in page.one("thead").all("th") if "why" in heading.text()], [])
        self.assertNotIn("its usual pace", page.body_text())


def pace_multiples(page) -> list[str | None]:
    """The multiple each closed row's pace cell carries, in `data-m`, in the board's order (#236)."""
    return [[cell for cell in row.all("td") if "pc" in cell.classes()][0].attrs.get("data-m") for row in page.rows()]


class AFormula2Board(BuildTest):
    """A board day whose file names formula 2, as site-data/ holds them until RisingRepos publishes every board day
    again with formula 3: its rows keep formula 2's words, whatever How it works describes (#428)."""

    def setUp(self):
        super().setUp()
        self.as_formula_2()

    def shown(self) -> dict[str, tuple[str, str]]:
        page = self.build_pages()[BOARD]
        return reasons(page, read_json(self.out / "days" / "2026-11-09" / "history.json"))

    def test_its_rows_are_of_each_kind_formula_2_words_differently(self):
        board = read_json(self.board_file())
        self.assertEqual(board["formula_version"], 2)

        def kind(row: dict) -> str:
            if row["days_left_out"]:
                return "a recent day left out"
            if row["baseline"] < 0:
                return "losing stars"
            return "under the floor" if row["baseline"] < row["divided_by"] else "at the floor or over it"

        kinds = {"a recent day left out", "losing stars", "under the floor", "at the floor or over it"}
        self.assertEqual({kind(row) for row in board["rows"]}, kinds)

    def test_a_board_ranked_by_formula_2_keeps_formula_2s_words(self):
        """Above the floor, the line gives the stars above its own trend and its multiple of its usual pace. Under the
        floor it gives no multiple, which would be of the floor and not of the repository's pace. After losing stars,
        and with a recent day left out, it gives the stars gained, since the stars above its own trend are not what
        the file counts there. Each opens on the sum that gives its score from the stars and the days: with the score
        written out where the line gives no multiple, and naming the multiple as the score where it does."""
        self.assertEqual(self.shown(), FORMULA_2_REASONS)

    def test_a_formula_2_row_says_nothing_of_formula_3s_new_stars_or_the_pace_expected_of_its_size(self):
        for line, opened in self.shown().values():
            for word in ("new stars", "expected of a repository of its size", "stood higher", "read over 3"):
                with self.subTest(line=line, word=word):
                    self.assertNotIn(word, line + opened)

    def test_closed_rows_carry_the_score_multiple_on_the_pace_cell_when_baseline_meets_the_floor(self):
        """#236: closed scored rows carry data-m matching growth(row)['multiple'], omitting it below the floor."""
        rows = read_json(self.board_file())["rows"]
        actual = pace_multiples(self.build_pages()[BOARD])
        expected = [formula_2.growth(row)["multiple"] for row in rows]
        self.assertEqual(actual, expected)
        self.assertIn(None, expected)
        self.assertTrue(any(value and value.endswith("\N{MULTIPLICATION SIGN}") for value in expected))

    def test_a_row_whose_usual_pace_is_under_the_floor_gives_no_multiple(self):
        """However far it is above it: a multiple of the floor is no multiple of the repository's own pace."""
        board = read_json(self.board_file())
        board["rows"][0].update(
            {"score": 640.0, "recent_stars": 1280, "baseline": 0.9166666666666666, "excess": 1278.1666666666667}
        )
        self.write_board(board)
        line, _ = self.shown()["rising-repos-example/markup-in-description"]
        self.assertEqual(line, "+1,278 above its own trend · its usual pace was under 1 star a day")
        self.assertNotIn("×", line)


class TheNumbers(unittest.TestCase):
    def test_a_number_is_rounded_half_up_as_a_reader_rounds_it_and_parts_its_thousands(self):
        cases = [
            ((10.5, 0), "11"),
            ((95.5, 0), "96"),
            ((8.125, 2), "8.13"),
            ((30.166666666666668, 2), "30.17"),
            ((260.0, 2), "260"),
            ((0.25, 2), "0.25"),
            ((87779.66666666667, 0), "87,780"),
        ]
        for (value, places), shown in cases:
            with self.subTest(value=value, places=places):
                self.assertEqual(figure(value, places), shown)

    def test_a_multiple_takes_one_decimal_place_under_10_and_none_from_10(self):
        cases = [(3.0, "3"), (4.45, "4.5"), (8.63, "8.6"), (9.94, "9.9"), (9.96, "10"), (25.6, "26"), (1285.9, "1,286")]
        for score, shown in cases:
            with self.subTest(score):
                self.assertEqual(times(score), shown)


class HowItWorks(BuildTest):
    def page(self):
        return self.build_pages()[HOW_IT_WORKS]

    def notice(self) -> list:
        return [p for p in self.page().all("p") if "provisional" in p.classes()]

    def test_it_names_the_formula_it_describes(self):
        (line,) = [p for p in self.page().one("main").all("p") if "formula" in p.classes()]
        self.assertEqual(line.text(), f"How formula version {DESCRIBED_FORMULA} ranks a board.")

    def test_it_describes_formula_3_and_shows_no_notice_for_a_newest_board_that_formula_3_ranked(self):
        """#428: the page is redrawn for formula 3, which ranked the example's newest board."""
        self.assertEqual(DESCRIBED_FORMULA, 3)
        page = self.page()
        (line,) = [p for p in page.one("main").all("p") if "formula" in p.classes()]
        self.assertEqual(line.text(), "How formula version 3 ranks a board.")
        self.assertEqual([p for p in page.all("p") if "provisional" in p.classes()], [])

    def test_it_says_first_that_it_does_not_describe_formula_2_when_formula_2_ranked_the_newest_board(self):
        """As it will while site-data/ holds formula 2's files (#428)."""
        self.as_formula_2()
        (note,) = self.notice()
        self.assertEqual(
            note.text(),
            "The newest board was ranked by formula version 2, which this page does not describe. It describes"
            " version 3.",
        )

    def test_it_says_first_when_the_newest_board_was_ranked_by_a_formula_it_does_not_describe(self):
        self.assertEqual(self.notice(), [])
        board = read_json(self.board_file())
        write_json(self.board_file(), {**board, "formula_version": DESCRIBED_FORMULA + 1})
        shutil.rmtree(self.out)  # built above
        (note,) = self.notice()
        self.assertEqual(
            note.text(),
            f"The newest board was ranked by formula version {DESCRIBED_FORMULA + 1}, which this page does not"
            f" describe. It describes version {DESCRIBED_FORMULA}.",
        )

    def test_it_leads_back_to_the_boards_and_its_one_script_is_the_theme_and_the_examples(self):
        """The theme switch, in the site's bar, is on every page, and the diagram's examples are this page's own
        (#214). The page runs nothing else and fetches nothing."""
        page = self.page()
        self.assertIn(("/", "The newest board"), page.links())
        self.assertIn(("/days/", "History"), page.links())
        (script,) = page.all("script")
        self.assertEqual("".join(script.children), shipped("theme.js") + shipped("how-it-works.js"))
        self.assertNotIn("connect-src", page.directives())


if __name__ == "__main__":
    unittest.main()
