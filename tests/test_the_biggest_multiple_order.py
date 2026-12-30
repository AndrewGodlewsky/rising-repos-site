"""The order "Biggest multiple first": a board's rows from the biggest multiple of their own usual pace to the smallest
(#445).

Every row carries its multiple, and an opened row names it, but a board is ranked by pace for size, so the biggest
breakouts were scattered down it. This order lists them first, each keeping its rank, with every filter, and the
address keeps it as `sort=multiple`. While it is chosen, each row shows its multiple in the accent, in the place of what
it gained under its line of stars, and in every other order it shows none (#477). The order reads the multiple each row
carries, which the build wrote from the file's score, so the site computes nothing (B1).

What the order does is for a browser to say, so these open the pages in the Chrome the machine already has, as
`tests/test_card_view.py` does, with the clock at the newest board's publish time, so that no page hides its board.
"""

import itertools
import unittest
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlencode, urlparse

from helpers import BuildTest, read_json, write_json
from test_age_menu import AGES, EARLIER, NEWEST, write_boards
from test_progressive_board import make_rows
from test_reasons import NUMBERS

from sitebuild import board_day_page
from sitework.layout import chrome, published, served

SCORES = {1: 12.0, 2: 45.0, 3: 3.4, 4: 210.0, 5: 8.6, 6: 99.0, 7: 30.0, 8: 5.1, 9: 61.0, 10: 18.0}
"""The score of each row of the newest board, by its rank, so that its rows written as multiples, 12×, 45×, 3.4×,
210×, 8.6×, 99×, 30×, 5.1×, 61×, and 18×, stand in an order of their own, unlike their ranks."""

STARS = {1: 750, 2: 1_500, 3: 4_200, 4: 1_900, 5: 12_000, 6: 650, 7: 2_700, 8: 45_000, 9: 1_200, 10: 8_800}
"""The stars of each row of the newest board, by its rank, so that a star band holds rows whose multiples stand in
another order than their ranks: 1k-3k holds the second, fourth, seventh, and ninth."""

LANGUAGE, WORD = "TypeScript", "breakout"
"""A language that the first, third, and ninth rows of the newest board are in, and a word that the descriptions of
its third, sixth, and tenth rows begin with, so that each leaves rows whose multiples stand in another order than
their ranks."""

EARLIER_SCORES = (9.0, 1285.9)
"""The scores of the earlier board's two rows, by rank: 9× and 1,286×, a multiple the board writes with a comma."""

ORDER = "multiple"
"""The order's value in the menu and in the address."""

SEEN = """() => ({
  shown: [...document.querySelectorAll("table.chart > tbody > tr")].filter((row) => !row.hidden)
    .map((row) => Number(row.querySelector("td.rk").textContent)),
  sort: document.getElementById("sort").value,
  search: location.search,
})"""
"""The ranks of the rows shown, in the order shown, the order chosen in the menu, and the address's query."""

FACTS = """() => [...document.querySelectorAll("table.chart > tbody > tr")].map((row) => {
  const pace = row.querySelector("td.mo");
  const description = row.querySelector(".de");
  return {
    rank: Number(row.querySelector("td.rk").textContent),
    multiple: pace && pace.getAttribute("data-m"),
    words: (row.querySelector(".re a").textContent + " " +
      (description.classList.contains("none") ? "" : description.textContent)).toLowerCase(),
    stars: Number(row.querySelector(".st").textContent.replace(/\\D/g, "")),
    language: row.getAttribute("data-l") || "",
    fresh: !!row.querySelector(".re .new"),
  };
})"""
"""What the page as built says of each row, in rank order: its rank, the multiple the cell of its stars carries, the
words a search reads, its stars, its language, and whether it is New."""

BANDS = """() => [...document.querySelectorAll("#bands button[data-below]")].filter((b) => !b.hidden).map((b) => ({
  word: b.getAttribute("data-word"),
  below: b.getAttribute("data-below") ? Number(b.getAttribute("data-below")) : null,
}))"""
"""Each star band the board offers: its word in the address, and the count it stops below."""

MOVE = """(search) => {
  history.pushState(null, "", location.pathname + search);
  dispatchEvent(new PopStateEvent("popstate"));
}"""
"""Change the address in place and tell the page it moved, as Back and Forward do."""

