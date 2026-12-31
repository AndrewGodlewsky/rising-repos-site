"""The order "Most forks gained": a board's rows from the most forks gained over their recent days to the fewest (#458).

A fork is a repository someone set out to build on, and every row of a formula 3 board carries the forks it gained,
which an opened row gives as "Forks gained". This order lists the rows that gained the most first, each keeping its
rank and its name as they were, with every filter, and the address keeps it as `sort=forks`. While it is chosen, the
caption under each row's line of stars gives its forks and its own recent days, "+976 forks in 2 days", in the place
of what it gained in stars, as "Biggest multiple first" puts its multiple there; the line itself still shows stars.
The owner chose that place on the issue, on 18 December 2026, over a label beside the name. A board whose rows carry
no forks, as formula 2's do not, offers no such order. The build words each row's forks, and the script sorts by them
and places them, so the site computes nothing (B1, P6).

What the order does is for a browser to say, so these open the pages in the Chrome the machine already has, as
`tests/test_card_view.py` does, with the clock at the newest board's publish time, so that no page hides its board.
"""

import itertools
import json
import shutil
import unittest
from urllib.parse import parse_qs, urlencode, urlparse

from helpers import ROOT, read_json, write_json
from test_age_menu import AGES, EARLIER, NEWEST, write_boards
from test_progressive_board import make_rows
from test_the_biggest_multiple_order import ABrowserOnOneBuild

from sitebuild import board_day_page

FORKS = {1: 1, 2: 12, 3: 976, 4: 315, 5: 12, 6: 1_636, 7: 48, 8: 3, 9: 488, 10: 12}
"""The forks each row of the newest board gained, by its rank, so that they stand in an order unlike their ranks, three
rows gained as many, 12, and one gained a single fork."""

DAYS = {1: 3, 8: 3}
"""The rows of the newest board, by rank, whose recent days were three, and not two as the rest's were."""

STARS = {1: 750, 2: 1_500, 3: 4_200, 4: 1_900, 5: 12_000, 6: 650, 7: 2_700, 8: 45_000, 9: 1_200, 10: 8_800}
"""The stars of each row of the newest board, by its rank, so that a star band holds rows whose forks stand in another
order than their ranks: 1k-3k holds the second, fourth, seventh, and ninth."""

LANGUAGE, WORD = "TypeScript", "builder"
"""A language that the first, third, and ninth rows of the newest board are in, and a word that the descriptions of
its third, sixth, and tenth rows begin with, so that each leaves rows whose forks stand in another order than their
ranks."""

EARLIER_FORKS = (5, 1_200)
"""The forks of the earlier board's two rows, by rank: the second gained more, a figure the board writes with a
comma."""

ORDER = "forks"
"""The order's value in the menu and in the address."""

SEEN = """() => ({
  shown: [...document.querySelectorAll("table.chart > tbody > tr")].filter((row) => !row.hidden)
    .map((row) => Number(row.querySelector("td.rk").textContent)),
  sort: document.getElementById("sort").value,
  search: location.search,
})"""
"""The ranks of the rows shown, in the order shown, the order chosen in the menu, and the address's query."""

ROWS = """(token) => {
  const probe = document.createElement("span");
  probe.style.color = `var(${token})`;
  document.body.appendChild(probe);
  const ink = getComputedStyle(probe).color;
  probe.remove();
  return [...document.querySelectorAll("table.chart > tbody > tr")].filter((row) => !row.hidden).map((row) => {
    const cell = row.querySelector("td.mo");
    const shown = [...cell.querySelectorAll("p")].filter((p) => getComputedStyle(p).display !== "none");
    const line = cell.querySelector("svg");
    return {
      rank: Number(row.querySelector("td.rk").textContent),
      name: row.querySelector(".re a").textContent,
      header: row.querySelector("th.re").textContent.replace(/\\s+/g, " ").trim(),
      caption: shown.map((p) => p.textContent).join(" | "),
      figure: shown.length ? getComputedStyle(shown[0]).color : null,
      ink,
      after: getComputedStyle(cell, "::after").content,
      line: line ? line.outerHTML : null,
      drawn: !!line && getComputedStyle(line).visibility === "visible" && line.getBoundingClientRect().width > 0 &&
        line.getBoundingClientRect().height > 0,
      said: (cell.querySelector(".sr") || {}).textContent,
    };
  });
}"""
"""For each row shown, in the order shown: its rank, its name, its header's words, the caption under its line of
stars as it shows, each caption shown parted by a bar, the colour of that caption's figure, the colour the token
`token` gives, what the cell shows after its caption, which is where a row's multiple shows in its order, the line of
its stars, whether the line is shown, with a box of its own, and what a screen reader hears of the line."""

