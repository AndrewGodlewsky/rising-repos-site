"""The not-found page at a board day's address that holds no page (#411).

The host answers every address that holds no page with the not-found page, so a reader who opens the address of a
day whose board is not out yet, of a day between two boards that had none, or of a day before the first board, was
told only that there is no page there, perhaps from a link that was mistyped. The page now says which of the three
it is, and links the board nearest the day. Any other address keeps the page's own text, and so does every address
with scripts off.

What the page shows at an address is something only a browser can say, so these build the example, with a board
added two days after its newest so that one day between two boards has none, serve it as the host does, with the
not-found page and the status 404 at every address that holds no page, and open it in the Chrome the machine already
has, through Playwright, as `tests/test_card_view.py` does.
"""

import functools
import http.server
import threading
import unittest
from pathlib import Path

from helpers import BuildTest, read_json, write_json

from sitebuild import NOT_FOUND
from sitework.layout import chrome

NEWEST, GAP, EARLIER, FIRST = "2026-11-11", "2026-11-10", "2026-11-09", "2026-11-08"
"""The board days of the made-up site, newest first: a board added two days after the example's newest, the day
between them that has no board, and the example's two boards."""

TODAYS = (
    "There is no page at this address",
    "It may be a board day that was never published, or a link that was mistyped.",
    [("/", "the latest daily board"), ("/days/", "every board day")],
)
"""What the not-found page said at every address before #411: its heading, its opening line, and its links, each by
its address and its words."""

SHOWN = """() => {
  const main = document.querySelector('main');
  const shown = element => element.checkVisibility();
  return {
    headings: [...main.querySelectorAll('h1')].filter(shown).map(h => h.textContent.trim()),
    ledes: [...main.querySelectorAll('.lede')].filter(shown).map(p => p.textContent.trim()),
    links: [...main.querySelectorAll('a')].filter(shown)
      .map(a => [a.getAttribute('href'), a.textContent.replace(/\\s+/g, ' ').trim()]),
  };
}"""
"""What the page's main part shows a reader: each heading, each opening line, and each link, by its address and its
words, of those that are drawn."""

FRAMES = """() => {
  let frames = 0;
  window.todaysTextDrawn = false;
  window.framesLooked = false;
  const look = () => {
    const drawn = [...document.querySelectorAll('h1')].filter(h => h.checkVisibility());
    if (drawn.some(h => h.textContent.trim() === 'There is no page at this address')) window.todaysTextDrawn = true;
    frames += 1;
    if (document.readyState === 'complete' && frames > 10) window.framesLooked = true;
    else requestAnimationFrame(look);
  };
  requestAnimationFrame(look);
}"""
"""A script the browser runs in a page before the page's own: before each frame is drawn, from the first, until the
page has loaded and ten frames have passed, it notes whether the frame would show today's heading."""


class Answering(http.server.SimpleHTTPRequestHandler):
    """Hands out the built pages as the host does: a folder's index.html at the folder's address, and the built
    not-found page, with the status 404, at an address that holds no page."""

    def send_error(self, code, message=None, explain=None):
        if code != 404:
            super().send_error(code, message, explain)
            return
        page = (Path(self.directory) / NOT_FOUND).read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def list_directory(self, path):
        """Nothing: a folder with no index.html holds no page."""
        self.send_error(404)

    def log_message(self, *arguments):
        """Nothing: a line for each request would bury the tests' own report."""


