"""Languages, sorted by a column, and each of its languages shown or found by its name. Sentences 72 and 73 of the
owner's tests."""

import re
import unittest

from playwright.sync_api import Locator, Page, expect

from owner_tests.scenario import Scenario, number


class SortingTheLanguages(Scenario):
    def languages(self, page: Page) -> Locator:
        """The rows of Languages' table that are shown, in the order shown, but the row of headings."""
        return (
            page.get_by_role("main")
            .get_by_role("table")
            .first.get_by_role("row")
            .filter(has=page.get_by_role("rowheader"))
        )

    def test_sorted_by_the_newest_board_the_languages_go_from_the_largest_count_to_the_smallest(self):
        """Sentence 72. On Languages, pressing "Newest board" over the counts sorts the languages from the largest
        count on the newest board to the smallest, and pressing it again from the smallest to the largest."""
        page = self.reader()
        self.visit(page, "/languages/")
        table = page.get_by_role("main").get_by_role("table").first
        headings = [" ".join(words.split()) for words in table.get_by_role("columnheader").all_inner_texts()]
        self.given(self.languages(page).count() > 1, "Languages lists fewer than two languages, and offers no sort")
        # The language is each row's header, and no cell, so a cell's place is its heading's less one.
        at = headings.index("Newest board") - 1
        for largest_first in (True, False):
            table.get_by_role("columnheader").get_by_role("button", name="Newest board", exact=True).click()
            # The count is the cell's first figure, and the language's share of the board stands under it (#442).
            counts = [
                number(row.get_by_role("cell").nth(at).inner_text().split()[0]) for row in self.languages(page).all()
            ]
            self.assertEqual(counts, sorted(counts, reverse=largest_first))

    def test_every_language_can_be_shown_and_one_past_the_tenth_found_by_its_name(self):
        """Sentence 73. Languages shows ten languages, and "Show all", which gives their number, shows as many as it
        says. With the ten shown again, the last of them all, found by its name in the filter, shows among the
        languages whose names hold it, and no other shows."""
        if self.site.boards is not None:
            self.skipTest("the made-up boards name ten languages or fewer, so Languages shows them all at once")
        page = self.reader()
        self.visit(page, "/languages/")
        more = page.get_by_role("button", name=re.compile(r"^Show all \d+$"))
        self.given(more.count(), "the boards of the last 30 days name ten languages or fewer")
        expect(self.languages(page)).to_have_count(10)
        more.click()
        expect(self.languages(page)).to_have_count(number(more.inner_text()))
        # A language the newest board does not list is no link, so its name is the first line of its row's header,
        # without the place that stands beside it.
        words = self.languages(page).last.get_by_role("rowheader").inner_text().strip().splitlines()[0]
        name = re.sub(r"\s+\d+(st|nd|rd|th)\b.*$", "", words)
        # Pressed again, "Show all" leaves the ten, so that the filter has to look past the rows that show.
        more.click()
        expect(self.languages(page)).to_have_count(10)
        page.get_by_role("searchbox", name="Filter languages by name").fill(name)
        expect(self.languages(page).last.get_by_role("rowheader")).to_contain_text(name)
        found = self.languages(page).get_by_role("rowheader").all_inner_texts()
        self.assertTrue(found)
        for language in found:
            self.assertIn(name.lower(), language.lower())


if __name__ == "__main__":
    unittest.main()
