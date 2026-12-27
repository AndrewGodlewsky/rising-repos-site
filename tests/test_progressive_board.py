"""Progressive board tail loading past INITIAL_ROWS and bucketed summary prefetching
(docs/adr/0011, AndrewGodlewsky/RisingRepos#387).

Checks that boards over 50 rows keep initial load to 1 HTTP request and 50 inline rows while seamlessly loading
`more-rows.json` on search, filter, Ctrl+F, or deep-linked `?open=`, that hover prefetch debounces pointer sweeps,
that scripts-off readers get a styled continuation page at `/days/<day>/more/` (at 390 px width with notices), and
that transient fetch failures retry or degrade gracefully.
"""

import re
import unittest

from helpers import BuildTest, read_json, write_json
from test_page_weight import with_redesign_fields

from sitebuild import INITIAL_ROWS, board_day_more_page, board_day_page, summary_bucket, summary_bucket_path
from sitework.layout import chrome, published, served

NEWEST = "2026-11-09"
OLDER = "2026-11-08"
TAIL_COUNT = 65
PHONE, DESKTOP = 390, 1440


def make_rows(count: int) -> list[dict]:
    """Deterministic scored rows with a hostile-markup description past `INITIAL_ROWS`."""
    rows = []
    for rank in range(1, count + 1):
        desc = (
            'Tail <script>alert("xss")</script><img src=x onerror=alert(1)> finder-needle'
            if rank == 60
            else f"Repository description number {rank} for testing."
        )
        rows.append(
            with_redesign_fields(
                {
                    "rank": rank,
                    "github_id": 880000000 + rank,
                    "full_name": f"example-org/repo-{rank:03d}",
                    "description": desc,
                    "language": "Rust" if rank == 60 else "Python",
                    "stars": 5000 - rank * 10,
                    "baseline": 2.0,
                    "divided_by": 2.0,
                    "recent_stars": 100,
                    "recent_days": 2,
                    "days_left_out": 0,
                    "excess": 96.0,
                    "score": 25.0,
                    "recent_forks": 3,
                }
            )
        )
    return rows