INKS = """(token) => {
  const probe = document.createElement("span");
  probe.style.color = `var(${token})`;
  document.body.appendChild(probe);
  const ink = getComputedStyle(probe).color;
  probe.remove();
  const cells = [...document.querySelectorAll("table.chart > tbody > tr:not([hidden]) td.mo[data-m]")];
  return {
    ink,
    multiples: cells.map((cell) => getComputedStyle(cell, "::after").color),
    shown: cells.map((cell) => getComputedStyle(cell, "::after").content),
    figures: cells.map((cell) => getComputedStyle(cell.querySelector("p")).display),
    old: document.querySelectorAll("td.pc, td[style*='--u']").length,
  };
}"""
"""The colour the token `token` gives; for each row shown that has a multiple, the colour its multiple is set in, what
its cell shows after its figure, and whether its figure, what it gained under its line, shows; and how many cells
draw the old drawing of a row's own pace."""


def times(written: str) -> float:
    """A multiple as a row shows it, '8.6×' or '1,286×', as a number."""
    return float(written.removesuffix("×").replace(",", ""))


def biggest_first(facts: list[dict]) -> list[int]:
    """The ranks of `facts`, from the biggest multiple shown to the smallest, by the sentence of the plan: a row that
    shows none after every row that shows one, and rows that tie in their rank order, as Python's sort keeps them."""
    return [
        fact["rank"]
        for fact in sorted(facts, key=lambda fact: -times(fact["multiple"]) if fact["multiple"] else float("inf"))
    ]


