"""The repositories on a board for the first time in a month, on that month's page. Sentence 69 of the owner's tests."""

import re
import unittest

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, heading, number, opened_rows

OPENING = re.compile(r"([\d,]+) of them reached a board for the first time that month")
"""The month's count of new repositories, as its page's opening gives it."""


class TheNewOfAMonth(Scenario):
    def test_a_months_new_are_as_many_as_its_opening_says_and_a_best_rank_opens_its_row(self):
        """Sentence 69. History, reached from the site's bar, links the newest month that is over to its page. There
        the part headed "New in" and the month gives the count of new repositories that the page's opening gives,
        and lists no more than that. Its first repository's best rank says a rank and a day, as "#1 on 31 October",
        and following it leads to that day's board, on which one row is opened: the row of that rank, in view."""
        page = self.reader()
        self.visit(page)
        page.get_by_role("banner").get_by_role("link", name="History").click()
        months = page.get_by_role("main").get_by_role("link", name=re.compile(r"^On the most boards in "))
        self.given(months.count(), "no month is over, so History links no month's page")
        months.first.click()
        counted = OPENING.search(page.get_by_role("main").inner_text())
        self.given(counted, "no repository was new in the newest month that is over")
        new = page.get_by_role("main").get_by_role("region", name=re.compile(r"^New in [A-Z][a-z]+: "))
        said = new.get_by_role("heading").inner_text()
        self.assertEqual(number(re.search(r"the ([\d,]+) that", said)[1]), number(counted[1]))
        ranks = new.get_by_role("link", name=re.compile(r"^#\d+ on \d{1,2} [A-Z][a-z]+$"))
        self.assertTrue(1 <= ranks.count() <= number(counted[1]), ranks.count())
        rank, day, month = re.fullmatch(
            r"#(\d+) on (\d{1,2}) ([A-Z][a-z]+)", " ".join(ranks.first.inner_text().split())
        ).groups()
        ranks.first.click()
        expect(heading(page)).to_have_text(re.compile(rf"\b{day} {month[:3]}"))
        opened = opened_rows(page)
        expect(opened).to_have_count(1)
        expect(opened.get_by_role("cell").first).to_have_text(rank)
        expect(opened).to_be_in_viewport()


if __name__ == "__main__":
    unittest.main()
