"""Where a sentence of the site turns: the edge at which one wording gives way to another (#50).

The site says a thing one way on one side of a number and another way on the other: a repository's usual pace at
the floor or under it, a pace that was falling, a gain or a loss, a board made late, the star band a count falls
in, and since #428 the formula a file names, and under formula 3 an own pace over or under its usual pace, a count on
the first of the 14 days before the recent days, and a count there above the one the recent days start from. The
tests of a built page hold each wording on a row well inside it. The mutation report on `sitebuild/` (#47) moved these
edges 80 ways that no test noticed, since no row stood on one.

So each test here puts a number on the edge and on each side of it, and holds what the function's own docstring
says of the three.
"""

import unittest

from sitebuild import MADE_LATE, Band, band_name, formula_2, formula_3, formula_of, gain_class, made_late, per_day_class


def row(baseline: float, divided_by: float = 1, **more) -> dict:
    """A row that gained 96 stars in two days, with this usual pace and the divisor its score took."""
    numbers = {"recent_stars": 96, "recent_days": 2, "days_left_out": 0, "excess": 90.0}
    return {**numbers, "baseline": baseline, "divided_by": divided_by, "score": 48 / divided_by, **more}


class TheReason(unittest.TestCase):
    """Formula 2's edges, which a board day that formula 2 ranked still words by (#428)."""

    def test_a_usual_pace_of_nothing_was_under_the_floor_and_one_below_nothing_had_been_losing_stars(self):
        self.assertIn("its usual pace was under 1 star a day", formula_2.why(row(baseline=0))["line"])
        self.assertIn("it had been losing stars", formula_2.why(row(baseline=-0.01))["line"])
        self.assertEqual(formula_2.growth(row(baseline=0))["note"], "baseline under 1 a day")
        self.assertEqual(formula_2.growth(row(baseline=-0.01))["note"], "it had been losing stars")

    def test_the_stars_above_its_own_trend_are_given_at_a_usual_pace_of_nothing_and_not_below_it(self):
        self.assertEqual(formula_2.why(row(baseline=0))["above"], "90")
        self.assertIsNone(formula_2.why(row(baseline=-0.01))["above"])
        self.assertIn("+96 in 2 days", formula_2.why(row(baseline=-0.01))["line"])


def history(**counts: int | None) -> list[int | None]:
    """A star history of 31 days whose recent days are the last two, starting from 400 stars two days before the board
    day, with no count on any day before them but those given, by how many days before the board day each is."""
    days = [None] * 31
    days[28:] = [400, 448, 496]
    for name, count in counts.items():
        days[30 - int(name.removeprefix("d"))] = count
    return days


class AFormula3Reason(unittest.TestCase):
    """Formula 3's edges (#428): its usual pace lies between its own pace and the pace expected of its size, so the
    pace for its size is higher, lower, or the same as its own; and its star history says whether it has a count in
    the 14 days before its recent days, and whether one there stands above the count they start from."""

    def test_the_pace_for_its_size_is_higher_under_its_usual_pace_the_same_at_it_and_lower_over_it(self):
        counted = history(d16=390)
        said = [
            formula_3.why(row(baseline=baseline, divided_by=1.5, star_history=counted))["detail"]
            for baseline in (1.49, 1.5, 1.51)
        ]
        self.assertIn("with the higher pace expected of a repository of its size", said[0])
        self.assertIn("which is also the pace expected of a repository of its size", said[1])
        self.assertIn("with the lower pace expected of a repository of its size", said[2])

    def test_a_count_16_days_before_the_board_day_is_one_before_its_recent_days_and_one_17_days_before_is_not(self):
        """The 14 days before two recent days end 2 days before the board day, so they start 16 days before it."""
        before = formula_3.why(row(baseline=0.2, divided_by=1.1, star_history=history(d16=390)))["detail"]
        self.assertIn("Its usual pace blends its own 0.2 a day", before)
        earlier = formula_3.why(row(baseline=0, divided_by=1.4, star_history=history(d17=390)))["detail"]
        self.assertIn("It has no count in the 14 days before those 2 days", earlier)

    def test_it_stood_higher_only_where_a_count_before_its_recent_days_is_above_the_one_they_start_from(self):
        said = [
            formula_3.why(row(baseline=0, divided_by=1.4, star_history=history(d16=count)))["detail"]
            for count in (401, 400)
        ]
        self.assertIn("It had stood higher in the 14 days before those 2 days", said[0])
        self.assertNotIn("stood higher", said[1])

    def test_a_file_names_formula_3_from_version_3_on_and_formula_2_below_it_or_with_none(self):
        versions = [{"formula_version": 2}, {"formula_version": 3}, {"formula_version": 4}, {}]
        self.assertEqual([formula_of(board) for board in versions], [formula_2, formula_3, formula_3, formula_2])


class AGain(unittest.TestCase):
    def test_a_gains_cell_is_a_loss_below_nothing_and_nil_at_nothing_and_neither_for_the_smallest_gain(self):
        self.assertEqual(
            [gain_class(-0.5), gain_class(0), gain_class(None), gain_class(0.5)], [" loss", " nil", " nil", ""]
        )

    def test_a_rows_gain_a_day_takes_its_class_from_what_it_gained_over_its_recent_days(self):
        def gained(stars: int, days: int) -> str:
            return per_day_class({"recent_stars": stars, "recent_days": days})

        # A star in two days is a gain, though it is under one a day, and a star lost in two days is a loss.
        self.assertEqual([gained(1, 2), gained(-1, 2), gained(0, 2), gained(-3, 1)], ["", " loss", " nil", " loss"])


class ABoard(unittest.TestCase):
    def test_a_board_published_many_days_after_its_day_was_made_late_as_one_two_days_after_was(self):
        def published(days_after: int) -> dict:
            return {"board_day": "2026-11-09", "published_at": f"2026-11-{9 + days_after:02}T00:41:07Z"}

        self.assertEqual(MADE_LATE, 2)
        self.assertEqual([made_late(published(after)) for after in (0, 1, 2, 5)], [False, False, True, True])

    def test_a_count_of_stars_at_a_bands_stop_falls_in_the_band_above(self):
        bands = [
            Band(number=0, label="200–1k", below=1000, word="200-1k", name="200–1k"),
            Band(number=1, label="1k–3k", below=3000, word="1k-3k", name="1k–3k"),
            Band(number=2, label="3k+", below=None, word="3k-plus", name="3k or more"),
        ]
        names = [band_name(bands, stars) for stars in (999, 1000, 2999, 3000, 500000)]
        self.assertEqual(names, ["200–1k", "1k–3k", "1k–3k", "3k or more", "3k or more"])


if __name__ == "__main__":
    unittest.main()
