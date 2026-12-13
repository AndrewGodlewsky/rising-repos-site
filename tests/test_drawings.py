"""The two drawings: that a mark is where its figures say (#50).

`pace_chart` places every row of a board on Baseline's chart, by its usual pace across and its recent pace up,
and `stars_line` draws one row's stars over the last 30 days as a line (#477). The tests of a built page see that
each drawing is there and what it says. The mutation report on `sitebuild/` (#47) changed where a mark is put 247
ways that no test noticed, the name of a guide among them.

A test of each coordinate would take its value from a run of the code. These hold what a reader could lose: a
dot at the tick of its pace, a row on the guide of its multiple, rows that sit close under one label, a higher
pace drawn higher. Each is a relation between what a row's figures are and where its mark is, so a change to the
drawing's room or its size leaves them standing, and a mark put in the wrong place does not.
"""

import math
import re
import unittest

from sitebuild import TOP, formula_2, formula_3, pace_chart, stars_line
from sitebuild.charts import GLYPH, PHONE_PLOT
from sitebuild.formatting import MINUS, STARS_BOX

DOT = re.compile(r"M([\d.-]+) ([\d.-]+)h0")
"""A dot in one of the chart's two paths: how far across it is and how far down, in hundredths of the plot."""

TENTH = 0.1
"""A dot is placed to a tenth of a hundredth of the plot, and a label and a tick to a hundredth."""


def rows(*paces: tuple[float, float]) -> list[dict]:
    """A board's rows with these paces, in rank order: the usual pace, and the recent one."""
    return [
        {"rank": rank, "divided_by": usual, "score": recent / usual} for rank, (usual, recent) in enumerate(paces, 1)
    ]


def chart(*paces: tuple[float, float]) -> dict:
    """The chart of a board whose rows have these paces, in rank order: the usual pace, and the recent one."""
    return pace_chart(rows(*paces))


def dots(drawn: dict) -> list[tuple[float, float]]:
    """Each dot, in the order drawn: across and down."""
    return [(float(across), float(down)) for across, down in DOT.findall(drawn["lead"] + drawn["rest"])]


PATH = re.compile(r"[MmLlHhVvZz]|-?[\d.]+")
"""A command of a path, or one of its numbers."""


def runs(d: str) -> list[list[tuple[float, float]]]:
    """Each stretch of the path `d`, as its points in the box's own units, across and down, from the commands the
    stars' line and its fill are written in: a move begins a stretch, a pair after a move or a line is a line to it,
    and a lowercase command is from the point before, but for a path's first move, which is from the box's corner."""
    stretches: list[list[tuple[float, float]]] = []
    tokens = PATH.findall(d)
    x = y = 0.0
    command, at, start = "", 0, (0.0, 0.0)
    while at < len(tokens):
        token = tokens[at]
        if token.isalpha():
            command, at = token, at + 1
            if command in "Zz":
                x, y = start
            continue
        if command in "Hh":
            x = float(token) + (x if command == "h" else 0)
            at += 1
        elif command in "Vv":
            y = float(token) + (y if command == "v" else 0)
            at += 1
        else:
            dx, dy = float(token), float(tokens[at + 1])
            relative = command.islower() and not (command == "m" and not stretches)
            x, y = (x + dx, y + dy) if relative else (dx, dy)
            at += 2
            if command in "Mm":
                stretches.append([])
                start = (x, y)
                command = "l" if command == "m" else "L"
        stretches[-1].append((x, y))
    return stretches


