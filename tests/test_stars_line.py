"""A row's stars over the last 30 days, as a browser draws them in the row's cell in place of its own pace (#477): the
line in the accent over a soft fill, its dot on the board day's count, the dashed floor, and what it gained under it,
in the list and the cards, at a phone's width and a desktop's, with scripts off, for the rows a long board loads from
more-rows.json, and in forced colours.

`tests/test_drawings.py` holds where the line's points are and what its words say. These hold what only a browser can
say: that each part is drawn, in its colour, whole and in its place. One build is served once and opened in one Chrome,
as `tests/test_card_view.py` does (#213), with the clock at the newest board's publish time, so that no page hides its
board.
"""

import io
import re
from datetime import datetime, timedelta

from helpers import BuildTest, read_json
from PIL import Image
from test_drawings import runs
from test_progressive_board import make_rows

from sitebuild import INITIAL_ROWS, board_day_more_page
from sitework.layout import chrome, published, served

PHONE, DESKTOP = 390, 1440

ROWS = 60
"""The newest board's rows: more than `INITIAL_ROWS`, so that its last 10 are on its continuation page, and in
more-rows.json for the script to draw."""


def history(rank: int) -> list[int | None]:
    """The star counts of the row at `rank`, as the published boards hold them, each kind in turn: a row counted for 4
    days alone, as most of a board's top rows are; one counted all 31 days, rising more on some days than others; one
    with days that have no count; one whose board day's count has no count the day before; one whose counts reach
    six figures and gained 123,456, the widest figure; and one that lost stars over the days drawn."""
    kind = rank % 6
    if kind == 1:
        return [None] * 27 + [4_000, 4_900, 6_300, 9_502]
    if kind == 2:
        return [2_000 + day * day * 3 + (day % 4) * 40 for day in range(31)]
    if kind == 3:
        counts: list[int | None] = [700 + day * 25 for day in range(31)]
        for day in (4, 5, 17, 26):
            counts[day] = None
        return counts
    if kind == 4:
        return [None] * 22 + [1_200, 1_260, 1_330, 1_400, 1_480, 1_560, 1_650, None, 1_900]
    if kind == 5:
        return [1_000_000 + round(123_456 * day / 30) for day in range(31)]
    return [9_000 - day * 4 for day in range(31)]


def rows() -> list[dict]:
    """The newest board's rows, each with its star counts, its stars the last of them, and its gains from them, as a
    board day's file gives them."""
    made = []
    for row in make_rows(ROWS):
        counts = history(row["rank"])

        def since(days: int, counts: list[int | None] = counts) -> int | None:
            return None if counts[30 - days] is None else counts[30] - counts[30 - days]

        made.append(
            {
                **row,
                "stars": counts[30],
                "star_history": counts,
                "gained_1_day": since(1),
                "gained_7_days": since(7),
                "gained_30_days": since(30),
            }
        )
    return made


CELLS = """() => [...document.querySelectorAll("table.chart > tbody > tr")].filter((row) => !row.hidden).map((row) => {
  const cell = row.querySelector("td.mo");
  const box = (element) => { const r = element.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
  const drawing = cell.querySelector("svg"), gained = cell.querySelector("p");
  const [fill, line] = drawing ? [...drawing.querySelectorAll("path")] : [null, null];
  const style = drawing && getComputedStyle(drawing);
  return {
    rank: Number(row.querySelector("td.rk").textContent),
    cell: box(cell),
    drawing: drawing && box(drawing),
    gained: gained && box(gained),
    shown: gained ? getComputedStyle(gained).display : "none",
    cut: gained ? gained.scrollWidth > gained.clientWidth + 0.5 : false,
    text: gained ? gained.textContent : "",
    line: line && line.getAttribute("d"),
    fill: fill && fill.getAttribute("d"),
    stroke: line && getComputedStyle(line).stroke,
    filled: fill && getComputedStyle(fill).fill,
    marker: line && getComputedStyle(line).markerEnd,
    floor: style && [style.backgroundImage, style.backgroundSize, style.backgroundPosition, style.backgroundRepeat],
    multiple: getComputedStyle(cell, "::after").content,
    outer: cell.outerHTML,
  };
})"""
"""What each row shown draws in the cell of its stars: where the cell, its drawing, and its figure lie on the screen,
whether the figure shows and is cut, its words, the drawing's two paths, their colours and the marker at the line's
end, where that end is, the drawing's background, what the cell shows after its figure, and its markup."""

