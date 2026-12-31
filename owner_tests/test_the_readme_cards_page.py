"""The page that makes a repository's README card, with scripts on. Sentences 85 to 87 of the owner's tests."""

import unittest

from playwright.sync_api import Page, expect

from owner_tests.scenario import Scenario, address_of, names, open_row, rows_that_open

CARD = '<svg xmlns="http://www.w3.org/2000/svg" width="272" height="96"><title>A card</title></svg>'
"""What each request for a card is answered with here, so that a scenario asks nothing of the service that draws
them."""


class TheReadmeCardsPage(Scenario):
    def reader_with_cards(self) -> Page:
        """A reader whose requests for a card are answered here."""
        page = self.reader()
        page.route("**/api/badge/**", lambda route: route.fulfill(content_type="image/svg+xml", body=CARD))
        return page

    def test_the_address_a_repository_is_cloned_from_gives_the_markdown_for_its_card(self):
        """Sentence 85. The address GitHub's Clone button gives for a repository gives the Markdown for its README card:
        the card's address holds the repository's name and no more of the address. The repository is the one of the
        newest board with the shortest name, since a name can be too long for a card once `.git` is counted in it."""
        page = self.reader_with_cards()
        self.visit(page)
        listed = names(page)
        self.given(listed, "a repository on the newest board")
        name = min(listed, key=len)
        self.visit(page, "/readme-card/")
        page.get_by_label("GitHub repository").fill(f"https://github.com/{name}.git")
        page.get_by_role("button", name="Preview cards").click()
        markdown = page.get_by_label("Paste this Markdown into your README")
        expect(markdown).to_be_visible()
        self.assertIn(f"/api/badge/{name}?", markdown.input_value())

    def test_the_design_and_rank_chosen_on_a_board_are_those_the_readme_cards_page_opens_with(self):
        """Sentence 86. In the newest board's first row a reader chooses the next design of its README card and
        leaves its rank off. The link to the README card's page then shows another reader that design chosen, with
        Hide rank, and the Markdown for both."""
        page = self.reader_with_cards()
        self.visit(page)
        listed = names(page)
        self.given(listed, "a repository on the newest board")
        row = rows_that_open(page).first
        open_row(row)
        row.get_by_role("button", name="Next design").click()
        row.get_by_label("Show rank").uncheck()
        other = self.reader_with_cards()
        self.visit(other, address_of(row.get_by_role("link", name="Full chooser")).removeprefix(self.site.address))
        markdown = other.get_by_label("Paste this Markdown into your README")
        expect(markdown).to_be_visible()
        expect(other.get_by_role("group", name="Choose a design").get_by_role("radio").nth(1)).to_be_checked()
        expect(other.get_by_label("Hide rank")).to_be_checked()
        design = other.get_by_role("group", name="Choose a design").get_by_role("radio", checked=True).input_value()
        self.assertIn(f"?style={design}&rank=hide", markdown.input_value())

    def test_a_reload_of_the_readme_cards_page_gives_the_repository_design_and_rank_chosen(self):
        """Sentence 87. A reader gives the README card's page the newest board's first repository, chooses the last
        design, and hides the rank. After a reload the page has all three, and the Markdown it had."""
        page = self.reader_with_cards()
        self.visit(page)
        listed = names(page)
        self.given(listed, "a repository on the newest board")
        self.visit(page, "/readme-card/")
        page.get_by_label("GitHub repository").fill(listed[0])
        page.get_by_label("Hide rank").check()
        page.get_by_role("button", name="Preview cards").click()
        design = page.get_by_role("group", name="Choose a design").get_by_role("radio").last
        design.check()
        markdown = page.get_by_label("Paste this Markdown into your README")
        given = markdown.input_value()
        page.reload()
        expect(markdown).to_have_value(given)
        expect(page.get_by_label("GitHub repository")).to_have_value(listed[0])
        expect(design).to_be_checked()
        expect(page.get_by_label("Hide rank")).to_be_checked()


if __name__ == "__main__":
    unittest.main()
