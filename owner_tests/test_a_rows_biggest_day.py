"""An opened row's biggest day on its candles of the last 30 days. Sentence 56 of the owner's tests."""

import re
import unittest

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, heading, number, open_row, rows_that_open, the_day

CANDLES = "Its stars over the last 30 days"
"""The caption that names an opened row's candles of its stars over the last 30 days."""

OPENED = 5
"""How many of the board's first rows are opened and their candles read."""

WRITTEN = re.compile(r"[+−][0-9]+(\.[0-9])?k?|0")
"""A day's gain as it is written over its candle: in full under 1,000, as +1.3k or +12k above, and 0 for a day that
gained none. A count beside the chart is written with no sign, and a date with letters."""

DAY = re.compile(r"[A-Z][a-z]{2} ([0-9]{1,2} [A-Z][a-z]{2}): [0-9,]+ to [0-9,]+ stars, ([+−]?[0-9,]+)")
"""A day as a reader who points at its candle reads it, and a screen reader hears it: its date, its two counts, and
its gain."""

THIS_BOARD_DAY = "This board day brought its biggest gain of the 30."
"""What the chart says under it when its biggest day is the board day or the day before it, the two the board's
ranking counts."""


def written(gain: int) -> str:
    """A gain as it stands over its candle."""
    sign = "+" if gain > 0 else "−" if gain < 0 else ""
    size = abs(gain)
    if size < 1000:
        return f"{sign}{size}"
    if size < 10000:
        return f"{sign}{size / 1000:.1f}".removesuffix(".0") + "k"
    return f"{sign}{round(size / 1000)}k"


class ARowsBiggestDay(Scenario):
    def test_an_opened_rows_candles_write_each_days_gain_over_it_and_the_biggest_is_the_biggest_days(self):
        """Sentence 56. Each of the newest board's first five rows is opened, and its candles of its stars over the
        last 30 days are read, by their caption. Over each day's candle is written what it gained that day, and the
        biggest of those is the biggest day's gain. Where the chart names its biggest day in the sentence under it,
        that sentence says that this board day brought it, when that day is the board day, which the page's heading
        names, or the day before it, and otherwise names the same day and the same gain. At least one chart has to
        draw a candle (#487)."""
        page = self.reader()
        self.visit(page)
        board_day = the_day(heading(page).inner_text())
        shown = rows_that_open(page)
        self.given(shown.count(), "the newest board lists no row that opens")
        drawn = 0
        for at in range(min(OPENED, shown.count())):
            row = shown.nth(at)
            open_row(row)
            chart = row.get_by_role("figure", name=CANDLES, exact=True)
            expect(chart).to_be_visible()
            days = [DAY.fullmatch(said.strip()) for said in chart.get_by_role("listitem").all_text_contents()]
            if not days:
                continue
            with self.subTest(row=at):
                self.assertTrue(all(days), days)
                gains = [number(day.group(2)) for day in days]
                over = [text for text in chart.locator("svg text").all_text_contents() if WRITTEN.fullmatch(text)]
                self.assertEqual(over, [written(gain) for gain in gains])
                biggest = max(gains)
                when = [day.group(1) for day, gain in zip(days, gains, strict=True) if gain == biggest][-1]
                said = chart.get_by_text(re.compile(r"^(Its biggest day in the 30 was|This board day brought)"))
                if biggest > 0 and said.count():
                    # The day is written without its year, which is the latest such day up to the board day.
                    then = the_day(f"{when} {board_day.year}")
                    if then > board_day:
                        then = the_day(f"{when} {board_day.year - 1}")
                    if (board_day - then).days <= 1:
                        expect(said).to_have_text(THIS_BOARD_DAY)
                    else:
                        gain = f"+{biggest:,}"
                        expect(said).to_have_text(
                            re.compile(rf"^Its biggest day in the 30 was {when}, {re.escape(gain)}")
                        )
            drawn += 1
        self.given(drawn, "no chart of the newest board's first rows draws a candle")


if __name__ == "__main__":
    unittest.main()
