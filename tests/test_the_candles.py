"""An opened row's stars over the last 30 days, as candles (#487).

The owner chose a candle a day for an opened row's month of stars, in place of its line and the drawing of its own
pace: each from the day before's count to that day's, green for a gain, red for a loss, a flat mark for a day that
gained none, and a gap for a day with no count on either side. The data holds one count a day, so a candle has no
wicks. Over each candle stands that day's gain, in full under 1,000 and in thousands above, turned on end on a phone,
where a candle has about 10 px; and a reader who points at a day reads its date, its two counts, and its gain.

The script draws them from the board day's `history.json`, so these open a row in the Chrome the machine already has,
through Playwright, and hand the page a made-up history for its first row, as tests/test_the_biggest_day.py did, so
that each holds the very counts its case needs.
"""

from helpers import BuildTest

from sitebuild import biggest_day, month_words
from sitework.layout import chrome, published, served

PHONE, DESKTOP = 390, 1440
NEWEST = "2026-11-09"
HISTORY = "**/history.json"

COUNTS = [1000, 1000, 1118, 1115, None, 1200, 2500, 4500, 16900] + [16900 + 10 * day for day in range(1, 23)]
"""31 counts, the first the day before the first candle's: a day that gained none, a gain of 118, a loss of 3, a day
with no count, which leaves the candle into it and the candle out of it out, gains of 1,300, 2,000, and 12,400, and
then 10 a day."""

DRAWN = 28
"""The candles `COUNTS` draws: 30 days less the two on either side of the day with no count."""

LABELS = ["0", "+118", "\N{MINUS SIGN}3", "+1.3k", "+2k", "+12k"] + ["+10"] * 22
"""Each day's gain that `COUNTS` draws, in order, as it is written over its candle: in full under 1,000, to one place
of thousands under 10,000 with a nought after the point left off, and in whole thousands from there."""

CALM = [500 + 10 * day for day in range(31)]
"""31 counts of a repository that gained 10 stars a day, whose gains have room over every candle on a desktop."""

LARGE = [1_200_000 + 1_500 * day for day in range(31)]
"""31 counts of a repository with more than a million stars, whose counts in the chart's margin are the longest a
row's are."""

WIDTHS = (390, 768, 1024, 1440)
"""A phone, a tablet held upright, a small laptop, and a desktop: the window widths at which the chart's type is
measured."""

FEW = [None] * 30 + [5]
"""A row with one count, which draws no candle."""

PART = """row => {
  const figure = row.querySelector("figure.candles");
  if (!figure) return null;
  const box = part => { const edges = part.getBoundingClientRect();
    return { left: edges.left, right: edges.right, top: edges.top, bottom: edges.bottom }; };
  return {
    name: document.getElementById(figure.getAttribute("aria-labelledby")).textContent,
    days: [...figure.querySelectorAll("g.day")].map(day => {
      const text = day.querySelector("text");
      return {
        kind: ["up", "down", "flat"].find(kind => day.querySelector("." + kind)) || "",
        label: text ? text.textContent : null,
        turned: text ? (text.getAttribute("transform") || "").includes("rotate(-90)") : null,
        written: text ? box(text) : null,
      };
    }),
    figure: box(figure),
    svg: !!figure.querySelector(".candles-plot svg"),
    note: (figure.querySelector(".drawing-note") || {}).textContent || null,
    said: (figure.querySelector("p.sr") || {}).textContent || null,
    listed: [...figure.querySelectorAll("ul.sr li")].map(item => item.textContent),
    sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
    sizes: [...figure.querySelectorAll("svg text")].map(text => ({
      kind: text.getAttribute("class"),
      set: parseFloat(getComputedStyle(text).fontSize),
      shown: parseFloat(getComputedStyle(text).fontSize) * Math.hypot(text.getScreenCTM().a, text.getScreenCTM().b),
    })),
    counts: [...figure.querySelectorAll("svg text.axis")].map(text => box(text)),
  };
}"""
"""Run on an opened row: its candles' figure, as a reader and a screen reader meet it."""


def case(counts: list[int | None]) -> dict:
    """What history.json gives a row whose stars are `counts`, as the build words them."""
    made = {"stars": counts}
    month = month_words(counts, NEWEST)
    best = biggest_day({"star_history": counts, "gained_1_day": None}, NEWEST)
    if month:
        made["month"] = month
    if best:
        made["best"] = best
    return made


