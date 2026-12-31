"""The Ownership menu: the newest board narrowed to what organisations own, or to what individuals do. Sentence 71 of
the owner's tests."""

import re
import unittest

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, board, facts, names, open_row, open_rows, rows

SAID = re.compile(r"^Only repositories (owned by .+): (\d+) of (\d+)\.$")
"""The line under the filter that says the owner chosen: "Only repositories owned by an individual: 224 of 353."."""

OWNERS = (
    ("Organisations", "owned by an organisation", "An organisation"),
    ("Individuals", "owned by an individual", "An individual"),
)
"""Each choice of the menu, how the line says it, and what an opened row gives as its Owner."""


class TheOwnerMenu(Scenario):
    def test_choosing_an_owner_shows_only_the_repositories_whose_opened_rows_say_that_owner(self):
        """Sentence 71. On the newest board, choosing Organisations in the Ownership menu beside All and New leaves
        only repositories whose opened rows say an organisation owns them, and choosing Individuals only those whose
        rows say an individual does. Each time a line under the filter says the choice in words, with as many
        repositories as are left, of all the board lists. Show all repositories gives back every one. The made-up
        boards are from before a file said who owns a repository, and offer no such menu, so the sentence reads only a
        site built from real board days, a live one or the build of site-data/ served with SITE, and is skipped on
        them."""
        if self.site.boards is not None:
            self.skipTest("the made-up boards are from before a file said who owns a repository")
        page = self.reader()
        self.visit(page)
        self.given(rows(page).count(), "the newest board lists no repository")
        # The scenario starts from what a row says, and not from the menu, so that a board that has lost its menu
        # fails and is not skipped.
        open_row(rows(page).first)
        self.given("Owner" in facts(rows(page).first), "the newest board does not say who owns its first repository")
        for choice, words, owner in OWNERS:
            with self.subTest(choice):
                # Each from the board as it opens, so that a row opened for one choice is not closed for the next.
                self.visit(page)
                everything = len(names(page))
                page.get_by_role("combobox", name="Ownership", exact=True).select_option(label=choice)
                left = names(page)
                total = int(page.get_by_role("button", name=re.compile(r"^All\s*\d+$")).inner_text().split()[-1])
                self.assertEqual(len(left), total)
                line = SAID.fullmatch(page.get_by_text(SAID).filter(visible=True).inner_text().strip())
                self.assertEqual((line[1], int(line[2]), int(line[3])), (words, len(left), everything))
                if left:
                    open_rows(rows(page))
                    # The facts of every row shown, in one reading: a row the filter hides gives none.
                    terms = board(page).get_by_role("term").all_inner_texts()
                    given = board(page).get_by_role("definition").all_inner_texts()
                    said = [value for term, value in zip(terms, given, strict=True) if term == "Owner"]
                    self.assertEqual(said, [owner] * len(left))
                page.get_by_role("button", name="Show all repositories", exact=True).click()
                expect(rows(page)).to_have_count(everything)
                expect(page.get_by_text(SAID).filter(visible=True)).to_have_count(0)


if __name__ == "__main__":
    unittest.main()
