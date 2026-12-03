"""The address of the day after the newest board, before that day's board is out. Sentence 54 of the owner's tests."""

import re
import unittest
from datetime import timedelta

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, heading, the_day


class ABoardDayNotOutYet(Scenario):
    def test_the_day_after_the_newest_board_says_its_board_is_not_out_yet_and_leads_to_the_newest(self):
        """Sentence 54. The reader reads the newest board's day from the root's heading, and opens the address of the
        day after it, as one who guesses or shares the address of a board not yet out does. The site answers that it
        holds no page there, with the status 404, and the page's heading names that day and says it has no board
        yet. Its link to the newest board, found by its words, opens the board of the day the root named."""
        page = self.reader()
        self.visit(page)
        newest = the_day(heading(page).inner_text())
        after = newest + timedelta(days=1)
        answer = self.visit(page, f"/days/{after.isoformat()}/")
        self.assertEqual(answer.status, 404)
        expect(heading(page)).to_have_text(re.compile(r"\bno board\b.*\byet\b", re.IGNORECASE))
        self.assertEqual(the_day(heading(page).inner_text()), after)
        page.get_by_role("main").get_by_role("link", name=re.compile("newest board")).click()
        expect(heading(page)).not_to_have_text(re.compile(r"\byet\b"))
        self.assertEqual(the_day(heading(page).inner_text()), newest)


if __name__ == "__main__":
    unittest.main()
