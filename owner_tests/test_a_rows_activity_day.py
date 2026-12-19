"""A day of an opened row's GitHub activity, chosen to read its counts. Sentence 61 of the owner's tests."""

import re
import unittest

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, open_row, rows_that_open

ACTIVITY = "GitHub activity · last 30 days"
"""The title of an opened row's GitHub activity, which names its figure and heads the button that shows it."""

DAYS = "Its activity, day by day"
"""The name of the list in which a screen reader hears each day of the activity, with its counts."""

DAY = re.compile(r"[A-Z][a-z]{2} ([0-9]{1,2}) ([A-Z][a-z]{2}): ")
"""The start of a day's words, as a screen reader hears them: its weekday, its day of the month, and its month."""


def shown_date(words: str, first: bool) -> str:
    """The date a day's box shows, from the day's words: its day of the month, and its month as well on the first day
    and on the 1st of a month (#495)."""
    day, month = DAY.match(words).groups()
    return f"{day} {month}" if first or day == "1" else day


class TheActivityDay(Scenario):
    def test_a_day_of_an_opened_rows_activity_chosen_with_the_pointer_or_an_arrow_key_gives_its_counts_under_the_days(
        self,
    ):
        """Sentence 61. A reader 1440 pixels wide opens the newest board's first row and presses "Show calendar".
        Each day the screen reader's list names shows its date in the activity, by its day of the month, and its
        month as well on the first day and on the 1st. Under the days, a line the screen reader hears as a status
        gives the last day's counts at first, in the words the list gives that day. A day chosen with the pointer
        gives its own, and the arrow keys then move to the day after and to the same weekday a week later, each
        giving its own. The days have no role to find them by, so each is found by the date it shows. The made-up
        boards are formula 2's, whose rows carry no activity, so the sentence reads only a site built from real
        board days: a live one, or the build of site-data/ served with SITE."""
        page = self.reader()
        self.visit(page)
        shown = rows_that_open(page)
        self.given(shown.count(), "the newest board lists no row that opens")
        row = shown.first
        open_row(row)
        activity = row.get_by_role("figure", name=ACTIVITY, exact=True)
        if self.site.boards is not None and not activity.count():
            self.skipTest("the made-up boards are formula 2's, whose rows carry no activity")
        activity.get_by_role("button", name="Show calendar").click()
        said = activity.get_by_role("list", name=DAYS, exact=True).get_by_role("listitem").all_text_contents()
        self.given(said, "the newest board's first row has no count of its activity")
        dates = [shown_date(words, at == 0) for at, words in enumerate(said)]
        for date in dates:
            with self.subTest(date=date):
                expect(activity.get_by_text(date, exact=True)).to_be_visible()
        line = activity.get_by_role("status")
        expect(line).to_have_text(said[-1])
        activity.get_by_text(dates[5], exact=True).click()
        expect(line).to_have_text(said[5])
        page.keyboard.press("ArrowRight")
        expect(line).to_have_text(said[6])
        page.keyboard.press("ArrowDown")
        expect(line).to_have_text(said[13])


if __name__ == "__main__":
    unittest.main()