FACTS = """() => [...document.querySelectorAll("table.chart > tbody > tr")].map((row) => {
  const description = row.querySelector(".de");
  return {
    rank: Number(row.querySelector("td.rk").textContent),
    words: (row.querySelector(".re a").textContent + " " +
      (description.classList.contains("none") ? "" : description.textContent)).toLowerCase(),
    stars: Number(row.querySelector(".st").textContent.replace(/\\D/g, "")),
    language: row.getAttribute("data-l") || "",
    fresh: !!row.querySelector(".re .new"),
  };
})"""
"""What the page as built says of each row, in rank order: its rank, the words a search reads, its stars, its
language, and whether it is New."""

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

ORDERS = """() => [...document.querySelectorAll("#sort option")].map((o) => [o.value, o.textContent])"""
"""Each order the menu offers, its value and its words."""


def most_forks_first(ranks: list[int]) -> list[int]:
    """`ranks` from the most forks gained to the fewest, by the sentence of the plan: rows that gained as many in their
    rank order, as Python's sort keeps them."""
    return sorted(ranks, key=lambda rank: -FORKS[rank])


def told(forks: int, days: int) -> str:
    """The caption the plan gives a row that gained `forks` over `days` recent days: "+976 forks in 2 days", and "+1
    fork in 3 days"."""
    return f"+{forks:,} {'fork' if forks == 1 else 'forks'} in {days} days"


