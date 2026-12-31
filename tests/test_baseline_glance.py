"""Baseline's strip of four figures, "Today's baseline at a glance", over its chart (#772).

The chart shows the shape of a board day and the table under it gives every growth, and nothing summed them up. The
strip gives how many repositories are on the newest board, their median growth, and how many grew 10× and 100× or
more, with the highest. Its figures are those of the table's Growth column as a reader sees it, whose multiples are
rounded, so a board here holds scores on either side of what rounds to 10× and to 100×.

Where the figures stand on a phone and on a desktop is something only a browser can show, so that is read in the
machine's Chrome, as `tests/test_baseline_chart.py` reads the chart.
"""

from helpers import read_json
from test_baseline_chart import DESKTOP, PHONE, ChartTest

from sitebuild import BASELINE

BOXES = """() => {
  const box = el => { const r = el.getBoundingClientRect(); return {left: r.left, right: r.right, top: r.top,
    bottom: r.bottom}; };
  const words = el => { const range = document.createRange(); range.selectNodeContents(el); return box(range); };
  const strip = document.querySelector('.glance');
  return {
    strip: box(strip), spills: document.documentElement.scrollWidth > innerWidth,
    figures: [...strip.querySelectorAll('dl > div')].map(part => ({
      name: words(part.querySelector('dt')), figure: words(part.querySelector('dd')),
      all: [...part.children].map(words),
    })),
  };
}"""
"""Where the strip is drawn, and in it each figure, its name, and all the words of its part."""


class GlanceTest(ChartTest):
    def scored(self, *scores: float) -> None:
        """Make the newest board hold one repository for each of `scores`, in that order."""
        board = read_json(self.board_file())
        model = board["rows"][0]
        rows = [
            {
                **model,
                "rank": rank,
                "github_id": model["github_id"] + rank,
                "full_name": f"o/row-{rank}",
                "score": score,
            }
            for rank, score in enumerate(scores, start=1)
        ]
        self.write_board({**board, "rows": rows})

    def paced(self, *paces: tuple) -> None:
        """Make the newest board one that formula 2 ranked, with a row for each of `paces`, as `rows_of` takes them."""
        self.as_formula_2()
        self.write_board({**read_json(self.board_file()), "rows": self.rows_of(paces, "o")})

    def figures(self) -> list[tuple[str, ...]]:
        """What the built strip says: for each figure, its name, the figure, and the words beside it, if any. The strip
        is the first part under the page's opening words, over the chart."""
        main = self.build_pages()[BASELINE].one("main")
        headings = [heading.text() for heading in main.all("h2")]
        self.assertEqual(headings[:2], ["Today's baseline at a glance", "Each repository against its own pace"])
        (strip,) = [part for part in main.all("section") if "glance" in part.classes()]
        (words,) = strip.all("dl")
        return [tuple(cell.text() for cell in (*part.all("dt"), *part.all("dd"))) for part in words.all("div")]


class TheGlance(GlanceTest):
    def test_above_the_chart_it_gives_the_repositories_the_median_growth_and_how_many_grew_10_and_100_times(self):
        self.scored(1093.6, 250.0, 42.0, 7.1, 3.2)
        self.assertEqual(
            self.figures(),
            [
                ("Repositories on the board", "5"),
                ("Median growth", "42×"),
                ("Growth of 10× or more", "3"),
                ("Growth of 100× or more", "2", "highest 1,094×"),
            ],
        )

    def test_a_multiple_the_table_rounds_up_to_10_or_100_is_counted_as_the_table_shows_it(self):
        self.scored(99.6, 99.4, 9.96, 9.94, 3.0)
        _, _, tens, hundreds = self.figures()
        self.assertEqual((tens[1], hundreds[1], hundreds[2]), ("3", "1", "highest 100×"))

    def test_the_median_of_an_even_number_of_multiples_is_halfway_between_the_middle_two_the_table_shows(self):
        # The table shows 20×, 5.8×, 5.7×, and 3×. The middle of the scores themselves is 5.735, which no table shows.
        self.scored(20.0, 5.76, 5.71, 3.0)
        self.assertEqual(self.figures()[1], ("Median growth", "5.75×"))

    def test_with_none_at_100_times_it_says_0_and_still_gives_the_highest(self):
        self.scored(42.0, 7.1, 3.2)
        self.assertEqual(self.figures()[3], ("Growth of 100× or more", "0", "highest 42×"))

    def test_where_some_have_no_multiple_the_median_is_of_those_that_do_and_it_says_how_many(self):
        # The second's baseline is under the floor of 1, so its score of 48 is a pace and not a multiple.
        self.paced((10.0, 10.0, 120.0, 2400, 2), (0.25, 1.0, 48.0, 96, 2), (12.5, 12.5, 4.0, 100, 2))
        self.assertEqual(
            self.figures(),
            [
                ("Repositories on the board", "3"),
                ("Median growth", "62×", "of the 2 with a multiple"),
                ("Growth of 10× or more", "1"),
                ("Growth of 100× or more", "1", "highest 120×"),
            ],
        )

    def test_where_none_has_a_multiple_the_median_is_the_tables_dash_and_no_highest_is_named(self):
        self.paced((0.25, 1.0, 148.0, 296, 2), (-0.5, 1.0, 15.0, 30, 2))
        self.assertEqual(
            self.figures(),
            [
                ("Repositories on the board", "2"),
                ("Median growth", "—", "none has a multiple"),
                ("Growth of 10× or more", "0"),
                ("Growth of 100× or more", "0"),
            ],
        )

    def test_an_empty_newest_board_has_no_figures_above_its_message(self):
        board = read_json(self.board_file())
        self.write_board({**board, "rows": []})
        main = self.build_pages()[BASELINE].one("main")
        self.assertEqual(main.all("dl"), [])
        self.assertIn("The newest board has no repository to place.", main.text())


