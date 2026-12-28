"""A row is on the board for its score, a multiple of its usual pace under formula 3, which its closed row carries, and
a page explains in plain sentences how a board is ranked (AndrewGodlewsky/RisingRepos#49). The line that gave each row's
reason in its opened view, and the sum behind it, went with the redesign of the opened row (#487): an opened row gives
its multiple among its facts (tests/test_history.py), and the closed row in its cell of its stars over 30 days.

The example's newest board is ranked by formula 3, and has one row for each way formula 3 reads one of its rows: an own
pace before the recent days under the usual pace, no count before them, three recent days, and a count that had stood
higher before them. A board ranked by formula 2 keeps formula 2's multiples, from the example's newest board as it was
under formula 2 (#428).
"""

import shutil
import unittest

from helpers import BuildTest, read_json, shipped, write_json

from sitebuild import BOARD, DESCRIBED_FORMULA, HOW_IT_WORKS, figure, formula_2, formula_3, times

NUMBERS = ("baseline", "divided_by", "excess", "recent_days", "recent_stars", "days_left_out", "score")
"""The fields a row's score is read from, as the data contract names them."""


class TheReason(BuildTest):
    def newest(self) -> dict:
        return read_json(self.board_file())

    def with_numbers(self, numbers: dict) -> dict:
        """The example's newest board with its first row given `numbers`, written as its file."""
        board = self.newest()
        board["rows"][0].update(numbers)
        self.write_board(board)
        return board

    def test_the_example_is_ranked_by_formula_3_and_holds_a_row_of_each_kind_its_rows_are_worded_by(self):
        board = self.newest()
        self.assertEqual(board["formula_version"], 3)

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

    def multiple(self) -> str | None:
        """Build, and read the multiple the closed first row carries."""
        return pace_multiples(self.build_pages()[BOARD])[0]

    def test_closed_rows_carry_the_score_multiple_on_the_stars_cell(self):
        """#236: closed scored rows carry data-m matching growth(row)['multiple'], which every formula 3 row has."""
        rows = self.newest()["rows"]
        actual = pace_multiples(self.build_pages()[BOARD])
        self.assertEqual(actual, [formula_3.growth(row)["multiple"] for row in rows])
        self.assertTrue(all(value and value.endswith("\N{MULTIPLICATION SIGN}") for value in actual))

    def test_a_row_opens_on_a_summary_named_for_it_and_the_page_holds_nothing_of_what_it_opens_on(self):
        """A <details> opens on its <summary>, a control a browser gives a keyboard and assistive technology itself,
        named for its row. What it opens on, the script draws once the row's history is in, so the page holds an empty
        part for it, and with scripts off the stylesheet shows no control that would open it on nothing (#487)."""
        for row in self.build_pages()[BOARD].rows():
            (cell,) = [cell for cell in row.all("td") if "wy" in cell.classes()]
            self.assertEqual(cell.attrs["role"], "cell")
            (details,) = cell.all("details")
            self.assertEqual(details.children[0].tag, "summary")
            self.assertEqual(details.children[0].text(), f"More on {row.all('a')[0].text()}")
            self.assertNotIn("open", details.attrs)
            (part,) = [element for element in details.all("div") if "op" in element.classes()]
            self.assertEqual((part.all(), part.text()), ([], ""))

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
        self.assertEqual(self.multiple(), "1,286×")

    def test_the_page_works_out_no_score_and_shows_the_numbers_its_file_gives(self):
        """A score the file gives that its stars do not give is shown as the file gives it: the site only rounds."""
        self.with_numbers({"score": 99.25, "excess": 1234.5})
        self.assertEqual(self.multiple(), "99×")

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
        # The sections beside the board (#619) are disclosures of their own, so this looks for one in a row alone.
        self.assertEqual([details for row in page.rows() for details in row.all("details")], [])
        self.assertEqual([cell for cell in page.all("td") if "wy" in cell.classes()], [])
        self.assertEqual([heading.text() for heading in page.one("thead").all("th") if "why" in heading.text()], [])
        self.assertEqual(pace_multiples(page), [None] * len(board["rows"]))


def pace_multiples(page) -> list[str | None]:
    """The multiple each closed row carries, in `data-m`, in the board's order (#236), on its cell before its total
    stars: the cell of its stars over 30 days, which took the place of the cell of its own pace (#477)."""
    return [row.all("td")[-2].attrs.get("data-m") for row in page.rows()]


class AFormula2Board(BuildTest):
    """A board day whose file names formula 2, as site-data/ holds them until RisingRepos publishes every board day
    again with formula 3: its rows keep formula 2's words, whatever How it works describes (#428)."""

    def setUp(self):
        super().setUp()
        self.as_formula_2()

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

    def test_closed_rows_carry_the_score_multiple_on_the_stars_cell_when_baseline_meets_the_floor(self):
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
        self.assertIsNone(pace_multiples(self.build_pages()[BOARD])[0])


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
        self.assertEqual(
            "".join(script.children), shipped("theme.js") + shipped("pilot.js") + shipped("how-it-works.js")
        )
        self.assertNotIn("connect-src", page.directives())


if __name__ == "__main__":
    unittest.main()
