"""Languages: each language's count on the newest board, which the board's own filter shows, and where a language and
the repository that leads it lead. Sentences 50 and 51 of the owner's tests."""

import unittest

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, boards_it_was_on, heading, names, number, offered_languages, rows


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
            # The count is the cell's first figure, and the language's share of the board stands under it (#442).
            counted[row.get_by_role("rowheader").inner_text().strip()] = number(cells[at].split()[0])
        self.given(counted, "Languages lists no language, since no board of its days gave one")
        self.visit(page)
        languages = page.get_by_role("combobox", name="Language")
        self.given(languages.count(), "the newest board lists no repository, so it offers no Language filter")
        # A language is chosen by its option's value, which is its bare name, and the option's words give that name
        # and then its count of the whole board, which is the count Languages gives (#457).
        offered = {language: (name, given) for language, name, given in offered_languages(languages)}
        for language, count in counted.items():
            with self.subTest(language):
                self.assertEqual(language in offered, count > 0)
                if count:
                    self.assertEqual(offered[language], (language, count))
                    languages.select_option(value=language)
                    expect(rows(page)).to_have_count(count)

    def test_following_a_language_or_the_repository_leading_it_opens_the_newest_board_on_it(self):
        """Sentence 51. On Languages, the name of each language the newest board lists leads to the newest board
        with that language chosen in its Language filter, showing as many rows as Languages counts for it. The
        repository Languages names for it under "Leading on the newest board" leads to the same board, with that
        repository's row first among those shown, and opened."""
        page = self.reader()
        self.visit(page, "/languages/")
        table = page.get_by_role("main").get_by_role("table").first
        headings = [" ".join(words.split()) for words in table.get_by_role("columnheader").all_inner_texts()]
        # The language is each row's header, and no cell, so a cell's place is its heading's less one.
        counted, leading = headings.index("Newest board") - 1, headings.index("Leading on the newest board") - 1
        led = []
        for row in table.get_by_role("row").all()[1:]:
            language = row.get_by_role("rowheader").get_by_role("link")
            if language.count():
                cells = row.get_by_role("cell")
                leader = cells.nth(leading).get_by_role("link").inner_text().strip()
                # The count is the cell's first figure, and the language's share of the board stands under it (#442).
                figure = cells.nth(counted).inner_text().split()[0]
                led.append((language.inner_text().strip(), number(figure), leader))
        self.given(led, "the newest board lists no language that Languages lists")
        for language, count, leader in led:
            with self.subTest(language):
                for link in (language, leader):
                    self.visit(page, "/languages/")
                    table = page.get_by_role("main").get_by_role("table").first
                    table.get_by_role("link", name=link, exact=True).first.click()
                    expect(page.get_by_role("combobox", name="Language")).to_have_value(language)
                    expect(rows(page)).to_have_count(count)
                # The leader is written "#<rank> <owner/name>", and its row is headed by the name alone.
                name = leader.split(" ", 1)[1]
                self.assertEqual(names(page)[0], name)
                expect(boards_it_was_on(rows(page).first)).to_be_visible()


if __name__ == "__main__":
    unittest.main()
