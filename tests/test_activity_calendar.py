"""An opened row's activity calendar: its last 30 days of activity on GitHub (AndrewGodlewsky/RisingRepos#405).

A row opened on a board, as a row of the list or as a card, shows its activity over the 30 UTC days before the board day
as an activity calendar of boxes, a week to a line, Monday first. Under All activity, pressed at first, a day's shade is
its combined level, on one scale for every repository; each of four buttons shows one measure alone, shaded against the
row's own busiest day of it, and All activity returns to the combined view. Shade or Count chooses whether each box
also writes its count: the four measures summed under All activity, or the one measure's (#487). A row whose activity
was not read says so and draws no boxes, and a measure with no counts says so once its button is chosen: neither is ever
drawn as a quiet day.

The activity calendar is drawn by the page's script from the board day's history.json, so these open a row in the Chrome
the machine already has, through Playwright, as tests/test_the_opened_drawing.py does, and hand the page a made-up `act`
for the newest board's first row, so that each case holds the very counts it needs, with made-up words for its days,
which the build writes and the script only places (tests/test_history.py words them).
"""

import math
import unittest

from helpers import BuildTest
from playwright.sync_api import expect

from sitework.layout import chrome, published, served

PHONE, DESKTOP = 390, 1440

HISTORY = "**/history.json"

LEVEL = [0, 1, 2, 3, 4] * 6
COMMITS = [0, 3, 0, 8, 1, 0] * 5
PRS = [1, 0, 0, 0, 2, 0] * 5
OPENED = [0] * 29 + [2]
CLOSED = [0] * 30

BUSY = [LEVEL, COMMITS, PRS, OPENED, CLOSED]
"""A row with every measure: a level of each step, commits whose busiest day is 8, and no issues closed at all."""

ISSUES_OFF = [LEVEL, COMMITS, PRS, [None] * 30, [None] * 30]
"""A row whose repository has issues turned off."""

NOTHING = [[None] * 30] * 5
"""A row read, whose repository GitHub gave no count of any measure for."""

QUIET = [[0] * 30] * 5
"""A row read, whose repository did nothing on GitHub on any of the 30 days."""

LOW = [[0, 1, 2] * 10, COMMITS, PRS, OPENED, CLOSED]
"""A row whose busiest level is 2, below the top of the level's scale, 4."""

SUMS = [sum(counts) for counts in zip(COMMITS, PRS, OPENED, CLOSED, strict=True)]
"""What each day of `BUSY` counts under All activity: its four measures summed."""

BIG = [LEVEL, [1347] + [0] * 29, [0] * 30, [12400] + [0] * 29, [0] * 30]
"""A row whose first day counts 1,347 commits and 13,747 in all."""

SAID = [f"Day {n}: in the build's words" for n in range(30)]
"""Made-up words for each day of a row with counts."""

WIDE = [LEVEL, [1347] * 30, [0] * 30, [0] * 30, [0] * 30]
"""A row whose every day writes the widest count a box can, 1.3k, under Count."""

PLACES = """(figure) => [...figure.querySelectorAll(".act-days .act")].map((cell) => {
  const box = cell.getBoundingClientRect(), date = cell.querySelector(".d").getBoundingClientRect();
  const count = cell.querySelector(".n").getBoundingClientRect();
  const within = (r) => r.left >= box.left && r.right <= box.right && r.top >= box.top && r.bottom <= box.bottom;
  const middle = (r) => [r.left + r.width / 2, r.top + r.height / 2];
  return {
    date: cell.querySelector(".d").textContent,
    corner: [date.left - box.left, date.top - box.top],
    inside: within(date) && within(count),
    apart: date.bottom <= count.top || count.bottom <= date.top || date.right <= count.left || count.right <= date.left,
    centred: middle(count).map((at, n) => at - middle(box)[n]),
    count: cell.querySelector(".n").textContent,
  };
})"""
"""Where each box puts its date and its count: the date's offset from the box's top left corner, whether both lie inside
the box and apart, and how far the count's middle is from the box's."""

