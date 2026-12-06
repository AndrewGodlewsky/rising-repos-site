"""Formula 3's words: for a row, and for each part of a page that says something else under another formula (#428).

AndrewGodlewsky/RisingRepos#339 replaced formula 2 with formula 3. `formulas.formula_of` gives a board the module of
the formula its file names, this one or sitebuild/formula_2.py, which has the same names, and the build, the
templates, and the agent copy ask that module for a row's words and for the page's. So a board is worded by the
formula that ranked it, and nothing outside the two modules asks which formula that was.
"""

from sitebuild.formatting import figure, rounded, signed, times

VERSION = 3
"""The formula these words are for. A board day's history.json names it, so that its script draws each opened row as
this formula's drawing (templates/js/opened-row.js)."""

REACH = 14
"""How many days before a row's recent days its baseline and its earlier high reach back: the days its own pace is
measured over, at most, and the days in which a higher count than the one its recent days start from makes the stars up
to it not new (AndrewGodlewsky/RisingRepos#339)."""

PACE_SUBHEADING = "usual, then recent"
"""What the board's own-pace column sets side by side, under its heading: its usual pace, then its recent days, which
are two or three."""

PACE_MARK = "its new stars a day over its last 2 or 3 days"
"""What the agent copy's mark for a row's pace says its recent pace is."""

BASELINE_DESCRIPTION = (
    "Each repository on the newest board, placed by its usual pace against the pace of its last two or three days."
)
"""The Baseline page's description, for a search engine and a link's preview."""

BASELINE_LEDE = "placed by its usual pace against the pace of its last two or three days"
"""The end of the Baseline page's lede, after its count of the repositories on the board."""

BASELINE_CAPTION = (
    "Across, its usual pace: its own stars a day before its last two or three days, blended with the pace expected of"
    " a repository of its size. Up, the new stars a day it gained over those days. The further above the dashed line of"
    " its own pace, the higher its score. The board itself is ordered by pace for size."
)
"""The caption of the Baseline page's chart."""

BASELINE_AXIS = "Usual pace"
"""What the Baseline page's chart places a repository by across: its axis's name, and in lower case how the chart's
label for a screen reader says it."""

BASELINE_COLUMN = "Usual"
"""The name of the Baseline page's column of usual paces, before ", a day", which its readout names the place across
by."""

BASELINE_NOTE = (
    "Growth is its score, its recent pace as a multiple of its usual pace. A repository with no count in the 14 days"
    " before its recent days is held to the pace expected of its size alone."
)
"""The note under the Baseline page's table."""


def before_recent(row: dict) -> tuple[list[int | None], int]:
    """A row's star counts on the `REACH` days before its recent days, oldest first, null where it has none, and its
    count on its recent days' first day, which is one of the three counts its score reads, from its star history
    (AndrewGodlewsky/RisingRepos#193). Every formula 3 row carries its history, and has a count on that first day."""
    counts = row["star_history"]
    start = len(counts) - 1 - row["recent_days"]
    return counts[start - REACH : start], counts[start]


def stood_higher(row: dict) -> bool:
    """Whether a row's count had stood higher on one of the `REACH` days before its recent days than on their first,
    so that only its stars above that high are new."""
    before, start = before_recent(row)
    return any(count is not None and count > start for count in before)


def why(row: dict) -> dict:
    """Why a row's repository is on its board, in words, from the numbers its file gives the row as its score worked
    them out (AndrewGodlewsky/RisingRepos#49): `line` for the row, and `detail`, the score and the sum it came from,
    for the row's expanded view, with `gained`, the line's first half, and `above`, the stars above its own trend,
    which the opened row's drawing labels itself with.

    Every row is worded alike: its score is its recent pace over what the file names `divided_by`, which the page calls
    its usual pace, so the score is always a multiple of it, and its excess is its new stars above what that pace would
    have brought, its stars above its own trend. Its new stars are those above the highest count it held in the `REACH`
    days before its recent days. The detail gives the sum, then says what its usual pace was made of: its own pace
    before its recent days, blended with the pace expected of a repository of its size, which the site names but
    cannot give, since it is worked out from a count the file does not carry. Where its star history has no count on
    any of those days, it was held to that pace alone, and the detail says so. A row read over three days says why, and
    one whose count had stood higher in those days says that only the stars above that high are new, both from its
    history. The site works out no score: it rounds what it shows.
    """
    days, baseline, divisor = row["recent_days"], row["baseline"], row["divided_by"]
    those = f"those {days} days"
    above = figure(row["excess"], 0)
    gained_text = f"{signed(above)} above its own trend"
    detail = (
        f"That multiple is its score: {figure(row['recent_stars'], 0)} new stars ÷ {days} days ÷ its usual "
        f"{figure(divisor, 2)} a day."
    )
    if days == 3:
        detail += " It is read over 3 days, not 2, since it has no count on one of the 2 days before the board day."
    if stood_higher(row):
        detail += (
            f" It had stood higher in the {REACH} days before {those}, and only its stars above that high are new."
        )
    if all(count is None for count in before_recent(row)[0]):
        detail += (
            f" It has no count in the {REACH} days before {those}, so its usual pace is the pace expected of a"
            " repository of its size."
        )
    elif baseline == divisor:
        detail += (
            f" Its usual pace is its own {figure(baseline, 2)} a day before {those}, which is also the pace expected of"
            " a repository of its size."
        )
    else:
        # A baseline of 0 is a pace that gained nothing or lost stars, which formula 3 takes as 0.
        own = f"its own {figure(baseline, 2)} a day" if baseline else "its own pace"
        own += f" before {those}" + ("" if baseline else ", which gained it no stars,")
        side = "higher" if divisor > baseline else "lower"
        detail += f" Its usual pace blends {own} with the {side} pace expected of a repository of its size."
    return {
        "line": f"{gained_text} · {times(row['score'])}× its usual pace",
        "detail": detail,
        "gained": gained_text,
        "above": above,
    }