class ProgressiveBoardLoading(BuildTest):
    def build_split_board(self, activity: dict | None = None) -> None:
        """Build a newest board of `TAIL_COUNT` rows, and the board before it with the same rows, the first row's
        activity on GitHub `activity`, and summaries for ranks 1 to 5 and 60."""
        board = read_json(self.board_file())
        rows = make_rows(TAIL_COUNT)
        rows[0] = {**rows[0], "activity": activity}
        self.write_board({**board, "rows": rows})
        # Also populate the earlier board day so earlier-board continuation pages (with notices) can be checked.
        older = read_json(self.board_file(OLDER))
        self.write_board({**older, "state": "rows", "rows": rows})
        # Attach summaries to ranks 1-5 and rank 60 so hover debounce and tail-row summary bucket fetching are tested.
        shard_path = self.data / "summaries" / "months" / "2026-11" / "summaries.json"
        shard = read_json(shard_path)
        for rank_idx in (0, 1, 2, 3, 4, 59):
            item = rows[rank_idx]
            shard["summaries"].append(
                {
                    "github_id": item["github_id"],
                    "board_day": NEWEST,
                    "headline": f"Rank {item['rank']} summary headline.",
                    "what_it_is": f"Explains what rank {item['rank']} does.",
                    "how": "Streams rows on demand.",
                    "groups": ["api-tools/api-clients"],
                    "model": "meta/muse-ember",
                    "summarised_at": "2026-11-09T12:00:00Z",
                }
            )
        shard["summaries"].sort(key=lambda item: item["github_id"])
        write_json(shard_path, shard)
        self.build_pages()

    def test_the_continuation_pages_rows_offer_nothing_to_open(self):
        """#487: an opened row is drawn by the board's script, which the continuation page does not run, so its rows
        hold no disclosure, and each keeps an empty cell under the heading of one."""
        self.build_split_board()
        html = (self.out / board_day_more_page(NEWEST)).read_text(encoding="utf-8")
        self.assertNotIn("<details", html)
        self.assertEqual(html.count("<td class=wy role=cell></td>"), TAIL_COUNT - INITIAL_ROWS)

    def test_a_continuation_page_asks_search_engines_not_to_index_it_but_to_follow_its_links(self):
        """#679: the continuation page is left out of the sitemap, so it says so to a crawler as well, while the
        board day's own page stays indexable."""
        self.build_split_board()
        more = (self.out / board_day_more_page(NEWEST)).read_text(encoding="utf-8").split("</head>")[0]
        self.assertEqual(more.count('name="robots"'), 1)
        self.assertIn('<meta name="robots" content="noindex, follow">', more)
        self.assertNotIn('name="robots"', (self.out / board_day_page(NEWEST)).read_text(encoding="utf-8"))
        self.assertNotIn("/more/", (self.out / "sitemap.xml").read_text(encoding="utf-8"))

    def test_a_board_over_initial_rows_splits_into_inline_rows_more_json_and_continuation_page(self):
        self.build_split_board()
        more_page = self.out / board_day_more_page(NEWEST)
        more_json = self.out / board_day_page(NEWEST).replace("index.html", "more-rows.json")
        self.assertTrue(more_page.is_file())
        self.assertTrue(more_json.is_file())
        payload = read_json(more_json)
        self.assertTrue(payload["explained"])
        self.assertEqual(len(payload["rows"]), TAIL_COUNT - INITIAL_ROWS)
        self.assertEqual(payload["rows"][0]["r"], INITIAL_ROWS + 1)
        self.assertEqual(payload["rows"][-1]["r"], TAIL_COUNT)

    def test_until_its_later_rows_arrive_a_board_says_how_many_of_its_rows_are_shown_and_then_that_it_has_no_more(self):
        """Before the first scroll a board over 50 rows holds its first 50, so a screen reader hears "50 of 65 shown"
        and not that all 65 are. Once its later rows arrive the board says "All 65 shown", and its table no longer
        names a file of rows still to fetch, which is how the owner's tests know that the board has every row (#479)."""
        self.build_split_board()
        with served(self.out) as site, chrome() as browser:
            page = browser.new_page(viewport={"width": DESKTOP, "height": 900})
            page.clock.set_fixed_time(published(self.out))
            page.goto(site, wait_until="networkidle")
            table = page.locator("table.chart")
            self.assertEqual(page.locator("#shown").text_content(), f"{INITIAL_ROWS} of {TAIL_COUNT} shown")
            self.assertIsNotNone(table.get_attribute("data-more"))
            page.mouse.wheel(0, 300)
            page.locator("table.chart > tbody > tr").nth(TAIL_COUNT - 1).wait_for(state="attached")
            page.locator("table.chart:not([data-more])").wait_for(state="attached", timeout=5000)
            self.assertEqual(page.locator("#shown").text_content(), f"All {TAIL_COUNT} shown")
            page.close()

    def test_while_its_later_rows_are_on_their_way_the_boards_table_is_busy_and_not_once_they_are_in(self):
        """A filter chosen in the address fetches a long board's later rows. While they are on their way the board
        shows only the matches among its first rows, so its table says it is busy, and a screen reader, or the owner's
        tests, wait for the rest; once they are in, it is busy no longer (#479)."""
        self.build_split_board()
        with served(self.out) as site, chrome() as browser:
            page = browser.new_page(viewport={"width": DESKTOP, "height": 900})
            page.clock.set_fixed_time(published(self.out))
            busy_in_flight: list[str | None] = []

            def check_busy(route):
                busy_in_flight.append(page.locator("table.chart").get_attribute("aria-busy"))
                route.continue_()

            page.route("**/more-rows.json", check_busy)
            page.goto(f"{site}/?lang=Rust", wait_until="domcontentloaded")
            page.locator("table.chart:not([data-more])").wait_for(state="attached", timeout=5000)
            self.assertEqual(busy_in_flight, ["true"])
            self.assertIsNone(page.locator("table.chart").get_attribute("aria-busy"))
            page.close()

    def test_idle_load_makes_no_tail_fetch_while_ctrl_f_search_and_open_load_tail_and_bucketed_summary(self):
        self.build_split_board()
        rank60_id = 880000060
        rank60_bucket = summary_bucket(rank60_id)
        with served(self.out) as site, chrome() as browser:
            # 1. Idle load stays at 1 request (no more-rows.json or history.json) and keeps All 65 visible.
            page = browser.new_page(viewport={"width": DESKTOP, "height": 900})
            page.clock.set_fixed_time(published(self.out))
            fetched: list[str] = []
            page.on("request", lambda req: fetched.append(req.url))
            page.goto(site, wait_until="networkidle")
            self.assertEqual(page.locator("table.chart > tbody > tr").count(), INITIAL_ROWS)
            self.assertEqual(page.locator("#count-all").text_content(), str(TAIL_COUNT))
            self.assertFalse(any("more-rows.json" in u or "history.json" in u for u in fetched))
            self.assertFalse(page.locator("#more-rows-note").is_visible())

            # 2. Quick pointer sweep across inline rows does not fire summary bucket fetches (hover dwell debounce).
            #    The page's clock stands still but for the 50 ms given to each row, under the dwell of 75 ms, and for
            #    more than the dwell once the pointer has left: on a loaded machine one move took longer than the dwell.
            boxes = page.evaluate(
                "() => [...document.querySelectorAll('table.chart > tbody > tr')].slice(0, 5)"
                ".map(tr => { const r = tr.getBoundingClientRect();"
                " return [r.left + r.width / 2, r.top + r.height / 2]; })"
            )
            page.clock.pause_at(published(self.out))
            for x, y in boxes:
                page.mouse.move(x, y)
                page.clock.run_for(50)
            page.mouse.move(0, 0)
            page.clock.run_for(120)
            page.wait_for_timeout(120)
            self.assertFalse(any("/summaries/" in u for u in fetched))
            page.clock.resume()

            # 3. Pressing Ctrl+F seamlessly loads the remaining rows into the DOM with safe text escaping.
            page.keyboard.press("Control+f")
            page.locator("table.chart > tbody > tr").nth(TAIL_COUNT - 1).wait_for()
            self.assertEqual(page.locator("table.chart > tbody > tr").count(), TAIL_COUNT)
            row60 = page.locator("table.chart > tbody > tr").nth(59)
            # Its summary's headline stands in its line, and its own description, which holds markup, in the line's
            # data-d, as text, for the search (#487).
            self.assertEqual(row60.locator("td.de").text_content(), "Rank 60 summary headline.")
            self.assertIn('<script>alert("xss")</script>', row60.locator("td.de").get_attribute("data-d"))
            self.assertEqual(row60.locator("td.de script, td.de img").count(), 0)

            # 4. Dwelling over rank 60 prefetches lean history.json and its /summaries/<bucket>.json before click.
            row60.hover()
            page.wait_for_timeout(150)
            self.assertTrue(any(f"/{summary_bucket_path(rank60_bucket)}" in u for u in fetched))
            row60.locator("summary").first.click()
            row60.locator(".op .brief").wait_for()
            self.assertEqual(row60.locator(".op .brief").text_content(), "Explains what rank 60 does.")
            self.assertEqual(row60.locator(".op .dm .dn").all_text_contents(), ["API Tools"])
            self.assertEqual(row60.locator(".op .dm li").all_text_contents(), ["API Clients"])
            page.close()

            # 5. Filtered deep link holds #none-shown and #shown steady while more-rows.json is in flight,
            #    then displays exact matches and supports searching tail rows.
            filt = browser.new_page(viewport={"width": DESKTOP, "height": 900})
            filt.clock.set_fixed_time(published(self.out))
            checked_in_flight: list[bool] = []

            def check_tail_in_flight(route):
                self.assertFalse(filt.locator("#none-shown").is_visible())
                self.assertNotIn("0 of", filt.locator("#shown").text_content())
                checked_in_flight.append(True)
                route.continue_()

            filt.route("**/more-rows.json", check_tail_in_flight)
            filt.goto(f"{site}/?lang=Rust", wait_until="domcontentloaded")
            filt.locator("table.chart > tbody > tr:not([hidden])").first.wait_for()
            self.assertEqual(checked_in_flight, [True])
            self.assertEqual(filt.locator("#count-all").text_content(), "1")
            self.assertIn("example-org/repo-060", filt.locator("table.chart > tbody > tr:not([hidden])").text_content())
            filt.locator("#language").select_option("")
            filt.locator("#day-q").fill("finder-needle")
            self.assertEqual(filt.locator("table.chart > tbody > tr:not([hidden])").count(), 1)
            filt.close()

            # 6. Combined ?sort=large&open= past rank 50 loads tail, opens row, and scrolls it into view on phone.
            phone = browser.new_page(viewport={"width": PHONE, "height": 844})
            phone.clock.set_fixed_time(published(self.out))
            phone.goto(f"{site}/?sort=large&open=example-org/repo-060", wait_until="load")
            opened60 = phone.locator(
                "table.chart > tbody > tr",
                has=phone.locator("th.re a[href='https://github.com/example-org/repo-060']"),
            )
            opened60.locator(".op .brief").wait_for()
            self.assertEqual(opened60.locator("th.re a").get_attribute("referrerpolicy"), "strict-origin")
            self.assertGreater(phone.evaluate("window.scrollY"), 0)
            self.assertFalse(
                phone.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
            )
            phone.close()

            # 7. Scripts-off readers see the continuation link and /days/<day>/more/ renders cleanly at 390 px.
            ctx = browser.new_context(java_script_enabled=False, viewport={"width": PHONE, "height": 844})
            nojs = ctx.new_page()
            nojs.goto(f"{site}/days/{OLDER}/", wait_until="load")
            self.assertEqual(nojs.locator("table.chart > tbody > tr").count(), INITIAL_ROWS)
            link = nojs.locator("#more-rows-note a")
            self.assertTrue(link.is_visible())
            link.click()
            nojs.wait_for_load_state("load")
            self.assertEqual(nojs.locator("table.chart > tbody > tr").count(), TAIL_COUNT - INITIAL_ROWS)
            self.assertTrue(nojs.locator(".notes .earlier").is_visible())
            self.assertEqual(nojs.locator(".strip h1.here").evaluate("el => getComputedStyle(el).fontSize"), "20px")
            self.assertLessEqual(
                nojs.locator(".strip .latest .when").evaluate("el => el.getBoundingClientRect().width"), 1.5
            )
            self.assertFalse(
                nojs.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
            )
            ctx.close()

            # 8. Transient more-rows.json failure shows fallback note and retries cleanly on next interaction;
            #    summary bucket 500 degrades gracefully without breaking row open.
            fail_page = browser.new_page(viewport={"width": DESKTOP, "height": 900})
            fail_page.clock.set_fixed_time(published(self.out))
            attempts = {"more": 0}

            def fail_once(route):
                attempts["more"] += 1
                if attempts["more"] == 1:
                    route.fulfill(status=500, body="error")
                else:
                    route.continue_()

            fail_page.route("**/more-rows.json", fail_once)
            fail_page.route("**/summaries/*.json", lambda route: route.fulfill(status=500, body="error"))
            fail_page.goto(site, wait_until="load")
            fail_page.keyboard.press("Control+f")
            fail_page.locator("#more-rows-note.more-failed").wait_for()
            fail_page.keyboard.press("Control+f")
            fail_page.locator("table.chart > tbody > tr").nth(TAIL_COUNT - 1).wait_for()
            r60 = fail_page.locator("table.chart > tbody > tr").nth(59)
            r60.locator("summary").first.click()
            r60.locator(".op table").wait_for()
            self.assertEqual(r60.locator(".op .brief").count(), 0)
            fail_page.close()


