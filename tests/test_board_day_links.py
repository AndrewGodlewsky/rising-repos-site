"""Where an opened row's links to board days lead (#462).

An opened row links to the other boards its repository was on in three places: the cells of its strip of the last 30
board days, the dates of its table of the boards it was on, and the list "Show all earlier boards" brings. Each led
to the board day alone, which opened at its top with no row opened, so a reader who followed one had to look for the
repository among up to some 350 rows. Each now names the repository in `?open=`, as a search result's board day and
a month's best rank do, and the board followed opens its row and brings it into view. A board lists a repository
renamed since by its earlier name, which is the name `?open=` has to give there: the build writes it into the board
day's `history.json`, for the boards older than the 30 as well, since the query service's history of a repository
gives each board day and rank and no name.

What the build writes is read as data. Where a link leads, and what the board followed does with it, is something only
a browser can say, so the rest open the newest board in the Chrome the machine already has, through Playwright, built
from the tests' own copy of the data contract's example, served from this machine alone, with the browser's clock set
to the newest board's publish time.
"""

import json
import unittest

from helpers import BuildTest, read_json
from playwright.sync_api import expect
from test_progressive_board import make_rows

from sitebuild import History, board_day_page, history_file
from sitework.layout import chrome, published, served

NEWEST, OLDER = "2026-11-09", "2026-11-08"

PHONE, DESKTOP = 390, 1440

RENAMED = "example-org/was-repo-002"
"""The name the earlier board lists the newest board's second row by: it was renamed since."""

EARLIER, EARLIEST = "2026-08-11", "2026-08-10"
"""Two board days older than the example's, which the query service's history gives for the newest board's second
row: on the first it was listed by its earlier name, and on the second the build knows no name for it."""

BEFORE = "And 2 boards before 8 Nov, the first on 10 Aug 2026. Its best rank on any board: 1."
"""The line of those two boards under the row's table, as the build words it."""


def day_of(number: int) -> str:
    """The board day of the board at `number`, of 40 boards a day apart, newest first, as test_history.py dates them."""
    return f"2026-{10 + (40 - number) // 31:02d}-{(40 - number) % 31 + 1:02d}"


class TheNamesTheBoardsListed(unittest.TestCase):
    def test_a_board_that_listed_the_repository_under_another_name_gives_that_name_for_its_board_day(self):
        """A repository that a board listed under another name is named on that board by it, so the build gives it
        for that board day, one of the 30 or older, and gives none for a board that listed it by the same name in
        any case, which `?open=` matches as it is. A row never listed by another name gives none at all."""
        names = {0: "o/new", 1: "o/new", 5: "O/NEW", 10: "o/old", 35: "o/older"}
        boards = [
            {
                "board_day": day_of(number),
                "rows": [{"rank": 1, "github_id": 7, "full_name": names[number], "stars": 500}]
                + [{"rank": 2, "github_id": 8, "full_name": "o/same", "stars": 400}]
                if number in names
                else [],
            }
            for number in range(40)
        ]
        renamed, same = history_file(boards, History(boards), 0)["rows"]
        self.assertEqual(renamed["named"], {day_of(10): "o/old", day_of(35): "o/older"})
        self.assertNotIn("named", same)