class ABrowserOnOneBuild(BuildTest):
    """One build, served once and opened in one Chrome by every test of the class: a build and a browser for each
    test made the pull request's job longer than it is given (#213)."""

    @classmethod
    def write(cls, shared: BuildTest) -> None:
        """Write the boards the class reads into the copy of the example."""

    @classmethod
    def setUpClass(cls):
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        cls.write(shared)
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def open(self, path: str = "index.html", query: str = "", width: int = 1440):
        """The page at `path`, with `query` as its address's query, on a screen `width` pixels wide, with the clock
        at the newest board's publish time, once its type is in."""
        page = self.browser.new_page(viewport={"width": width, "height": 900})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(datetime.fromisoformat(published(self.built)) + timedelta(minutes=5))
        page.goto(f"{self.site}/{path.removesuffix('index.html')}{query}", wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        return page


class TheBiggestMultipleOrder(ABrowserOnOneBuild):
    """The newest board has ten rows whose multiples stand in an order unlike their ranks, created on days that put
    them in each of the Age menu's ages, as `tests/test_age_menu.py` has them. The board before lists two of them,
    so that the others are New, and its second row's multiple is 1,286×."""

    @classmethod
    def write(cls, shared: BuildTest) -> None:
        write_boards(shared)
        newest = read_json(shared.board_file(NEWEST))
        for row in newest["rows"]:
            rank = row["rank"]
            row["score"] = SCORES[rank]
            row["stars"] = row["star_history"][-1] = STARS[rank]
            if rank in (1, 3, 9):
                row["language"] = LANGUAGE
            if rank in (3, 6, 10):
                row["description"] = WORD.capitalize() + " " + row["description"]
        write_json(shared.board_file(NEWEST), newest)
        earlier = read_json(shared.board_file(EARLIER))
        for row, score in zip(earlier["rows"], EARLIER_SCORES, strict=True):
            row["score"] = score
        write_json(shared.board_file(EARLIER), earlier)

    def test_the_order_menu_offers_biggest_multiple_first_straight_after_by_rank(self):
        page = self.open()
        offered = page.eval_on_selector_all("#sort option", "options => options.map((o) => [o.value, o.textContent])")
        self.assertEqual(offered[:2], [["rank", "By rank"], [ORDER, "Biggest multiple first"]])

    def test_it_lists_the_rows_from_the_biggest_multiple_each_shows_to_the_smallest_and_each_keeps_its_rank(self):
        page = self.open()
        facts = page.evaluate(FACTS)
        self.assertEqual([fact["rank"] for fact in facts], list(range(1, 11)))
        page.select_option("#sort", ORDER)
        self.assertEqual(page.evaluate(SEEN)["shown"], [4, 6, 9, 2, 7, 10, 1, 5, 8, 3])
        self.assertEqual(page.evaluate(SEEN)["shown"], biggest_first(facts))

    def test_a_multiple_of_a_thousand_or_more_written_with_a_comma_stands_above_every_smaller_one(self):
        page = self.open(board_day_page(EARLIER), f"?sort={ORDER}")
        facts = page.evaluate(FACTS)
        self.assertEqual([fact["multiple"] for fact in sorted(facts, key=lambda fact: fact["rank"])], ["9×", "1,286×"])
        self.assertEqual(page.evaluate(SEEN)["shown"], [2, 1])

    def test_while_it_is_chosen_each_rows_multiple_is_set_in_the_accent_in_the_list_and_the_cards(self):
        for query in (f"?sort={ORDER}", f"?sort={ORDER}&view=cards"):
            with self.subTest(query):
                seen = self.open(query=query).evaluate(INKS, "--accent")
                self.assertEqual(len(seen["multiples"]), 10)
                self.assertEqual(set(seen["multiples"]), {seen["ink"]})
                # In the figure's place: the multiple shows, and what the row gained under its line does not.
                self.assertTrue(all(shown.endswith('×"') for shown in seen["shown"]), seen["shown"])
                self.assertEqual(set(seen["figures"]), {"none"})

    def test_in_every_other_order_no_row_or_card_shows_the_old_drawing_or_its_multiple(self):
        """#477: a row shows its stars over the last 30 days where its own pace was, and what it gained under them, and
        no longer the drawing of its pace or the multiple under it."""
        orders = self.open().eval_on_selector_all("#sort option", "options => options.map((o) => o.value)")
        # "Most forks gained" shows a row's forks in the figure's place, which tests/test_the_most_forks_order.py holds
        # (#458), and shows no multiple either.
        others = [order for order in orders if order not in (ORDER, "forks")]
        self.assertEqual(len(others), 5)
        for order, view in itertools.product(others, ("", "&view=cards")):
            with self.subTest(order=order, view=view):
                seen = self.open(query=f"?sort={order}{view}").evaluate(INKS, "--text-2")
                self.assertEqual(len(seen["multiples"]), 10)
                self.assertEqual(set(seen["shown"]), {"none"})
                self.assertEqual(set(seen["figures"]), {"block"})
                self.assertEqual(seen["old"], 0)

    def test_with_new_a_band_a_language_an_age_and_a_search_it_orders_only_the_rows_they_let_by(self):
        page = self.open()
        facts = page.evaluate(FACTS)
        bands = page.evaluate(BANDS)

        def band_of(stars: int) -> str:
            return next(band["word"] for band in bands if band["below"] is None or stars < band["below"])

        band = band_of(STARS[2])
        values = {"age": ["", *AGES], "show": ["", "new"], "band": ["", band], "lang": ["", LANGUAGE], "q": ["", WORD]}
        tried, moved = 0, set()
        for chosen in itertools.product(*values.values()):
            view = {name: value for name, value in zip(values, chosen, strict=True) if value}
            with self.subTest(**view):
                kept = [
                    fact
                    for fact in facts
                    if ("age" not in view or fact["rank"] in AGES[view["age"]])
                    and ("show" not in view or fact["fresh"])
                    and ("band" not in view or band_of(fact["stars"]) == band)
                    and ("lang" not in view or fact["language"] == LANGUAGE)
                    and ("q" not in view or WORD in fact["words"])
                ]
                page.evaluate(MOVE, "?" + urlencode({**view, "sort": ORDER}))
                self.assertEqual(page.evaluate(SEEN)["shown"], biggest_first(kept))
                tried += 1
                if len(view) == 1 and biggest_first(kept) != [fact["rank"] for fact in kept]:
                    moved |= set(view.items())
        self.assertEqual(tried, 64)
        # The views mean something only where the order moves the rows they leave: each filter alone does, but for
        # the age of 5 years or more, whose two rows' multiples stand in their rank order.
        self.assertEqual(
            moved,
            {("age", "90d"), ("age", "1y"), ("show", "new"), ("band", band), ("lang", LANGUAGE), ("q", WORD)},
        )

    def test_choosing_it_writes_sort_multiple_into_the_address_and_a_reload_opens_the_board_in_that_order(self):
        page = self.open()
        page.select_option("#sort", ORDER)
        self.assertEqual(parse_qs(urlparse(page.url).query), {"sort": [ORDER]})
        chosen = page.evaluate(SEEN)["shown"]
        page.reload(wait_until="load")
        seen = page.evaluate(SEEN)
        self.assertEqual((seen["sort"], seen["shown"]), (ORDER, chosen))
        self.assertEqual(chosen, [4, 6, 9, 2, 7, 10, 1, 5, 8, 3])

    def test_the_links_to_other_board_days_carry_sort_multiple_and_open_their_board_in_that_order(self):
        newest = self.open(query=f"?sort={ORDER}")
        before = newest.locator('.strip a[rel="prev"]')
        self.assertEqual(parse_qs(urlparse(before.get_attribute("href")).query), {"sort": [ORDER]})
        before.click()
        newest.wait_for_url(f"**/days/{EARLIER}/?sort={ORDER}")
        self.assertEqual(newest.evaluate(SEEN)["sort"], ORDER)
        links = newest.locator('[rel="next"], .latest')
        self.assertGreater(links.count(), 1)
        for href in [link.get_attribute("href") for link in links.all()]:
            with self.subTest(href):
                self.assertEqual(parse_qs(urlparse(href).query), {"sort": [ORDER]})
        newest.locator('.strip a[rel="next"]').click()
        newest.wait_for_url(f"**/?sort={ORDER}")
        seen = newest.evaluate(SEEN)
        self.assertEqual((seen["sort"], seen["shown"]), (ORDER, [4, 6, 9, 2, 7, 10, 1, 5, 8, 3]))

    def test_by_rank_stays_the_first_order_and_the_one_a_board_opens_in(self):
        page = self.open()
        first = page.eval_on_selector("#sort option", "option => [option.value, option.textContent]")
        self.assertEqual(first, ["rank", "By rank"])
        seen = page.evaluate(SEEN)
        self.assertEqual((seen["sort"], seen["shown"], seen["search"]), ("rank", list(range(1, 11)), ""))


class OnAFormula2Board(ABrowserOnOneBuild):
    """The newest board as formula 2 ranked it: its first and fourth rows' usual pace was under the floor, so they
    show no multiple."""

    @classmethod
    def write(cls, shared: BuildTest) -> None:
        shared.as_formula_2()

    def test_rows_that_show_no_multiple_stand_after_every_row_that_shows_one_in_their_rank_order(self):
        page = self.open(query=f"?sort={ORDER}")
        facts = page.evaluate(FACTS)
        self.assertEqual([fact["rank"] for fact in facts if not fact["multiple"]], [1, 4])
        self.assertEqual(page.evaluate(SEEN)["shown"], [2, 3, 5, 1, 4])


class OnABoardWithAMultipleBelowZero(ABrowserOnOneBuild):
    """The board before the newest, made of the newest board's five rows with the second one's score below 0, which
    the row shows with the true minus, as `times` writes it: −12×. Its other rows show 74×, 25×, 15×, and 7.9×. None
    of the published rows is below 0 yet, and a score has no floor in the daily schema (#455). The board is an earlier
    one because the Baseline page's chart, which the newest board draws, places each row on a log scale and has no
    place for a pace below 0."""

    DAY = "2026-11-08"

    @classmethod
    def write(cls, shared: BuildTest) -> None:
        rows = read_json(shared.board_file())["rows"]
        rows[1]["score"] = -12.34
        shared.write_board({**read_json(shared.board_file(cls.DAY)), "state": "rows", "rows": rows})

    def test_a_multiple_below_zero_sorts_below_zero(self):
        page = self.open(board_day_page(self.DAY), f"?sort={ORDER}")
        facts = page.evaluate(FACTS)
        self.assertEqual([fact["multiple"] for fact in facts if fact["rank"] == 2], ["−12×"])
        self.assertEqual(page.evaluate(SEEN)["shown"], [1, 3, 4, 5, 2])


class OnABoardWithNoScores(ABrowserOnOneBuild):
    """The newest board as a file from before the rows' numbers gives it: no row has a score, and so none a multiple."""

    @classmethod
    def write(cls, shared: BuildTest) -> None:
        shared.drop_fields(row_fields=NUMBERS)

    def test_a_board_whose_rows_show_no_multiple_offers_no_such_order_and_opens_by_rank_when_asked_for_it(self):
        page = self.open(query=f"?sort={ORDER}")
        self.assertEqual([fact["multiple"] for fact in page.evaluate(FACTS)], [None] * 5)
        orders = page.eval_on_selector_all("#sort option", "options => options.map((o) => o.value)")
        self.assertNotIn(ORDER, orders)
        seen = page.evaluate(SEEN)
        self.assertEqual((seen["sort"], seen["shown"]), ("rank", [1, 2, 3, 4, 5]))
        for href in page.eval_on_selector_all('.strip a[rel="prev"]', "links => links.map((a) => a.href)"):
            with self.subTest(href):
                self.assertEqual(urlparse(href).query, "")


class OnASplitBoard(ABrowserOnOneBuild):
    """A board of 65 rows, whose rows past the first 50 are in its `more-rows.json`: each row's multiple is its rank
    and three more, so the biggest are the last."""

    @classmethod
    def write(cls, shared: BuildTest) -> None:
        rows = make_rows(65)
        for row in rows:
            row["score"] = row["rank"] + 3.0
        shared.write_board({**read_json(shared.board_file()), "rows": rows})

    def test_the_rows_past_the_first_50_take_their_places_in_the_order_too(self):
        page = self.open()
        self.assertEqual(page.locator("table.chart > tbody > tr").count(), 50)
        page.select_option("#sort", ORDER)
        page.wait_for_function("() => document.querySelectorAll('table.chart > tbody > tr').length === 65")
        self.assertEqual(page.evaluate(SEEN)["shown"], list(range(65, 0, -1)))


if __name__ == "__main__":
    unittest.main()
