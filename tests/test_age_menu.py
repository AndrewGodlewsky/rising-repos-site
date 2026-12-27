"""The Age menu: a board narrowed to the repositories made lately, or to those made long ago (#387).

A board mixes repositories weeks old with ones of many years that rose again. Each row's file gives when its
repository was created, which an opened row shows as Created, and the menu narrows the board by it: Any age, Under 3
months old, Under a year old, and 5 years old or more, each with its count on the board. The owner asked on the issue
that it take no room the filter does not have, so it is a small arrow at the right-hand end of All and New's group,
and the collapsed rows carry nothing more. A repository's age is counted to its board day, so that an earlier board's
ages never change.

The newest board here has ten rows whose creation days stand on each side of each age's last day. What the menu does
to them is for a browser to say, so most of these open the pages in the Chrome the machine already has, as
`tests/test_card_view.py` does, with the clock at the newest board's publish time, so that no page hides its board.
"""

import itertools
import unittest
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlencode, urlparse

from helpers import BuildTest, Page, read_json, write_json
from test_colour import contrast, rgb
from test_page_weight import typical_rows

from sitebuild import board_day_page
from sitework.layout import chrome, published, served

NEWEST, EARLIER, EMPTY = "2026-11-10", "2026-11-09", "2026-11-08"
"""The newest board, of ten rows; an earlier board, of two of them; and the example's board with no rows."""

CREATED = {
    1: "2026-11-10T08:00:00Z",
    2: "2026-08-12T23:59:59Z",
    3: "2026-08-11T00:00:00Z",
    4: "2025-11-10T12:00:00Z",
    5: "2025-11-09T12:00:00Z",
    6: "2021-11-10T12:00:00Z",
    7: "2021-11-11T00:00:00Z",
    8: "2011-01-26T19:01:12Z",
    9: None,
    10: "2024-03-01T09:30:00Z",
}
"""When each row of the newest board, by its rank, was created: on the board day; 90 days before it, the last day under
3 months; 91 days before it; 365 days before it, the last day under a year; 366 days before it; on the same date five
years before, the first day of 5 years or more; the day after that date; many years before; never said; and between a
year and five."""

AGES = {"90d": [1, 2], "1y": [1, 2, 3, 4], "5y": [6, 8]}
"""The ranks of the newest board each age leaves, by its word in the address, from the sentence of the plan: 90 days
old or less is under 3 months, 365 days or less is under a year, and created on or before the same date five years
before the board day is 5 years old or more."""

OFFERED = [
    ("", "Any age"),
    ("90d", "Under 3 months old (2)"),
    ("1y", "Under a year old (4)"),
    ("5y", "5 years old or more (2)"),
]
"""The menu's options on the newest board: each value, which the address holds, and its words."""

EARLIER_RANKS = (6, 8)
"""The newest board's rows that the earlier board lists too, so that they are not New: the two of 5 years or more."""

SEEN = """() => ({
  shown: [...document.querySelectorAll("table.chart > tbody > tr")].filter((row) => !row.hidden)
    .map((row) => Number(row.querySelector("td.rk").textContent)),
  all: document.getElementById("count-all").textContent,
  fresh: (document.getElementById("count-new") || {}).textContent,
  said: document.getElementById("none-shown").hidden ? null : document.querySelector("#none-shown p").textContent,
  age: document.getElementById("age").value,
  search: location.search,
})"""
"""The ranks of the rows shown, in the order shown, what All and New say, the line that says nothing matches when it
is shown, the age chosen, and the address's query."""

FACTS = """() => [...document.querySelectorAll("table.chart > tbody > tr")].map((row) => ({
  rank: Number(row.querySelector("td.rk").textContent),
  words: (row.querySelector(".re a").textContent + " " +
    (row.querySelector(".de").classList.contains("none") ? "" : row.querySelector(".de").textContent)).toLowerCase(),
  stars: Number(row.querySelector(".st").textContent.replace(/\\D/g, "")),
  language: row.getAttribute("data-l") || "",
  fresh: !!row.querySelector(".re .new"),
}))"""
"""What the page as built says of each row: its rank, the words a search reads, its stars, its language, and whether
it is New."""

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

