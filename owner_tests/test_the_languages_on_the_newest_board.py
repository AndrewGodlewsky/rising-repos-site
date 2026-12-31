"""Languages, with only the languages that have a repository on the newest board shown. Sentence 84 of the owner's
tests."""

import re
import unittest

from playwright.sync_api import Locator, Page, expect

from owner_tests.scenario import Scenario, number


class TheLanguagesOnTheNewestBoard(Scenario):
    def counts(self, page: Page) -> tuple[Locator, list[int]]:
        """The rows of Languages' table that are shown, but the row of headings, and the count each gives for the
        newest board."""
        table = page.get_by_role("main").get_by_role("table").first
        shown = table.get_by_role("row").filter(has=page.get_by_role("rowheader"))
        headings = [" ".join(words.split()) for words in table.get_by_role("columnheader").all_inner_texts()]
        # The language is each row's header, and no cell, so a cell's place is its heading's less one.
        at = headings.index("Newest board") - 1
        # The count is the cell's first figure, and the language's share of the board stands under it (#442).
        return shown, [number(row.get_by_role("cell").nth(at).inner_text().split()[0]) for row in shown.all()]

    def test_on_the_newest_board_leaves_the_languages_with_a_count_there_and_pressed_again_brings_the_rest_back(self):
        """Sentence 84. On Languages, with every language shown, "On the newest board" leaves as many as have a
        count above 0 on the newest board, each with such a count, and the page says how many of how many it shows.
        Pressed again, it brings back every language."""
        if self.site.boards is not None:
            self.skipTest("the made-up boards name ten languages or fewer, so Languages offers no such choice")
        page = self.reader()
        self.visit(page, "/languages/")
        more = page.get_by_role("button", name=re.compile(r"^Show all \d+$"))
        self.given(more.count(), "the boards of the last 30 days name ten languages or fewer")
        more.click()
        shown, before = self.counts(page)
        there = sum(count > 0 for count in before)
        self.given(0 < there < len(before), "every language Languages lists is on the newest board, or none is")
        newest = page.get_by_role("button", name="On the newest board", exact=True)
        newest.click()
        expect(shown).to_have_count(there)
        self.assertGreater(min(self.counts(page)[1]), 0)
        expect(page.get_by_text(f"Showing {there} of {len(before)}, on the newest board")).to_be_visible()
        newest.click()
        expect(shown).to_have_count(len(before))


if __name__ == "__main__":
    unittest.main()
