"""A board drawn before all of it has arrived does not move when the rest does (#581).

A browser can draw a page while the page is still arriving. Until the first rows were in, a board was too short to
scroll. When the rest came, a browser whose scrollbar takes room from the page, as Chrome's does on Windows and on
the site eval's runner, drew one 15 px wide, and everything on the page, set in the middle of the window, moved
7.5 px to the left. The eval measured that as a layout shift of 0.014 on a slow runner, against its limit of 0.010.

So this serves the example's newest board and holds back its rows until the browser has drawn what comes before them.
Playwright hides scrollbars unless it is told not to, and with them hidden the page never moves.
"""

import http.server
import threading

from helpers import BuildTest

from sitework.layout import published

WINDOW = {"width": 1350, "height": 600}
"""A desktop's window, as wide as the site eval's, and short enough that the example's board has to scroll."""

PLACE = """() => ({
  left: document.querySelector('main').getBoundingClientRect().left,
  scrolls: document.documentElement.scrollHeight > innerHeight,
  scrollbar: innerWidth - document.documentElement.clientWidth,
})"""
"""Where the board's left edge is, whether the page is longer than the window, and the room the scrollbar takes."""

DRAWN = """() => new Promise(drawn => requestAnimationFrame(() => requestAnimationFrame(() => drawn(true))))"""
"""Wait until the browser has drawn what the page holds so far. It draws once between one frame and the next."""


class ABoardThatArrivesInTwoParts(BuildTest):
    def setUp(self):
        super().setUp()
        self.build_pages("--no-share-images")
        page = (self.out / "index.html").read_bytes()
        rows = page.index(b"<tbody")
        self.rest = threading.Event()
        rest = self.rest

        class InTwoParts(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path != "/":
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page[:rows])
                self.wfile.flush()
                rest.wait(20)
                self.wfile.write(page[rows:])

            def log_message(self, *_):
                """Nothing: a test's output holds no line for each request."""

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), InTwoParts)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        self.addCleanup(self.rest.set)
        self.address = f"http://127.0.0.1:{server.server_address[1]}/"

    def test_a_board_drawn_before_its_rows_arrive_does_not_move_sideways_when_they_do(self):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                channel="chrome", headless=True, ignore_default_args=["--hide-scrollbars"]
            )
            try:
                page = browser.new_page(viewport=WINDOW)
                page.set_default_timeout(10_000)
                page.clock.set_fixed_time(published(self.out))
                page.goto(self.address, wait_until="commit")
                page.locator(".toolbar").wait_for()
                page.evaluate(DRAWN)
                before = page.evaluate(PLACE)
                self.rest.set()
                page.wait_for_load_state("load")
                after = page.evaluate(PLACE)
            finally:
                self.rest.set()
                browser.close()
        self.assertFalse(before["scrolls"], "the first part was long enough to scroll, so this shows nothing")
        self.assertTrue(after["scrolls"], "the whole board was too short to scroll, so this shows nothing")
        self.assertGreater(after["scrollbar"], 0, "this browser's scrollbar takes no room, so this shows nothing")
        self.assertEqual(before["left"], after["left"])
