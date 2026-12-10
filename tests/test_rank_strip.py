"""An opened row's strip of its rank on the last 30 board days, as a browser lays it out on a phone (#443).

On a phone the strip wraps its 30 cells into rows, but its axis named only the first board day, under the first
cell of the bottom row, and the newest, under the last. So the bottom row read as the whole span, and nothing said
that the strip runs left to right and then down. Each row now starts with the board day of its first cell, written
over it, and only the newest board day stands under the strip. The issue asks that no cell be narrower than 24 px
and that nothing spill at 320 px. A label beside each row leaves no 24 px cells on a 390 px screen, where the strip
is 276 px wide, so each label stands over its row; and ten cells a row are narrower than 24 px below 375 px, and
narrower than a rank of three figures at 320 px, so there the strip is laid out in rows of six. From 768 px up the
strip is one row of 30, with a date under each end, as it was.

Where a part sits on a screen is something only a browser can say, so these open the newest board's first row in
the Chrome the machine already has, through Playwright, as `tests/test_opened_row.py` does. The site is built once
for the class from the example, with 30 board days that each list that row, and one calendar day among them that
has no board, so that a label counted from the calendar would name another day than the board day it starts on.
"""

import unittest
from datetime import date, timedelta

from helpers import BuildTest, read_json, write_json

from sitework.layout import chrome, published, served

NEWEST = "2026-11-09"
MISSING = "2026-10-15"
"""The calendar day among the 30 board days on which no board was made."""

DAYS = [
    day for offset in range(31) if (day := (date.fromisoformat(NEWEST) - timedelta(days=offset)).isoformat()) != MISSING
]
"""The 30 board days, newest first, as the index gives them: 10 October to 9 November 2026, without 15 October."""

THREE_FIGURES = 713
"""The rank the row has on its fourth board day, 13 October: a board's longest rank, and the widest a cell holds."""

PHONE, NARROW, SMALL = 390, 320, 360
TABLET, DESKTOP = 768, 1440

SEEN = """(row) => {
  const run = row.querySelector(".op .run");
  const strip = run.querySelector(".run-days");
  const edges = (box) => ({ left: box.left, right: box.right, top: box.top, bottom: box.bottom, width: box.width });
  const shown = (part) => part.getClientRects().length > 0 && getComputedStyle(part).visibility !== "hidden";
  const words = (part) => {
    const range = document.createRange();
    range.selectNodeContents(part);
    return edges(range.getBoundingClientRect());
  };
  const look = (part) => {
    const style = getComputedStyle(part);
    return {
      color: style.color, family: style.fontFamily, size: style.fontSize, weight: style.fontWeight,
      shadow: style.boxShadow, background: style.backgroundColor, border: style.borderTopStyle,
    };
  };
  const part = (thing) => ({
    cell: thing.hasAttribute("title"), text: thing.textContent, words: words(thing), look: look(thing),
    ...edges(thing.getBoundingClientRect()),
  });
  return {
    box: edges(row.querySelector(".op").getBoundingClientRect()),
    strip: edges(strip.getBoundingClientRect()),
    parts: [...strip.children].filter(shown).map(part),
    under: [...run.querySelector(".run-axis").children].filter(shown).map(part),
    wider: document.documentElement.scrollWidth > document.documentElement.clientWidth,
  };
}"""
"""Run on a board's row once it is opened: where its box and its strip are, each part of the strip that is drawn, in
order, and each date drawn under the strip, and whether the page is wider than the screen. A part says whether it is
a cell, which carries its board day in its title, its text, where its words are and where its box is, and how it is
set: its colour, face, size, and weight, and any shadow, background, or border that would draw a box round it."""


