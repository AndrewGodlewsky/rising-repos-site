"""The Language menu's counts, and its choice of the rows that give no language (#457).

The Age menu beside it gave each age with its count of the board, and the Language menu gave bare names, so a reader
learnt only after choosing that a language held one repository, and the rows that give no language were reached by no
choice at all. So the menu gives each language with its count of the whole board, as "Python (25)", after "All
languages" with every row's, and last, when the board has such rows, "No language named" with theirs. Each option's
value is the bare name, which the address holds, and "none" for the rows with no language. A native menu shows the
words of the option chosen when it is closed, and the owner asked that it keep showing the name alone and keep its
width, so the name chosen is drawn over the menu's own words.

The newest board here has 60 rows, so that its last ten come in the board's second file, as a long board's do, and
the languages below, in an order that a seeded draw shuffles, so that the later rows hold several of them and some
rows with no language. What the menu does to them is for a browser to say, so most of these open the root in the
Chrome the machine already has, as `tests/test_age_menu.py` does, with the clock at the newest board's publish time,
so that the page does not hide its board.
"""

import random
import unittest

from helpers import BuildTest, Page, read_json
from test_page_weight import typical_rows

from sitework.layout import chrome, published, served

LANGUAGES = ["Python"] * 25 + ["Rust"] * 12 + ["C"] * 9 + ["go"] * 5 + ["Jupyter Notebook"] + [None] * 8
random.Random(457).shuffle(LANGUAGES)
"""The language of each row of the newest board, by its rank, None for a row that gives none: 25 in Python, 12 in
Rust, 9 in C, 5 in "go", written in lower case so that the order is by the name in any case, one in Jupyter Notebook,
and 8 that give no language."""

OFFERED = [
    ("", "All languages (60)"),
    ("C", "C (9)"),
    ("go", "go (5)"),
    ("Jupyter Notebook", "Jupyter Notebook (1)"),
    ("Python", "Python (25)"),
    ("Rust", "Rust (12)"),
    ("none", "No language named (8)"),
]
"""The menu's options on that board, each value and its words, from the sentence of the plan: every row first, then
each language in the order of its name, in any case, with its count of the whole board, and last the rows that give no
language, with theirs."""

NAMES = {"": "All languages", "Python": "Python", "none": "No language named"}
"""What the closed menu shows for each of three choices, by the option's value: the name chosen alone, with no count."""

ROOM = 20
"""How far inside the menu's padding the browser cuts its own words, to keep room for its arrow at the right-hand end.
Chrome's arrow begins 14 px inside the menu's right-hand edge, and its last word ends before 121 px of a menu 150 px
wide."""

SHOWN = """() => [...document.querySelectorAll("table.chart > tbody > tr")].filter((row) => !row.hidden)
  .map((row) => Number(row.querySelector("td.rk").textContent))"""
"""The rank of each row the board shows, in the order shown."""

WHOLE = """() => !document.querySelector("table.chart").hasAttribute("data-more")"""
"""Whether the board holds every row: the table names no file still to fetch once its later rows are in (#479)."""

OVER = """() => {
  const menu = document.getElementById("language");
  const box = menu.getBoundingClientRect();
  const style = getComputedStyle(menu);
  const pen = document.createElement("canvas").getContext("2d");
  pen.font = style.font;
  const start = box.left + parseFloat(style.borderLeftWidth) + parseFloat(style.paddingLeft);
  const look = (element) => {
    const drawn = getComputedStyle(element);
    return [drawn.backgroundColor, drawn.color];
  };
  return {
    value: menu.value,
    start: start,
    end: start + pen.measureText(menu.options[menu.selectedIndex].text).width,
    cut: box.right - parseFloat(style.borderRightWidth) - parseFloat(style.paddingRight),
    top: box.top,
    bottom: box.bottom,
    look: look(menu),
    over: [...menu.parentElement.children].filter((element) => element !== menu && element.checkVisibility())
      .map((element) => ({
        words: element.textContent,
        box: element.getBoundingClientRect().toJSON(),
        look: look(element),
      }))
      .filter((drawn) => drawn.box.left < box.right && drawn.box.right > box.left && drawn.box.top < box.bottom &&
        drawn.box.bottom > box.top),
  };
}"""
"""The closed Language menu: the value chosen; where its own words begin and end, as the browser lays them in its type,
and where it cuts them before the room it keeps for its arrow; its top and its foot; its fill and its ink; and each
part drawn over it, with its words, its box, its fill, and its ink."""


