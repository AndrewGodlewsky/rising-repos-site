"""A board, or Search, drawn before all of it has arrived does not move when the rest does (#581, #717, #742, #750).

A browser can draw a page while the page is still arriving. Until the first rows were in, a board was too short to
scroll. When the rest came, a browser whose scrollbar takes room from the page, as Chrome's does on Windows and on
the site eval's runner, drew one 15 px wide, and everything on the page, set in the middle of the window, moved
7.5 px to the left. The eval measured that as a layout shift of 0.014 on a slow runner, against its limit of 0.010.

So this serves the example's newest board and holds back its rows until the browser has drawn what comes before them.
Playwright hides scrollbars unless it is told not to, and with them hidden the page never moves.

On a phone the filter over the rows moved in the same way (#717). Its search box comes last in the markup and is drawn
first, so it pushed the star bands and every other control down by 50 px. So this holds the board back there too.

The parts at the right-hand end of the day bar pushed each other to the left as they came (#742). A first mend drew the
bar only when the whole page was in, and it then pushed the rows down. So this holds the board back twice: inside the
bar, and at the rows, by when the bar has to be drawn.

Search moved in the same ways, and once more when its script ran, which waits for the whole page (#750). The line of the
trail stood empty until then and pushed the form down 31 px on a phone. On a desktop the status line held longer words
until then, and Order, which they had pushed on to a line of its own, went back up beside them.
"""

import http.server
import itertools
import threading

from helpers import BuildTest

from sitework.layout import chrome, published

WINDOW = {"width": 1350, "height": 600}
"""A desktop's window, as wide as the site eval's, and short enough that the example's board has to scroll."""

PHONE = {"width": 390, "height": 844}

SCREENS = {320: 700, 390: 1600, 768: 1600, 1440: 1600}
"""The widths Search is held to, each with a height. A tall screen has every part in sight. At 320 px the status line's
first words take a line more than it has room for, below the first screen of a phone that narrow (#723)."""

PLACE = """() => ({
  left: document.querySelector('main').getBoundingClientRect().left,
  scrolls: document.documentElement.scrollHeight > innerHeight,
  scrollbar: innerWidth - document.documentElement.clientWidth,
})"""
"""Where the board's left edge is, whether the page is longer than the window, and the room the scrollbar takes."""

CONTROLS = """() => Object.fromEntries([...document.querySelectorAll('.toolbar > .js-only')]
  .filter(control => control.checkVisibility())
  .map(control => [control.id || control.className, control.getBoundingClientRect().top]))"""
"""How far down the window each of the filter's controls is that a reader can see."""

BAR = """() => Object.fromEntries([...document.querySelectorAll(
    '.strip nav > *, .section-links > *, .strip [role=search]')]
  .filter(part => part.checkVisibility({visibilityProperty: true}))
  .map(part => [part, part.getBoundingClientRect()])
  .map(([part, box]) => [part.role || part.textContent.trim(), [box.left, box.top]]))"""
"""Where each part of the day bar that a reader can see is, by its words, and the search by its role."""

MOVED = """() => {
  const before = window.before ??= new Map();
  return [...document.querySelectorAll('main :is(h1, h2, p, ol, label, input, select, button, a)')].flatMap(part => {
    if (!part.checkVisibility({visibilityProperty: true})) return [];
    const {x, y, height} = part.getBoundingClientRect(), old = before.get(part);
    if (height && y < innerHeight) before.set(part, [x, y]);
    return old && Math.hypot(x - old[0], y - old[1]) >= 1 ? [[part.id || part.textContent.trim(), old, [x, y]]] : [];
  });
}"""
"""Each part of the page that stood on the screen at the last look and is somewhere else now, and where."""

DRAWN = """() => new Promise(drawn => requestAnimationFrame(() => requestAnimationFrame(() => drawn(true))))"""
"""Wait until the browser has drawn what the page holds so far. It draws once between one frame and the next."""


class PageInParts(BuildTest):
    ADDRESS = "/"

    def setUp(self):
        super().setUp()
        self.build_pages("--no-share-images")
        self.page = (self.out / self.ADDRESS[1:] / "index.html").read_bytes()

    def held_back_at(self, *marks: bytes, after: bytes = b"<div class=toolbar>") -> tuple[str, list[threading.Event]]:
        """The page's address, held back from the first of each of `marks` that follows `after`, and what lets it go on
        from each, in the order they come."""
        page, begins, address = self.page, self.page.index(after), self.ADDRESS
        cuts = [page.index(mark, begins) for mark in marks]
        parts = [page[start:end] for start, end in zip([0, *cuts], [*cuts, len(page)], strict=True)]
        rests = [threading.Event() for _ in marks]

        class InParts(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path.partition("?")[0] != address:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(parts[0])
                for rest, part in zip(rests, parts[1:], strict=True):
                    self.wfile.flush()
                    rest.wait(20)
                    self.wfile.write(part)

            def log_message(self, *_):
                """Nothing: a test's output holds no line for each request."""

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), InParts)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        for rest in rests:
            self.addCleanup(rest.set)
        return f"http://127.0.0.1:{server.server_address[1]}{address}", rests


