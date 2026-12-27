"""Where a repository's rank on Baseline leads. Sentence 75 of the owner's tests."""

import re
import unittest

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, heading, opened_rows, rows, the_day


class ARankOnBaseline(Scenario):
    def test_on_baseline_a_repositorys_rank_leads_to_the_board_day_shown_with_that_repositorys_row_opened(self):
        """Sentence 75. On Baseline, the rank of the first repository its table lists, and of the last, is a link. It
        leads to the board day Baseline says it shows, where the one opened row has that rank and that repository's
        name, and is in view."""
        page = self.reader()
        self.visit(page)
        page.get_by_role("banner").get_by_role("link", name="Baseline").click()
        expect(heading(page)).to_be_visible()
        listed = rows(page).count()
        self.given(listed, "the newest board lists no repository, so Baseline has no table")
        day = the_day(page.get_by_text("The newest daily board").inner_text())
        baseline = page.url
        for place in sorted({0, listed - 1}):
            with self.subTest(place=place):
                page.goto(baseline)
                line = rows(page).nth(place)
                name = line.get_by_role("rowheader").get_by_role("link").inner_text().strip()
                rank = line.get_by_role("link", name=re.compile(r"^#\d+$"))
                said = rank.inner_text().strip()
                rank.click(timeout=10_000)
                expect(heading(page)).to_have_text(re.compile(rf"\b{day.day} {day.strftime('%b')}"))
                opened = opened_rows(page)
                expect(opened).to_have_count(1)
                expect(opened.get_by_role("cell").first).to_have_text(said.removeprefix("#"))
                expect(opened.get_by_role("rowheader").first.get_by_role("link")).to_have_text(name)
                expect(opened).to_be_in_viewport()


if __name__ == "__main__":
    unittest.main()
