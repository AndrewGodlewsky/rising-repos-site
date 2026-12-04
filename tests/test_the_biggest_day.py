"""An opened row's line of its stars over the last 30 days, and the dot, the label, and the sentence that name the day
on which it gained the most (#419).

The idea's mockup set the label below and to the right of the dot. A line can rise above its biggest day's count
before it and fall below it after, as 12 lines of the board of 2 December 2026 rose before and 22 fell after, so no
side of the dot is clear on every line. The label stands instead in a strip of its own above the line, which the line
never enters, from the dot's place to the right, or to its left where the dot is in the line's right half.

The line is drawn by the page's script from the board day's `history.json`, so these open a row in the Chrome the
machine already has, through Playwright, and hand the page a made-up history for its first row, as
tests/test_the_opened_drawing.py does, so that each case holds the very counts it needs. Each label and sentence is
written here as the plan of #419 words it, and not by the build, whose words tests/test_history.py holds.
"""

import re
import unittest
from datetime import datetime, timedelta

from helpers import BuildTest
from test_the_opened_drawing import overlap, runs, touches

from sitebuild import month_words
from sitework.layout import chrome, published, served

PHONE, DESKTOP = 390, 1440

HISTORY = "**/history.json"

DAY = "2026-12-02"
"""The board day the cases' counts end on, whose words their labels use."""

VERONICA = [288, 402, 481, 836, 910, 1008, 1020, 1031, 1034, 1039, 1044, 1051, 1054, 1054, 1052, 1053, 1052, 1054]
VERONICA += [1052, 1051, 1049, 1047, 1046, 1045, 1044, 1043, 1040, 1039, 1067, 1067, 1350]
"""namannn04/veronica's counts on the board of 2 December 2026, whose biggest day, 5 Nov, is near the line's start."""

SURGE = "Its biggest day in the 30 was {}: a second surge, not its first."
ON_THE_DAY = "This board day brought its biggest gain of the 30."

FALLING = [2000 - 30 * day for day in range(15)] + [1880 - 40 * day for day in range(16)]
FALLING[15] = FALLING[14] + 300
"""A line in the middle of whose days a gain of 300 stands below the counts before it and above every count after."""

TOP = [1000 + 5 * day for day in range(20)] + [1495 - 10 * day for day in range(11)]
"""A line whose biggest day, in its right half, is its highest count."""

CASES = {
    "near the start": (
        VERONICA,
        [3, "+355 on 5 Nov, its biggest day", SURGE.format("5 Nov, +355, more than the +283 of this board day")],
    ),
    "at the start": (
        [1000, 1500] + [1500 + day for day in range(1, 30)],
        [1, "+500 on 3 Nov, its biggest day", SURGE.format("3 Nov, +500, more than the +1 of this board day")],
    ),
    "on the board day": (
        [1712 + day for day in range(30)] + [1910],
        [30, "+169 on 2 Dec, its biggest day", ON_THE_DAY, ON_THE_DAY[:-1] + ", +169 on 2 Dec."],
    ),
    "in the middle, above before and below after": (
        FALLING,
        [
            15,
            "+300 on 17 Nov, its biggest day",
            SURGE.format("17 Nov, +300, more than the \N{MINUS SIGN}40 of this board day"),
        ],
    ),
    "at the top, in the right half": (
        TOP,
        [
            20,
            "+400 on 22 Nov, its biggest day",
            SURGE.format("22 Nov, +400, more than the \N{MINUS SIGN}10 of this board day"),
        ],
    ),
}
"""Each case's counts and its biggest day: its place, its label, its sentence, and, where the sentence does not name
the day and the gain, what a screen reader hears in its place."""

DOT = re.compile(r"M(-?[0-9.e-]+) (-?[0-9.e-]+)h0")
"""A dot's path, a stroke of no length at its one point, which its round end draws as a dot."""

NONE = [1000] * 31
"""A line that gained no star on any day."""

SEEN = """(row) => {
  const figure = row.querySelector("figure.month-line");
  const box = (part) => {
    if (!part) return null;
    const edges = part.getBoundingClientRect();
    return { left: edges.left, right: edges.right, top: edges.top, bottom: edges.bottom };
  };
  const path = (name) => {
    const found = figure.querySelector("path." + name);
    return found ? found.getAttribute("d") : null;
  };
  const note = figure.querySelector(".drawing-note");
  const shown = (part) => part !== null && part.getClientRects().length > 0;
  return {
    stars: path("stars"),
    dot: path("best"),
    plot: box(figure.querySelector("svg")),
    figure: box(figure),
    caption: box(figure.querySelector("figcaption")),
    label: box(figure.querySelector(".month-mark span")),
    words: figure.querySelector(".month-mark") ? figure.querySelector(".month-mark").textContent : null,
    ends: Array.from(figure.querySelectorAll(".run-axis span")).map(box),
    note: note ? note.textContent : null,
    noteShown: shown(note),
    noteBelow: note ? note.getBoundingClientRect().top >= box(figure.querySelector(".run-axis")).bottom : null,
    heard: figure.querySelector(".sr").textContent,
  };
}"""
"""Run on a board's row once its line is drawn: the paths of the line and of the dot, where the plot, the figure, its
caption, the label, and the line's two end labels are, the label's words, the sentence under the line, whether it
shows and stands below the end labels, and what a screen reader hears of the figure."""