class ABoardThatArrivesInTwoParts(PageInParts):
    def test_a_board_drawn_before_its_rows_arrive_does_not_move_sideways_when_they_do(self):
        from playwright.sync_api import sync_playwright

        address, [rest] = self.held_back_at(b"<tbody")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                channel="chrome", headless=True, ignore_default_args=["--hide-scrollbars"]
            )
            try:
                page = browser.new_page(viewport=WINDOW)
                page.set_default_timeout(10_000)
                page.clock.set_fixed_time(published(self.out))
                page.goto(address, wait_until="commit")
                page.locator(".toolbar").wait_for()
                page.evaluate(DRAWN)
                before = page.evaluate(PLACE)
                rest.set()
                page.wait_for_load_state("load")
                after = page.evaluate(PLACE)
            finally:
                rest.set()
                browser.close()
        self.assertFalse(before["scrolls"], "the first part was long enough to scroll, so this shows nothing")
        self.assertTrue(after["scrolls"], "the whole board was too short to scroll, so this shows nothing")
        self.assertGreater(after["scrollbar"], 0, "this browser's scrollbar takes no room, so this shows nothing")
        self.assertEqual(before["left"], after["left"])

    def test_on_a_phone_no_control_of_the_filter_moves_when_the_search_box_arrives_after_it(self):
        from playwright.sync_api import sync_playwright

        address, [rest] = self.held_back_at(b'<div class="js-only board-query"')
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome", headless=True)
            try:
                page = browser.new_page(viewport=PHONE)
                page.set_default_timeout(10_000)
                page.clock.set_fixed_time(published(self.out))
                page.goto(address, wait_until="commit")
                page.locator(".toolbar > #layout").wait_for(state="attached")
                page.evaluate(DRAWN)
                self.assertEqual(page.locator(".toolbar > .board-query").count(), 0, "the search box was not held back")
                before = page.evaluate(CONTROLS)
                rest.set()
                page.wait_for_load_state("load")
                after = page.evaluate(CONTROLS)
            finally:
                rest.set()
                browser.close()
        self.assertEqual(len(after), 6, after)
        self.assertEqual({control: after[control] for control in before}, before)

    def test_nothing_in_the_day_bar_moves_once_it_is_drawn_and_all_of_it_is_drawn_before_the_rows_arrive(self):
        from playwright.sync_api import sync_playwright

        address, [bar, rows] = self.held_back_at(
            b"<button class=js-only type=button popovertarget=launches", b"<tbody", after=b"<div class=strip>"
        )
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome", headless=True)
            try:
                page = browser.new_page(viewport=WINDOW)
                page.set_default_timeout(10_000)
                page.clock.set_fixed_time(published(self.out))
                page.goto(address, wait_until="commit")
                page.locator(".section-links a").wait_for(state="attached")
                page.evaluate(DRAWN)
                self.assertEqual(page.locator(".strip [role=search]").count(), 0, "the search was not held back")
                first = page.evaluate(BAR)
                bar.set()
                page.locator(".toolbar > #shown").wait_for(state="attached")
                page.evaluate(DRAWN)
                self.assertEqual(page.locator("tbody").count(), 0, "the rows were not held back")
                second = page.evaluate(BAR)
                rows.set()
                page.wait_for_load_state("load")
                whole = page.evaluate(BAR)
            finally:
                bar.set()
                rows.set()
                browser.close()
        self.assertEqual({part: whole.get(part) for part in first}, first)
        self.assertEqual(len(second), 5, second)
        self.assertEqual(whole, second)


class SearchThatArrivesInParts(PageInParts):
    ADDRESS = "/search/"

    # The last part of each row, whose arrival moved those before it, and then the end of the page, each by its
    # selector and its markup.
    LAST = {
        "#trail-reset": b"<button type=button id=trail-reset",
        ".search-go": b"<button type=submit class=search-go",
        "#archive-filters button": b"<button type=submit class=search-page",
        "#trail-list": b"<button type=button id=trail-list",
        "#archive-order": b"<select id=archive-order",
        ".colophon": b"<footer class=colophon",
    }

    def test_no_part_of_a_shared_address_moves_as_the_rest_arrives_or_when_the_script_runs(self):
        shared = ("?q=tables&topic=education/coding-tutorials", "?related=42")
        with chrome() as browser:
            for query, (width, height) in itertools.product(shared, SCREENS.items()):
                with self.subTest(query=query, width=width):
                    address, rests = self.held_back_at(*self.LAST.values(), after=b"<main")
                    page = browser.new_page(viewport={"width": width, "height": height})
                    page.set_default_timeout(10_000)
                    # No answer comes, so whatever moves here moves without one.
                    page.add_init_script("window.fetch = () => new Promise(() => {})")
                    page.goto(address + query, wait_until="commit")
                    page.locator("#trail-steps").wait_for(state="attached")
                    moved = []
                    for part, rest in zip(self.LAST, rests, strict=True):
                        page.evaluate(DRAWN)
                        self.assertEqual(page.locator(part).count(), 0, "this part was not held back")
                        moved += page.evaluate(MOVED)
                        rest.set()
                        page.locator(part).wait_for(state="attached")
                    page.wait_for_load_state("load")
                    page.evaluate(DRAWN)
                    self.assertEqual(moved + page.evaluate(MOVED), [])
                    page.close()