class TheRankStrip(BuildTest):
    @classmethod
    def setUpClass(cls):
        """One build, served once and opened in one Chrome by every test. The newest board's first row is listed on
        every board day, at ranks from 1 to 20 and 713th on 13 October, so that each cell of its strip has a rank."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        newest = read_json(shared.board_file(NEWEST))
        first = newest["rows"][0]
        for place, day in enumerate(DAYS[1:], 1):
            following = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
            rank = THREE_FIGURES if day == "2026-10-13" else 1 + place % 20
            write_json(
                shared.board_file(day),
                {
                    **newest,
                    "board_day": day,
                    "rows": [{**first, "rank": rank}],
                    "daily_job_started_at": f"{following}T00:28:44Z",
                    "published_at": f"{following}T00:41:07Z",
                },
            )
        entries = [{"board_day": NEWEST, "row_count": len(newest["rows"])}]
        entries += [{"board_day": day, "row_count": 1} for day in DAYS[1:]]
        write_json(shared.index, {**read_json(shared.index), "board_days": entries})
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def seen(self, width: int, scheme: str = "light", read: str = SEEN):
        """The newest board's first row, opened on a screen `width` pixels wide in the `scheme` theme once its table
        has arrived, and what `read` gives of it."""
        page = self.browser.new_page(viewport={"width": width, "height": 900}, color_scheme=scheme)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        page.goto(self.site, wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        row = page.locator("table.chart > tbody > tr").first
        row.locator("summary").first.click()
        row.locator(".op table").wait_for()
        seen = row.evaluate(read) if read.startswith("(") else row.locator(read).aria_snapshot()
        page.close()
        return seen

    def assert_rows_start_with_their_board_days(self, seen: dict, rows: list[int], labels: list[str]) -> None:
        """The strip's cells lie in rows of `rows` cells, each row has over its first cell, and under the row above,
        a label that says `labels`, and the newest board day, alone, stands under the last cell."""
        cells = [part for part in seen["parts"] if part["cell"]]
        self.assertEqual(len(cells), 30)
        lines: list[list[dict]] = []
        for cell in cells:
            if lines and abs(cell["top"] - lines[-1][0]["top"]) < 0.5:
                lines[-1].append(cell)
            else:
                lines.append([cell])
        self.assertEqual([len(line) for line in lines], rows)
        said = [part for part in seen["parts"] if not part["cell"]]
        self.assertEqual([part["text"] for part in said], labels)
        for at, (label, line) in enumerate(zip(said, lines, strict=True)):
            with self.subTest(label=label["text"]):
                self.assertLessEqual(label["words"]["bottom"], line[0]["top"] + 0.5)
                if at:
                    self.assertGreaterEqual(label["words"]["top"], lines[at - 1][0]["bottom"] - 0.5)
                self.assertAlmostEqual(label["words"]["left"], line[0]["left"], delta=0.5)
        last = cells[-1]
        self.assertEqual([part["text"] for part in seen["under"]], ["9 Nov"])
        (end,) = seen["under"]
        self.assertGreaterEqual(end["words"]["top"], last["bottom"] - 0.5)
        self.assertAlmostEqual(end["words"]["right"], last["right"], delta=0.5)

    def test_at_390_px_each_of_three_rows_of_ten_starts_with_its_first_board_day_and_the_newest_is_under_the_last_cell(
        self,
    ):
        """The 11th board day is 21 October, since no board was made on 15 October, and the 21st is 31 October."""
        self.assert_rows_start_with_their_board_days(self.seen(PHONE), [10] * 3, ["10 Oct", "21 Oct", "31 Oct"])

    def test_below_375_px_each_row_of_six_starts_with_its_first_board_day_and_the_newest_is_under_the_last_cell(self):
        for width in (NARROW, SMALL):
            with self.subTest(width=width):
                self.assert_rows_start_with_their_board_days(
                    self.seen(width), [6] * 5, ["10 Oct", "17 Oct", "23 Oct", "29 Oct", "4 Nov"]
                )

    def test_on_a_phone_no_cell_of_the_strip_is_narrower_than_24_px(self):
        for width in (NARROW, SMALL, 374, 375, PHONE, 412, 767):
            with self.subTest(width=width):
                cells = [part for part in self.seen(width)["parts"] if part["cell"]]
                self.assertEqual(len(cells), 30)
                self.assertGreaterEqual(min(cell["width"] for cell in cells), 24)

    def test_at_320_px_a_rank_of_three_figures_and_each_label_are_whole_and_nothing_reaches_past_the_screen(self):
        seen = self.seen(NARROW)
        self.assertIn(str(THREE_FIGURES), [part["text"] for part in seen["parts"]])
        self.assertFalse(seen["wider"], "the page scrolls sideways")
        for part in seen["parts"] + seen["under"]:
            with self.subTest(part=part["text"]):
                self.assertGreaterEqual(part["words"]["left"], part["left"] - 0.5)
                self.assertLessEqual(part["words"]["right"], part["right"] + 0.5)
                self.assertGreaterEqual(part["left"], seen["box"]["left"] - 0.5)
                self.assertLessEqual(part["right"], seen["box"]["right"] + 0.5)

    def test_from_768_px_the_strip_is_one_row_of_30_cells_with_no_labels_and_a_date_under_each_end(self):
        for width in (TABLET, DESKTOP):
            with self.subTest(width=width):
                seen = self.seen(width)
                parts = seen["parts"]
                self.assertEqual([part["cell"] for part in parts], [True] * 30)
                self.assertEqual({round(part["top"]) for part in parts}, {round(parts[0]["top"])})
                self.assertEqual([part["text"] for part in seen["under"]], ["10 Oct", "9 Nov"])
                start, end = seen["under"]
                self.assertAlmostEqual(start["words"]["left"], parts[0]["left"], delta=0.5)
                self.assertAlmostEqual(end["words"]["right"], parts[-1]["right"], delta=0.5)
                self.assertGreaterEqual(start["words"]["top"], parts[0]["bottom"] - 0.5)

    def test_in_light_and_dark_each_label_takes_the_axis_colour_and_type_with_no_box_round_it(self):
        colours = set()
        for scheme in ("light", "dark"):
            with self.subTest(scheme=scheme):
                seen = self.seen(PHONE, scheme)
                labels = [part for part in seen["parts"] if not part["cell"]]
                self.assertEqual(len(labels), 3)
                (end,) = seen["under"]
                for label in labels:
                    self.assertEqual(
                        label["look"],
                        {**end["look"], "shadow": "none", "background": "rgba(0, 0, 0, 0)", "border": "none"},
                    )
                colours.add(end["look"]["color"])
        self.assertEqual(len(colours), 2, "the two themes set the dates in one colour")

    def test_a_screen_reader_hears_the_strips_caption_and_none_of_its_dates(self):
        heard = self.seen(PHONE, read=".op .run")
        self.assertIn("Its rank on the last 30 board days", heard)
        for day in ("10 Oct", "21 Oct", "31 Oct", "9 Nov"):
            self.assertNotIn(day, heard)


if __name__ == "__main__":
    unittest.main()
