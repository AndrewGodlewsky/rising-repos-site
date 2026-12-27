"""The address a row opened on the root leaves in the bar (#490).

An opened row names itself in the address, as `?open=` and its name, so that a reader can share it (#238). The
root shows whichever board is newest, so a row's `?open=` on the root named the row only until the next board day
was out: the same address then opened the next board, and no row. A row opened on the root now leaves the board
day's own address, `/days/<board day>/?open=<owner>/<name>`, which keeps its board for good (B6), and closing it
gives the root's address back. Back and Forward step through the views as before, and a board day's own page
writes its own address, as it did.

What the address is, and what a page opened at it shows, are things only a browser can say, so these open the
pages in the Chrome the machine already has. Two builds are served: the example, whose newest board is FIRST, and
the same with a later board, LATER, which lists every row of FIRST but its first, so that the root of the second
build no longer holds the row a reader opened on the root of the first. In both, the board before FIRST lists two
of its rows, so that New has rows to choose.
"""

import unittest
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlsplit

from helpers import BuildTest, read_json, write_json

from sitework.layout import chrome, published, served

BEFORE, FIRST, LATER = "2026-11-08", "2026-11-09", "2026-11-10"

ADDRESS = "() => location.pathname + location.search"

BOARD_DAY = "() => document.querySelector('#board time').getAttribute('datetime')"
"""The board day the page's heading names."""

OPENED = """() => [...document.querySelectorAll("table.chart > tbody > tr")]
  .filter((row) => row.querySelector("td.wy details[open]"))
  .map((row) => row.querySelector(".re a").textContent.trim())"""
"""The name of each row that is opened, as its line gives it."""