class OnAScreen(GlanceTest):
    def test_the_figures_stand_one_under_another_on_a_phone_and_side_by_side_from_768_px_inside_the_strip(self):
        self.scored(*[123456.0] * 60, *[5.76] * 30, *[5.71] * 90)
        with self.run_chart() as browser:
            for width in (320, PHONE, 768, DESKTOP):
                with self.subTest(width=width):
                    page = self.baseline(browser, width, touch=width < 768)
                    page.set_default_timeout(10_000)
                    drawn = page.evaluate(BOXES)
                    page.context.close()
                    figures = drawn["figures"]
                    self.assertEqual(len(figures), 4)
                    self.assertFalse(drawn["spills"], "the page is wider than its screen")
                    for part in figures:
                        for words in part["all"]:
                            self.assertGreater(words["left"], drawn["strip"]["left"])
                            self.assertLess(words["right"], drawn["strip"]["right"])
                            self.assertLess(words["bottom"], drawn["strip"]["bottom"])
                    pairs = list(zip(figures, figures[1:], strict=False))
                    if width < 768:
                        self.assertEqual(len({round(part["figure"]["right"]) for part in figures}), 1)
                        for part in figures:
                            self.assertLess(part["name"]["right"], part["figure"]["left"])
                            self.assertLess(part["figure"]["top"], part["name"]["bottom"])
                        for above, below in pairs:
                            self.assertLessEqual(above["all"][-1]["bottom"], below["name"]["top"])
                    else:
                        self.assertEqual(len({round(part["figure"]["top"]) for part in figures}), 1)
                        for left, right in pairs:
                            self.assertLess(max(words["right"] for words in left["all"]), right["name"]["left"])

    def test_at_768_px_each_name_keeps_one_line_beside_a_median_that_says_how_many_it_is_of(self):
        """A board that formula 2 ranked says of how many its median is, and the words took the names' room (#785)."""
        # The usual paces differ, since ten leading dots on one spot would share a mark wider than the chart's margin.
        self.paced(*[(pace, pace, 120.0, 2400, 2) for pace in range(1, 276)], *[(0.25, 1.0, 48.0, 96, 2)] * 100)
        with self.run_chart() as browser:
            page = self.baseline(browser, 768, touch=False)
            page.set_default_timeout(10_000)
            drawn = page.evaluate(BOXES)
            aside = page.get_by_text("of the 275 with a multiple").count()
            page.context.close()
        figures = drawn["figures"]
        self.assertEqual((len(figures), aside), (4, 1))
        self.assertFalse(drawn["spills"], "the page is wider than its screen")
        self.assertEqual(len({round(part["name"]["bottom"]) for part in figures}), 1)
        self.assertEqual(len({round(part["figure"]["top"]) for part in figures}), 1)
        for left, right in zip(figures, figures[1:], strict=False):
            self.assertLess(max(words["right"] for words in left["all"]), right["name"]["left"])
        self.assertLess(max(words["right"] for words in figures[-1]["all"]), drawn["strip"]["right"])