class TheCandles(BuildTest):
    def setUp(self):
        super().setUp()
        self.build_pages()

    def opened(self, counts, width=DESKTOP, hover=None):
        """The newest board's first row, given `counts` as its stars, opened on a screen `width` pixels wide, what its
        candles show, and, where `hover` names a candle by its place, the words a reader who points at it reads."""

        def hand_over(route) -> None:
            response = route.fetch()
            history = response.json()
            history["rows"][0] = {
                **{key: value for key, value in history["rows"][0].items() if key not in ("month", "best")},
                **case(counts),
            }
            route.fulfill(response=response, json=history)

        with served(self.out) as site, chrome() as browser:
            page = browser.new_page(viewport={"width": width, "height": 900})
            page.clock.set_fixed_time(published(self.out))
            page.route(HISTORY, hand_over)
            page.goto(site, wait_until="load")
            page.evaluate("document.fonts.ready.then(() => true)")
            row = page.locator("table.chart > tbody > tr").first
            row.locator("summary").first.click()
            row.locator("details[data-drawn]").wait_for(state="attached")
            seen = row.evaluate(PART)
            if hover is not None:
                row.locator("figure.candles g.day rect.hit").nth(hover).hover()
                tip = row.locator("figure.candles .tip")
                tip.wait_for(state="visible")
                seen["tip"] = tip.text_content()
            page.close()
        return seen

    def test_an_opened_row_draws_a_candle_for_each_day_with_two_counts_and_a_gap_for_a_day_without(self):
        seen = self.opened(COUNTS)
        self.assertEqual(seen["name"], "Its stars over the last 30 days")
        self.assertEqual(len(seen["days"]), DRAWN)
        self.assertNotIn("Wed 14 Oct", " ".join(seen["listed"]))
        self.assertNotIn("Thu 15 Oct", " ".join(seen["listed"]))

    def test_each_candle_rises_for_a_gain_falls_for_a_loss_and_is_flat_for_none(self):
        kinds = [day["kind"] for day in self.opened(COUNTS)["days"]]
        self.assertEqual(kinds[:6], ["flat", "up", "down", "up", "up", "up"])

    def test_each_gain_written_over_a_candle_is_its_days_in_full_under_1000_and_in_thousands_above(self):
        for width in (PHONE, DESKTOP):
            with self.subTest(width=width):
                labels = [day["label"] for day in self.opened(COUNTS, width)["days"]]
                self.assertEqual(
                    [label for label in labels if label is not None],
                    [written for written, label in zip(LABELS, labels, strict=True) if label is not None],
                )

    def test_where_the_candles_have_room_each_has_its_gain_written_over_it(self):
        self.assertEqual([day["label"] for day in self.opened(CALM)["days"]], ["+10"] * 30)

    def test_on_a_crowded_chart_no_two_gains_touch_and_the_biggest_days_and_the_board_days_are_written(self):
        """#487: where the candles stand too close for every gain, the gains that would touch are left out, and the
        biggest day's, the later of two alike, and the board day's are always written. Each day's gain is still in the
        words a reader who points at it reads, and in the list a screen reader hears."""
        seen = self.opened(COUNTS, PHONE)
        written = [day for day in seen["days"] if day["label"] is not None]
        self.assertLess(len(written), DRAWN)
        for one, other in zip(written, written[1:], strict=False):
            a, b = one["written"], other["written"]
            touch = a["right"] > b["left"] and a["bottom"] > b["top"] and b["bottom"] > a["top"]
            self.assertFalse(touch, (one["label"], other["label"]))
        self.assertEqual(seen["days"][5]["label"], "+12k")
        self.assertEqual(seen["days"][-1]["label"], "+10")
        self.assertEqual(len(seen["listed"]), DRAWN)

    def test_on_a_phone_the_gains_are_turned_on_end_and_none_runs_outside_the_chart(self):
        for width, turned in ((PHONE, True), (DESKTOP, False)):
            with self.subTest(width=width):
                seen = self.opened(COUNTS, width)
                self.assertEqual({day["turned"] for day in seen["days"] if day["label"] is not None}, {turned})
                written = [day for day in seen["days"] if day["label"] is not None]
                inside = [
                    day["label"]
                    for day in written
                    if day["written"]["left"] >= seen["figure"]["left"] - 1
                    and day["written"]["right"] <= seen["figure"]["right"] + 1
                    and day["written"]["top"] >= seen["figure"]["top"] - 1
                ]
                self.assertEqual(inside, [day["label"] for day in written])
                self.assertFalse(seen["sideways"])

    def test_at_every_width_of_window_the_charts_type_is_shown_at_the_size_the_stylesheet_sets(self):
        """#487: the chart is drawn at the width it is shown at, so that its type keeps the page's size: a gain at
        10 px, an axis's count and date at 11 px, on a phone, a tablet, a small laptop, and a desktop alike."""
        for width in WIDTHS:
            with self.subTest(width=width):
                sizes = self.opened(COUNTS, width)["sizes"]
                self.assertEqual({size["set"] for size in sizes}, {10.0, 11.0})
                for size in sizes:
                    self.assertAlmostEqual(size["shown"], size["set"], delta=0.5, msg=size["kind"])

    def test_the_counts_in_the_charts_margin_stay_inside_it_for_a_repository_of_more_than_a_million_stars(self):
        for width in WIDTHS:
            with self.subTest(width=width):
                seen = self.opened(LARGE, width)
                self.assertEqual(len(seen["counts"]), 6)
                for count in seen["counts"]:
                    self.assertGreaterEqual(count["left"], seen["figure"]["left"] - 1)
                    self.assertLessEqual(count["right"], seen["figure"]["right"] + 1)

    def test_hovering_a_day_gives_its_date_its_two_counts_and_its_gain(self):
        seen = self.opened(COUNTS, hover=2)
        self.assertEqual(seen["tip"], "Tue 13 Oct: 1,118 to 1,115 stars, \N{MINUS SIGN}3")
        self.assertEqual(self.opened(COUNTS, hover=5)["tip"], "Sun 18 Oct: 4,500 to 16,900 stars, +12,400")

    def test_a_screen_reader_hears_the_charts_words_its_biggest_day_and_each_day(self):
        seen = self.opened(COUNTS)
        month, best = month_words(COUNTS, NEWEST), biggest_day({"star_history": COUNTS, "gained_1_day": None}, NEWEST)
        self.assertEqual(seen["said"], f"{month[2]} {best[3] if len(best) > 3 else best[2]}")
        self.assertEqual(len(seen["listed"]), DRAWN)
        self.assertEqual(seen["listed"][1], "Mon 12 Oct: 1,000 to 1,118 stars, +118")

    def test_a_row_with_fewer_than_two_counted_days_draws_no_chart_and_says_so(self):
        seen = self.opened(FEW)
        self.assertFalse(seen["svg"])
        self.assertEqual(seen["note"], "Fewer than two days in a row were counted, so there are no candles to draw.")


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