class TheAddressOfAnOpenedRow(BuildTest):
    @classmethod
    def setUpClass(cls):
        """Two builds, each served once, and one Chrome for every test: the example, and the example with a later
        board day that leaves out the first row of FIRST. In both, the example's board before FIRST lists two of
        its rows, the third and the fifth, so that New is told on FIRST and its first row is New."""
        first = cls.example()
        first.build_pages()
        cls.rows = read_json(first.board_file(FIRST))["rows"]
        later = cls.example()
        board = read_json(later.board_file(FIRST))
        at = "2026-11-11T00:41:07Z"
        rows = [{**row, "rank": rank} for rank, row in enumerate(board["rows"][1:], start=1)]
        write_json(
            later.board_file(LATER),
            {**board, "board_day": LATER, "published_at": at, "daily_job_started_at": at, "rows": rows},
        )
        index = read_json(later.index)
        entries = [{"board_day": LATER, "row_count": len(rows)}, *index["board_days"]]
        write_json(later.index, {**index, "board_days": entries})
        later.build_pages()
        cls.first, cls.later = first.out, later.out
        cls.site = cls.enterClassContext(served(cls.first))
        cls.later_site = cls.enterClassContext(served(cls.later))
        cls.browser = cls.enterClassContext(chrome())

    @classmethod
    def example(cls) -> BuildTest:
        """A copy of the example to build, whose board before FIRST lists FIRST's third and fifth rows."""
        made = cls()
        made.setUp()
        cls.addClassCleanup(made.doCleanups)
        rows = read_json(made.board_file(FIRST))["rows"]
        before = read_json(made.board_file(BEFORE))
        made.write_board({**before, "state": "rows", "rows": [rows[2], rows[4]]})
        return made

    def open(self, path: str = "/", built=None, site: str | None = None):
        """The page at `path` of a served build, on a screen 1440 by 900 pixels, with the clock just after its newest
        board was published, so that no page hides its board."""
        page = self.browser.new_page(viewport={"width": 1440, "height": 900})
        page.set_default_timeout(10_000)
        self.addCleanup(page.close)
        page.clock.set_fixed_time(datetime.fromisoformat(published(built or self.first)) + timedelta(minutes=5))
        page.goto((site or self.site) + path, wait_until="load")
        return page

    def toggle(self, page, at: int = 0):
        """Open or close the row at `at` by its chevron, and wait until what it opens on is drawn."""
        row = page.locator("table.chart > tbody > tr").nth(at)
        row.locator("td.wy summary").click()
        row.locator("td.wy details[data-drawn]").wait_for()
        return row

    def at(self, page, address: str):
        """Wait until the address in the bar is `address`, its path and its query, and say whether it came."""
        page.wait_for_function(f"(address) => ({ADDRESS})() === address", arg=address)
        return page.evaluate(ADDRESS)

    def test_a_row_opened_on_the_root_leaves_the_board_days_own_address_in_the_bar(self):
        page = self.open()
        self.toggle(page)
        there = urlsplit(page.evaluate(ADDRESS))
        self.assertEqual(there.path, f"/days/{FIRST}/")
        self.assertEqual(parse_qs(there.query), {"open": [self.rows[0]["full_name"]]})

    def test_that_address_opens_the_same_row_on_the_same_board_after_a_later_board_day_is_out(self):
        page = self.open()
        self.toggle(page)
        address = page.evaluate(ADDRESS)
        # The later build's root has moved on to LATER, which does not list the row.
        root = self.open(built=self.later, site=self.later_site)
        self.assertEqual(root.evaluate(BOARD_DAY), LATER)
        shared = self.open(address, built=self.later, site=self.later_site)
        shared.locator("td.wy details[open]").first.wait_for()
        self.assertEqual(shared.evaluate(BOARD_DAY), FIRST)
        self.assertEqual(shared.evaluate(OPENED), [self.rows[0]["full_name"]])

    def test_an_old_link_to_a_row_on_the_root_opens_the_row_and_leaves_the_board_days_own_address(self):
        """The query is right as it came, and only the path is not (#554)."""
        query = f"?open={self.rows[0]['full_name'].replace('/', '%2F')}"
        page = self.open(f"/{query}")
        self.at(page, f"/days/{FIRST}/{query}")
        self.assertEqual(page.evaluate(OPENED), [self.rows[0]["full_name"]])

    def test_closing_the_row_on_the_root_gives_back_the_roots_address_with_the_view_kept(self):
        page = self.open()
        page.click('#kinds button[data-kind="new"]')
        self.at(page, "/?show=new")
        shown = page.locator("table.chart > tbody > tr:not([hidden])").first
        shown.locator("td.wy summary").click()
        shown.locator("td.wy details[data-drawn]").wait_for()
        shown.locator("td.wy summary").click()
        self.assertEqual(self.at(page, "/?show=new"), "/?show=new")

    def test_back_and_forward_on_the_root_step_through_its_views_at_the_board_days_address(self):
        page = self.open()
        name = self.rows[0]["full_name"]
        self.toggle(page)
        opened = f"/days/{FIRST}/?open={name.replace('/', '%2F')}"
        self.at(page, opened)
        page.click('#kinds button[data-kind="new"]')
        chosen = f"/days/{FIRST}/?show=new&open={name.replace('/', '%2F')}"
        self.at(page, chosen)
        page.go_back()
        self.assertEqual(self.at(page, opened), opened)
        self.assertEqual(page.locator('#kinds button[aria-pressed="true"]').get_attribute("data-kind"), "")
        self.assertEqual(page.evaluate(OPENED), [name])
        page.go_forward()
        self.assertEqual(self.at(page, chosen), chosen)
        self.assertEqual(page.locator('#kinds button[aria-pressed="true"]').get_attribute("data-kind"), "new")

    def test_a_row_opened_and_closed_on_a_board_days_own_page_keeps_that_pages_address(self):
        own = f"/days/{FIRST}/"
        page = self.open(own)
        self.toggle(page)
        there = urlsplit(page.evaluate(ADDRESS))
        self.assertEqual((there.path, parse_qs(there.query)), (own, {"open": [self.rows[0]["full_name"]]}))
        page.locator("table.chart > tbody > tr").first.locator("td.wy summary").click()
        self.assertEqual(self.at(page, own), own)


if __name__ == "__main__":
    unittest.main()
