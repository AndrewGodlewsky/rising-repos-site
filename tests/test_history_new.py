"""History's choice between Total and New: which count each day shows, and gives its shade (#721).

The calendar was shaded by each board's count of repositories alone, and a phone showed no count of new at all. New
puts how many of a board's repositories were new in the place of how many it had, and shades the day on a fixed ramp
of its own. These open History in the Chrome the machine already has, through Playwright, as
tests/test_history_calendar.py does, on made-up boards that all lie under Total's first step and on each step of
New's, so that a day shaded by the wrong count shows.
"""

import contextlib
import unittest

from helpers import BuildTest, read_json, write_json

from sitebuild import DAYS, History, calendar
from sitework.layout import chrome, published, served

PHONE, DESKTOP = 390, 1440
WIDTHS = (320, PHONE, 768, 1100, DESKTOP)
HISTORY = f"/{DAYS.removesuffix('index.html')}"

FIRST, EMPTY, AFTER_EMPTY = "2026-11-02", "2026-11-07", "2026-11-08"
"""The first board and the board after an empty one, whose new repositories cannot be told, and the empty one."""

NEW = {"2026-11-03": 59, "2026-11-04": 60, "2026-11-05": 80, "2026-11-06": 100}
"""How many repositories are new on each board that can tell, each on a step of New's ramp of its own."""

CARRIED = 5
"""How many repositories each of those boards has from the first board, besides its new ones."""

CELLS = """() => {
  const colour = (value) => {
    const probe = document.createElement('i');
    probe.style.backgroundColor = value;
    document.body.append(probe);
    const found = getComputedStyle(probe).backgroundColor;
    probe.remove();
    return found;
  };
  const shades = ['transparent', ...[1, 2, 3, 4].map((step) => `var(--shade-${step})`)].map(colour);
  const seen = {};
  for (const cell of document.querySelectorAll('.cal a')) {
    const figures = ['.count', '.fresh', '.untold'].map((name) => cell.querySelector(name)).filter((element) => {
      const box = element && element.getBoundingClientRect();
      return box && box.width > 1 && box.height > 1;
    });
    figures.sort((one, other) => one.getBoundingClientRect().top - other.getBoundingClientRect().top);
    seen[cell.getAttribute('href').slice(6, -1)] = {
      shade: shades.indexOf(getComputedStyle(cell).backgroundColor),
      figures: figures.map((element) => {
        const words = [...element.childNodes].filter((node) => node.nodeType === 3
          || (!node.classList.contains('sr') && node.getBoundingClientRect().width > 1));
        const after = getComputedStyle(element, '::after').content.split('"')[1] || '';
        return words.map((node) => node.textContent).join('') + after;
      }),
      sizes: figures.map((element) => parseFloat(getComputedStyle(element).fontSize)),
    };
  }
  return seen;
}"""
"""Each board day of the calendar as a reader sees it: the step of the ramp its shade is, 0 for none, and the
figures that show in it from the top down, with their sizes."""

PLACES = """() => [...document.querySelectorAll('header *, main *')]
  .filter((element) => !element.closest('.cal a > *'))
  .map((element) => { const box = element.getBoundingClientRect();
    return [element.tagName, element.className, box.x, box.y + scrollY, box.width, box.height]; })"""
"""Where everything on the page is, but for what is inside a day's cell, whose two figures change places."""


def legend(page) -> list[str]:
    """The words of the legend and the notes under it that show."""
    return page.evaluate(
        """() => [...document.querySelectorAll('.ramp-title, .ramp-legend span:has(> i), .ramp-notes')]
          .map((part) => part.innerText.trim()).filter(Boolean)"""
    )