LOOK = """() => {
  const look = (element) => {
    const style = getComputedStyle(element);
    return [style.backgroundColor, style.color];
  };
  return {
    age: look(document.getElementById("age")),
    pressed: look(document.querySelector('#kinds button[aria-pressed="true"]')),
    plain: look(document.querySelector('#kinds button[aria-pressed="false"]')),
  };
}"""
"""The background and the ink of the Age menu, of the pressed button of All and New, and of the other."""


LISTED = """() => [...document.querySelectorAll("#age option")].map((option) => {
  const style = getComputedStyle(option);
  return [option.textContent, style.color, style.backgroundColor];
})"""
"""Each option of the Age menu, as its open list draws it: its words, its ink, and its background."""

SAID = [("90d", "under 3 months old", "2"), ("1y", "under a year old", "4"), ("5y", "5 years old or more", "2")]
"""What the line under the filter names for each age of the newest board, from the sentence of the plan (#418) and
`OFFERED`: the age's value in the address, its words as the menu gives them begun in lower case, and its count of the
whole board as the menu gives it."""

ROWS = "10"
"""The newest board's count of repositories, which the line gives each age's count of."""

LINE = """() => {
  const line = document.getElementById("age-note");
  if (!line || !line.getClientRects().length) return null;
  const words = [...line.querySelectorAll("strong")].filter((b) => b.getClientRects().length);
  const filter = document.querySelector(".toolbar").getBoundingClientRect();
  const board = document.querySelector("table.chart").getBoundingClientRect();
  const drawn = line.getBoundingClientRect();
  return {
    text: line.innerText.replace(/\\s+/g, " ").trim(),
    age: words.map((b) => b.textContent),
    under: drawn.top >= filter.bottom && drawn.bottom <= board.top,
    live: !!line.closest("[aria-live]"),
  };
}"""
"""What the line about the chosen age says, when it is drawn: its words, the age's words in it, whether it lies under
the filter and over the board, and whether it or a part it is in is a live region. Nothing when it is not drawn."""

FILTER = """() => {
  const filter = document.querySelector(".toolbar").getBoundingClientRect();
  return [filter.width, filter.height];
}"""
"""The filter's width and height."""

INKS = """() => {
  const line = document.getElementById("age-note");
  const ground = (element) => {
    for (let at = element; at; at = at.parentElement) {
      const fill = getComputedStyle(at).backgroundColor;
      if (fill !== "rgba(0, 0, 0, 0)" && fill !== "transparent") return fill;
    }
    return getComputedStyle(document.documentElement).backgroundColor;
  };
  const words = [...line.querySelectorAll("strong")].find((b) => b.getClientRects().length);
  return [line, words, line.querySelector("button")]
    .map((part) => [part.textContent.trim(), getComputedStyle(part).color, ground(part)]);
}"""
"""The line's words, the age's words in it, and its button: each one's words, its ink, and the first background it is
set on."""

BEFORE_THE_SCRIPT = """document.addEventListener("DOMContentLoaded", () => {
  const line = document.getElementById("age-note");
  window.drawnFirst = {
    line: line && line.getClientRects().length ? line.innerText.replace(/\\s+/g, " ").trim() : null,
    age: document.getElementById("age").value,
  };
}, { once: true });"""
"""Run before the page's own script, so that its listener is the first the parsed page calls, before the board's
script has read the address: what the line about an age says then, and what the Age menu holds."""


def written(colour: str) -> str:
    """A colour as the browser gives it, rgb(r, g, b) or rgba(r, g, b, a), in the form `rgb` of the colour tests
    reads."""
    return "rgba(" + colour.split("(", 1)[1].removesuffix(")") + (", 1)" if colour.startswith("rgb(") else ")")


