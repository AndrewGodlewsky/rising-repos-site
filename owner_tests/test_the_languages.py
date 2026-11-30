"""Languages: each language's count on the newest board, which the board's own filter shows. Sentence 50 of the owner's
tests."""

import unittest

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, heading, number, rows


class TheLanguages(Scenario):
    def test_each_count_languages_gives_for_the_newest_board_is_the_rows_its_filter_shows(self):
        """Sentence 50. Languages, reached from the site's bar, lists languages, each with its count on the newest
        board under the column "Newest board". On the newest board, the Language filter offers each language whose
        count is above 0 and no other of those listed, and choosing one shows as many rows as Languages counts."""
        page = self.reader()
        self.visit(page)
        page.get_by_role("banner").get_by_role("link", name="Languages").click()
        expect(heading(page)).to_have_text("Languages")
        table = page.get_by_role("main").get_by_role("table").first
        headings = [" ".join(words.split()) for words in table.get_by_role("columnheader").all_inner_texts()]
        # The language is each row's header, and no cell, so a cell's place is its heading's less one.
        at = headings.index("Newest board") - 1
        counted = {}
        for row in table.get_by_role("row").all()[1:]:
            cells = row.get_by_role("cell").all_inner_texts()
            counted[row.get_by_role("rowheader").inner_text().strip()] = number(cells[at])
        self.given(counted, "Languages lists no language, since no board of its days gave one")
        self.visit(page)
        languages = page.get_by_role("combobox", name="Language")
        self.given(languages.count(), "the newest board lists no repository, so it offers no Language filter")
        offered = languages.get_by_role("option").all_inner_texts()[1:]
        for language, count in counted.items():
            with self.subTest(language):
                self.assertEqual(language in offered, count > 0)
                if count:
                    languages.select_option(label=language)
                    expect(rows(page)).to_have_count(count)


if __name__ == "__main__":
    unittest.main()