class TheRampOfNew(unittest.TestCase):
    def test_a_day_is_shaded_for_new_by_the_fixed_steps_of_60_80_and_100_new_repositories(self):
        """None are new on a board whose repositories were all on the one before it, and that takes the first shade,
        where a board that cannot tell takes none."""
        counts = [0, 59, 60, 79, 80, 99, 100]
        boards = [{"board_day": "2026-11-01", "rows": [{"github_id": 1, "full_name": "o/first"}]}]
        for at, count in enumerate(counts, 2):
            fresh = [{"github_id": at * 1000 + n, "full_name": f"o/r{at}-{n}"} for n in range(count)]
            boards.insert(0, {"board_day": f"2026-11-{at:02d}", "rows": [*boards[-1]["rows"], *fresh]})
        (month,) = calendar(boards, History(boards))
        days = [cell for week in month["weeks"] for cell in week if cell]
        self.assertEqual(
            [(cell["new"], cell["new_shade"]) for cell in days],
            [(None, 0), (0, 1), (59, 1), (60, 2), (79, 2), (80, 3), (99, 3), (100, 4)],
        )


class HistoryTest(BuildTest):
    def setUp(self):
        super().setUp()
        newest, older = read_json(self.board_file()), read_json(self.board_file("2026-11-08"))
        row = newest["rows"][0]

        def rows(day: str, count: int) -> list[dict]:
            ids = int(day.replace("-", "")) * 1000  # apart from every other day's
            return [{**row, "github_id": ids + at, "full_name": f"example/r{ids + at}"} for at in range(count)]

        first = rows(FIRST, CARRIED)
        boards = {
            FIRST: first,
            **{day: [*first, *rows(day, count)] for day, count in NEW.items()},
            EMPTY: [],
            AFTER_EMPTY: first[:3],
        }
        for day, listed in boards.items():
            ranked = [{**row, "rank": rank} for rank, row in enumerate(listed, 1)]
            state = "rows" if listed else older["state"]
            write_json(self.board_file(day), {**older, "board_day": day, "state": state, "rows": ranked})
        index = read_json(self.index)
        days = [{"board_day": day, "row_count": len(listed)} for day, listed in sorted(boards.items(), reverse=True)]
        write_json(self.index, {**index, "board_days": [index["board_days"][0], *days]})
        self.build_pages()

    @contextlib.contextmanager
    def reader(self, width: int = PHONE, **context):
        """A page of the built site, as a browser opens it on a screen `width` pixels wide, not yet on History."""
        with served(self.out) as site, chrome() as browser:
            opened = browser.new_context(viewport={"width": width, "height": 900}, base_url=site, **context)
            page = opened.new_page()
            page.set_default_timeout(10_000)
            page.clock.set_fixed_time(published(self.out))
            try:
                yield page
            finally:
                opened.close()

    def button(self, page, name: str):
        return page.get_by_role("button", name=name, exact=True)

    def pressed(self, page) -> str:
        """The one button of the two that is pressed."""
        (name,) = [name for name in ("Total", "New") if self.button(page, name).get_attribute("aria-pressed") == "true"]
        return name