class TheMostForksOrder(ABrowserOnOneBuild):
    """The newest board has ten rows whose forks stand in an order unlike their ranks, created on days that put them in
    each of the Age menu's ages, as `tests/test_age_menu.py` has them. The board before lists two of them, so that the
    others are New, and its second row gained 1,200 forks."""

    @classmethod
    def write(cls, shared) -> None:
        write_boards(shared)
        newest = read_json(shared.board_file(NEWEST))
        for row in newest["rows"]:
            rank = row["rank"]
            row["recent_forks"] = FORKS[rank]
            row["recent_days"] = DAYS.get(rank, 2)
            row["stars"] = row["star_history"][-1] = STARS[rank]
            if rank in (1, 3, 9):
                row["language"] = LANGUAGE
            if rank in (3, 6, 10):
                row["description"] = WORD.capitalize() + " " + row["description"]
        write_json(shared.board_file(NEWEST), newest)
        earlier = read_json(shared.board_file(EARLIER))
        for row, forks in zip(earlier["rows"], EARLIER_FORKS, strict=True):
            row["recent_forks"] = forks
            row["recent_days"] = 2
        write_json(shared.board_file(EARLIER), earlier)

    def test_the_order_menu_offers_most_forks_gained_straight_after_the_orders_by_stars_gained_and_by_rank_first(self):
        offered = self.open().evaluate(ORDERS)
        values = [value for value, _ in offered]
        self.assertEqual(offered[values.index("least-gained") + 1], [ORDER, "Most forks gained"])
        self.assertEqual(offered[0], ["rank", "By rank"])

    def test_it_lists_the_rows_from_the_most_forks_gained_to_the_fewest_ties_in_rank_order_each_as_it_was(self):
        page = self.open()
        by_rank = page.evaluate(ROWS, "--accent")
        self.assertEqual([row["rank"] for row in by_rank], list(range(1, 11)))
        page.select_option("#sort", ORDER)
        chosen = page.evaluate(ROWS, "--accent")
        self.assertEqual([row["rank"] for row in chosen], [6, 3, 9, 4, 7, 2, 5, 10, 8, 1])
        self.assertEqual([row["rank"] for row in chosen], most_forks_first(list(range(1, 11))))
        # Each row keeps its rank and its header, its name and New where it is new, and nothing more: sentence 45 of
        # the owner's tests holds the header so in every order but "Most often".
        headers = {row["rank"]: (row["name"], row["header"]) for row in by_rank}
        self.assertEqual({row["rank"]: (row["name"], row["header"]) for row in chosen}, headers)
        for row in chosen:
            with self.subTest(rank=row["rank"]):
                self.assertIn(row["header"], (row["name"], row["name"] + " New"))

    def test_while_it_is_chosen_each_rows_caption_gives_its_forks_and_its_own_days_in_the_list_and_the_cards(self):
        for query in (f"?sort={ORDER}", f"?sort={ORDER}&view=cards"):
            with self.subTest(query):
                seen = self.open(query=query).evaluate(ROWS, "--accent")
                self.assertEqual(
                    [row["caption"] for row in seen],
                    [told(FORKS[row["rank"]], DAYS.get(row["rank"], 2)) for row in seen],
                )
                self.assertIn("+1 fork in 3 days", [row["caption"] for row in seen])
                self.assertIn("+1,636 forks in 2 days", [row["caption"] for row in seen])
                # The figure in the accent, as a row's multiple is in its order, and the multiple not shown.
                self.assertEqual({row["figure"] for row in seen}, {seen[0]["ink"]})
                self.assertEqual({row["after"] for row in seen}, {"none"})

    def test_the_line_of_stars_and_what_a_screen_reader_hears_of_it_are_the_same_in_every_order(self):
        page = self.open()
        drawn = {row["rank"]: (row["line"], row["drawn"], row["said"]) for row in page.evaluate(ROWS, "--accent")}
        self.assertTrue(all(line and shown and " stars over " in said for line, shown, said in drawn.values()), drawn)
        for value, _ in page.evaluate(ORDERS):
            with self.subTest(value):
                page.select_option("#sort", value)
                self.assertEqual(
                    {row["rank"]: (row["line"], row["drawn"], row["said"]) for row in page.evaluate(ROWS, "--accent")},
                    drawn,
                )

    def test_in_every_other_order_each_row_shows_that_orders_caption_and_none_shows_its_forks(self):
        page = self.open()
        opened = {row["rank"]: row["caption"] for row in page.evaluate(ROWS, "--accent")}
        self.assertTrue(all(caption and "fork" not in caption for caption in opened.values()), opened)
        others = [value for value, _ in page.evaluate(ORDERS) if value != ORDER]
        self.assertEqual(len(others), 7)
        for value in others:
            with self.subTest(value):
                # Chosen after "Most forks gained", so that the order puts its own caption back.
                page.select_option("#sort", ORDER)
                page.select_option("#sort", value)
                seen = page.evaluate(ROWS, "--accent")
                if value == "multiple":
                    self.assertEqual({row["caption"] for row in seen}, {""})
                    self.assertTrue(all(row["after"].endswith('×"') for row in seen), seen)
                else:
                    self.assertEqual({row["rank"]: row["caption"] for row in seen}, opened)
                    self.assertEqual({row["after"] for row in seen}, {"none"})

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
                    fact["rank"]
                    for fact in facts
                    if ("age" not in view or fact["rank"] in AGES[view["age"]])
                    and ("show" not in view or fact["fresh"])
                    and ("band" not in view or band_of(fact["stars"]) == band)
                    and ("lang" not in view or fact["language"] == LANGUAGE)
                    and ("q" not in view or WORD in fact["words"])
                ]
                page.evaluate(MOVE, "?" + urlencode({**view, "sort": ORDER}))
                self.assertEqual(page.evaluate(SEEN)["shown"], most_forks_first(kept))
                tried += 1
                if len(view) == 1 and most_forks_first(kept) != kept:
                    moved |= set(view.items())
        self.assertEqual(tried, 64)
        # The views mean something only where the order moves the rows they leave: each filter alone does, but for
        # the age of 5 years or more, whose two rows' forks stand in their rank order.
        self.assertEqual(
            moved,
            {("age", "90d"), ("age", "1y"), ("show", "new"), ("band", band), ("lang", LANGUAGE), ("q", WORD)},
        )

    def test_choosing_it_writes_sort_forks_into_the_address_and_a_reload_opens_the_board_in_that_order(self):
        page = self.open()
        page.select_option("#sort", ORDER)
        self.assertEqual(parse_qs(urlparse(page.url).query), {"sort": [ORDER]})
        page.reload(wait_until="load")
        seen = page.evaluate(SEEN)
        self.assertEqual((seen["sort"], seen["shown"]), (ORDER, most_forks_first(list(range(1, 11)))))

    def test_the_links_to_other_board_days_carry_sort_forks_and_open_their_board_in_that_order(self):
        newest = self.open(query=f"?sort={ORDER}")
        before = newest.locator('.strip a[rel="prev"]')
        self.assertEqual(parse_qs(urlparse(before.get_attribute("href")).query), {"sort": [ORDER]})
        before.click()
        newest.wait_for_url(f"**/days/{EARLIER}/?sort={ORDER}")
        seen = newest.evaluate(SEEN)
        self.assertEqual((seen["sort"], seen["shown"]), (ORDER, [2, 1]))
        self.assertEqual([row["caption"] for row in newest.evaluate(ROWS, "--accent")], [told(1_200, 2), told(5, 2)])
        links = newest.locator('[rel="next"], .latest')
        self.assertGreater(links.count(), 1)
        for href in [link.get_attribute("href") for link in links.all()]:
            with self.subTest(href):
                self.assertEqual(parse_qs(urlparse(href).query), {"sort": [ORDER]})
        newest.locator('.strip a[rel="next"]').click()
        newest.wait_for_url(f"**/?sort={ORDER}")
        seen = newest.evaluate(SEEN)
        self.assertEqual((seen["sort"], seen["shown"]), (ORDER, most_forks_first(list(range(1, 11)))))


