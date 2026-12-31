"""A board sorted by pressing the heading of a column. Sentence 89 of the owner's tests."""

import re
import unittest

from owner_tests.scenario import Scenario, board, column, names, number


class SortingABoard(Scenario):
    def test_pressing_stars_gained_sorts_by_the_most_then_the_fewest_and_then_gives_back_the_boards_own_order(self):
        """Sentence 89. On the newest board, pressing "Stars gained" over the gains puts the most stars gained first,
        pressing it again the fewest, and pressing it a third time gives back the board's own order. A row with no
        count for the day comes last both times, and every order lists every row."""
        page = self.reader()
        self.visit(page)
        self.given(len(names(page)) > 1, "the newest board lists fewer than two repositories, and has nothing to sort")
        heading = board(page).get_by_role("columnheader").get_by_role("button", name=re.compile("^Stars gained"))
        listed = {}
        for press in ("most", "fewest", "own"):
            heading.click()
            # The names are read once a long board's later rows are in, and the gains after them.
            listed[press] = names(page)
            gains = [number(gained) for gained in column(page, "Stars gained")]
            if press != "own":
                with self.subTest(press):
                    told = [gain for gain in gains if gain is not None]
                    self.assertEqual(gains, sorted(told, reverse=press == "most") + [None] * (len(gains) - len(told)))
        self.assertEqual(column(page, "Rank"), [str(place) for place in range(1, len(listed["own"]) + 1)])
        self.assertCountEqual(listed["most"], listed["own"])
        self.assertCountEqual(listed["fewest"], listed["own"])


if __name__ == "__main__":
    unittest.main()