class BaselinesChart(unittest.TestCase):
    def test_every_row_is_one_dot_in_the_boards_order_with_the_first_rows_in_a_path_of_their_own(self):
        drawn = chart(*[(2.0**place, 2.0 ** (place + 2)) for place in range(TOP + 5)])
        across = [dot[0] for dot in dots(drawn)]
        self.assertEqual((drawn["count"], len(across)), (TOP + 5, TOP + 5))
        self.assertEqual((len(DOT.findall(drawn["lead"])), len(DOT.findall(drawn["rest"]))), (TOP, 5))
        # Each row's usual pace is twice the one before, so each dot is further across than the last.
        self.assertEqual(across, sorted(across))
        self.assertEqual(len(set(across)), len(across))

    def test_a_dot_sits_at_the_tick_of_its_usual_pace_across_and_of_its_recent_pace_up(self):
        drawn = chart((1, 10), (10, 100), (100, 1000))
        across = {tick["text"]: tick["at"] for tick in drawn["xticks"]}
        up = {tick["text"]: tick["at"] for tick in drawn["yticks"]}
        self.assertEqual((list(across), list(up)), (["1", "10", "100"], ["1", "10", "100", "1,000"]))
        for (left, top), usual, recent in zip(dots(drawn), ("1", "10", "100"), ("10", "100", "1,000"), strict=True):
            self.assertAlmostEqual(left, across[usual], delta=TENTH)
            self.assertAlmostEqual(top, up[recent], delta=TENTH)
        # Ten times the pace is the same step every time, and a faster recent pace is higher up the plot.
        self.assertAlmostEqual(across["10"] - across["1"], across["100"] - across["10"], delta=0.02)
        self.assertAlmostEqual(up["1"] - up["10"], up["100"] - up["1,000"], delta=0.02)
        self.assertGreater(up["1"], up["1,000"])
        self.assertGreater(across["100"], across["1"])
        # The axis fills the plot, and its first tick and its last stand a little inside the frame.
        self.assertTrue(0 < across["1"] < 10 and 90 < across["100"] < 100, across)

    def test_a_row_gaining_at_a_guides_multiple_of_its_usual_pace_lies_on_that_guide(self):
        multiples = (1, 3, 10, 100, 1000)
        # Once on a board whose usual paces begin at 1 star a day, and once on one where they begin at 100.
        for slowest in (1.0, 100.0):
            rows = [(10 * slowest, 10 * slowest * multiple) for multiple in multiples]
            drawn = chart(*rows, (slowest, 2 * slowest), (100 * slowest, 150 * slowest))
            guides = {guide["multiple"]: guide for guide in drawn["guides"]}
            self.assertEqual(sorted(guides), list(multiples))
            self.on_their_guides(dots(drawn), guides, multiples, slowest)

    def on_their_guides(self, placed: list, guides: dict, multiples: tuple, slowest: float) -> None:
        for (left, top), multiple in zip(placed, multiples, strict=False):
            with self.subTest(multiple=multiple, slowest=slowest):
                guide = guides[multiple]
                run, rise = guide["x2"] - guide["x1"], guide["y2"] - guide["y1"]
                # How far the dot is from the line through the guide's two ends, in hundredths of the plot.
                away = abs((left - guide["x1"]) * rise - (top - guide["y1"]) * run) / math.hypot(run, rise)
                self.assertLess(away, 2 * TENTH)
                # The guide runs up to the right, across the plot and not along one edge of it.
                self.assertGreater(run, 10)
                self.assertLess(rise, -10)

    def test_a_guide_that_would_lie_outside_the_plot_is_not_drawn(self):
        # Usual paces from 1 to 10 and recent paces up to 50, so the plot reaches 100 stars a day at most. Ten times
        # a usual pace is in it for every row, and 1,000 times the slowest usual pace is ten times past its top.
        drawn = [guide["multiple"] for guide in chart((1.0, 2.0), (10.0, 50.0))["guides"]]
        self.assertNotIn(1000, drawn)
        self.assertEqual(drawn[:3], [1, 3, 10])

    def test_the_top_ten_rows_are_named_by_rank_at_their_dot_and_rows_that_sit_close_share_one_label(self):
        drawn = chart((1.0, 10.0), (1.05, 10.5), (100.0, 5000.0), *[(1.5 * 2**place, 2.0) for place in range(TOP)])
        placed = dots(drawn)
        labels = {label["text"]: (label["left"], label["top"]) for label in drawn["labels"]}
        # Ranks 1 and 2 are a hair apart, and rank 3 is far from both. Each of the top ten is named, every green dot
        # (#431), and no row after them.
        self.assertEqual(list(labels)[:2], ["1, 2", "3"])
        self.assertEqual(sorted(int(rank) for text in labels for rank in text.split(", ")), list(range(1, 11)))
        for text, rank in (("1, 2", 1), ("3", 3)):
            self.assertAlmostEqual(labels[text][0], placed[rank - 1][0], delta=TENTH)
            self.assertAlmostEqual(labels[text][1], placed[rank - 1][1], delta=TENTH)

    def test_rows_far_apart_across_or_up_each_keep_a_label_of_their_own(self):
        # The same usual pace and recent paces far apart, and then the same recent pace and usual paces far apart.
        self.assertEqual([label["text"] for label in chart((10.0, 20.0), (10.0, 2000.0))["labels"]], ["1", "2"])
        self.assertEqual([label["text"] for label in chart((1.0, 500.0), (100.0, 500.0))["labels"]], ["1", "2"])

    def test_the_floor_counts_the_rows_whose_usual_pace_is_one_star_a_day(self):
        """Formula 2's floor, which the page's note under the chart counts (#428)."""
        note = formula_2.floor_note(rows((1, 10), (1, 30), (2, 30), (40, 80)))
        self.assertTrue(note.startswith("The 2 on the left edge "), note)

    def test_the_labels_of_the_lines_that_leave_by_the_top_edge_do_not_meet_on_a_phones_plot(self):
        """Usual paces from 0.65 to 300 stars a day, as the example's newest board and one row more give them under
        formula 3, put the 3× and 10× lines' ends on the top edge so close that, set one past its line's end and the
        other ending at its own, the two labels met on a 360 px phone (#428). Each label's box is measured as the
        page sets it, past its line's end by 4 px or ending there, at the plot's width on that phone."""
        drawn = chart((0.65, 48), (1.2, 22.5), (12.82, 320), (2.91, 44), (1.33, 10.5), (300, 900))
        boxes = []
        for guide in drawn["guides"]:
            if guide["multiple"] == 1 or guide["y2"] != 0:
                continue
            at, wide = guide["x2"] / 100 * PHONE_PLOT, len(guide["label"]) * GLYPH
            boxes.append((at - wide, at) if guide["flip"] else (at + 4, at + 4 + wide))
        self.assertGreaterEqual(len(boxes), 2, drawn["guides"])
        boxes.sort()
        for (_, right), (left, _) in zip(boxes, boxes[1:], strict=False):
            self.assertLessEqual(right, left, boxes)
        self.assertLessEqual(boxes[-1][1], PHONE_PLOT, boxes)

    def test_formula_3_has_no_floor_and_a_usual_pace_under_1_is_placed_on_an_axis_that_starts_below_it(self):
        """Its usual pace blends its own pace with the pace expected of its size, and can be under 1 star a day: the
        axis then starts at 0.1, written as such, and no row is counted on a floor (#428)."""
        drawn = chart((0.4, 10), (1, 30), (2, 30), (40, 80))
        self.assertIsNone(formula_3.floor_note(rows((0.4, 10), (1, 30), (2, 30), (40, 80))))
        across = {tick["text"]: tick["at"] for tick in drawn["xticks"]}
        self.assertEqual(list(across), ["0.1", "1", "10", "100"])
        self.assertLess(across["0.1"], dots(drawn)[0][0], "the slowest dot is not right of 0.1")
        self.assertLess(dots(drawn)[0][0], across["1"], "the slowest dot is not left of 1")