class AMissingBoardDay(BuildTest):
    @classmethod
    def setUpClass(cls):
        """One build, served once and opened in one Chrome by every test. The example's newest board is given again
        as a board two days later, so that the day between them has none."""
        shared = cls()
        BuildTest.setUp(shared)
        cls.addClassCleanup(shared.doCleanups)
        board = read_json(shared.board_file(EARLIER))
        at = "2026-11-11T23:30:06Z"
        write_json(
            shared.board_file(NEWEST),
            {**board, "board_day": NEWEST, "published_at": at, "daily_job_started_at": at},
        )
        index = read_json(shared.index)
        entries = [{"board_day": NEWEST, "row_count": len(board["rows"])}, *index["board_days"]]
        write_json(shared.index, {**index, "board_days": entries})
        shared.build_pages()
        handler = functools.partial(Answering, directory=str(shared.out))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.addClassCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        cls.site = f"http://127.0.0.1:{server.server_address[1]}"
        cls.browser = cls.enterClassContext(chrome())

    def setUp(self):
        """Nothing: the class's build serves every test, and none of them changes it."""

    def open(self, path: str, *, scripts: bool = True, before: str | None = None):
        """The page at the site's address `path`, in a browser of its own, with scripts on or off, and with the
        script `before` run in it ahead of the page's own. The site answers 404, as the host does."""
        context = self.browser.new_context(viewport={"width": 1440, "height": 900}, java_script_enabled=scripts)
        self.addCleanup(context.close)
        context.set_default_timeout(10_000)
        if before:
            context.add_init_script(f"({before})()")
        page = context.new_page()
        answer = page.goto(self.site + path, wait_until="load")
        self.assertEqual(answer.status, 404, path)
        return page

    def shown(self, path: str, **options) -> tuple:
        shown = self.open(path, **options).evaluate(SHOWN)
        (heading,) = shown["headings"]
        (lede,) = shown["ledes"]
        return heading, lede, [tuple(link) for link in shown["links"]]

    def test_the_day_after_the_newest_says_its_board_is_not_out_yet_and_when_and_links_the_newest_board(self):
        """The plan's criterion 1: the address of the day after the newest board, the one a reader most often guesses
        or shares before its board is out, names the day, says when boards come out, and links the newest board."""
        self.assertEqual(
            self.shown("/days/2026-11-12/"),
            (
                "No board for 12 November 2026 yet",
                "Each day's board is published in the early hours of that day, by 8:00 am New York time.",
                [("/days/2026-11-11/", "the newest board, for 11 November 2026"), ("/days/", "every board day")],
            ),
        )

    def test_a_later_day_says_its_board_is_not_out_yet_and_links_the_newest_board(self):
        """The plan's criterion 2: a later day than that is not one the page holds, so it is "this day" (P22)."""
        for path in ("/days/2026-11-13/", "/days/2027-01-05"):
            with self.subTest(path):
                self.assertEqual(
                    self.shown(path),
                    (
                        "No board for this day yet",
                        "Each day's board is published in the early hours of that day, by 8:00 am New York time.",
                        [
                            ("/days/2026-11-11/", "the newest board, for 11 November 2026"),
                            ("/days/", "every board day"),
                        ],
                    ),
                )

    def test_a_day_with_no_board_between_two_says_none_was_published_and_links_both_boards(self):
        """The plan's criterion 3."""
        self.assertEqual(
            self.shown(f"/days/{GAP}/"),
            (
                "No board was published for 10 November 2026",
                "History marks it as a day with no board.",
                [
                    ("/days/2026-11-09/", "‹ 9 November 2026"),
                    ("/days/2026-11-11/", "11 November 2026 ›"),
                    ("/days/", "every board day"),
                ],
            ),
        )

    def test_a_day_before_the_first_board_says_boards_start_on_its_day_and_links_it(self):
        """The plan's criterion 4."""
        for path in ("/days/2026-11-07/", "/days/2025-01-01/"):
            with self.subTest(path):
                self.assertEqual(
                    self.shown(path),
                    (
                        "Boards start on 8 November 2026",
                        "There is no board for a day before the first.",
                        [("/days/2026-11-08/", "the first board, for 8 November 2026"), ("/days/", "every board day")],
                    ),
                )

    def test_a_malformed_day_or_another_address_shows_the_text_it_showed_before(self):
        """The plan's criterion 5: an impossible date, a date in another shape, a day with more after it, and an
        address that is not a board day's."""
        for path in (
            "/days/2026-13-45/",
            "/days/2026-02-30/",
            "/days/2026-11-1/",
            "/days/12-11-2026/",
            "/days/2026-11-12/more/",
            "/no-page-is-at-this-address/",
        ):
            with self.subTest(path):
                self.assertEqual(self.shown(path), TODAYS)

    def test_with_scripts_off_a_missing_board_days_address_shows_the_text_it_showed_before(self):
        """The plan's criterion 6: the page is whole without its script (P3)."""
        for path in ("/days/2026-11-12/", f"/days/{GAP}/", "/days/2026-11-07/"):
            with self.subTest(path):
                page = self.open(path, scripts=False)
                headings = page.get_by_role("main").get_by_role("heading", level=1)
                self.assertEqual(headings.all_inner_texts(), [TODAYS[0]])
                links = page.get_by_role("main").get_by_role("link")
                self.assertEqual(
                    [(link.get_attribute("href"), link.inner_text()) for link in links.all()],
                    TODAYS[2],
                )

    def test_the_message_is_in_place_before_the_page_is_first_drawn(self):
        """The plan's criterion 8: no frame shows today's heading before the message takes its place, so nothing on
        the page moves (P11). At an address that is not a board day's, the same look sees today's heading drawn."""
        for path, drawn in (
            ("/days/2026-11-12/", False),
            (f"/days/{GAP}/", False),
            ("/days/2026-11-07/", False),
            ("/no-page-is-at-this-address/", True),
        ):
            with self.subTest(path):
                page = self.open(path, before=FRAMES)
                page.wait_for_function("() => window.framesLooked")
                self.assertIs(page.evaluate("() => window.todaysTextDrawn"), drawn)


if __name__ == "__main__":
    unittest.main()