def menu_of(page: Page):
    """The board's Language menu."""
    (menu,) = [element for element in page.all("select") if element.attrs.get("id") == "language"]
    return menu


class TheMenusWords(BuildTest):
    def built(self, languages: list[str | None]) -> Page:
        """The root, built from a newest board whose rows give `languages`, by rank."""
        rows = typical_rows(len(languages))
        for row, language in zip(rows, languages, strict=True):
            row["language"] = language
        self.write_board({**read_json(self.board_file()), "rows": rows})
        return self.build_pages()["index.html"]

    def test_each_language_is_offered_as_its_name_and_its_count_of_the_whole_board_in_order(self):
        menu = menu_of(self.built(LANGUAGES))
        offered = [(option.attrs.get("value"), option.text()) for option in menu.all("option")]
        self.assertEqual(offered[:-1], OFFERED[:-1])

    def test_rows_that_give_no_language_are_offered_last_as_no_language_named_with_their_count(self):
        menu = menu_of(self.built(LANGUAGES))
        last = menu.all("option")[-1]
        self.assertEqual((last.attrs.get("value"), last.text()), OFFERED[-1])

    def test_a_board_whose_every_row_gives_a_language_offers_no_choice_of_no_language_named(self):
        menu = menu_of(self.built([language or "Rust" for language in LANGUAGES]))
        options = menu.all("option")
        self.assertTrue(options)
        self.assertEqual([option for option in options if option.attrs.get("value") == "none"], [])
        self.assertEqual([option for option in options if option.text().startswith("No language")], [])