STYLESHEET = """() => {
  const selectors = [], frames = [], run = [];
  const walk = (rules) => {
    for (const rule of rules) {
      if (rule instanceof CSSKeyframesRule) {
        frames.push(rule.name);
        continue;
      }
      if (rule.selectorText) {
        selectors.push(rule.selectorText);
        run.push(...rule.style.animationName.split(", ").filter(Boolean));
      }
      if (rule.cssRules) walk(rule.cssRules);
    }
  };
  for (const sheet of document.styleSheets) walk(sheet.cssRules);
  const carried = [...document.querySelectorAll("*")].flatMap((element) => [...element.classList]);
  return { selectors, frames, run, carried: [...new Set(carried)] };
}"""
"""Run on a page: every selector of its stylesheet, in its media and container rules as well, the names of its
keyframes and of the animations its rules run, and every class an element of the page carries."""

OPENED = """() => {
  const inside = new Set(document.querySelectorAll("table.chart td.wy *"));
  const classes = (parts) => new Set([...parts].flatMap((part) => [...part.classList]));
  const elsewhere = classes([...document.querySelectorAll("*")].filter((part) => !inside.has(part)));
  return {
    drawn: [...classes(inside)].filter((kind) => !elsewhere.has(kind)),
    table: [...document.querySelector("table.chart").classList],
  };
}"""
"""Run on a board's page: every class of what its rows open on that nothing else on the page carries, as the type's
figures and the words only a screen reader hears are carried elsewhere too, and the classes of its table."""