class TheLinksOfAnOpenedRow(BuildTest):
    @classmethod
    def setUpClass(cls):
        """One build, served once and opened in one Chrome by every test. The newest board lists 65 rows. The board
        day before lists the same 65 in another order: the newest board's third row first, its second 59th under the
        name it had then, and its first 60th, past the 50 rows a board shows before it loads the rest."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        rows = make_rows(65)
        shared.write_board({**read_json(shared.board_file(NEWEST)), "rows": rows})
        earlier = rows[2:3] + rows[3:60] + [{**rows[1], "full_name": RENAMED}] + rows[0:1] + rows[60:]
        ranked = [{**row, "rank": rank} for rank, row in enumerate(earlier, start=1)]
        shared.write_board({**read_json(shared.board_file(OLDER)), "state": "rows", "rows": ranked})
        shared.build_pages()
        cls.built = shared.out
        cls.names = [row["full_name"] for row in rows]
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def board(self, width: int = DESKTOP, cards: bool = False, opened: int = 0):
        """The newest board on a screen `width` pixels wide, in the cards or the list, with its row at `opened`,
        counted from 0, opened as a reader opens it, once its table has arrived. The page is closed with its
        context."""
        context = self.browser.new_context(viewport={"width": width, "height": 900})
        self.addCleanup(context.close)
        if cards:
            context.add_init_script("localStorage.setItem('layout', 'cards')")
        page = context.new_page()
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        page.goto(self.site, wait_until="load")
        row = page.locator("table.chart > tbody > tr").nth(opened)
        row.locator("summary").first.click()
        row.locator(".op table").wait_for()
        return row

    def followed(self, row, name: str):
        """Follow the opened `row`'s date of the board day before in its table, and give, on the board it leads to,
        the row of the repository the board lists as `name`."""
        page = row.page
        row.locator(".op table a").last.click()
        page.wait_for_url(f"**/days/{OLDER}/**")
        return page.locator("table.chart > tbody > tr", has=page.locator(f"th.re a[href='https://github.com/{name}']"))

    def assertOpenedInView(self, landed, rank: int) -> None:
        """The row `landed` is the one ranked `rank`, it is opened, and its line is in the window."""
        expect(landed.locator("td.wy details[data-drawn]")).to_have_count(1)
        self.assertTrue(landed.locator("td.wy details").evaluate("details => details.open"))
        self.assertEqual(landed.locator("td.rk").text_content().strip(), str(rank))
        expect(landed.locator("th.re")).to_be_in_viewport()

    def test_each_strip_cell_and_table_date_links_its_board_day_with_the_row_named_as_that_board_listed_it(self):
        """The strip's cells and the table's dates, the board being viewed among them, each lead to their board day
        with the repository named in `?open=` as that board listed it: the second row by its earlier name on the
        board before."""
        for opened, before in ((0, self.names[0]), (1, RENAMED)):
            with self.subTest(self.names[opened]):
                row = self.board(opened=opened)
                strip = row.locator(".op .run-days a").evaluate_all("links => links.map(a => a.getAttribute('href'))")
                table = row.locator(".op table a").evaluate_all("links => links.map(a => a.getAttribute('href'))")
                self.assertEqual(strip, [f"/days/{OLDER}/?open={before}", f"/days/{NEWEST}/?open={self.names[opened]}"])
                self.assertEqual(table, list(reversed(strip)))

    def test_each_earlier_board_shown_links_its_board_day_with_the_row_named_as_that_board_listed_it(self):
        """A row on boards older than the 30 shows them when asked, from the query service's history. Each leads to
        its board day with the repository named in `?open=` as that board listed it, where the board day's
        history.json gives a name, and by its name on this board where it gives none. The example holds two boards,
        so the line of older boards and the name are written into the built file, as the build words them."""
        path = self.built / board_day_page(NEWEST).replace("index.html", "history.json")
        kept = path.read_text(encoding="utf-8")
        self.addCleanup(path.write_text, kept, encoding="utf-8")
        history = json.loads(kept)
        history["rows"][1]["before"] = BEFORE
        history["rows"][1]["named"] = {EARLIER: RENAMED}
        path.write_text(json.dumps(history), encoding="utf-8")
        answer = {"repository": {"history": [{"board_day": EARLIEST, "rank": 3}, {"board_day": EARLIER, "rank": 1}]}}
        row = self.board(opened=1)
        row.page.route("**/api/repo/**", lambda route: route.fulfill(json=answer))
        row.get_by_role("button", name="Show all earlier boards").click()
        listed = row.locator(".earlier-list a")
        expect(listed).to_have_count(2)
        self.assertEqual(
            listed.evaluate_all("links => links.map(a => a.getAttribute('href'))"),
            [f"/days/{EARLIER}/?open={RENAMED}", f"/days/{EARLIEST}/?open={self.names[1]}"],
        )

    def test_a_board_that_listed_the_repository_under_an_earlier_name_opens_its_row_by_that_name(self):
        """The newest board's second row was listed on the board before by its earlier name, 59th."""
        self.assertOpenedInView(self.followed(self.board(opened=1), RENAMED), 59)

    def test_a_board_day_where_it_ranked_past_50_opens_with_its_row_opened_and_in_view_in_the_list_and_the_cards(self):
        """The newest board's first row was 60th on the board before, among the rows it loads once asked for them."""
        for width in (DESKTOP, PHONE):
            for cards in (False, True):
                with self.subTest(width=width, cards=cards):
                    self.assertOpenedInView(self.followed(self.board(width, cards, 0), self.names[0]), 60)

    def test_a_board_day_where_it_ranked_in_the_first_50_opens_with_its_row_opened_and_in_view(self):
        """The newest board's third row was first on the board before, in the list and in the cards."""
        for width in (DESKTOP, PHONE):
            for cards in (False, True):
                with self.subTest(width=width, cards=cards):
                    self.assertOpenedInView(self.followed(self.board(width, cards, 2), self.names[2]), 1)

    def test_the_strips_cells_stay_out_of_the_keyboards_path_and_the_tables_dates_stay_in_it(self):
        """P14: the strip is hidden from a screen reader and its cells from the keyboard, since the table beside it
        gives each of its links again, and each of the table's dates is in the keyboard's path."""
        row = self.board()
        cells = row.locator(".op .run-days a")
        dates = row.locator(".op table a")
        self.assertEqual(cells.evaluate_all("links => links.map(a => a.tabIndex)"), [-1, -1])
        self.assertEqual(dates.evaluate_all("links => links.map(a => a.tabIndex)"), [0, 0])
        dates.first.focus()
        row.page.keyboard.press("Tab")
        self.assertEqual(
            row.page.evaluate("document.activeElement.getAttribute('href')"), dates.last.get_attribute("href")
        )


if __name__ == "__main__":
    unittest.main()
