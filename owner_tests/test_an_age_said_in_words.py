"""A shared address that chooses an age, and the line that names it. Sentence 55 of the owner's tests."""

import re
import unittest

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, names, rows

OFFERED = re.compile(r"^(.+) \((\d+)\)$")
"""An age the menu offers, with its count of the board's repositories: "Under 3 months old (84)"."""

SAID = re.compile(r"^Only repositories ")
"""How the line that names the age chosen begins."""


class AnAgeSaidInWords(Scenario):
    def test_an_address_that_chooses_an_age_names_it_in_words_and_show_any_age_gives_back_every_repository(self):
        """Sentence 55. On the newest board, the reader chooses the first age the Age menu offers, and a second reader
        opens the address that leaves, as one who follows a shared link does. Under the filter, the second reader's
        page names the age in words, with as many repositories as the menu gives it, of all the board lists:
        "Only repositories under 3 months old: 84 of 300." Its button, Show any age, gives back every repository
        of the board, and the line, and the age in the address, are gone."""
        page = self.reader()
        self.visit(page)
        self.given(rows(page).count(), "the newest board lists no repository")
        menu = page.get_by_role("combobox", name="Age", exact=True)
        self.given(menu.count(), "the newest board offers no Age menu, since none of its rows says when it was made")
        everything = len(names(page))
        age = OFFERED.fullmatch(menu.get_by_role("option").all_inner_texts()[1].strip())
        menu.select_option(label=age[0])
        expect(rows(page)).to_have_count(int(age[2]))
        shared = self.reader()
        shared.goto(page.url)
        words = age[1][0].lower() + age[1][1:]
        expect(shared.get_by_text(f"Only repositories {words}: {age[2]} of {everything}.", exact=True)).to_be_visible()
        shared.get_by_role("button", name="Show any age", exact=True).click()
        expect(rows(shared)).to_have_count(everything)
        expect(shared.get_by_text(SAID).filter(visible=True)).to_have_count(0)
        self.assertNotIn("age=", shared.url)


if __name__ == "__main__":
    unittest.main()
