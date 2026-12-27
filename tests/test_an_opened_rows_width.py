"""How wide an opened row is, on a phone and from 768 px up (#501).

Below 768 px a row is stacked, with its name beside the rank and its other lines under the name. What a row opens on
used to keep that indent too, under the rank's column for its whole length, which left a phone's opened row 310 px of
a 390 px screen. So below 768 px the part it opens on takes the row's whole width, with 12 px of room inside it at
each side, while the row's own lines keep their indent and its chevron stays under the rank. From 768 px up the part
starts under the description, as before.

Where a part sits on a screen is something only a browser can say, so these open the newest board of the example in
the Chrome the machine already has, through Playwright, as tests/test_opened_row.py does, with the clock set to the
board's publish time. The board's first row is handed a made-up `act`, as tests/test_activity_calendar.py hands it,
so that its opened row draws an activity calendar to measure.
"""

import unittest

from helpers import BuildTest

from sitework.layout import chrome, published, served

PHONES = (320, 390, 767)
"""The narrowest phone a page is held to, the phone of P15, and the widest screen that lays a row out as a phone."""

WIDE = (768, 1440)
"""The narrowest screen that lays a row out in columns, and the desktop of P15."""

HISTORY = "**/history.json"

BUSY = [[0, 1, 2, 3, 4] * 6, [0, 3, 0, 8, 1, 0] * 5, [1, 0, 0, 0, 2, 0] * 5, [0] * 29 + [2], [0] * 30]
"""A day's level and its four measures over 30 days, so that the activity calendar has boxes to draw."""

EDGE, ROOM = 1, 12
"""The opened part's edge, and the room inside it at each side below 768 px."""

RULE = 1
"""The rule over each row of the list."""

CALENDAR = 640
"""The widest the activity calendar is drawn at any width (`.act-panel`), which a screen 767 px wide reaches."""

SEEN = """(row) => {
  const edges = (thing) => {
    const box = thing.getBoundingClientRect();
    return { left: box.left, right: box.right, top: box.top, bottom: box.bottom };
  };
  const opened = row.querySelector(".op");
  const style = getComputedStyle(opened);
  return {
    row: edges(row),
    opened: edges(opened),
    room: [style.paddingTop, style.paddingRight, style.paddingBottom, style.paddingLeft],
    description: edges(row.querySelector("td.de")),
    chevron: edges(row.querySelector("td.wy summary")),
    shown: row.querySelector("td.wy summary").checkVisibility(),
    parts: {
      summary: edges(opened.querySelector(".brief")),
      candles: edges(opened.querySelector(".candles")),
      activity: edges(opened.querySelector(".act-days")),
      strip: edges(opened.querySelector(".run-days")),
    },
    wider: document.documentElement.scrollWidth > document.documentElement.clientWidth,
  };
}"""
"""Run on a board's row once it is opened: where the row, the part it opened on, the row's description, and its
chevron are; the room inside the opened part; whether the chevron is shown; where the summary, the candles, the
activity calendar's boxes and the strip of board days are; and whether the page is wider than the screen."""

CHEVRON = """(row) => {
  const chevron = row.querySelector("td.wy summary");
  const box = chevron.getBoundingClientRect();
  const line = row.getBoundingClientRect();
  const met = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2);
  return { left: box.left - line.left, top: box.top - line.top, width: box.width, height: box.height,
           met: met !== null && met.closest("summary") === chevron };
}"""
"""Run on a board's row in view: where its chevron is, from the row's top left corner, how big it is, and whether a
tap on its middle meets it."""