ROWS_LIE = """(first) => [...document.querySelectorAll("table.chart > tbody > tr")]
  .filter((row) => Number(row.querySelector(".rk").textContent) >= first)
  .map((row) => {
    const box = row.getBoundingClientRect(), top = box.top + row.clientTop, at = (value) => Math.round(value * 2) / 2;
    return [row.querySelector(".rk").textContent, at(box.height - row.clientTop), [...row.children].map((cell) => {
      const own = cell.getBoundingClientRect();
      return [cell.className, at(own.left - box.left), at(own.top - top), at(own.width), at(own.height)];
    })];
  })"""
"""Run on a board's table with the rank of its first row on the continuation page: each such row's rank, its height,
and each of its cells' class and box within the row, to the half pixel, all measured from under the rule over the
row, which the first row of a table does not draw."""


class TheContinuationPagesStylesheet(BuildTest):
    """The continuation page runs no script, and so draws no opened row: its stylesheet carries none of an opened row's
    rules, and its rows are laid out by the board's own (#474). One split board is built, served once, and opened in
    one Chrome (#213)."""

    @classmethod
    def setUpClass(cls):
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        # The first row's activity on GitHub, as the example's first row has it, so that its opened row draws the
        # activity calendar as well.
        activity = read_json(shared.board_file())["rows"][0]["activity"]
        ProgressiveBoardLoading.build_split_board(shared, activity)
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def open(self, path: str, width: int = DESKTOP):
        """The page at `path` on a screen `width` pixels wide, with the clock at the newest board's publish time, once
        its type is in."""
        page = self.browser.new_page(viewport={"width": width, "height": 900})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        page.goto(f"{self.site}/{path.removesuffix('index.html')}", wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        return page

    def test_the_continuation_pages_stylesheet_holds_no_rule_for_what_an_opened_row_draws(self):
        board = self.open(board_day_page(NEWEST))
        rows = board.locator("table.chart > tbody > tr")
        # The first row, with a summary and its activity calendar opened, and the seventh, with no summary.
        rows.nth(0).locator("summary").click()
        rows.nth(0).locator(".op .brief").wait_for()
        rows.nth(0).locator(".act-toggle").click()
        rows.nth(0).locator(".act-days .act").first.wait_for()
        rows.nth(6).locator("summary").click()
        rows.nth(6).locator(".op .candles").wait_for()
        drawn = board.evaluate(OPENED)
        sheet = self.open(board_day_more_page(NEWEST)).evaluate(STYLESHEET)
        # What an opened row alone draws, and the class the script gives the table, which the continuation page's
        # table does not carry, so that a row opens on a click.
        opened = set(drawn["drawn"]) | (set(drawn["table"]) - set(sheet["carried"]))
        self.assertTrue({"op", "clickable", "act-days"} <= opened, opened)
        named = {kind for selector in sheet["selectors"] for kind in re.findall(r"\.(-?[A-Za-z_][\w-]*)", selector)}
        self.assertEqual(sorted(named & opened), [])
        # A row's disclosure, a `details` or a `summary` in the board's table. The ring the keyboard draws round
        # every summary of the site is the site's, and names no table.
        disclosure = [
            part
            for selector in sheet["selectors"]
            for part in selector.split(", ")
            if re.search(r"(?<![\w.#-])(details|summary)(?![\w-])", part) and re.search(r"\.(chart|wy)(?![\w-])", part)
        ]
        self.assertEqual(disclosure, [])
        self.assertEqual(sorted(set(sheet["frames"]) - set(sheet["run"])), [])

    def test_a_continuation_pages_rows_lie_as_the_same_rows_loaded_on_the_board_at_390_and_1440_px(self):
        for width in (PHONE, DESKTOP):
            with self.subTest(width=width):
                board = self.open(board_day_page(NEWEST), width)
                board.mouse.wheel(0, 300)
                board.locator("table.chart:not([data-more])").wait_for(state="attached")
                loaded = board.evaluate(ROWS_LIE, INITIAL_ROWS + 1)
                more = self.open(board_day_more_page(NEWEST), width).evaluate(ROWS_LIE, INITIAL_ROWS + 1)
                self.assertEqual(len(more), TAIL_COUNT - INITIAL_ROWS)
                self.assertEqual(more, loaded)


if __name__ == "__main__":
    unittest.main()
