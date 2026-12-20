"""The order "Most forks gained": a board's rows from the most forks gained over their recent days to the fewest, each
saying its forks under its line of stars. Sentence 63 of the owner's tests."""

import re
import unittest

from playwright.sync_api import expect

from owner_tests.scenario import (
    Scenario,
    board,
    column,
    facts,
    names,
    number,
    open_row,
    open_rows,
    rows,
    rows_that_open,
)

ORDER = "Most forks gained"
"""The words of the order in the board's Order menu."""

ALL = re.compile(r"^All \d")
"""The name of the button that shows every row of the board, which ends in how many rows the board has."""

LINE = "Last 30 days"
"""The heading of the column that holds each row's line of stars, and the caption under it."""

FORKS = re.compile(r"\+([0-9,]+) forks? in ([0-9]+) days?$")
"""The forks a row says it gained under its line of stars, "+976 forks in 2 days" or "+1 fork in 3 days", which end
what the column says of it."""

GAINED = re.compile(r"^([0-9,]+) in ([0-9]+) days?$")
"""The forks an opened row gives among its facts, as "Forks gained": "976 in 2 days"."""


class TheMostForksOrder(Scenario):
    def ranks(self, page) -> dict[str, int]:
        """The rank each row shown gives, by its name, once every row of the board is shown."""
        expect(rows(page)).to_have_count(number(page.get_by_role("button", name=ALL).inner_text()))
        return dict(zip(names(page), [number(place) for place in column(page, "Rank")], strict=True))

    def test_with_most_forks_gained_chosen_the_rows_go_from_most_forks_to_fewest_each_saying_its_forks_under_its_stars(
        self,
    ):
        """Sentence 63. The reader chooses "Most forks gained" in the newest board's Order menu: each row gives the
        rank it gives by rank, and says under its line of stars the forks it gained and in how many days, "+976
        forks in 2 days". The reader opens every row and reads its "Forks gained" among its facts, "976 in 2 days":
        each row's caption gives the same forks and days, and the forks go from the most to the fewest. On the board
        afresh, the reader chooses the order and then "By rank": no row says forks under its line. The made-up
        boards are formula 2's, whose rows carry no forks and whose menu offers no such order, so the sentence reads
        only a site built from real board days, a live one or the build of site-data/ served with SITE, and is
        skipped on them. On a real site the reader first opens the newest board's first row: when it gives no "Forks
        gained", the board gives no forks, and the sentence is skipped; when it does, the menu has to offer the
        order."""
        if self.site.boards is not None:
            self.skipTest("the made-up boards are formula 2's, whose rows carry no forks")
        page = self.reader()
        self.visit(page)
        self.given(rows(page).count(), "the newest board lists no repository")
        # The board gives forks when its first row, opened, gives "Forks gained", and such a board offers the order.
        open_row(rows_that_open(page).first)
        told = [term.strip() for term in facts(rows_that_open(page).first)]
        self.given("Forks gained" in told, "the newest board gives no row's forks")
        self.visit(page)
        order = page.get_by_role("combobox", name="Order")
        self.assertIn(ORDER, order.get_by_role("option").all_inner_texts())
        by_rank = self.ranks(page)

        order.select_option(label=ORDER)
        placed = self.ranks(page)
        self.assertEqual(placed, by_rank)
        said = [FORKS.search(words) for words in column(page, LINE)]
        self.assertTrue(all(said), column(page, LINE))
        captions = [(number(found.group(1)), int(found.group(2))) for found in said]

        open_rows(rows(page))
        terms = board(page).get_by_role("term").all_inner_texts()
        given = board(page).get_by_role("definition").all_inner_texts()
        gained = [
            GAINED.match(value.strip())
            for term, value in zip(terms, given, strict=True)
            if term.strip() == "Forks gained"
        ]
        self.assertEqual(len(gained), len(placed))
        self.assertTrue(all(gained), gained)
        opened = [(number(found.group(1)), int(found.group(2))) for found in gained]
        self.assertEqual(captions, opened)
        forks = [count for count, _ in opened]
        self.assertEqual(forks, sorted(forks, reverse=True))

        # Afresh, since an opened row holds a table of its own, and its name is in the address.
        self.visit(page)
        order.select_option(label=ORDER)
        order.select_option(label="By rank")
        self.assertEqual(self.ranks(page), by_rank)
        self.assertEqual([words for words in column(page, LINE) if "fork" in words], [])


if __name__ == "__main__":
    unittest.main()
