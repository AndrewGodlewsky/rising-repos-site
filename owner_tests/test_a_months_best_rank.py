"""A month's page, and where a repository's best rank there leads. Sentence 52 of the owner's tests."""

import re
import unittest

from playwright.sync_api import expect

from owner_tests.scenario import REASON, Scenario, heading, rows, the_day

BEST = re.compile(r"#(\d+) on (\d{1,2} [A-Z][a-z]+ \d{4})")
"""A best rank as a reader and a screen reader take it in: "#31 on 20 October 2026"."""


class TheBestRank(Scenario):
    def test_a_months_best_rank_leads_to_its_board_day_with_that_repositorys_row_opened(self):
        """Sentence 52. History, reached from the site's bar, links the newest month that is over to its page. On
        it, each repository of the first table gives its best rank on the month's boards and the board day it had
        it, as "#31 on 20 October 2026". Following it leads to that board day's board, on which one row is opened:
        the row ranked as the link said, brought into view. The row is found by its rank and not by its name, since
        a repository renamed later in the month is listed on that board day by the name it had then."""
        page = self.reader()
        self.visit(page)
        page.get_by_role("banner").get_by_role("link", name="History").click()
        months = page.get_by_role("main").get_by_role("link", name=re.compile(r"^On the most boards in "))
        self.given(months.count(), "no month is over, so History links no month's page")
        months.first.click()
        month = page.url
        table = page.get_by_role("main").get_by_role("table").first
        # The best rank is the second of a row's cells, after its count of boards. The name is the row's header.
        headings = [" ".join(words.split()) for words in table.get_by_role("columnheader").all_inner_texts()]
        at = headings.index("Best rank") - 1
        best = [row.get_by_role("cell").nth(at).inner_text() for row in rows(page).all()]
        self.given(best, "the month's page lists no repository")
        for place, said in enumerate(best):
            with self.subTest(said):
                rank, day = BEST.fullmatch(" ".join(said.split())).groups()
                page.goto(month)
                rows(page).nth(place).get_by_role("cell").nth(at).get_by_role("link").click()
                expect(heading(page)).to_have_text(re.compile(rf"\b{the_day(day).day} {day.split()[1][:3]}"))
                opened = rows(page).filter(has=page.get_by_text(REASON).filter(visible=True))
                expect(opened).to_have_count(1)
                expect(opened.get_by_role("cell").first).to_have_text(rank)
                expect(opened).to_be_in_viewport()


if __name__ == "__main__":
    unittest.main()
