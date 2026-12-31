"""The page that makes a repository's README card, with scripts on. Sentence 85 of the owner's tests."""

import unittest

from playwright.sync_api import Page, expect

from owner_tests.scenario import Scenario, names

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


if __name__ == "__main__":
    unittest.main()