def entry(counts: list[int | None], best: list | None) -> dict:
    """What a row's history gives its line: its counts, their words, and its biggest day, as the build writes it,
    with what a screen reader hears of the day, which is the sentence where that names the day and the gain."""
    given = {"stars": counts, "month": month_words(counts, DAY)}
    if best:
        given["best"] = best if len(best) == 4 else [*best, best[2]]
    return given


class TheBiggestDay(BuildTest):
    @classmethod
    def setUpClass(cls):
        """One build of the example, served once and opened in one Chrome: the newest board's first row is opened
        for each case, on a phone's screen and a desktop's, with that case's history for it."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        shared.build_pages()
        site = cls.enterClassContext(served(shared.out))
        browser = cls.enterClassContext(chrome())
        cases = {name: entry(counts, best) for name, (counts, best) in CASES.items()}
        cases["none"] = entry(NONE, None)
        cls.given, cls.seen = cases, {}
        for name, given in cases.items():
            for width in (PHONE, DESKTOP):
                cls.seen[name, width] = cls.opened(browser, site, published(shared.out), given, width)

    @staticmethod
    def opened(browser, site: str, at: str, given: dict, width: int) -> dict:
        """The newest board's first row, given `given` as its line in the place of its own, opened on a screen
        `width` pixels wide, and what its line shows there."""

        def hand_over(route) -> None:
            response = route.fetch()
            history = response.json()
            kept = {name: value for name, value in history["rows"][0].items() if name != "best"}
            history["rows"][0] = {**kept, **given}
            route.fulfill(response=response, json=history)

        page = browser.new_page(viewport={"width": width, "height": 900})
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(datetime.fromisoformat(at) + timedelta(minutes=5))
        page.route(HISTORY, hand_over)
        page.goto(site, wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        row = page.locator("table.chart > tbody > tr").first
        row.locator("summary").first.click()
        row.locator("figure.month-line").wait_for()
        seen = row.evaluate(SEEN)
        page.close()
        return seen

    def each(self):
        """Each case with a biggest day, on each screen, with its counts, its biggest day, and what its line shows."""
        for (name, width), seen in self.seen.items():
            if name != "none":
                counts, best = CASES[name]
                with self.subTest(name, width=width):
                    yield counts, best, seen

    def test_the_dot_stands_on_the_line_at_the_biggest_days_count(self):
        for _, best, seen in self.each():
            (point,) = [
                point for run in runs(seen["stars"]) for point in run if abs(point[0] - best[0] / 30 * 100) < 1e-6
            ]
            x, y = (float(part) for part in DOT.fullmatch(seen["dot"]).groups())
            self.assertAlmostEqual(x, point[0], places=6)
            self.assertAlmostEqual(y, point[1], places=6)

    def test_the_label_touches_no_segment_of_the_line_nor_an_end_label_and_stays_in_the_figure(self):
        for _, best, seen in self.each():
            label, plot = seen["label"], seen["plot"]
            self.assertEqual(seen["words"], best[1])
            for run in runs(seen["stars"]):
                for start, end in zip(run, run[1:], strict=False):
                    self.assertFalse(touches(label, plot, start, end), (label, start, end))
            for other in [*seen["ends"], seen["caption"]]:
                self.assertFalse(overlap(label, other), (label, other))
            self.assertGreaterEqual(label["left"], seen["figure"]["left"] - 0.5)
            self.assertLessEqual(label["right"], seen["figure"]["right"] + 0.5)
            dot = plot["left"] + best[0] / 30 * (plot["right"] - plot["left"])
            edge = label["left"] if best[0] / 30 <= 0.5 else label["right"]
            self.assertLess(abs(edge - dot), 1.5, (label, dot))

    def test_the_sentence_shows_under_the_line_and_a_screen_reader_hears_it_after_the_lines_words(self):
        for counts, best, seen in self.each():
            self.assertEqual(seen["note"], best[2])
            self.assertTrue(seen["noteShown"] and seen["noteBelow"], seen)
            said = best[3] if len(best) == 4 else best[2]
            self.assertEqual(seen["heard"], month_words(counts, DAY)[2] + " " + said)

    def test_a_row_whose_history_gives_no_biggest_day_draws_its_line_with_no_dot_label_or_sentence(self):
        for width in (PHONE, DESKTOP):
            seen = self.seen["none", width]
            with self.subTest(width=width):
                self.assertEqual((seen["dot"], seen["label"], seen["note"]), (None, None, None))
                self.assertEqual(len(runs(seen["stars"])), 1)
                self.assertEqual(seen["heard"], month_words(NONE, DAY)[2])


class ABoardsPage(BuildTest):
    def test_a_boards_page_holds_none_of_the_biggest_days_words_before_a_row_is_opened(self):
        """A closed row says nothing of its biggest day: the build writes its words into `history.json` alone, which
        the page fetches when a row is first opened, so neither the root nor a board day's page holds them."""
        pages = self.build_pages()
        boards = [path for path in pages if path == "index.html" or path.startswith("days/2026-")]
        self.assertTrue(boards)
        for path in boards:
            with self.subTest(path):
                text = (self.out / path).read_text(encoding="utf-8")
                self.assertNotIn("biggest day", text)
                self.assertNotIn("biggest gain", text)


if __name__ == "__main__":
    unittest.main()