class TheStarsLine(unittest.TestCase):
    """A row's stars over the last 30 days, drawn in its cell in place of its own pace (#477): one line through its
    `star_history`, each day one equal step across, on its own scale, with a soft fill under it and what it gained
    under the line."""

    def test_a_rows_line_steps_one_equal_step_a_day_from_its_lowest_count_at_the_bottom_to_its_highest_at_the_top(self):
        width, height = STARS_BOX
        counts = [1000 + day * day * 7 for day in range(31)]
        (run,) = runs(stars_line({"star_history": counts})["line"])
        self.assertEqual(len(run), 31)
        # The same 31 steps in every row: each day is one equal step across the whole box, whatever its counts.
        self.assertEqual([x for x, _ in run], [width * day / 30 for day in range(31)])
        (other,) = runs(stars_line({"star_history": [50_000 - day for day in range(31)]})["line"])
        self.assertEqual([x for x, _ in other], [x for x, _ in run])
        # Its lowest count is at the bottom and its highest at the top, with the rest between them as far up as
        # their counts are, so that the line shows the shape of its rise and not its size.
        low, high = run[0][1], run[-1][1]
        self.assertEqual(low, max(y for _, y in run))
        self.assertEqual(high, min(y for _, y in run))
        self.assertGreater(low, height * 0.8)
        self.assertLess(high, height * 0.2)
        for (_, y), count in zip(run, counts, strict=True):
            self.assertAlmostEqual((low - y) / (low - high), (count - counts[0]) / (counts[-1] - counts[0]), delta=0.03)
        # A row whose count fell is drawn falling, from the top down.
        self.assertLess(other[0][1], other[-1][1])

    def test_the_soft_fill_runs_under_each_stretch_of_the_line_down_to_the_floor(self):
        width, height = STARS_BOX
        counts = [None] * 5 + [200 + day for day in range(10)] + [None] + [300 + day for day in range(15)]
        drawn = stars_line({"star_history": counts})
        stretches, filled = runs(drawn["line"]), runs(drawn["fill"])
        self.assertEqual(len(stretches), 2)
        self.assertEqual(len(filled), 2)
        for stretch, area in zip(stretches, filled, strict=True):
            # Each area runs along its stretch of the line, then down to the floor under its last day and back
            # along the floor to under its first.
            self.assertEqual(area, [*stretch, (stretch[-1][0], height), (stretch[0][0], height)])

    def test_a_row_counted_for_fewer_days_starts_its_line_at_its_first_count_part_way_across(self):
        width, _ = STARS_BOX
        counts = [None] * 27 + [10_000, 11_200, 13_400, 15_502]
        (run,) = runs(stars_line({"star_history": counts})["line"])
        self.assertEqual([x for x, _ in run], [width * day / 30 for day in (27, 28, 29, 30)])
        (area,) = runs(stars_line({"star_history": counts})["fill"])
        self.assertEqual(min(x for x, _ in area), width * 27 / 30)

    def test_a_day_with_no_count_is_a_gap_in_the_line_and_never_drawn_as_0(self):
        width, height = STARS_BOX
        counts = [5000 + 40 * day for day in range(31)]
        counts[12] = None
        stretches = runs(stars_line({"star_history": counts})["line"])
        self.assertEqual(
            [[x for x, _ in stretch] for stretch in stretches],
            [
                [width * day / 30 for day in range(12)],
                [width * day / 30 for day in range(13, 31)],
            ],
        )
        # A count of 0 would sit far under the lowest count, 5,000, at the foot of the scale or below it: no point
        # is lower than the first day's, which is the lowest count there is.
        self.assertEqual(max(y for stretch in stretches for _, y in stretch), stretches[0][0][1])
        self.assertLess(stretches[0][0][1], height)
        # A board day whose day before has no count still ends the line, with no stretch to draw, so that its dot
        # stands on it.
        counts[29] = None
        last = runs(stars_line({"star_history": counts})["line"])[-1]
        self.assertEqual(set(last), {(width, last[0][1])})

    def test_under_the_line_a_row_shows_what_it_gained_over_the_days_drawn_and_how_many_days(self):
        def under(counts: list) -> str:
            drawn = stars_line({"star_history": counts})
            return f"{drawn['gained']} {drawn['days']}"

        self.assertEqual(under([18_968 + day * 166 for day in range(31)][:30] + [24_116]), "+5,148 in 30 days")
        self.assertEqual(under([None] * 27 + [1_000, 3_000, 5_000, 6_502]), "+5,502 in 3 days")
        self.assertEqual(under([None] * 29 + [700, 820]), "+120 in 1 day")
        self.assertEqual(under([None] * 20 + [900] * 5 + [None] * 5 + [780]), f"{MINUS}120 in 10 days")
        self.assertEqual(under([400] * 31), "0 in 30 days")

    def test_a_screen_reader_hears_the_line_as_its_first_and_last_counts_and_the_days_they_span(self):
        counts = [18_968, *([None] * 29), 24_116]
        self.assertEqual(stars_line({"star_history": counts})["said"], "From 18,968 to 24,116 stars over 30 days")
        self.assertEqual(
            stars_line({"star_history": [None] * 28 + [12, 30, 75]})["said"], "From 12 to 75 stars over 2 days"
        )

    def test_a_row_with_no_star_history_or_one_count_alone_has_no_line(self):
        self.assertIsNone(stars_line({}))
        self.assertIsNone(stars_line({"star_history": [None] * 30 + [480]}))


if __name__ == "__main__":
    unittest.main()
