"""A board day an opened row was on, and where it leads. Sentence 59 of the owner's tests."""

import re
import unittest

from playwright.sync_api import expect

from owner_tests.scenario import REASON, Scenario, boards_it_was_on, heading, open_row, rows_that_open, the_day


class TheBoardDay(Scenario):
    def test_a_board_day_in_an_opened_rows_table_leads_to_that_board_with_the_repositorys_row_opened_and_in_view(self):
        """Sentence 59. A reader 1440 pixels wide opens the newest board's rows in turn, until one's table of the
        boards it was on lists a board day before this one: its first board day is this board's, and the next is
        the latest before it. Following that board day's date leads to that board day's board, on which one row is
        opened: the row ranked as the table said, brought into view. The row is found by its rank and not by its
        name, since a repository renamed since is listed on that board by the name it had then."""
        page = self.reader()
        self.visit(page)
        shown = rows_that_open(page)
        earlier = None
        for at in range(shown.count()):
            row = shown.nth(at)
            open_row(row)
            expect(boards_it_was_on(row)).to_be_visible()
            days = boards_it_was_on(row).get_by_role("row")
            if days.count() > 2:
                earlier = days.nth(2)
                break
        self.given(earlier, "no row of the newest board was on an earlier board")
        day = earlier.get_by_role("rowheader").inner_text().strip()
        rank = earlier.get_by_role("cell").first.inner_text().strip()
        earlier.get_by_role("rowheader").get_by_role("link").click()
        expect(heading(page)).to_have_text(re.compile(rf"\b{the_day(day).day} {day.split()[1][:3]}"))
        opened = rows_that_open(page).filter(has=page.get_by_text(REASON).filter(visible=True))
        expect(opened).to_have_count(1)
        expect(opened.get_by_role("cell").first).to_have_text(rank)
        expect(opened).to_be_in_viewport()


if __name__ == "__main__":
    unittest.main()