class TheCountOfNew(HistoryTest):
    def test_new_puts_each_days_count_of_new_in_the_large_figure_and_shades_it_by_that_count(self):
        """At a phone's width the count of new stands alone, and at a desktop's the whole board's is under it, in the
        sizes Total gives the two. Every board here is under 200 repositories, so Total shades them all alike. A
        screen reader hears both counts under New, each with the word that says what it counts."""
        for width in (PHONE, DESKTOP):
            for scheme in ("light", "dark"):
                with self.subTest(width=width, scheme=scheme), self.reader(width, color_scheme=scheme) as page:
                    page.goto(HISTORY)
                    total = page.evaluate(CELLS)
                    self.button(page, "New").click()
                    new = page.evaluate(CELLS)
                    heard = {day: page.locator(f'.cal a[href="/days/{day}/"]').aria_snapshot() for day in NEW}
                    self.button(page, "Total").click()
                    self.assertEqual(page.evaluate(CELLS), total)
                    wide = width == DESKTOP
                    for (day, count), step in zip(NEW.items(), (1, 2, 3, 4), strict=True):
                        whole = count + CARRIED
                        self.assertEqual(total[day]["figures"], [f"{whole}", f"{count} new"][: 1 + wide])
                        self.assertEqual(new[day]["figures"], [f"{count}", f"{whole} total"][: 1 + wide])
                        self.assertEqual(new[day]["sizes"], total[day]["sizes"])
                        self.assertEqual((total[day]["shade"], new[day]["shade"]), (1, step))
                        self.assertIn(f': {whole} repositories {count} new"', heard[day])

    def test_a_day_with_no_count_of_new_has_a_dash_and_no_shade_and_a_screen_reader_hears_why(self):
        """An empty board says that it has 0 repositories, and nothing after that (#91)."""
        for width in (PHONE, DESKTOP):
            with self.subTest(width), self.reader(width) as page:
                page.goto(f"{HISTORY}?show=new")
                seen = page.evaluate(CELLS)
                for day, whole in ((FIRST, CARRIED), (EMPTY, 0), (AFTER_EMPTY, 3)):
                    self.assertEqual(seen[day]["shade"], 0, day)
                    self.assertEqual(seen[day]["figures"], ["—", f"{whole} total"][: 1 + (width == DESKTOP)])
                cells = page.locator(".cal").first.get_by_role("link")
                told = r"3 repositories \(how many were new cannot be told\)"
                self.assertEqual(cells.filter(has_text="8 November").count(), 1)
                self.assertRegex(cells.filter(has_text="Sunday 8 November").aria_snapshot(), told)
                self.assertRegex(cells.filter(has_text="Saturday 7 November").aria_snapshot(), ': 0 repositories"')

    def test_the_legend_and_the_note_give_the_words_of_the_count_that_shows(self):
        others = ["the newest board", "some star bands held back", "no repository on the board", "no board"]
        total = ["Repositories on the board", "under 200", "200–274", "275–349", "350 or more", *others]
        new = ["New repositories", "under 60", "60–79", "80–99", "100 or more", *others]
        means = "New counts repositories under a name on none of the boards before it. A dash means no count of new."
        under = "Under each count, how many of its repositories were new: under a name on none of the boards before it."
        for width in (PHONE, DESKTOP):
            with self.subTest(width), self.reader(width) as page:
                page.goto(HISTORY)
                self.assertEqual(legend(page), [*total, under if width == DESKTOP else means])
                self.button(page, "New").click()
                self.assertEqual(legend(page), [*new, means])


class ThePress(HistoryTest):
    def test_a_press_of_new_or_total_moves_nothing_on_the_page(self):
        """P11. The words of the legend differ in width and a day with no count of new has a line fewer under Total,
        so either could move what is under it."""
        with self.reader() as page:
            for width in WIDTHS:
                with self.subTest(width):
                    page.set_viewport_size({"width": width, "height": 900})
                    page.goto(HISTORY)
                    before = page.evaluate(PLACES)
                    self.assertGreater(len(before), 100)
                    self.button(page, "New").click()
                    self.assertEqual(page.evaluate(PLACES), before)

    def test_the_keyboard_reaches_each_button_shows_a_ring_on_it_and_presses_it(self):
        """P14. The ring shows on the button pressed as on the other, also in forced colours, where the one pressed
        has an edge of its own."""
        ring = """() => { const button = document.activeElement, style = getComputedStyle(button);
          return [button.textContent, style.outlineStyle, style.outlineWidth, style.outlineOffset]; }"""
        for forced in ("none", "active"):
            with self.subTest(forced_colours=forced), self.reader(forced_colors=forced) as page:
                page.goto(HISTORY)
                self.button(page, "Total").focus()
                page.keyboard.press("Tab")
                self.assertEqual(page.evaluate(ring), ["New", "solid", "2px", "2px"])
                page.keyboard.press("Enter")
                self.assertEqual(self.pressed(page), "New")
                self.assertEqual(page.evaluate(ring), ["New", "solid", "2px", "2px"])
                page.keyboard.press("Shift+Tab")
                self.assertEqual(page.evaluate(ring), ["Total", "solid", "2px", "2px"])

    def test_in_forced_colours_the_button_pressed_alone_is_edged_in_the_highlight(self):
        """P16: its tint is gone there, and the days' shades with it, so nothing else would say which count shows."""
        edged = """() => {
          const probe = document.createElement('i');
          probe.style.cssText = 'forced-color-adjust: none; color: Highlight';
          document.body.append(probe);
          const highlight = getComputedStyle(probe).color;
          probe.remove();
          return [...document.querySelectorAll('main button')].filter((button) => {
            const style = getComputedStyle(button);
            return style.borderTopWidth === '2px' && style.borderTopColor === highlight;
          }).map((button) => button.textContent);
        }"""
        with self.reader(forced_colors="active") as page:
            for address, name in ((HISTORY, "Total"), (f"{HISTORY}?show=new", "New")):
                with self.subTest(name):
                    page.goto(address)
                    self.assertEqual(page.evaluate(edged), [name])


