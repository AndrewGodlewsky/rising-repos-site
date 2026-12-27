"""The Markdown an owner puts in a README, and the card its readers see. Sentence 82 of the owner's tests."""

import re
import unittest
from urllib.parse import SplitResult, parse_qs, urlsplit

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, heading

WIDTH = 272
BLANK = f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="96"/>'
"""What each request for a card is answered with here, so that the scenario asks nothing of the service that draws
them, and reads only which card a reader's browser asks for."""


class TheReadmeCardsMarkdown(Scenario):
    def card_shown(self, markdown: str, dark: bool) -> SplitResult:
        """The address of the one card that `markdown` shows a reader in the dark theme or the light, inside its one
        link. The Markdown is HTML on one line, which a README shows as it stands."""
        page = self.reader(dark=dark)
        asked = []

        def answer(route):
            asked.append(route.request.url)
            route.fulfill(content_type="image/svg+xml", body=BLANK)

        page.route("**/*", answer)
        page.set_content(markdown)
        card = page.get_by_role("link").get_by_role("img", name="Ranked on Rising Repos")
        expect(card).to_have_js_property("naturalWidth", WIDTH)
        expect(page.get_by_role("img")).to_have_count(1)
        expect(page.get_by_role("link")).to_have_count(1)
        (address,) = asked
        return urlsplit(address)

    def test_with_scripts_off_the_markdown_given_shows_a_dark_reader_the_dark_card_and_any_other_the_light_one(self):
        """Sentence 82. With scripts off, the README card page, reached from How it works, gives Markdown to put in a
        README. A reader in the dark theme is shown the dark card, and one in the light theme the same card without
        the dark, and either way it is the only picture, inside the only link."""
        page = self.reader(scripts=False)
        self.visit(page, "/how-it-works/")
        page.get_by_role("link", name="Get a README card").click()
        expect(heading(page)).to_have_text("Get a README card")
        markdown = page.get_by_text(re.compile(r"^\s*<a href=")).inner_text()
        dark, light = self.card_shown(markdown, dark=True), self.card_shown(markdown, dark=False)
        self.assertEqual((dark.netloc, dark.path), (light.netloc, light.path))
        self.assertNotIn("theme", parse_qs(light.query))
        self.assertEqual(parse_qs(dark.query), {**parse_qs(light.query), "theme": ["dark"]})


if __name__ == "__main__":
    unittest.main()
