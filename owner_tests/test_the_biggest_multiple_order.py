"""The order "Biggest multiple first": a board's rows from the biggest multiple of their usual pace to the smallest.
Sentence 58 of the owner's tests."""

import re
import unittest

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, board, column, names, number, open_rows, rows

ORDER = "Biggest multiple first"
"""The words of the order in the board's Order menu."""

ALL = re.compile(r"^All \d")
"""The name of the button that shows every row of the board, which ends in how many rows the board has."""

TIMES = re.compile(r"^([0-9,]+(?:\.[0-9])?)×$")
"""A multiple as an opened row gives it, "629×", "8.6×", or "1,286×"."""


class TheBiggestMultipleOrder(Scenario):
    def ranks(self, page) -> dict[str, int]:
        """The rank each row shown gives, by its name, once every row of the board is shown."""
        expect(rows(page)).to_have_count(number(page.get_by_role("button", name=ALL).inner_text()))
        return dict(zip(names(page), [number(place) for place in column(page, "Rank")], strict=True))

    def test_with_biggest_multiple_first_chosen_the_rows_go_from_the_biggest_multiple_to_the_smallest_at_their_ranks(
        self,
    ):
        """Sentence 58. The reader chooses "Biggest multiple first" in the newest board's Order menu, and then "By
        rank": each row gives the same rank in both, and the board shows every row in each. Back in the order of the
        multiples, the reader opens every row and reads the multiple it gives among its facts: they go from the
        biggest to the smallest, and any row that gives none, since its usual pace was under a floor, comes after
        every row that gives one."""
        page = self.reader()
        self.visit(page)
        self.given(rows(page).count(), "the newest board lists no repository")
        order = page.get_by_role("combobox", name="Order")

        order.select_option(label=ORDER)
        placed = self.ranks(page)
        order.select_option(label="By rank")
        by_rank = self.ranks(page)
        self.assertEqual(list(by_rank.values()), sorted(by_rank.values()))
        self.assertEqual(placed, by_rank)

        order.select_option(label=ORDER)
        self.assertEqual(list(self.ranks(page)), list(placed))
        open_rows(rows(page))
        terms = board(page).get_by_role("term").all_inner_texts()
        given = board(page).get_by_role("definition").all_inner_texts()
        multiples = [value.strip() for term, value in zip(terms, given, strict=True) if term.strip() == "Multiple"]
        self.assertEqual(len(multiples), len(placed))
        read = []
        for name, multiple in zip(placed, multiples, strict=True):
            with self.subTest(name=name):
                written = TIMES.match(multiple)
                self.assertTrue(written or multiple.startswith("None"), multiple)
                read.append(float(written.group(1).replace(",", "")) if written else None)
        figures = [figure for figure in read if figure is not None]
        self.assertEqual(read, figures + [None] * (len(read) - len(figures)))
        self.assertEqual(figures, sorted(figures, reverse=True))


if __name__ == "__main__":
    unittest.main()