class TheAddress(HistoryTest):
    def test_new_is_in_the_address_and_back_undoes_a_press_and_returns_to_it_from_a_board(self):
        with self.reader() as page:
            page.goto(HISTORY)
            self.button(page, "New").click()
            self.button(page, "New").click()  # a press of the button pressed adds no step
            self.assertTrue(page.url.endswith("/days/?show=new"), page.url)
            page.locator(".cal").get_by_role("link").first.click()
            page.wait_for_url("**/days/2026-*/")
            page.go_back()
            self.assertEqual((self.pressed(page), page.evaluate(CELLS)["2026-11-06"]["shade"]), ("New", 4))
            page.go_back()
            self.assertTrue(page.url.endswith("/days/"), page.url)
            self.assertEqual((self.pressed(page), page.evaluate(CELLS)["2026-11-06"]["shade"]), ("Total", 1))
            page.go_forward()
            self.assertEqual((self.pressed(page), page.evaluate(CELLS)["2026-11-06"]["shade"]), ("New", 4))

    def test_an_address_that_asks_for_anything_but_new_shows_total(self):
        """P22: the value only chooses among the two the page holds."""
        with self.reader() as page:
            for query in ("?show=", "?show=all", "?show=NEW", "?show=%22%3E%3Cb%3E", "?new", "?show=all&show=new"):
                with self.subTest(query):
                    page.goto(f"{HISTORY}{query}")
                    self.assertEqual((self.pressed(page), page.evaluate(CELLS)["2026-11-06"]["shade"]), ("Total", 1))

    def test_an_address_that_asks_for_new_is_drawn_so_before_the_page_is_parsed(self):
        """P11: the root is marked in the head, before any day is there to be drawn with the other count."""
        with self.reader() as page:
            page.add_init_script(
                """new MutationObserver((_, watch) => { if (!document.body) return; watch.disconnect();
                  window.atBody = document.documentElement.getAttribute('data-show'); })
                  .observe(document, { childList: true, subtree: true });"""
            )
            page.goto(f"{HISTORY}?show=new")
            self.assertEqual(page.evaluate("window.atBody"), "new")


class WithoutTheScript(HistoryTest):
    def test_with_scripts_off_history_shows_total_whatever_is_asked_and_neither_a_choice_nor_a_word_of_it(self):
        """P3."""
        for width in (PHONE, DESKTOP):
            with self.subTest(width), self.reader(width, java_script_enabled=False) as page:
                page.goto(f"{HISTORY}?show=new")
                self.assertEqual(page.get_by_role("main").get_by_role("button").count(), 0)
                for words in ("under 60", "New repositories", "New counts repositories", "—"):
                    self.assertEqual([part for part in page.get_by_text(words).all() if part.is_visible()], [], words)
                for words in ("under 200", "350 or more"):
                    self.assertTrue(page.get_by_text(words, exact=True).is_visible(), words)


if __name__ == "__main__":
    unittest.main()
