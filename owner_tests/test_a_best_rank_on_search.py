"""Where a repository's best rank on Search leads. Sentence 70 of the owner's tests."""

import re
from urllib.parse import urlsplit

from playwright.sync_api import expect

from owner_tests.scenario import PHONE, Scenario, address_of, day_bar, names, opened_rows, rows


class TheBestRankOnSearch(Scenario):
    def test_a_best_rank_on_search_leads_to_its_board_day_with_that_repositorys_row_opened(self):
        """Sentence 70. On a phone, Search finds the last repository of the board before the newest, whose rank
        there is its best. The query service is stood in for, since the made-up site has none. Following the number
        leads to that board day, on which one row is opened, that repository's, and brought into view."""
        page = self.reader(width=PHONE)
        self.visit(page)
        before = day_bar(page).get_by_role("link", name=re.compile("^The board before"))
        self.given(before.count(), "the newest board is the first, so no board is before it")
        earlier = urlsplit(address_of(before)).path
        self.visit(page, earlier)
        self.given(names(page), "a repository on the board before the newest")
        name = names(page)[-1]
        rank = int(rows(page).last.get_by_role("cell").first.inner_text())
        day = earlier.strip("/").rpartition("/")[2]
        found = {"repository": name, "github_id": 1, "best_rank": rank, "first_best_day": day}
        answer = {"results": [found], "total": 1, "page_size": 20}
        page.route("**/api/discover*", lambda route: route.fulfill(json=answer))
        self.visit(page, "/search/")
        box = page.get_by_role("searchbox")
        box.fill("tables")
        box.press("Enter")
        page.get_by_role("link", name=re.compile(rf"^#{rank} on \d")).click()
        expect(page).to_have_url(re.compile(rf"{re.escape(earlier)}(\?.*)?$"))
        opened = opened_rows(page)
        expect(opened).to_have_count(1)
        expect(opened.get_by_role("cell").first).to_have_text(str(rank))
        expect(opened).to_be_in_viewport()