def write_boards(test: BuildTest) -> list[dict]:
    """Write the newest board, of ten rows created as `CREATED` gives, and the earlier board, which lists two of them,
    in the copy of the example, and give the newest board's rows. No row says who owns it, so that the Age menu ends
    the group: `tests/test_owner_menu.py` names the owners and tests the menu after it."""
    empty = read_json(test.board_file(EMPTY))
    rows = typical_rows(10)
    for row in rows:
        row.update(created_at=CREATED[row["rank"]], owned_by_organisation=None)
    earlier = [{**rows[rank - 1], "rank": place} for place, rank in enumerate(EARLIER_RANKS, 1)]
    for day, held, at in ((NEWEST, rows, "2026-11-11T00:41:07Z"), (EARLIER, earlier, "2026-11-10T00:41:07Z")):
        write_json(
            test.board_file(day),
            {**empty, "board_day": day, "published_at": at, "daily_job_started_at": at, "state": "rows", "rows": held},
        )
    entries = [
        {"board_day": NEWEST, "row_count": len(rows)},
        {"board_day": EARLIER, "row_count": len(earlier)},
        {"board_day": EMPTY, "row_count": 0},
    ]
    write_json(test.index, {**read_json(test.index), "board_days": entries})
    return rows


class TheMenu(BuildTest):
    def built(self) -> Page:
        """The newest board's page at the root, built from the boards `write_boards` writes."""
        write_boards(self)
        return self.build_pages()["index.html"]

    def test_all_and_new_end_in_a_menu_named_age_offering_any_age_and_three_ages_with_counts(self):
        page = self.built()
        (kinds,) = [element for element in page.all("div") if element.attrs.get("id") == "kinds"]
        self.assertIn("js-only", kinds.classes())
        controls = [element for element in kinds.all() if element.tag in ("button", "select")]
        self.assertEqual([control.tag for control in controls], ["button", "button", "select"])
        menu = controls[-1]
        self.assertEqual(menu.attrs.get("id"), "age")
        (label,) = [element for element in page.all("label") if element.attrs.get("for") == "age"]
        self.assertEqual(label.text(), "Age")
        self.assertEqual([(option.attrs.get("value"), option.text()) for option in menu.all("option")], OFFERED)

    def test_a_board_whose_rows_give_no_creation_day_offers_no_age_menu(self):
        write_boards(self)
        board = read_json(self.board_file(NEWEST))
        self.write_board({**board, "rows": [{**row, "created_at": None} for row in board["rows"]]})
        page = self.build_pages()["index.html"]
        self.assertTrue(page.rows())
        self.assertEqual([element for element in page.all("select") if element.attrs.get("id") == "age"], [])
        self.assertEqual([element for element in page.all("label") if element.attrs.get("for") == "age"], [])

    def test_a_collapsed_row_carries_only_the_attributes_it_did(self):
        page = self.built()
        self.assertEqual(len(page.rows()), 10)
        for row in page.rows():
            with self.subTest(row.text()[:20]):
                self.assertLessEqual(set(row.attrs), {"role", "data-o", "data-l"})


