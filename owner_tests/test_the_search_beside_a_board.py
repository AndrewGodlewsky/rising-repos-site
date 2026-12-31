"""The search of a board, and the repositories listed beside it. Sentence 88 of the owner's tests."""

import re
import unittest

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, names, rows

LISTS = re.compile(r"^(Climbing steadily|Just launched) \d+")
"""The buttons of the day bar that open the lists beside a board, each with how many it lists."""

BESIDE = "Also featured on this day"
"""The part of the page that shows what a search found in those lists."""


class TheSearchBesideABoard(Scenario):
    def test_a_search_finds_a_repository_listed_beside_the_board_names_its_list_and_leaves_the_boards_count_alone(self):
        """Sentence 88. The reader opens each list the newest board's day bar offers, reads its first repository's
        name, and searches the board for that name. It shows under "Also featured on this day", as a link to the same
        address on GitHub, with the name of its list. It is not among the board's rows, and All still counts those
        rows alone. With the search cleared, that part is gone and every row is back. The made-up boards are from
        before a board day had such lists, so the sentence reads only a site built from real board days, a live one or
        the build of site-data/ served with SITE, and is skipped on them, as it is on a day with nothing listed."""
        if self.site.boards is not None:
            self.skipTest("the made-up boards are from before a board day had lists beside its board")
        page = self.reader()
        self.visit(page)
        buttons = page.get_by_role("button", name=LISTS)
        self.given(buttons.count(), "the newest board has nothing listed beside it")
        self.given(rows(page).count(), "the newest board lists no repository")
        everything = len(names(page))
        for button in buttons.all():
            title = LISTS.match(" ".join(button.inner_text().split()))[1]
            with self.subTest(title):
                button.click()
                listed = page.get_by_role("region", name=title).get_by_role("link").filter(has_text="/").first
                name, address = listed.inner_text().strip(), listed.get_attribute("href")
                page.keyboard.press("Escape")

                box = page.get_by_role("searchbox")
                box.fill(name)
                part = page.get_by_role("region", name=BESIDE, exact=True)
                found = part.get_by_role("listitem").filter(has=page.get_by_role("link", name=name, exact=True))
                expect(found).to_have_count(1)
                expect(found.get_by_role("link")).to_have_attribute("href", address)
                expect(found.get_by_text(title, exact=True)).to_be_visible()
                ranked = names(page)
                self.assertNotIn(name, ranked)
                counted = page.get_by_role("button", name=re.compile(r"^All\s*\d+$")).inner_text().split()[-1]
                self.assertEqual(int(counted), len(ranked))

                box.fill("")
                expect(part).to_have_count(0)
                expect(rows(page)).to_have_count(everything)


if __name__ == "__main__":
    unittest.main()
