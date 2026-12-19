"""The Language menu's choice of the repositories that GitHub named no language for. Sentence 62 of the owner's
tests."""

import unittest

from playwright.sync_api import expect

from owner_tests.scenario import COUNTED, Scenario, board, column, names, open_rows, rows

NOT_GIVEN = "Not given"
"""What an opened row gives for its language when GitHub named none."""

NO_LANGUAGE = "No language"
"""What a row's language cell says when GitHub named none."""


class NoLanguageNamed(Scenario):
    def test_choosing_no_language_named_shows_only_the_repositories_with_no_language_as_many_as_it_says(self):
        """Sentence 62. On the newest board, when it lists repositories that GitHub named no language for, the
        Language menu offers "No language named" last, with its count. Chosen, it leaves only those repositories, as
        many as it says, and each gives no language once opened."""
        page = self.reader()
        self.visit(page)
        self.given(rows(page).count(), "the newest board lists no repository")
        # The scenario starts from the board's own rows, and not from the menu, so that a menu that has lost the
        # choice fails and is not skipped.
        unnamed = column(page, "Language").count(NO_LANGUAGE)
        self.given(unnamed, "every repository on the newest board gives a language")
        languages = page.get_by_role("combobox", name="Language")
        last = languages.get_by_role("option").last
        counted = COUNTED.fullmatch(last.inner_text().strip())
        self.assertIsNotNone(counted, last.inner_text())
        self.assertEqual((counted["name"], int(counted["count"])), ("No language named", unnamed))
        chosen = last.get_attribute("value")
        languages.select_option(value=chosen)
        expect(languages).to_have_value(chosen)
        left = len(names(page))
        self.assertEqual(left, unnamed)
        open_rows(rows(page))
        # The facts of every row shown, in one reading: a row the filter hides gives none.
        terms = board(page).get_by_role("term").all_inner_texts()
        given = board(page).get_by_role("definition").all_inner_texts()
        read = [value for term, value in zip(terms, given, strict=True) if term == "Language"]
        self.assertEqual(read, [NOT_GIVEN] * left)


if __name__ == "__main__":
    unittest.main()
