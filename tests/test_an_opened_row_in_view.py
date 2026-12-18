"""An opened row is brought into view once it has opened, in the List and the Cards (#357).

The page did not move when a row opened, so a reader who opened one near the foot of the window saw little or
nothing happen: in the List the opened detail ran on below the window, and in the Cards an opened card, which takes
the whole width of the grid, dropped onto a line of its own below the others. Now, once a row has opened, by its
chevron or by a click on its line, its top comes to rest 16 px under what stays stuck at the top of the window: the
day bar, and in the List from 768 px up the column headings under it. A row that fits in the window as opened leaves
the page where it is, the scroll is smooth and in one step for a reader who asks for reduced motion, closing a row
moves nothing, and a shared `?open=` link lands as it did.

Where a row lies on the screen, and how the page scrolls to it, only a browser can say, so these open the pages in
the Chrome the machine already has, through Playwright, as `tests/test_card_view.py` does, with the browser's clock
at the newest board's publish time, so that no page hides its board. Every scroll the page makes is counted from its
scroll events, so that a scroll that should not happen is seen however small it is.
"""

import unittest

from helpers import BuildTest, read_json
from test_page_weight import typical_rows

from sitework.layout import chrome, published, served

GAP = 16
"""How far under what stays stuck at the top of the window an opened row's top comes to rest, in pixels."""

ROWS = "table.chart > tbody > tr"

WHERE = """(n) => {
  const row = document.querySelectorAll('table.chart > tbody > tr')[n];
  const box = row.getBoundingClientRect();
  const bar = document.querySelector('.strip').getBoundingClientRect();
  const head = document.querySelector('table.chart > thead');
  const headings = head.checkVisibility() && head.getBoundingClientRect().height > 1;
  return {top: box.top, bottom: box.bottom, height: box.height, scrollY: scrollY, window: innerHeight,
          bar: bar.bottom, stuck: Math.max(bar.bottom, headings ? head.getBoundingClientRect().bottom : 0),
          open: row.querySelector('td.wy details').open};
}"""
"""Where the `n`th row lies: its box, how far the page is scrolled, the window's height, the foot of the day bar,
the foot of all that stays stuck at the top of the window, which is the column headings where they are drawn, and
whether the row is open."""

LAST_WHOLE = """() => {
  const rows = [...document.querySelectorAll('table.chart > tbody > tr')];
  return rows.findIndex(row => row.getBoundingClientRect().bottom > innerHeight) - 1;
}"""
"""The place on the board of the last row whose line is whole in the window, from the top of the page."""

COUNT = """() => {
  window.scrolls = [];
  if (!window.counting) addEventListener('scroll', () => scrolls.push(scrollY));
  window.counting = true;
}"""
"""Note each scroll of the page from now on, by where it took the page, forgetting those before."""

AT_THE_FOOT = """(n) => document.querySelectorAll('table.chart > tbody > tr')[n].scrollIntoView({block: 'end'})"""
"""Scroll the page at once so that the `n`th row's line ends at the foot of the window."""

PLACED = 5
"""The row each test opens at the foot of the window: in the cards at 1440 px, the last card of the second line."""

SETTLE = """() => new Promise(done => {
  let quiet;
  const wait = () => {
    clearTimeout(quiet);
    quiet = setTimeout(() => { removeEventListener('scroll', wait); done(); }, 600);
  };
  addEventListener('scroll', wait);
  wait();
})"""
"""Wait until the page has not scrolled for 600 ms, which a smooth scroll, a scroll event to each frame, never
leaves."""


REST = "(n) => { const at = (" + WHERE + f")(n); scrollBy(0, at.top - at.stuck - {GAP}); }}"
"""Scroll the page at once so that the `n`th row's top is GAP pixels under what is stuck at the top of the window where
the row is now, which is where an opened row rests once the day bar is stuck."""