SEEN = """(figure) => ({
  caption: document.getElementById(figure.getAttribute("aria-labelledby")).textContent,
  cells: [...figure.querySelectorAll(".act-days .act")].map((cell) => cell.className),
  blanks: figure.querySelectorAll(".act-days .blank").length,
  grid: !figure.querySelector(".act-days") || figure.querySelector(".act-days").hidden,
  key: figure.querySelector(".act-key") ? figure.querySelector(".act-key").textContent : null,
  note: figure.querySelector(".act-note") ? figure.querySelector(".act-note").textContent : null,
  noted: !!figure.querySelector(".act-note") && !figure.querySelector(".act-note").hidden,
  pressed: [...figure.querySelectorAll(".act-views button")].map((b) => [b.textContent, b.ariaPressed]),
  modes: [...figure.querySelectorAll(".act-mode button")].map((b) => [b.textContent, b.ariaPressed]),
  written: [...figure.querySelectorAll(".act-days .act")].map((cell) => cell.querySelector(".n").textContent),
  said: [...figure.querySelectorAll("ul.sr li")].map((li) => li.textContent),
  list: figure.querySelector("ul.sr") ? figure.querySelector("ul.sr").ariaLabel : null,
  tables: figure.querySelectorAll("table").length,
  listed: !!figure.querySelector("ul.sr") && !figure.querySelector("ul.sr").hidden,
  after: figure.previousElementSibling ? figure.previousElementSibling.className : null,
})"""