INK = """(token) => {
  const probe = document.createElement("span");
  probe.style.color = `var(${token})`;
  document.body.appendChild(probe);
  const ink = getComputedStyle(probe).color;
  probe.remove();
  return ink;
}"""
"""The colour the token `token` gives on the page."""

DOT = """() => {
  const dot = document.getElementById("dot");
  return dot && dot.tagName === "marker" ? getComputedStyle(dot.querySelector("circle")).fill : null;
}"""
"""The colour of the dot that the marker of the line's end draws, or None where the page has no such marker."""

FIGURE = re.compile(r"[+−]?[\d,]+ in \d+ days?")
"""What a row shows under its line: '+5,148 in 30 days', '0 in 30 days', or '−12 in 1 day'."""


def inside(inner: list[float], outer: list[float]) -> bool:
    """Whether the box `inner` lies within the box `outer`, to half a pixel."""
    return (
        inner[0] >= outer[0] - 0.5
        and inner[1] >= outer[1] - 0.5
        and inner[2] <= outer[2] + 0.5
        and inner[3] <= outer[3] + 0.5
    )


class TheStarsLine(BuildTest):
    @classmethod
    def setUpClass(cls):
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        board = read_json(shared.board_file())
        shared.write_board({**board, "rows": rows()})
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def open(self, path: str = "index.html", query: str = "", width: int = DESKTOP, **options):
        """The page at `path`, with `query` as its address's query, on a screen `width` pixels wide, in a browser
        context of its own made with `options`, with the clock at the newest board's publish time, once its type is
        in."""
        context = self.browser.new_context(viewport={"width": width, "height": 900}, **options)
        self.addCleanup(context.close)
        page = context.new_page()
        page.set_default_timeout(10_000)
        if options.get("java_script_enabled", True):
            page.clock.set_fixed_time(datetime.fromisoformat(published(self.built)) + timedelta(minutes=5))
        page.goto(f"{self.site}/{path.removesuffix('index.html')}{query}", wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        return page

    def test_at_390_and_1440_px_in_list_and_cards_each_rows_line_and_figure_lie_whole_inside_its_cell(self):
        for width in (PHONE, DESKTOP):
            for view in ("", "?view=cards"):
                for scheme in ("light", "dark"):
                    with self.subTest(width=width, view=view, scheme=scheme):
                        cells = self.open(query=view, width=width, color_scheme=scheme).evaluate(CELLS)
                        self.assertEqual(len(cells), INITIAL_ROWS)
                        for cell in cells:
                            self.assertTrue(inside(cell["drawing"], cell["cell"]), cell)
                            self.assertTrue(inside(cell["gained"], cell["cell"]), cell)
                            self.assertGreater(cell["drawing"][2] - cell["drawing"][0], 40, cell)
                            self.assertFalse(cell["cut"], cell)
                            self.assertRegex(cell["text"], FIGURE)

    def test_the_line_is_in_the_accent_over_a_soft_fill_with_a_dot_in_the_accent_on_the_board_days_count(self):
        for scheme in ("light", "dark"):
            with self.subTest(scheme=scheme):
                page = self.open(color_scheme=scheme)
                accent, soft = page.evaluate(INK, "--accent"), page.evaluate(INK, "--gain-soft")
                self.assertEqual(page.evaluate(DOT), accent)
                cells = page.evaluate(CELLS)
                for cell in cells:
                    self.assertEqual(cell["stroke"], accent, cell["rank"])
                    self.assertEqual(cell["filled"], soft, cell["rank"])
                    self.assertEqual(cell["marker"], 'url("#dot")', cell["rank"])
                    # The line ends on the board day, at the right-hand edge of its box, whatever the days before it,
                    # where the marker of its end stands.
                    self.assertEqual(runs(cell["line"])[-1][-1][0], 90, cell["rank"])
                # And the dot is drawn there, in the accent: the pixel at the end of the first row's line is the
                # accent, where the line itself, which ends at the box's edge, would leave a lighter edge.
                drawing = page.locator("table.chart > tbody > tr td.mo svg").first
                box = drawing.bounding_box()
                end = runs(cells[0]["line"])[-1][-1]
                x = box["x"] + end[0] / 90 * box["width"] + 2
                y = box["y"] + end[1] / 30 * box["height"]
                shot = Image.open(io.BytesIO(page.screenshot(clip={"x": x - 1, "y": y - 1, "width": 3, "height": 3})))
                seen = shot.convert("RGB").getpixel((1, 1))
                wanted = tuple(int(part) for part in re.findall(r"\d+", accent)[:3])
                self.assertLess(max(abs(a - b) for a, b in zip(seen, wanted, strict=True)), 24, (seen, wanted))

    def test_a_dashed_floor_runs_along_the_bottom_of_every_rows_box_across_all_30_days(self):
        for width in (PHONE, DESKTOP):
            with self.subTest(width=width):
                for cell in self.open(width=width).evaluate(CELLS):
                    image, size, position, repeat = cell["floor"]
                    self.assertTrue(image.startswith("repeating-linear-gradient(90deg"), image)
                    # One pixel high, the whole width of the box, at its foot, drawn once.
                    self.assertEqual((size, position, repeat), ("100% 1px", "0px 100%", "no-repeat"))

    def test_with_scripts_off_every_row_of_the_root_and_the_continuation_page_shows_its_line_and_figure(self):
        for path, count in (("index.html", INITIAL_ROWS), (board_day_more_page("2026-11-09"), ROWS - INITIAL_ROWS)):
            with self.subTest(path):
                cells = self.open(path, java_script_enabled=False).evaluate(CELLS)
                self.assertEqual(len(cells), count)
                for cell in cells:
                    self.assertTrue(cell["line"] and cell["fill"], cell)
                    self.assertGreater(cell["drawing"][2] - cell["drawing"][0], 40, cell)
                    self.assertGreater(cell["drawing"][3] - cell["drawing"][1], 10, cell)
                    self.assertEqual(cell["shown"], "block", cell)
                    self.assertRegex(cell["text"], FIGURE)

    def test_a_row_loaded_from_more_rows_json_draws_the_same_line_and_figure_as_the_continuation_page(self):
        page = self.open(query="?sort=multiple")
        page.wait_for_function(f"document.querySelectorAll('table.chart > tbody > tr').length === {ROWS}")
        loaded = {cell["rank"]: cell for cell in page.evaluate(CELLS) if cell["rank"] > INITIAL_ROWS}
        listed = self.open(board_day_more_page("2026-11-09"), java_script_enabled=False).evaluate(CELLS)
        self.assertEqual(sorted(loaded), [cell["rank"] for cell in listed])
        for cell in listed:
            with self.subTest(rank=cell["rank"]):
                # A loaded row carries its forks in data-f for the order "Most forks gained", which the continuation
                # page runs no script to read, and so carries none (#458): the line and the figure are the same.
                self.assertEqual(re.sub(r' data-f="[^"]*"', "", loaded[cell["rank"]]["outer"]), cell["outer"])
                drawn, there = loaded[cell["rank"]]["drawing"], cell["drawing"]
                self.assertEqual((drawn[2] - drawn[0], drawn[3] - drawn[1]), (there[2] - there[0], there[3] - there[1]))

    def test_in_forced_colours_the_line_takes_the_texts_system_colour(self):
        for scheme in ("light", "dark"):
            with self.subTest(scheme=scheme):
                page = self.open(color_scheme=scheme, forced_colors="active")
                text = page.evaluate("getComputedStyle(document.querySelector('td.st')).color")
                self.assertEqual({cell["stroke"] for cell in page.evaluate(CELLS)}, {text})
                self.assertEqual(page.evaluate(DOT), text)
