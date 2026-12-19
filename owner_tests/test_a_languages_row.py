"""A language's row on Languages, which a tap opens anywhere in it, and not only on the language's name. Sentence 57 of
the owner's tests."""

import unittest

from playwright.sync_api import expect

from owner_tests.scenario import PHONE, Scenario, number, rows


class ALanguagesRow(Scenario):
    def test_a_tap_on_a_languages_line_opens_the_newest_board_with_that_language_chosen(self):
        """Sentence 57. On Languages, on a phone, a tap on the line of a language the newest board lists, away from
        its name, opens the newest board with that language chosen in its Language filter, showing as many rows as
        Languages counts for it."""
        page = self.reader(width=PHONE)
        self.visit(page, "/languages/")
        table = page.get_by_role("main").get_by_role("table").first
        headings = [" ".join(words.split()) for words in table.get_by_role("columnheader").all_inner_texts()]
        # The language is each row's header, and no cell, so a cell's place is its heading's less one.
        counted = headings.index("Newest board") - 1
        listed = []
        for row in table.get_by_role("row").all()[1:]:
            # On a phone the header holds the leader's link too, under the language's, which comes first.
            language = row.get_by_role("rowheader").get_by_role("link").first
            if language.count():
                # The count is the cell's first figure, and the language's share of the board stands under it (#442).
                figure = row.get_by_role("cell").nth(counted).inner_text().split()[0]
                listed.append((language.inner_text().strip(), number(figure)))
        self.given(listed, "the newest board lists no language that Languages lists")
        for language, count in listed:
            with self.subTest(language):
                self.visit(page, "/languages/")
                table = page.get_by_role("main").get_by_role("table").first
                row = table.get_by_role("row").filter(
                    has=page.get_by_role("rowheader").get_by_role("link", name=language, exact=True)
                )
                line = row.get_by_role("img")
                line.scroll_into_view_if_needed()
                box = line.bounding_box()
                page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                expect(page.get_by_role("combobox", name="Language")).to_have_value(language)
                expect(rows(page)).to_have_count(count)


if __name__ == "__main__":
    unittest.main()
