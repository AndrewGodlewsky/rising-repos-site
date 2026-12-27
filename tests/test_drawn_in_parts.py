"""A board drawn before all of it has arrived does not move when the rest does (#581, #717).

A browser can draw a page while the page is still arriving. Until the first rows were in, a board was too short to
scroll. When the rest came, a browser whose scrollbar takes room from the page, as Chrome's does on Windows and on
the site eval's runner, drew one 15 px wide, and everything on the page, set in the middle of the window, moved
7.5 px to the left. The eval measured that as a layout shift of 0.014 on a slow runner, against its limit of 0.010.

So this serves the example's newest board and holds back its rows until the browser has drawn what comes before them.
Playwright hides scrollbars unless it is told not to, and with them hidden the page never moves.

On a phone the filter over the rows moved in the same way (#717). Its search box comes last in the markup and is drawn
first, so it pushed the star bands and every other control down by 50 px. So this holds the board back there too.
"""

import http.server
import threading

from helpers import BuildTest

from sitework.layout import published

WINDOW = {"width": 1350, "height": 600}
"""A desktop's window, as wide as the site eval's, and short enough that the example's board has to scroll."""

PHONE = {"width": 390, "height": 844}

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

DRAWN = """() => new Promise(drawn => requestAnimationFrame(() => requestAnimationFrame(() => drawn(true))))"""
"""Wait until the browser has drawn what the page holds so far. It draws once between one frame and the next."""


class ABoardThatArrivesInTwoParts(BuildTest):
    def setUp(self):
        super().setUp()
        self.build_pages("--no-share-images")
        self.page = (self.out / "index.html").read_bytes()

    def held_back_at(self, mark: bytes) -> tuple[str, threading.Event]:
        """The address of the newest board, held back from the filter's first `mark` until the event is set."""
        page, held = self.page, self.page.index(mark, self.page.index(b"<div class=toolbar>"))
        rest = threading.Event()

        class InTwoParts(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path != "/":
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page[:held])
                self.wfile.flush()
                rest.wait(20)
                self.wfile.write(page[held:])

            def log_message(self, *_):
                """Nothing: a test's output holds no line for each request."""

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), InTwoParts)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        self.addCleanup(rest.set)
        return f"http://127.0.0.1:{server.server_address[1]}/", rest

    def test_a_board_drawn_before_its_rows_arrive_does_not_move_sideways_when_they_do(self):
        from playwright.sync_api import sync_playwright

        address, rest = self.held_back_at(b"<tbody")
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

        address, rest = self.held_back_at(b'<div class="js-only board-query"')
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
