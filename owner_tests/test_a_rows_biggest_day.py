"""An opened row's biggest day on its line of the last 30 days. Sentence 56 of the owner's tests."""

import re
import unittest

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, heading, open_row, rows_that_open, the_day

LINE = "Its stars over the last 30 days"
"""The caption that names an opened row's line of its stars over the last 30 days."""

OPENED = 5
"""How many of the board's first rows are opened and their lines read."""

LABEL = re.compile(r"(\+[0-9,]+) on ([0-9]{1,2} [A-Z][a-z]{2}), its biggest day")
"""The words beside the line's dot: the most stars the repository gained in a day, and that day."""

THIS_BOARD_DAY = "This board day brought its biggest gain of the 30."
"""What the line says under it when its biggest day is the board day or the day before it, the two the board's
ranking counts."""


class ARowsBiggestDay(Scenario):
    def test_an_opened_rows_30_day_line_names_its_biggest_day_and_says_if_this_board_day_brought_it(self):
        """Sentence 56. Each of the newest board's first five rows is opened, and its line of its stars over the last
        30 days is read, by its caption. Where the line names its biggest day, by the words beside its dot, the
        sentence under the line says that this board day brought it, when that day is the board day, which the
        page's heading names, or the day before it, and otherwise names the same day and the same gain. The label
        gives a day without its year, which is the latest such day up to the board day. At least one of the lines
        has to name a biggest day."""
        page = self.reader()
        self.visit(page)
        board_day = the_day(heading(page).inner_text())
        shown = rows_that_open(page)
        self.given(shown.count(), "the newest board lists no row that opens")
        named = 0
        for at in range(min(OPENED, shown.count())):
            row = shown.nth(at)
            open_row(row)
            line = row.get_by_role("figure", name=LINE, exact=True)
            expect(line).to_be_visible()
            label = line.get_by_text(LABEL)
            if not label.count():
                continue
            with self.subTest(row=at):
                expect(label).to_be_visible()
                gain, day = LABEL.fullmatch(label.inner_text().strip()).groups()
                when = the_day(f"{day} {board_day.year}")
                if when > board_day:
                    when = the_day(f"{day} {board_day.year - 1}")
                if (board_day - when).days <= 1:
                    said = line.get_by_text(THIS_BOARD_DAY, exact=True)
                else:
                    said = line.get_by_text(re.compile(rf"^Its biggest day in the 30 was {day}, {re.escape(gain)}[,:]"))
                expect(said).to_be_visible()
            named += 1
        self.given(named, "no line of the newest board's first rows names a biggest day")


if __name__ == "__main__":
    unittest.main()