def growth(row: dict) -> dict:
    """A row's growth, as the Baseline page's table and an opened row give it: the multiple the ranking itself uses.
    Its score is always its recent pace over its usual pace, so `multiple` is the score written as a multiple ('130×'),
    and `pace` and `note` are None. The site computes nothing: it rounds the score the file gives, as `times` does."""
    return {"multiple": f"{times(row['score'])}×", "pace": None, "note": None}


def usual_pace(row: dict) -> float:
    """The usual pace a row's own-pace cell and the Baseline page's table give it, and its small drawing is drawn
    against: what its score divides by, `divided_by`."""
    return row["divided_by"]


def recent_run(days: int) -> str:
    """Where a row's small drawing of 14 days starts its recent run, as the stylesheet's `--s`, for a row read over
    three recent days, which starts a day sooner than two; nothing for two, the stylesheet's own place."""
    return f";--s:{(14 - days) / 14:.3f}" if days > 2 else ""


def extra_facts(row: dict) -> list[list[str]]:
    """What an opened row's facts give after its multiple: its pace for size, which places it on the board, and the
    forks it gained over its recent days, which it needs one of to be on it (AndrewGodlewsky/RisingRepos#339), what a
    reader looks for to see why it stands where it does. The pace for size is a small number with no unit of its own,
    so it takes three places."""
    return [
        ["Pace for size", figure(row["pace_for_size"], 3)],
        ["Forks gained", f"{row['recent_forks']:,} in {row['recent_days']} days"],
    ]


def floor_note(rows: list[dict]) -> None:
    """What the Baseline page's chart says of the repositories on a floor: nothing, since formula 3's usual pace has
    no floor, and one under 1 star a day is placed where it is."""
    return None


def drawing_words(row: dict) -> tuple[list, list[str]]:
    """What an opened row's drawing of its own pace against what it gained is drawn from and labelled with: it runs
    over the `REACH` days before the row's recent days and its two or three recent days, and its dashed line is its
    usual pace, what its score divides by. The numbers its lines take are [that pace, to two places, its stars above
    its own trend, to two places, its recent days]: the dashed line rises at that pace and ends that far under the
    board day's count, so that the shading's height there is the file's excess. Where the count its recent days start
    from is the highest of those days, as it is for most rows, the dashed line starts from that count; where its count
    had stood higher before them, it starts from that high, above which alone its stars are new. Its words are [the
    label at the end of what it gained, which is the first half of the row's line, from `why`; the label at the end of
    its usual pace; the label of its usual pace; the whole of it in a sentence for a screen reader; the note under the
    drawing; and the axis's two ends]. Every figure takes its sign as `figure` and `signed` give it, and the script
    writes none of them (P6)."""
    divisor = float(rounded(row["divided_by"], 2))
    days = row["recent_days"]
    reason = why(row)
    usual, own = figure(divisor, 2), times(days * divisor)
    sentence = (
        f"Its usual pace is {usual} stars a day. Over its last {days} days it gained {figure(row['recent_stars'], 0)}"
        f" new stars, where that pace would have given {own}: {reason['above']} above its own trend."
    )
    start = (
        f"its highest count in the {REACH} days before them, since only the stars above it are new"
        if stood_higher(row)
        else "its count where they start"
    )
    note = (
        "Its stars, day by day, where a gap is a day with no count. The dashed line is its usual pace over its last"
        f" {days} days, carried on from {start}."
    )
    words = [
        reason["gained"],
        f"At its usual pace: {signed(own)}",
        f"Usual pace, {usual} a day",
        sentence,
        note,
        f"{REACH + days} days before",
        f"The last {days} days",
    ]
    return [divisor, float(rounded(row["excess"], 2)), days], words