class TheOpenedRowInView(BuildTest):
    @classmethod
    def setUpClass(cls):
        """One build, served once and opened in one Chrome by every test. The newest board has 40 rows, so that the
        board runs well below the first screen of a desktop and of a phone."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        cls.rows = typical_rows(40)
        shared.write_board({**read_json(shared.board_file()), "rows": cls.rows})
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def board(self, width=1440, height=900, cards=False, motion="no-preference", query="", scripts=True):
        """The newest board on a screen `width` by `height` pixels, in the cards or the list, with the browser
        asking for `motion`, once its type is in, and counting each scroll of the page."""
        context = self.browser.new_context(
            viewport={"width": width, "height": height}, reduced_motion=motion, java_script_enabled=scripts
        )
        self.addCleanup(context.close)
        if cards:
            context.add_init_script("localStorage.setItem('layout', 'cards')")
        page = context.new_page()
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        page.goto(f"{self.site}/{query}", wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        if scripts:
            self.assertEqual(page.evaluate("document.documentElement.getAttribute('data-layout')") == "cards", cards)
            page.evaluate(COUNT)
        return page

    def place(self, page, n: int = PLACED) -> int:
        """Scroll the page so that the `n`th row's line ends at the foot of the window, wait until it has, and count
        the page's scrolls afresh from there."""
        page.evaluate(AT_THE_FOOT, n)
        page.evaluate(SETTLE)
        page.evaluate(COUNT)
        return n

    def open(self, page, n: int, by: str = "chevron") -> dict:
        """Open the `n`th row by its chevron or by a click on its `line`, wait until it has opened and the page has
        stopped moving, and say where the row lies then."""
        row = page.locator(ROWS).nth(n)
        row.locator("td.wy summary" if by == "chevron" else "td.de").click()
        row.locator("td.wy details[open]:not([aria-busy])").wait_for(state="attached")
        page.evaluate(SETTLE)
        return page.evaluate(WHERE, n)

    def assertRestsUnderTheTop(self, page, by: str = "chevron") -> dict:
        """Opening a row whose line is whole at the foot of the window, and which runs on below it once opened,
        brings its top to rest GAP pixels under what stays stuck at the top of the window."""
        n = self.place(page)
        before = page.evaluate(WHERE, n)
        self.assertFalse(before["open"])
        self.assertGreaterEqual(before["top"], before["stuck"], before)
        self.assertLessEqual(before["bottom"], before["window"] + 1, before)
        opened = self.open(page, n, by)
        self.assertGreater(before["top"] + opened["height"], opened["window"], (before, opened))
        self.assertAlmostEqual(opened["top"], opened["stuck"] + GAP, delta=1, msg=(before, opened))
        self.assertGreater(opened["scrollY"], before["scrollY"])
        return opened

    def test_in_the_list_at_1440_an_opened_row_that_runs_below_the_window_rests_16_px_under_the_headings(self):
        for by in ("chevron", "line"):
            with self.subTest(by=by):
                opened = self.assertRestsUnderTheTop(self.board(), by)
                self.assertGreater(opened["stuck"], opened["bar"], "the list's headings are stuck under the bar")

    def test_in_the_cards_at_1440_an_opened_card_that_falls_below_the_window_rests_16_px_under_the_bar(self):
        for by in ("chevron", "line"):
            with self.subTest(by=by):
                opened = self.assertRestsUnderTheTop(self.board(cards=True), by)
                self.assertEqual(opened["stuck"], opened["bar"])

    def test_at_390_an_opened_row_or_card_that_runs_below_the_window_rests_16_px_under_the_day_bar(self):
        for cards in (False, True):
            with self.subTest(cards=cards):
                opened = self.assertRestsUnderTheTop(self.board(width=390, height=844, cards=cards))
                self.assertEqual(opened["stuck"], opened["bar"])

    def test_opening_a_row_or_a_card_that_fits_in_the_window_as_opened_does_not_move_the_page(self):
        for cards in (False, True):
            with self.subTest(cards=cards):
                page = self.board(height=4000, cards=cards)
                opened = self.open(page, 0)
                self.assertLessEqual(opened["bottom"], opened["window"], opened)
                self.assertEqual(page.evaluate("scrolls"), [])
                self.assertEqual(opened["scrollY"], 0)

    def test_a_row_opened_a_second_time_is_brought_into_view_as_the_first_opening_is(self):
        """A row whose detail is drawn already opens at once, by another way through the script than its first
        opening, and is brought into view the same (#373). It is opened, closed by a click in the page, as the test
        of closing a row has it, set again at the foot of the window, and opened once more."""
        for cards in (False, True):
            with self.subTest(cards=cards):
                page = self.board(cards=cards)
                n = self.place(page)
                self.open(page, n)
                row = page.locator(ROWS).nth(n)
                row.locator("td.wy summary").evaluate("part => part.click()")
                row.locator("td.wy details:not([open])").wait_for(state="attached")
                page.evaluate(SETTLE)
                self.assertRestsUnderTheTop(page)

    def test_under_reduced_motion_the_page_moves_to_an_opened_row_in_a_single_scroll(self):
        for cards in (False, True):
            with self.subTest(cards=cards):
                page = self.board(cards=cards, motion="reduce")
                self.assertRestsUnderTheTop(page)
                self.assertEqual(len(page.evaluate("scrolls")), 1)

    def test_without_reduced_motion_the_page_moves_to_an_opened_row_smoothly_in_many_steps(self):
        for cards in (False, True):
            with self.subTest(cards=cards):
                page = self.board(cards=cards)
                self.assertRestsUnderTheTop(page)
                self.assertGreater(len(page.evaluate("scrolls")), 1)

    def test_closing_a_row_or_a_card_by_its_chevron_or_its_line_leaves_its_line_where_it_was_on_the_screen(self):
        """The row is opened, and set where an opened row rests, 16 px under what stays stuck, before it is closed. A
        closed card goes back to its place in the grid, higher up the page, and the browser's scroll anchoring keeps
        it where it was on the screen, as it did before #357, so the page's scroll is read through where the row is
        drawn. Each is closed by a click in the page, since Playwright's own click first scrolls a chevron
        that lies within the page's `scroll-padding-top`, which a reader's click does not."""
        for cards in (False, True):
            for by in ("chevron", "line"):
                with self.subTest(cards=cards, by=by):
                    page = self.board(cards=cards, motion="reduce")
                    n = self.place(page)
                    opened = self.open(page, n)
                    # Where an opened row rests, on this commit and the one before alike: twice, since what is stuck
                    # at the top of the window is lower before the page has scrolled far enough to stick it.
                    for _ in range(2):
                        page.evaluate(REST, n)
                        page.evaluate(SETTLE)
                    opened = page.evaluate(WHERE, n)
                    self.assertAlmostEqual(opened["top"], opened["stuck"] + GAP, delta=1)
                    row = page.locator(ROWS).nth(n)
                    row.locator("td.wy summary" if by == "chevron" else "td.de").evaluate("part => part.click()")
                    row.locator("td.wy details:not([open])").wait_for(state="attached")
                    page.evaluate(SETTLE)
                    self.assertAlmostEqual(page.evaluate(WHERE, n)["top"], opened["top"], delta=1)

    def test_a_shared_open_link_lands_where_centring_the_rows_own_line_puts_it(self):
        n = 29
        for cards in (False, True):
            with self.subTest(cards=cards):
                plain = self.board(cards=cards)
                plain.evaluate(
                    "(n) => document.querySelectorAll('table.chart > tbody > tr')[n].scrollIntoView({block: 'center'})",
                    n,
                )
                centred = plain.evaluate(WHERE, n)
                self.assertGreater(centred["scrollY"], 0)
                shared = self.board(cards=cards, query=f"?open={self.rows[n]['full_name']}")
                shared.locator(ROWS).nth(n).locator("td.wy details[open]:not([aria-busy])").wait_for(state="attached")
                shared.evaluate(SETTLE)
                landed = shared.evaluate(WHERE, n)
                self.assertAlmostEqual(landed["scrollY"], centred["scrollY"], delta=1)

    def test_with_scripts_off_no_row_offers_to_open_and_each_closed_row_shows_its_line_gain_stars_and_total(self):
        """#487: what an opened row shows, the script draws, so with scripts off a row offers no control that would
        open it on nothing, and its closed row is whole: the line under its name, its gain, its stars over 30 days,
        and its total."""
        page = self.board(scripts=False)
        self.assertEqual(page.locator("td.wy summary").filter(visible=True).count(), 0)
        row = page.locator(ROWS).first
        for part in ("td.de", "td.gr", "td.mo svg", "td.st"):
            with self.subTest(part):
                self.assertTrue(row.locator(part).is_visible())

    def test_a_row_opened_from_its_chevron_by_the_keyboard_keeps_the_focus_on_its_chevron(self):
        for cards in (False, True):
            with self.subTest(cards=cards):
                page = self.board(cards=cards)
                n = self.place(page)
                chevron = page.locator(ROWS).nth(n).locator("td.wy summary")
                chevron.focus()
                page.keyboard.press("Enter")
                page.locator(ROWS).nth(n).locator("td.wy details[open]:not([aria-busy])").wait_for(state="attached")
                page.evaluate(SETTLE)
                self.assertTrue(chevron.evaluate("summary => summary === document.activeElement"))


if __name__ == "__main__":
    unittest.main()