class OnAFormula2Board(ABrowserOnOneBuild):
    """The newest board as formula 2 ranked it, whose rows carry no forks."""

    @classmethod
    def write(cls, shared) -> None:
        shared.as_formula_2()

    def test_a_board_whose_rows_give_no_forks_offers_the_orders_it_did_and_opens_sort_forks_by_rank(self):
        page = self.open(query=f"?sort={ORDER}")
        offered = [value for value, _ in page.evaluate(ORDERS)]
        self.assertEqual(offered, ["rank", "multiple", "gained", "least-gained", "often", "small", "large"])
        seen = page.evaluate(SEEN)
        self.assertEqual((seen["sort"], seen["shown"]), ("rank", [1, 2, 3, 4, 5]))
        for href in page.eval_on_selector_all('.strip a[rel="prev"]', "links => links.map((a) => a.href)"):
            with self.subTest(href):
                self.assertEqual(urlparse(href).query, "")


class OnASplitBoard(ABrowserOnOneBuild):
    """A board of 65 rows, whose rows past the first 50 are in its `more-rows.json`: each row gained as many forks as
    its rank, so the most are the last."""

    @classmethod
    def write(cls, shared) -> None:
        rows = make_rows(65)
        for row in rows:
            row["recent_forks"] = row["rank"]
        shared.write_board({**read_json(shared.board_file()), "rows": rows})

    def test_the_rows_past_the_first_50_take_their_places_in_the_order_and_show_their_forks(self):
        page = self.open()
        self.assertEqual(page.locator("table.chart > tbody > tr").count(), 50)
        page.select_option("#sort", ORDER)
        page.wait_for_function("() => document.querySelectorAll('table.chart > tbody > tr').length === 65")
        seen = page.evaluate(ROWS, "--accent")
        self.assertEqual([row["rank"] for row in seen], list(range(65, 0, -1)))
        self.assertEqual([row["caption"] for row in seen], [told(rank, 2) for rank in range(65, 0, -1)])


class OnTheBoardOf8December(ABrowserOnOneBuild):
    """The board of 8 December 2026 as `site-data/` holds it, alone, which the issue names the first four rows of in
    this order. Its 295 rows are a board of more than 50, so two of those four are fetched after the page."""

    DAY = "2026-12-08"

    @classmethod
    def write(cls, shared) -> None:
        data = ROOT / "site-data"
        shutil.rmtree(shared.data)
        shutil.copytree(data / "contract", shared.data / "contract")
        shutil.copytree(data / "summaries", shared.data / "summaries")
        shutil.copytree(data / "boards" / "days" / cls.DAY, shared.data / "boards" / "days" / cls.DAY)
        index = json.loads((data / "boards" / "index.json").read_text(encoding="utf-8"))
        days = [entry for entry in index["board_days"] if entry["board_day"] == cls.DAY]
        write_json(shared.index, {**index, "board_days": days})

    def test_its_first_four_are_larp_strata_icm_architect_and_game_anything_with_their_forks(self):
        page = self.open(board_day_page(self.DAY), f"?sort={ORDER}")
        page.wait_for_function("() => !document.querySelector('table.chart').hasAttribute('data-more')")
        first = [(row["name"], row["caption"]) for row in page.evaluate(ROWS, "--accent")[:4]]
        self.assertEqual(
            first,
            [
                ("larpcity/larp", "+976 forks in 2 days"),
                ("Niko1221/Strata", "+488 forks in 2 days"),
                ("RinDig/icm-architect", "+327 forks in 2 days"),
                ("HKUDS/Game-Anything", "+315 forks in 2 days"),
            ],
        )


class WithScriptsOff(ABrowserOnOneBuild):
    """The newest board of `TheMostForksOrder`, read with scripts off."""

    @classmethod
    def write(cls, shared) -> None:
        TheMostForksOrder.write(shared)

    def test_with_scripts_off_each_row_shows_what_it_gained_in_stars_and_no_forks(self):
        context = self.browser.new_context(java_script_enabled=False, viewport={"width": 1440, "height": 900})
        self.addCleanup(context.close)
        page = context.new_page()
        page.set_default_timeout(10_000)
        page.goto(f"{self.site}/?sort={ORDER}", wait_until="load")
        captions = page.eval_on_selector_all("table.chart > tbody > tr td.mo", "cells => cells.map((c) => c.innerText)")
        self.assertEqual(len(captions), 10)
        for caption in captions:
            with self.subTest(caption):
                self.assertRegex(caption, r"[+−]?[0-9,]+ in \d+ days?$")
                self.assertNotIn("fork", caption)


if __name__ == "__main__":
    unittest.main()