class TheActivityCalendar(BuildTest):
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

    def opened(
        self,
        act,
        *,
        said=None,
        width: int = DESKTOP,
        cards: bool = False,
        expand: bool = True,
        touch: bool = False,
        still: bool = False,
    ):
        """The newest board's first row, given `act` and its days' words `said`, opened at `width`, as a row or as a
        card, on a screen that takes taps where `touch` is set, and for a reader who asks for less motion where `still`
        is, so that the row is brought into view in one step and the page has stopped once it is open; the page, the
        activity calendar's figure, and the file's words."""
        words = {}

        def hand_over(route) -> None:
            response = route.fetch()
            history = response.json()
            entry = {key: value for key, value in history["rows"][0].items() if key != "act_said"}
            history["rows"][0] = entry | {"act": act} | ({"act_said": said} if said else {})
            words.update(history["activity"])
            route.fulfill(response=response, json=history)

        page = self.browser.new_page(
            viewport={"width": width, "height": 900}, has_touch=touch, reduced_motion="reduce" if still else None
        )
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.out))
        page.route(HISTORY, hand_over)
        page.goto(self.site + ("?view=cards" if cards else ""), wait_until="load")
        row = page.locator("table.chart > tbody > tr").first
        row.locator("summary").first.click()
        figure = row.locator("figure.activity")
        figure.wait_for()
        if expand:
            figure.get_by_role("button", name="GitHub activity · last 30 days").click()
        return page, figure, words

    def test_a_row_on_a_board_whose_rows_carry_no_activity_opens_drawn_with_no_activity_calendar(self):
        """P18 and #475: a board day published before AndrewGodlewsky/RisingRepos#405 gives no row an `act` and the
        file no activity calendar's words, so its opened row draws the rest of itself and no activity calendar. A
        row that tried to draw one with no words would never be drawn, and would not open."""

        def hand_over(route) -> None:
            response = route.fetch()
            history = {key: value for key, value in response.json().items() if key != "activity"}
            history["rows"] = [
                {key: value for key, value in entry.items() if key not in ("act", "act_said")}
                for entry in history["rows"]
            ]
            route.fulfill(response=response, json=history)

        page = self.browser.new_page(viewport={"width": DESKTOP, "height": 900})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.out))
        page.route(HISTORY, hand_over)
        page.goto(self.site, wait_until="load")
        row = page.locator("table.chart > tbody > tr").first
        row.locator("summary").first.click()
        expect(row.locator("td.wy details[data-drawn]"), "the row was not drawn").to_have_count(1)
        self.assertTrue(row.locator(".op .run").is_visible())
        self.assertEqual(row.locator("figure.activity").count(), 0)

    def test_activity_starts_closed_and_remembers_the_measure_and_mode_after_reopening(self):
        """The disclosure keeps the row open, with the calendar out of the tab order while closed (#535). The key and
        the line of a day's counts under the days are the calendar's too, and show only while it is open (#495)."""
        page, figure, _ = self.opened(BUSY, said=SAID, width=PHONE, expand=False)
        toggle = figure.get_by_role("button", name="GitHub activity · last 30 days")
        action = toggle.get_by_text("Show calendar", exact=True)
        self.assertTrue(action.is_visible())
        self.assertEqual(toggle.get_attribute("aria-expanded"), "false")
        self.assertFalse(figure.locator(".act-head").is_visible())
        self.assertFalse(figure.locator(".act-days").is_visible())
        self.assertFalse(figure.locator(".act-key").is_visible())
        self.assertFalse(figure.locator(".act-day").is_visible())
        self.assertTrue(page.locator(".op .run").is_visible())
        toggle.press("Enter")
        self.assertEqual(toggle.get_attribute("aria-expanded"), "true")
        self.assertTrue(toggle.get_by_text("Hide calendar", exact=True).is_visible())
        figure.get_by_role("button", name="Commits").click()
        figure.get_by_role("button", name="Count").click()
        toggle.press("Space")
        self.assertTrue(action.is_visible())
        self.assertFalse(figure.locator(".act-days").is_visible())
        self.assertFalse(figure.locator(".act-key").is_visible())
        self.assertFalse(figure.locator(".act-day").is_visible())
        page.keyboard.press("Tab")
        self.assertFalse(figure.evaluate("f => f.contains(document.activeElement)"))
        action.click()
        self.assertTrue(figure.locator(".act-days").is_visible())
        for label in ("Commits", "Count"):
            self.assertEqual(figure.get_by_role("button", name=label).get_attribute("aria-pressed"), "true")

    def test_it_draws_thirty_days_after_the_rank_strip_shaded_by_level_from_the_first_days_weekday(self):
        """The activity calendar follows the full-width rank strip under the table and facts (#534)."""
        _, figure, words = self.opened(BUSY, said=SAID)
        seen = figure.evaluate(SEEN)
        self.assertEqual(seen["caption"], words["title"])
        self.assertEqual(seen["after"], "run")
        self.assertEqual([cell.split()[-1] for cell in seen["cells"]], [f"a-{level}" for level in LEVEL])
        self.assertEqual(seen["blanks"], words["first"])
        self.assertEqual(seen["pressed"], [[label, str(n == 0).lower()] for n, label in enumerate(words["labels"])])
        self.assertEqual(seen["modes"], [["Shade", "true"], ["Count", "false"]])
        self.assertEqual(set(seen["written"]), {""})

    def test_all_activity_shades_each_day_by_its_level_on_the_one_scale_of_4_whatever_the_rows_busiest_level(self):
        """A day's level is on one scale for every repository, so a row whose busiest level is 2 shades no day as
        darkly as a level of 4 would be shaded (#475)."""
        _, figure, _ = self.opened(LOW, said=SAID)
        seen = figure.evaluate(SEEN)
        self.assertEqual([cell.split()[-1] for cell in seen["cells"]], [f"a-{level}" for level in LOW[0]])

    def test_each_box_writes_its_day_of_the_month_in_a_corner_from_the_builds_words(self):
        """#495: so that a reader can tell which line is which week, each box shows the date the build gives it, in
        its top left corner."""
        _, figure, words = self.opened(BUSY, said=SAID)
        places = figure.evaluate(PLACES)
        self.assertEqual([place["date"] for place in places], words["dates"])
        for n, place in enumerate(places):
            with self.subTest(day=n):
                self.assertTrue(place["inside"])
                self.assertLessEqual(max(place["corner"]), 6)

    def test_the_key_and_its_days_stand_under_the_boxes_in_each_of_the_five_views_and_both_modes(self):
        """#495, in the place of the key the owner took out in #487: Less, a box of each shade from a day with none to
        the darkest, More, and which 30 days the activity calendar covers, in the build's words. A row with every
        measure counted shows it in every view and mode, and says nothing under its days as it opens."""
        _, figure, words = self.opened(BUSY, said=SAID)
        self.assertFalse(figure.evaluate(SEEN)["noted"])
        key = figure.locator(".act-key")
        for mode in words["views"]:
            figure.get_by_role("button", name=mode).click()
            for label in words["labels"]:
                with self.subTest(mode=mode, view=label):
                    figure.get_by_role("button", name=label).click()
                    self.assertTrue(key.is_visible())
                    self.assertGreater(key.bounding_box()["y"], figure.locator(".act-days").bounding_box()["y"])
                    self.assertEqual(
                        key.evaluate("k => [...k.childNodes].map((n) => n.textContent)"),
                        ["LessMore", words["key"][2]],
                    )
                    self.assertEqual(
                        key.evaluate("k => [...k.querySelectorAll('.sw')].map((box) => box.className)"),
                        ["sw a-0", "sw a-1", "sw a-2", "sw a-3", "sw a-4"],
                    )

    def test_the_line_under_the_days_gives_the_last_day_at_first_then_the_day_hovered_tapped_or_focused(self):
        """#495: a day's counts were only in a box's title, which needs a mouse. A line under the days gives the last
        day's at first, in the words the screen reader's list gives it, and then those of the day a reader points at,
        taps, or reaches from the keyboard, and a screen reader hears it change, politely."""
        _, figure, _ = self.opened(BUSY, said=SAID, touch=True)
        line = figure.get_by_role("status")
        expect(line).to_have_text(SAID[29])
        self.assertEqual(line.get_attribute("aria-live"), "polite")
        self.assertGreater(line.bounding_box()["y"], figure.locator(".act-days").bounding_box()["y"])
        cells = figure.locator(".act-days .act")
        cells.nth(3).hover()
        expect(line).to_have_text(SAID[3])
        cells.nth(10).tap()
        expect(line).to_have_text(SAID[10])
        cells.nth(17).focus()
        expect(line).to_have_text(SAID[17])

    def test_a_day_that_comes_under_a_pointer_that_has_not_moved_leaves_the_line_on_the_last_day(self):
        """#675: the line took the day Chrome sent a `pointerover`, which it sends also when the page moves under a
        mouse that has not moved, so that a calendar opened after a click on a phone could give a day the reader never
        pointed at, as owner's test 61 found. Here the mouse rests on the calendar's button, above the days, and the
        page is scrolled until a day lies under it: the line still gives the last day, and gives that day once the
        mouse moves on it. The page asks for less motion, so that the row is not still being scrolled into view
        smoothly when the day is measured."""
        page, figure, _ = self.opened(BUSY, said=SAID, still=True)
        line = figure.get_by_role("status")
        cell = figure.locator(".act-days .act").nth(3)
        day, button = cell.bounding_box(), figure.locator(".act-toggle").bounding_box()
        x, y = day["x"] + day["width"] / 2, button["y"] + button["height"] / 2
        page.mouse.move(x, y)
        page.evaluate("(by) => scrollBy({ top: by, behavior: 'instant' })", day["y"] + day["height"] / 2 - y)
        page.wait_for_function("(cell) => cell.matches(':hover')", arg=cell.element_handle())
        self.assertEqual(line.text_content(), SAID[29])
        page.mouse.move(x + 1, y)
        expect(line).to_have_text(SAID[3])

    def test_a_mouse_moving_within_the_day_it_rests_on_leaves_the_keyboard_on_the_day_it_moved_to(self):
        """#675, from the review of #676: a day takes the keyboard when the mouse comes onto it, and a mouse that
        twitches within the day it rests on, while the reader moves on from it with the arrow keys, comes onto no
        other day. Chosen on `pointermove` against the day the line gave, that twitch took the keyboard back."""
        page, figure, _ = self.opened(BUSY, said=SAID, still=True)
        line = figure.get_by_role("status")
        cells = figure.locator(".act-days .act")
        cells.nth(3).hover()
        cells.nth(3).focus()
        page.keyboard.press("ArrowRight")
        expect(line).to_have_text(SAID[4])
        day = cells.nth(3).bounding_box()
        page.mouse.move(day["x"] + day["width"] / 2 + 1, day["y"] + day["height"] / 2)
        on = "() => [...document.querySelectorAll('.act-days .act')].indexOf(document.activeElement)"
        self.assertEqual((page.evaluate(on), line.text_content()), (4, SAID[4]))

    def test_a_mouse_that_left_the_days_and_comes_back_onto_the_day_it_left_takes_the_keyboard_there(self):
        """#675, from the second review of #676: a mouse that leaves the days from one day and comes straight back onto
        it has moved onto a day, so that day takes the keyboard and the line, as any other does. Where the day it left
        was still held as the one under it, it took nothing."""
        page, figure, _ = self.opened(BUSY, said=SAID, still=True)
        line = figure.get_by_role("status")
        cells = figure.locator(".act-days .act")
        cells.nth(3).hover()
        page.mouse.move(1, 1)
        cells.nth(3).focus()
        page.keyboard.press("ArrowRight")
        expect(cells.nth(4)).to_be_focused()
        expect(line).to_have_text(SAID[4])
        day = cells.nth(3).bounding_box()
        page.mouse.move(day["x"] + day["width"] / 2, day["y"] + day["height"] / 2)
        expect(cells.nth(3)).to_be_focused()
        expect(line).to_have_text(SAID[3])

    def test_the_keyboard_stops_on_the_days_once_and_an_arrow_key_moves_a_day_or_a_week_with_its_ring(self):
        """#495: the Tab key reaches the days at the day the line gives, the arrow keys move a day back or on, or a
        week up or down, and the day the keyboard is on is drawn with its ring (P14). A day pointed at while the
        keyboard is on another takes the keyboard there, so that the ring and the line name one day, and an arrow key
        held with Alt, as Alt and Left is the browser's Back, is left to the browser."""
        page, figure, words = self.opened(BUSY, said=SAID)
        figure.get_by_role("button", name=words["views"][-1]).focus()
        line = figure.get_by_role("status")
        on = """() => {
          const cells = [...document.querySelectorAll(".act-days .act")], at = cells.indexOf(document.activeElement);
          const ring = at < 0 ? null : getComputedStyle(document.activeElement);
          return [at, ring && ring.outlineStyle, ring && ring.outlineWidth];
        }"""
        page.keyboard.press("Tab")
        self.assertEqual(page.evaluate(on), [29, "solid", "2px"])
        for key, day in (("ArrowLeft", 28), ("ArrowUp", 21), ("ArrowRight", 22), ("ArrowDown", 29), ("ArrowDown", 29)):
            page.keyboard.press(key)
            self.assertEqual(page.evaluate(on)[0], day, key)
            expect(line).to_have_text(SAID[day])
        page.keyboard.press("ArrowUp")
        page.keyboard.press("Tab")
        self.assertEqual(page.evaluate(on)[0], -1)
        page.keyboard.press("Shift+Tab")
        self.assertEqual(page.evaluate(on)[0], 22)
        figure.locator(".act-days .act").nth(3).hover()
        self.assertEqual(page.evaluate(on)[0], 3)
        expect(line).to_have_text(SAID[3])
        left = "new KeyboardEvent('keydown', {key: 'ArrowLeft', altKey: true, bubbles: true, cancelable: true})"
        self.assertTrue(page.evaluate(f"() => document.activeElement.dispatchEvent({left})"))
        self.assertEqual(page.evaluate(on)[0], 3)

    def test_in_forced_colours_the_day_the_keyboard_is_on_is_ringed_in_the_systems_highlight(self):
        """The boxes keep their own colours there, since a shade is the figure, so the ring has to be given the
        system's (#495, #585)."""
        page, figure, words = self.opened(BUSY, said=SAID)
        page.emulate_media(forced_colors="active")
        figure.get_by_role("button", name=words["views"][-1]).focus()
        page.keyboard.press("Tab")
        expect(figure.locator(".act-days .act").last).to_be_focused()
        ring, highlight = page.evaluate("""() => {
          const probe = document.body.appendChild(document.createElement("p"));
          probe.style.color = "Highlight";
          return [getComputedStyle(document.activeElement).outlineColor, getComputedStyle(probe).color];
        }""")
        self.assertEqual(ring, highlight)

    def test_in_count_a_boxs_count_is_centred_and_its_date_stands_apart_in_its_corner_on_a_phone_and_a_desktop(self):
        """#495: the date takes a corner and the count keeps the middle, and neither covers the other, also at 390 px,
        where the seven boxes of a week share the width, and with the widest count a box writes. The first day's month
        stays on its line on the narrower phones too, 360 px and 320 px, where it wrapped into the count's place."""
        for width in (320, 360, PHONE, DESKTOP):
            with self.subTest(width=width):
                _, figure, _ = self.opened(WIDE, said=SAID, width=width)
                figure.get_by_role("button", name="Count").click()
                places = figure.evaluate(PLACES)
                self.assertEqual({place["count"] for place in places}, {"1.3k"})
                for n, place in enumerate(places):
                    with self.subTest(day=n):
                        self.assertTrue(place["inside"])
                        self.assertTrue(place["apart"])
                        self.assertLessEqual(max(abs(offset) for offset in place["centred"]), 1)

    def test_count_writes_each_days_count_in_its_box_summed_under_all_activity_and_the_one_measures_under_it(self):
        _, figure, _ = self.opened(BUSY, said=SAID)
        figure.get_by_role("button", name="Count").click()
        seen = figure.evaluate(SEEN)
        self.assertEqual(seen["modes"], [["Shade", "false"], ["Count", "true"]])
        self.assertEqual(seen["written"], [str(count) if count else "" for count in SUMS])
        self.assertEqual([cell.split()[-1] for cell in seen["cells"]], [f"a-{level}" for level in LEVEL])
        figure.get_by_role("button", name="Commits").click()
        self.assertEqual(figure.evaluate(SEEN)["written"], [str(count) if count else "" for count in COMMITS])
        figure.get_by_role("button", name="Shade").click()
        self.assertEqual(set(figure.evaluate(SEEN)["written"]), {""})

    def test_a_count_of_1000_or_more_is_written_in_thousands_as_a_candles_gain_is(self):
        """To one place under 10,000, with a nought after the point left off, and in whole thousands from there."""
        _, figure, _ = self.opened(BIG, said=SAID)
        figure.get_by_role("button", name="Count").click()
        self.assertEqual(figure.evaluate(SEEN)["written"][0], "14k")
        figure.get_by_role("button", name="Commits").click()
        self.assertEqual(figure.evaluate(SEEN)["written"][0], "1.3k")

    def test_a_button_shows_its_measure_alone_against_the_rows_busiest_day_and_all_activity_goes_back(self):
        _, figure, _ = self.opened(BUSY, said=SAID)
        figure.get_by_role("button", name="Commits").click()
        seen = figure.evaluate(SEEN)
        expected = [f"a-{math.ceil(4 * count / max(COMMITS))}" for count in COMMITS]
        self.assertEqual([cell.split()[-1] for cell in seen["cells"]], expected)
        self.assertEqual([state for _, state in seen["pressed"]], ["false", "true", "false", "false", "false"])
        figure.get_by_role("button", name="All activity").click()
        seen = figure.evaluate(SEEN)
        self.assertEqual([cell.split()[-1] for cell in seen["cells"]], [f"a-{level}" for level in LEVEL])
        self.assertEqual([state for _, state in seen["pressed"]], ["true", "false", "false", "false", "false"])

    def test_a_view_with_nothing_on_any_day_is_all_unshaded_and_says_so(self):
        """A measure with no day counted, once its button is pressed, and a row with nothing on any day, under All
        activity as it opens: two tests until #475 joined them, each now a subtest."""
        for act, button in ((BUSY, "Issues closed"), (QUIET, None)):
            with self.subTest(button=button or "All activity, as it opens"):
                _, figure, words = self.opened(act, said=SAID)
                if button:
                    figure.get_by_role("button", name=button).click()
                seen = figure.evaluate(SEEN)
                self.assertEqual({cell.split()[-1] for cell in seen["cells"]}, {"a-0"})
                self.assertEqual((seen["note"], seen["noted"]), (words["quiet"], True))

    def test_a_measure_github_has_no_counts_for_says_so_and_draws_no_days(self):
        _, figure, words = self.opened(ISSUES_OFF, said=SAID)
        figure.get_by_role("button", name="Issues opened").click()
        seen = figure.evaluate(SEEN)
        self.assertTrue(seen["grid"])
        self.assertEqual(seen["note"], words["nothing"][3])

    def test_a_row_whose_activity_was_not_read_says_so_and_draws_no_days_and_no_buttons(self):
        _, figure, words = self.opened(None)
        seen = figure.evaluate(SEEN)
        self.assertEqual(seen["note"], words["none"])
        self.assertEqual((seen["cells"], seen["pressed"], seen["modes"]), ([], [], []))

    def test_a_row_with_no_count_of_any_measure_says_so_and_lists_no_empty_days(self):
        _, figure, words = self.opened(NOTHING)
        seen = figure.evaluate(SEEN)
        self.assertTrue(seen["grid"])
        self.assertEqual(seen["note"], words["nothing"][0])
        self.assertFalse(seen["listed"])

    def test_each_day_is_read_once_in_the_builds_words_in_the_list_and_no_focusable_day_is_hidden_or_named(self):
        """#495 and the owner on the issue: the days are reached from the keyboard, so no day sits inside a part
        hidden from a screen reader, and a day carries no name or title of its own, so that one reached from the
        keyboard is spoken once, by the line under the days. A screen reader hears every day in the list, as before."""
        _, figure, words = self.opened(BUSY, said=SAID)
        seen = figure.evaluate(SEEN)
        self.assertEqual(seen["list"], words["list"])
        self.assertTrue(seen["listed"])
        self.assertEqual(seen["said"], SAID)
        self.assertEqual(seen["tables"], 0)
        hidden = figure.evaluate(
            'f => f.querySelectorAll(\'[aria-hidden="true"] [tabindex], [aria-hidden="true"][tabindex]\').length'
        )
        self.assertEqual(hidden, 0)
        cells = figure.locator(".act-days .act")
        self.assertEqual(
            cells.evaluate_all("cells => cells.filter((cell) => cell.hasAttribute('tabindex')).length"), 30
        )
        self.assertEqual(
            cells.evaluate_all("cells => cells.map((cell) => cell.title + (cell.ariaLabel || ''))"), [""] * 30
        )
        for n in range(30):
            expect(cells.nth(n)).to_have_accessible_name("")

    def test_an_opened_card_holds_the_activity_calendar_and_a_phone_scrolls_no_wider_than_its_screen(self):
        for width, cards in ((DESKTOP, True), (PHONE, False), (PHONE, True)):
            with self.subTest(width=width, cards=cards):
                page, figure, _ = self.opened(BUSY, said=SAID, width=width, cards=cards)
                self.assertEqual(figure.locator(".act-toggle svg").is_visible(), width == DESKTOP)
                self.assertEqual(len(figure.evaluate(SEEN)["cells"]), 30)
                wide = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                self.assertLessEqual(wide, 0)


if __name__ == "__main__":
    unittest.main()