class InABrowser(BuildTest):
    @classmethod
    def setUpClass(cls):
        """One build, served once and opened in one Chrome by every test, as `tests/test_card_view.py` does (#213)."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        write_boards(shared)
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def open(
        self,
        path: str = "index.html",
        query: str = "",
        dark: bool = False,
        width: int = 1440,
        scripts: bool = True,
        first: str = "",
    ):
        """The page at `path`, with `query` as its address's query, in the browser's light theme or its dark, on a
        screen `width` pixels wide, with scripts on or off, and with the clock at the newest board's publish time.
        `first`, when given, is a script the browser runs before any of the page's own."""
        # With less motion asked for, the stylesheet's transitions are off, so that a look is read as it ends.
        page = self.browser.new_page(
            viewport={"width": width, "height": 900},
            color_scheme="dark" if dark else "light",
            reduced_motion="reduce",
            java_script_enabled=scripts,
        )
        page.set_default_timeout(10_000)
        self.addCleanup(page.close)
        if first:
            page.add_init_script(first)
        page.clock.set_fixed_time(datetime.fromisoformat(published(self.built)) + timedelta(minutes=5))
        page.goto(f"{self.site}/{path.removesuffix('index.html')}{query}", wait_until="load")
        return page

    def test_a_repositorys_age_is_counted_to_its_board_day_up_to_each_ages_last_day(self):
        page = self.open()
        for age, ranks in AGES.items():
            with self.subTest(age):
                page.select_option("#age", age)
                self.assertEqual(page.evaluate(SEEN)["shown"], ranks)
        # The board the day before lists the repositories created five years to the date before the newest board
        # day, and many years before. Counted to its own day, the first is a day short of five years there.
        earlier = self.open(board_day_page(EARLIER), "?age=5y")
        self.assertEqual(earlier.evaluate(SEEN)["shown"], [2])

    def test_choosing_an_age_shows_only_its_rows_and_all_and_new_count_them(self):
        page = self.open()
        for age, ranks in AGES.items():
            with self.subTest(age):
                page.select_option("#age", age)
                seen = page.evaluate(SEEN)
                self.assertEqual(seen["shown"], ranks)
                self.assertEqual(seen["all"], str(len(ranks)))
                self.assertEqual(seen["fresh"], str(len([rank for rank in ranks if rank not in EARLIER_RANKS])))
        page.select_option("#age", "")
        seen = page.evaluate(SEEN)
        self.assertEqual((seen["shown"], seen["all"], seen["fresh"]), (list(range(1, 11)), "10", "8"))

    def test_an_age_with_new_a_band_a_language_and_a_search_shows_the_rows_all_let_by(self):
        page = self.open()
        facts = page.evaluate(FACTS)
        bands = page.evaluate(BANDS)

        def band_of(stars: int) -> str:
            return next(band["word"] for band in bands if band["below"] is None or stars < band["below"])

        # A band, a language, and a word that some rows of each age have, and others do not.
        band = band_of(facts[0]["stars"])
        language = next(row["language"] for row in facts if row["language"])
        word = facts[2]["words"].split()[0]
        values = {"age": ["", *AGES], "show": ["", "new"], "band": ["", band], "lang": ["", language], "q": ["", word]}
        tried = 0
        for chosen in itertools.product(*values.values()):
            view = {name: value for name, value in zip(values, chosen, strict=True) if value}
            with self.subTest(**view):
                expected = [
                    row["rank"]
                    for row in facts
                    if ("age" not in view or row["rank"] in AGES[view["age"]])
                    and ("show" not in view or row["fresh"])
                    and ("band" not in view or band_of(row["stars"]) == band)
                    and ("lang" not in view or row["language"] == language)
                    and ("q" not in view or word in row["words"])
                ]
                page.evaluate(MOVE, "?" + urlencode(view) if view else "")
                self.assertEqual(page.evaluate(SEEN)["shown"], expected)
                tried += 1
        self.assertEqual(tried, 64)

    def test_the_age_is_kept_in_the_address_and_chosen_again_from_it(self):
        page = self.open()
        page.select_option("#age", "1y")
        self.assertEqual(parse_qs(urlparse(page.url).query), {"age": ["1y"]})
        page.select_option("#age", "5y")
        self.assertEqual(parse_qs(urlparse(page.url).query), {"age": ["5y"]})
        page.go_back()
        seen = page.evaluate(SEEN)
        self.assertEqual((seen["age"], seen["shown"]), ("1y", AGES["1y"]))
        page.go_forward()
        seen = page.evaluate(SEEN)
        self.assertEqual((seen["age"], seen["shown"]), ("5y", AGES["5y"]))
        for age, ranks in AGES.items():
            with self.subTest(age):
                seen = self.open(query=f"?age={age}").evaluate(SEEN)
                self.assertEqual((seen["age"], seen["shown"]), (age, ranks))
        for unknown in ("2y", "<b>", "90D"):
            with self.subTest(unknown):
                seen = self.open(query="?" + urlencode({"age": unknown})).evaluate(SEEN)
                self.assertEqual((seen["age"], seen["shown"]), ("", list(range(1, 11))))

    def test_the_links_to_another_board_day_carry_the_age(self):
        newest = self.open(query="?age=90d")
        before = newest.locator('.strip a[rel="prev"]')
        self.assertEqual(parse_qs(urlparse(before.get_attribute("href")).query), {"age": ["90d"]})
        earlier = self.open(board_day_page(EARLIER), "?age=5y")
        links = earlier.locator('[rel="next"], .latest, .earlier a')
        self.assertGreater(links.count(), 2)
        for href in [link.get_attribute("href") for link in links.all()]:
            with self.subTest(href):
                self.assertEqual(parse_qs(urlparse(href).query), {"age": ["5y"]})

    def test_when_nothing_matches_the_line_names_the_age_and_clear_sets_any_age(self):
        page = self.open(query="?show=new&age=5y")
        seen = page.evaluate(SEEN)
        self.assertEqual(seen["shown"], [])
        self.assertEqual(seen["said"], "No repository on this board matches the filters: New and 5 years old or more.")
        page.locator("#none-shown button").click()
        seen = page.evaluate(SEEN)
        self.assertEqual((seen["age"], seen["shown"], seen["said"]), ("", list(range(1, 11)), None))
        page.goto(f"{self.site}/?age=90d&q=no-such-word", wait_until="load")
        self.assertEqual(
            page.evaluate(SEEN)["said"], "No repository on this board matches the search among under 3 months old."
        )

    def test_a_chosen_age_gives_the_arrow_the_pressed_look_and_any_age_the_plain_one(self):
        for dark in (False, True):
            with self.subTest(dark=dark):
                page = self.open(dark=dark)
                seen = page.evaluate(LOOK)
                self.assertEqual(seen["age"], seen["plain"])
                self.assertNotEqual(seen["pressed"], seen["plain"])
                page.select_option("#age", "90d")
                seen = page.evaluate(LOOK)
                self.assertEqual(seen["age"], seen["pressed"])
                page.select_option("#age", "")
                self.assertEqual(page.evaluate(LOOK)["age"], seen["plain"])

    def test_the_open_list_sets_each_age_at_4_5_to_1_on_a_background_of_its_own_in_both_themes(self):
        """The open list is the one place the menu shows its words, since closed they lie past its inside edge. The
        browser draws it apart from the page, over nothing of the page's, so each option has to set a background of
        its own, opaque, and its words have to meet 4.5:1 against it (P7), with any age and with one chosen, whose
        pressed look the closed menu takes."""
        for dark in (False, True):
            for chosen in ("", "90d"):
                with self.subTest(dark=dark, chosen=chosen):
                    page = self.open(query=f"?age={chosen}" if chosen else "", dark=dark)
                    listed = page.evaluate(LISTED)
                    self.assertEqual(len(listed), 4)
                    for words, ink, background in listed:
                        with self.subTest(words):
                            self.assertEqual(rgb(written(background))[1], 1.0, background)
                            self.assertGreaterEqual(contrast(written(ink), written(background)), 4.5, (ink, background))

    def test_a_chosen_age_is_said_under_the_filter_with_its_count_of_the_whole_board(self):
        """Closed, the menu shows no words, so a board that opened from a shared address with an age chosen looked
        only short (#418). Whether the address chose the age or the reader did, a line under the filter names it with
        its count of the board, and a button that gives the whole board back. A screen reader already hears the
        count the filter leaves, so the line is not a second live region."""
        for width in (390, 1440):
            for age, words, count in SAID:
                said = {
                    "text": f"Only repositories {words}: {count} of {ROWS}. Show any age",
                    "age": [words],
                    "under": True,
                    "live": False,
                }
                with self.subTest(width=width, age=age, chosen="in the address"):
                    self.assertEqual(self.open(query=f"?age={age}", width=width).evaluate(LINE), said)
                with self.subTest(width=width, age=age, chosen="in the menu"):
                    page = self.open(width=width)
                    page.select_option("#age", age)
                    self.assertEqual(page.evaluate(LINE), said)

    def test_show_any_age_clears_the_age_from_the_menu_and_the_address_and_shows_every_row(self):
        for age, _, _ in SAID:
            with self.subTest(age):
                page = self.open(query=f"?age={age}")
                page.get_by_role("button", name="Show any age", exact=True).click()
                seen = page.evaluate(SEEN)
                self.assertEqual((seen["age"], seen["search"], seen["shown"]), ("", "", list(range(1, 11))))
                self.assertIsNone(page.evaluate(LINE))

    def test_with_no_age_chosen_or_one_the_menu_does_not_offer_no_age_line_is_drawn(self):
        page = self.open()
        self.assertIsNone(page.evaluate(LINE))
        page.select_option("#age", "90d")
        page.select_option("#age", "")
        self.assertIsNone(page.evaluate(LINE))
        for unknown in ("2y", "<b>", "90D", ""):
            with self.subTest(unknown):
                self.assertIsNone(self.open(query="?" + urlencode({"age": unknown})).evaluate(LINE))

    def test_an_age_the_menu_does_not_offer_draws_no_line_even_before_the_boards_script_runs(self):
        """The head's part marks the root only with an age the menu offers. Were it to mark any word the address
        held, the line would be drawn as the page is parsed, with nothing in it but its button, and taken away once
        the board's script had read the address, moving every row under it (P11, P22)."""
        for unknown in ("2y", "<b>", "90D", ""):
            with self.subTest(unknown):
                page = self.open(query="?" + urlencode({"age": unknown}), first=BEFORE_THE_SCRIPT)
                self.assertEqual(page.evaluate("() => window.drawnFirst"), {"line": None, "age": ""})

    def test_a_chosen_age_leaves_the_filters_width_and_height_as_they_are_with_none(self):
        for width in (390, 1440):
            plain = self.open(width=width).evaluate(FILTER)
            for age, _, _ in SAID:
                with self.subTest(width=width, age=age):
                    self.assertEqual(self.open(query=f"?age={age}", width=width).evaluate(FILTER), plain)

    def test_the_age_lines_words_and_button_meet_4_5_to_1_in_both_themes(self):
        for dark in (False, True):
            with self.subTest(dark=dark):
                parts = self.open(query="?age=90d", dark=dark).evaluate(INKS)
                self.assertEqual([words for words, _, _ in parts][1:], ["under 3 months old", "Show any age"])
                for words, ink, background in parts:
                    with self.subTest(words):
                        self.assertGreaterEqual(contrast(written(ink), written(background)), 4.5, (ink, background))

    def test_stepping_to_the_day_before_keeps_the_age_and_its_line_gives_that_boards_count(self):
        """The board the day before lists two of the newest board's repositories, of which, counted to its own day,
        one is 5 years old or more."""
        page = self.open(query="?age=5y")
        page.locator('.strip a[rel="prev"]').click()
        page.wait_for_url(f"**/{board_day_page(EARLIER).removesuffix('index.html')}?age=5y")
        self.assertEqual(page.evaluate(LINE)["text"], "Only repositories 5 years old or more: 1 of 2. Show any age")

    def test_an_age_in_the_address_draws_its_line_before_the_boards_script_runs(self):
        """P11: a line that opens with the page is drawn with it, and pushes down no row once the rows are drawn. So
        it is there when the page is parsed, before the board's script has read the address into the menu."""
        for age, words, count in SAID:
            with self.subTest(age):
                page = self.open(query=f"?age={age}", first=BEFORE_THE_SCRIPT)
                self.assertEqual(
                    page.evaluate("() => window.drawnFirst"),
                    {"line": f"Only repositories {words}: {count} of {ROWS}. Show any age", "age": ""},
                )

    def test_with_scripts_off_an_age_in_the_address_draws_no_line_and_every_row(self):
        page = self.open(query="?age=90d", scripts=False)
        self.assertIsNone(page.evaluate(LINE))
        self.assertEqual(len(page.evaluate(SEEN)["shown"]), 10)


if __name__ == "__main__":
    unittest.main()