class TheOpenedRowsWidth(BuildTest):
    """One build of the example, served once and opened in one Chrome by every test (#213)."""

    @classmethod
    def setUpClass(cls):
        shared = cls()
        BuildTest.setUp(shared)
        cls.addClassCleanup(shared.doCleanups)
        shared.build_pages()
        cls.out = shared.out
        cls.site = cls.enterClassContext(served(cls.out))
        cls.browser = cls.enterClassContext(chrome())

    def setUp(self):
        """Every test reads the one build that `setUpClass` made."""

    def row(self, width: int):
        """The newest board's first row, on a screen `width` pixels wide, closed and in view, with its activity made
        up."""

        def hand_over(route) -> None:
            response = route.fetch()
            history = response.json()
            history["rows"][0] = history["rows"][0] | {"act": BUSY}
            route.fulfill(response=response, json=history)

        page = self.browser.new_page(viewport={"width": width, "height": 900})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.out))
        page.route(HISTORY, hand_over)
        page.goto(self.site, wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        # In view, since the sections beside the board can put its first row under a phone's first screen (#619).
        row = page.locator("table.chart > tbody > tr").first
        row.scroll_into_view_if_needed()
        return row

    def opened(self, width: int) -> dict:
        """What `SEEN` finds on the newest board's first row, opened on a screen `width` pixels wide, with its
        activity calendar shown."""
        row = self.row(width)
        row.locator("summary").first.click()
        row.locator(".op .run-days").wait_for()
        row.locator("figure.activity").get_by_role("button", name="GitHub activity · last 30 days").click()
        row.locator(".op .act-days").wait_for()
        return row.evaluate(SEEN)

    def test_from_320_to_767_px_an_opened_row_spans_the_rows_full_width_and_the_page_does_not_scroll_sideways(self):
        for width in PHONES:
            with self.subTest(width=width):
                seen = self.opened(width)
                self.assertAlmostEqual(seen["opened"]["left"], seen["row"]["left"], delta=0.5)
                self.assertAlmostEqual(seen["opened"]["right"], seen["row"]["right"], delta=0.5)
                self.assertFalse(seen["wider"], "the page scrolls sideways")

    def test_the_chevron_that_closes_an_opened_row_stays_under_the_rank_where_it_was_and_above_what_it_opens(self):
        for width in PHONES:
            with self.subTest(width=width):
                row = self.row(width)
                chevron = row.locator("summary").first
                closed = row.evaluate(CHEVRON)
                chevron.click()
                row.locator(".op .run-days").wait_for()
                chevron.scroll_into_view_if_needed()
                self.assertEqual(row.evaluate(CHEVRON), closed)
                self.assertTrue(closed["met"], "a tap on the chevron meets something else")
                # At the row's left edge, under the rank, 38 px under the row's 1 px rule, as it was.
                self.assertEqual((closed["left"], closed["top"]), (0, RULE + 38))
                seen = row.evaluate(SEEN)
                self.assertTrue(seen["shown"], "the chevron is hidden")
                self.assertLessEqual(seen["chevron"]["bottom"], seen["opened"]["top"])

    def test_its_summary_candles_activity_calendar_and_strip_of_board_days_take_its_whole_inside_less_12_px_a_side(
        self,
    ):
        for width in PHONES:
            seen = self.opened(width)
            # The opened part spans the row, so its inside is the row's width less its edge and its room.
            inside = (seen["row"]["left"] + EDGE + ROOM, seen["row"]["right"] - EDGE - ROOM)
            for name, part in seen["parts"].items():
                with self.subTest(width=width, part=name):
                    right = min(inside[1], inside[0] + CALENDAR) if name == "activity" else inside[1]
                    self.assertAlmostEqual(part["left"], inside[0], delta=0.5)
                    self.assertAlmostEqual(part["right"], right, delta=0.5)

    def test_below_768_px_an_opened_row_has_14_px_of_room_above_and_below_its_contents(self):
        for width in PHONES:
            with self.subTest(width=width):
                room = self.opened(width)["room"]
                self.assertEqual((room[0], room[2]), ("14px", "14px"))

    def test_from_768_px_up_an_opened_row_starts_under_the_description_with_the_room_inside_it_had(self):
        for width in WIDE:
            with self.subTest(width=width):
                seen = self.opened(width)
                self.assertAlmostEqual(seen["opened"]["left"], seen["description"]["left"], delta=0.5)
                self.assertAlmostEqual(seen["opened"]["right"], seen["row"]["right"], delta=0.5)
                self.assertEqual(seen["room"], ["20px", "24px", "20px", "24px"])
                self.assertFalse(seen["wider"], "the page scrolls sideways")


if __name__ == "__main__":
    unittest.main()
