"""The Baseline page's pace chart geometry: log-scale ticks, dots, labels, and diagonal guides (#252)."""

import math

TOP = 10
"""How many rows at the head of a board take the accent, in the pace chart and at their rank in the list. The pace
chart names each of them by rank beside its dot, so that every dot in the accent is named (#431)."""


def _ticks(low: float, high: float) -> list[float]:
    """The powers of ten from `low` to `high` inclusive, for a log axis: 1, 10, 100, 1000. Always at least one
    decade, so that a board whose rows all sit at one pace still has an axis."""
    first = int(math.floor(math.log10(low)))
    last = max(int(math.ceil(math.log10(high))), first + 1)
    return [10.0**power for power in range(first, last + 1)]


PHONE_PLOT = 240
"""About how wide Baseline's plot is, in px, on the narrowest phone the site is made for, 360 px: the guides' labels
along its top edge are placed so that they fit there, and so on any wider plot, where they stand further apart."""

GLYPH = 6.6
"""How wide one character of a guide's label is, in px: it is set in 11 px Rising Mono, whose characters are each
0.6 of its size."""


def _place_top_labels(guides: list[dict]) -> None:
    """Whether the label of each guide that leaves the plot by its top edge ends at its line's end, `flip`, or starts
    4 px past it, as every label once did by whether its line ended past 80 % across. Formula 3's usual pace has no
    floor, so its axis can start at 0.1 and span a decade more, and the 3× and 10× lines then leave the top edge so
    close that one label, past 80 %, ended at its line and the next, short of it, started at its own, and the two
    met on a phone (#428). So from the right, each label starts past its line's end where it fits there on a phone's
    plot, short of the label to its right or of the plot's edge, and otherwise ends at it. "own pace" is set beside
    its line on a phone (#34), so it keeps its own rule."""
    room = PHONE_PLOT
    for guide in sorted((g for g in guides if g["multiple"] != 1 and g["y2"] == 0), key=lambda g: -g["x2"]):
        at, wide = guide["x2"] / 100 * PHONE_PLOT, len(guide["label"]) * GLYPH
        guide["flip"] = at + 4 + wide > room
        room = at - wide if guide["flip"] else at + 4


def pace_chart(rows: list[dict]) -> dict | None:
    """The board's one chart: every row placed by its usual pace (across) against its recent pace (up), both in stars
    a day on log scales, so that a row's score, recent pace ÷ usual pace, is how far above the diagonal of its own pace
    it sits. The diagonals of 3×, 10×, 100×, and 1,000× are drawn as guides.

    The site computes no score: the usual pace is the divisor the file gives (`divided_by`), and the recent pace is the
    file's score times that divisor, which is the file's recent stars over its recent days. Under formula 3 the divisor
    is the repository's own pace blended with the pace expected of its size, which has no floor and can be under 1
    star a day, so the axis then starts below 1; under formula 2 it was the baseline or the floor of 1 star a day, and
    the page counts the rows on that floor by formula 2's `floor_note` (#428). Positions are percentages of the plot,
    so the page can stretch the chart to any shape and keep its dots round and its labels at their own size. None for
    a board with no rows, or rows without the numbers.
    """
    if not rows or "score" not in rows[0]:
        return None
    points = [(row["divided_by"], row["score"] * row["divided_by"]) for row in rows]
    xs, ys = _ticks(min(x for x, _ in points), max(x for x, _ in points)), _ticks(1, max(y for _, y in points))
    x0, x1, y0, y1 = math.log10(xs[0]), math.log10(xs[-1]), math.log10(ys[0]), math.log10(ys[-1])
    # A little room inside the frame, so that the dots at the floor and at the top clear the axes.
    x0, x1 = x0 - (x1 - x0) * 0.03, x1 + (x1 - x0) * 0.01
    # And room above the top tick, so that no dot sits on the plot's top edge. A rank's mark is set level with its
    # dot, half of it above, and the labels of the guides that leave by that edge stand just above it, so a dot on it
    # put its mark into their row, with the script and without it (#441). A mark is about 15 px tall, and 4 % of the
    # span keeps the highest dot about 10 px below the edge on a phone's plot, 260 px tall, and more on a desktop's.
    y1 += (y1 - y0) * 0.04

    def left(x: float) -> float:
        return round((math.log10(x) - x0) / (x1 - x0) * 100, 2)

    def top(y: float) -> float:
        return round((y1 - math.log10(y)) / (y1 - y0) * 100, 2)

    dots = [{"left": left(x), "top": top(y), "rank": row["rank"]} for row, (x, y) in zip(rows, points, strict=True)]
    # The labelled dots, by rank: every top row (#431). Dots that sit close together share one label, "1, 2", placed
    # at the first of them, so that a label does not drift from its dot. The build cannot know the size the chart is
    # drawn at, so where the script runs it sets the labels again at that size (#187).
    labels: list[dict] = []
    for dot in dots[:TOP]:
        near = next(
            (label for label in labels if abs(label["left"] - dot["left"]) < 6 and abs(label["top"] - dot["top"]) < 6),
            None,
        )
        if near:
            near["text"] += f", {dot['rank']}"
        else:
            labels.append({"text": str(dot["rank"]), "left": dot["left"], "top": dot["top"]})
    guides = []
    for multiple in (1, 3, 10, 100, 1000):
        # The diagonal y = multiple · x, clipped to the plot: in log space, a line of slope 1.
        shift = math.log10(multiple)
        start, end = max(x0, y0 - shift), min(x1, y1 - shift)
        if start >= end:
            continue
        # On a phone, "own pace" is set beside its line, at a point 60% of the way along it, and not at the line's
        # end: there the 3× line leaves the chart too, and the two labels printed on top of each other (#34). The
        # area below and to the right of the line is the board's emptiest, since a row is there only when its recent
        # pace is under its usual one.
        beside = start + (end - start) * 0.6
        guides.append(
            {
                "multiple": multiple,
                "x1": left(10**start),
                "y1": top(10 ** (start + shift)),
                "x2": left(10**end),
                "y2": top(10 ** (end + shift)),
                "bx": left(10**beside),
                "by": top(10 ** (beside + shift)),
                "label": "own pace" if multiple == 1 else f"{multiple:,}×",
                "flip": left(10**end) > 80,
            }
        )
    _place_top_labels(guides)
    return {
        # Every dot as one path, in the board's order, the top rows in their own: a zero-length stroke with a round
        # cap is a dot, placed to a tenth of a percent. One path costs about 12 bytes a row, where an element for each
        # dot cost several times that. baseline.js reads the dots back from these, in order.
        "lead": "".join(f"M{round(dot['left'], 1):g} {round(dot['top'], 1):g}h0" for dot in dots[:TOP]),
        "rest": "".join(f"M{round(dot['left'], 1):g} {round(dot['top'], 1):g}h0" for dot in dots[TOP:]),
        "count": len(dots),
        "labels": labels,
        "guides": guides,
        # A tick under 1, which only formula 3's divisor reaches, is written as its decimal, 0.1, and not rounded to 0.
        "xticks": [{"at": left(x), "text": f"{x:,.0f}" if x >= 1 else f"{x:g}"} for x in xs],
        "yticks": [{"at": top(y), "text": f"{y:,.0f}"} for y in ys],
    }