class TheMenuInABrowser(BuildTest):
    @classmethod
    def setUpClass(cls):
        """The newest board of `LANGUAGES`, built, served, and opened in one Chrome by every test."""
        build = cls()
        build.setUp()
        cls.addClassCleanup(build.doCleanups)
        rows = typical_rows(len(LANGUAGES))
        for row, language in zip(rows, LANGUAGES, strict=True):
            row["language"] = language
        build.write_board({**read_json(build.board_file()), "rows": rows})
        build.build_pages()
        cls.site, cls.clock = cls.enterClassContext(served(build.out)), published(build.out)
        cls.browser = cls.enterClassContext(chrome())

    def open(self, query: str = "", width: int = 1440, height: int = 900, forced: str = "none"):
        """The root at `query`, on a screen `width` by `height` pixels, in forced colours or not, once its type is
        in."""
        page = self.browser.new_page(viewport={"width": width, "height": height}, forced_colors=forced)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(self.clock)
        page.goto(self.site + "/" + query, wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        self.addCleanup(page.close)
        return page

    def shown(self, page) -> list[int]:
        """The ranks the board shows, once it holds every row."""
        page.wait_for_function(WHOLE)
        return page.evaluate(SHOWN)

    def test_no_language_named_shows_only_the_rows_that_give_none_and_is_kept_as_lang_none(self):
        unnamed = [rank for rank, language in enumerate(LANGUAGES, 1) if language is None]
        page = self.open()
        page.select_option("#language", "none")
        self.assertEqual(self.shown(page), unnamed)
        self.assertEqual(page.text_content("#count-all"), str(len(unnamed)))
        self.assertEqual(page.evaluate("() => location.search"), "?lang=none")
        again = self.open("?lang=none")
        self.assertEqual(again.input_value("#language"), "none")
        self.assertEqual(self.shown(again), unnamed)

    def test_each_option_of_a_split_board_shows_as_many_rows_as_its_count(self):
        page = self.open()
        for value, words in OFFERED:
            with self.subTest(value):
                page.select_option("#language", value)
                count = int(words.rsplit("(", 1)[1].rstrip(")"))
                expected = [
                    rank
                    for rank, language in enumerate(LANGUAGES, 1)
                    if value == "" or language == (None if value == "none" else value)
                ]
                self.assertEqual(len(expected), count)
                self.assertEqual(self.shown(page), expected)

    def test_the_closed_menu_shows_only_the_name_chosen_over_its_own_words(self):
        for width, height in ((390, 844), (1440, 900)):
            page = self.open(width=width, height=height)
            for value, name in NAMES.items():
                with self.subTest(width=width, value=value):
                    page.select_option("#language", value)
                    self.closed_on(page, value, name)

    def closed_on(self, page, value: str, name: str) -> None:
        """Hold the closed menu to showing `name` alone, over every word of its own, on its own fill."""
        seen = page.evaluate(OVER)
        self.assertEqual(seen["value"], value)
        (drawn,) = seen["over"]
        self.assertEqual(drawn["words"], name)
        self.assertEqual(drawn["look"], seen["look"])
        self.assertLessEqual(drawn["box"]["left"], seen["start"] + 0.5)
        self.assertGreaterEqual(drawn["box"]["right"], min(seen["end"], seen["cut"] - ROOM) - 0.5)
        self.assertLessEqual(drawn["box"]["top"], seen["top"] + 1.5)
        self.assertGreaterEqual(drawn["box"]["bottom"], seen["bottom"] - 1.5)

    def test_in_forced_colours_the_closed_menu_shows_only_the_name_in_its_own_colours(self):
        page = self.open(forced="active")
        page.select_option("#language", "Python")
        self.closed_on(page, "Python", "Python")

    def test_the_line_that_says_nothing_matches_names_no_language_named_in_its_words(self):
        page = self.open("?lang=none&q=no-such-word")
        page.wait_for_function(WHOLE)
        self.assertEqual(
            page.text_content("#none-shown p"),
            "No repository on this board matches the search among no language named.",
        )


NAMED_NONE = ["None", "Rust", None, "None", None, "NONE-1"]
"""A board whose owners named two repositories' language "None", and one's "NONE-1", beside two rows that give no
language. The address is read in any case, so "none" could choose either the language or the rows with none."""


class ALanguageNamedNone(BuildTest):
    def test_a_language_named_none_keeps_its_rows_and_no_language_named_takes_a_word_of_its_own(self):
        """The rows with no language are chosen by "none", or, where a language of the board is that word in any
        case, by the first of "none-1", "none-2", and on, that none is, so that each choice keeps its own rows."""
        rows = typical_rows(len(NAMED_NONE))
        for row, language in zip(rows, NAMED_NONE, strict=True):
            row["language"] = language
        self.write_board({**read_json(self.board_file()), "rows": rows})
        self.build_pages()
        named = [rank for rank, language in enumerate(NAMED_NONE, 1) if language == "None"]
        unnamed = [rank for rank, language in enumerate(NAMED_NONE, 1) if language is None]
        with served(self.out) as site, chrome() as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.set_default_timeout(10_000)
            page.clock.set_fixed_time(published(self.out))
            page.goto(site + "/?lang=none", wait_until="load")
            self.assertEqual(page.input_value("#language"), "None")
            self.assertEqual(page.evaluate(SHOWN), named)
            page.select_option("#language", label=f"No language named ({len(unnamed)})")
            self.assertEqual(page.input_value("#language"), "none-2")
            self.assertEqual(page.evaluate(SHOWN), unnamed)
            self.assertEqual(page.evaluate("() => location.search"), "?lang=none-2")
            page.select_option("#language", "None")
            self.assertEqual(page.evaluate(SHOWN), named)


if __name__ == "__main__":
    unittest.main()
