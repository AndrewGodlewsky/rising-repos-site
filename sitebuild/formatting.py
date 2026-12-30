"""Dates, figures, signs, board notes, and row paces, worded once for every page and agent copy (#252). A row's
reason is worded by the formula that ranked its board, in sitebuild/formula_2.py and sitebuild/formula_3.py (#428)."""

from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from functools import cache
from statistics import median
from types import ModuleType
from typing import NamedTuple

MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
SHORT_MONTHS = tuple(month[:3] for month in MONTHS)
"""Each month as a short date writes it, 'Nov'. The Search page's script is given them, to word the board day the
query service names in the same form (#308)."""
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

NEW_UNTOLD = (
    "What is new on this board cannot be told: the board before it held a star band back or listed no repository, "
    "so one missing from it may have been kept off."
)
"""What About this board says when New cannot be told, which the agent copy's header says too (#176)."""

MINUS = "\N{MINUS SIGN}"
"""What a figure below 0 is written with (AndrewGodlewsky/RisingRepos#199): the true minus, which the site's type
draws as wide as the plus and the figures, not the hyphen. A loss takes it, and so does a pace that was falling."""

STARS_BOX = (90, 30)
"""The box a row's line of its stars over 30 days is drawn in (#477), in the drawing's own units: 3 across for each of
the 30 days, and 30 down, so that every point is a whole number. It is three times as wide as it is high, the shape
the stylesheet gives the box at every width, so that the drawing is never stretched and its dot stays round."""

STARS_VIEWBOX = f"0 0 {STARS_BOX[0]} {STARS_BOX[1]}"
"""`STARS_BOX` as the viewBox of a row's drawing, which the page's rows and the script's rows are drawn in alike."""

STARS_TOP, STARS_FOOT = 2, 28
"""How far down the box a row's highest count and its lowest are drawn: a little inside its top, and a little above
its foot, where the dashed floor runs, so that the line never runs along the floor."""

MADE_LATE = 2
"""How many days after its board day, by the date in UTC, a board's publish time must fall for its page to say that
the board was made after its day. The daily job publishes a board on its day, or early on the next."""


def long_date(day: str) -> str:
    """'2026-11-09' as '9 November 2026'."""
    value = date.fromisoformat(day)
    return f"{value.day} {MONTHS[value.month - 1]} {value.year}"


def new_means(since: str) -> str:
    """What New means on a board, back to the first board day `since`, in the words of the page's About this board and
    of the agent copy's header, so that the two say it from one place (#176)."""
    return (
        f"New means under a name on none of the boards before this one, back to the first on {long_date(since)}. "
        "A repository renamed or moved since counts as new, and its opened row still lists the boards it was on before."
    )


def listed(items: list[str], last: str = "and") -> str:
    """['A'] as 'A', two joined by `last`, as 'A and B', and three as 'A, B, and C'."""
    if len(items) < 3:
        return f" {last} ".join(items)
    return ", ".join(items[:-1]) + f", {last} " + items[-1]


def long_dates(days: list[str]) -> str:
    """['2026-11-09'] as '9 November 2026', two days joined by 'and', and three as 'A, B, and C'."""
    return listed([long_date(day) for day in days])


def short_date(day: str) -> str:
    """'2026-11-09' as '9 Nov'."""
    value = date.fromisoformat(day)
    return f"{value.day} {SHORT_MONTHS[value.month - 1]}"


def weekday_date(day: str) -> str:
    """'2026-11-12' as 'Thu 12 Nov': a day of an opened row's activity calendar
    (AndrewGodlewsky/RisingRepos#405)."""
    return f"{WEEKDAYS[date.fromisoformat(day).weekday()][:3]} {short_date(day)}"


def day_name(day: str) -> str:
    """A day as an opened row names it: '2026-11-09' as '9 Nov 2026'. The Search page's script words a result's
    board day in this form too, from `SHORT_MONTHS`, since the query service names the day only once the page is
    open (sitebuild/templates/search.js, #308)."""
    return f"{short_date(day)} {day[:4]}"


def day_in_month(day: str) -> str:
    """'2026-11-09' as 'Monday 9 November'."""
    value = date.fromisoformat(day)
    return f"{WEEKDAYS[value.weekday()]} {value.day} {MONTHS[value.month - 1]}"


def month_day(day: str) -> str:
    """'2026-11-30' as '30 November': the day History's month in progress names for its page (#432)."""
    value = date.fromisoformat(day)
    return f"{value.day} {MONTHS[value.month - 1]}"


def month_name(month: str) -> str:
    """'2026-11' as 'November 2026'."""
    year, number = month.split("-")
    return f"{MONTHS[int(number) - 1]} {year}"


def utc_time(moment: str) -> str:
    """'2026-11-10T00:41:07Z' as '10 November 2026 at 00:41 UTC'."""
    value = datetime.fromisoformat(moment)
    return f"{long_date(value.date().isoformat())} at {clock(moment)}"


def clock(moment: str) -> str:
    """'2026-11-10T00:41:07Z' as '00:41 UTC'."""
    return f"{datetime.fromisoformat(moment):%H:%M} UTC"


def repositories(count: int) -> str:
    """5 as '5 repositories', 1 as '1 repository', and 0 as 'No repositories'."""
    if count == 0:
        return "No repositories"
    return "1 repository" if count == 1 else f"{count:,} repositories"


def partial_days(board: dict, lacked: list[dict]) -> dict | None:
    """What a board's page says about the partial snapshot days its ranking read: days on which the collector's
    snapshot missed some repositories (RisingRepos#45).

    None when the board's file does not say, as a file published before the data contract had `partial_days`
    does not. The page then says nothing about partial days: it neither names one nor says there was none.
    Otherwise `recent` lists, newest first as the file does, the other days over which the ranking measures a recent
    pace, but for any of `lacked`, the days the ranking lacked as `lacked_days` gives them, whose own note states it,
    so that the file's `unranked` is read in one place (AndrewGodlewsky/RisingRepos#166). `earlier`
    is how many days the ranking reads only further back, and `oldest` and `newest` the span they fall in, so that the
    page words one day and many alike.
    """
    if "partial_days" not in board:
        return None
    days = board["partial_days"]
    lacked_on = {day["day"] for day in lacked}
    earlier = [day["snapshot_day"] for day in days if not day["recent"]]
    return {
        "recent": [
            day["snapshot_day"]
            for day in days
            if day["recent"] and day["snapshot_day"] != board["board_day"] and day["snapshot_day"] not in lacked_on
        ],
        "earlier": len(earlier),
        "oldest": min(earlier, default=None),
        "newest": max(earlier, default=None),
    }


def lacked_days(board: dict) -> list[dict]:
    """Each day the board's ranking needed and lacked, as its file names it (`unranked`,
    AndrewGodlewsky/RisingRepos#13), with its `kind`, told once here for the notes in the band and for the message
    under a board with no row:

    - "missing": no snapshot was kept that day, which kept `repositories` from the ranking. A board with rows
      ranked the others without it (#735);
    - "unranked": its snapshot was partial and missed `repositories` that the ranking could otherwise have ranked;
    - "partial": its snapshot was partial but missed none of those.

    Empty for a file older than the field.
    """
    return [
        {
            "day": day["snapshot_day"],
            "repositories": day["repositories"],
            "kind": "missing" if day["status"] == "missing" else "unranked" if day["repositories"] else "partial",
        }
        for day in board.get("unranked", [])
    ]


def missed_by_day(days: list[dict]) -> str:
    """How many repositories each of several days kept from the ranking, for the one note that names them all (#719):
    '174 on 28 July, 179 on 27 July, and 177 on 26 July'. `days` are as `lacked_days` gives them. The counts are never
    added up, since a repository that two days' snapshots missed is in the count of each."""
    return listed([f"{day['repositories']:,} on {month_day(day['day'])}" for day in days])


def why_none(board: dict, lacked: list[dict]) -> str | None:
    """Why a board that lists no row lists none, as the message under it says, so that a board held back, or one whose
    ranking lacked a day, never reads as a day on which nothing rose (AndrewGodlewsky/RisingRepos#13): "held" when it
    holds a star band, as `state` says; otherwise "missing" or "unranked" when one of the days its ranking lacked
    (`lacked`, as `lacked_days` gives them) is of that kind, a missing day first; and "none" when nothing kept a
    repository off, as for a file older than those fields. None for a board that lists rows. It is given `lacked` and
    asks `state`, and reads neither field itself, so that each is read in one place (AndrewGodlewsky/RisingRepos#166,
    AndrewGodlewsky/RisingRepos#461)."""
    if board["rows"]:
        return None
    if state(board) == "held":
        return "held"
    kinds = {day["kind"] for day in lacked}
    return next((kind for kind in ("missing", "unranked") if kind in kinds), "none")


def star_run(run: dict) -> str:
    """A run of star counts as a file gives it, in words: 1,000 to 2,999; 30,000 or more, for a run with no most;
    and 281, for a run of one count."""
    least, most = run["least_stars"], run["most_stars"]
    if most is None:
        return f"{least:,} or more"
    return f"{least:,}" if most == least else f"{least:,} to {most:,}"


def state(board: dict) -> str:
    """Which of the data contract's three kinds of board a file gives (AndrewGodlewsky/RisingRepos#13): "rows",
    "empty", or "held". A file older than the field held no star band back, so it is "rows" when it lists rows and
    "empty" when it lists none. It is the one function that reads the field: `holds`, `comparable`, and each part
    that needs only to know whether a board is held ask it, so that a part that names no band builds no words for one
    (AndrewGodlewsky/RisingRepos#461). The board's page still copies the field into its `data-state` as the file
    gives it, and gives none for a file older than the field."""
    return board.get("state", "rows" if board["rows"] else "empty")


def holds(board: dict) -> dict | None:
    """What a board's page says about the star bands its board holds back (AndrewGodlewsky/RisingRepos#13): each
    band whose rows are left off, as `bands`, and each run of star counts the board day's own snapshot missed, as
    `missed`, which is why, both lowest first in words, as the file gives them.

    None when `state` says the board is not held, as for a file older than the field: the page then says nothing of
    a hold. The site decides no hold. RisingRepos decides each from its record of the board day's snapshot, and the
    file names the bands and the counts.
    """
    if state(board) != "held":
        return None
    return {
        "bands": [star_run(band) for band in board["holds"]],
        "missed": [star_run(run) for run in board["missed_stars"]],
    }


def rounded(value: float | Decimal, places: int) -> Decimal:
    """`value` to `places` decimal places, a half rounded up, as a reader rounds: 10.5 to none as 11, and 8.125 to
    two as 8.13. It rounds the number as JSON wrote it, not its nearest binary fraction, which may lie below it."""
    return Decimal(str(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def figure(value: float | Decimal, places: int) -> str:
    """A number to at most `places` decimal places, with thousands parted by commas, no zero at the end, and the true
    minus below 0: 260.0 as '260', 30.1667 to two places as '30.17', 1285.909 to two places as '1,285.91', and -3.421
    to two places as '−3.42'. The sign is the rounded figure's, so one that rounds to 0 takes none: -0.004 to two
    places is '0'. Every figure the site writes, a gain's or a loss's among them, takes its sign here."""
    number = rounded(value, places)
    text = f"{abs(number) if number == 0 else number:,}".replace("-", MINUS)
    return text.rstrip("0").rstrip(".") if "." in text else text


def fixed(value: Fraction, places: int) -> str:
    """A number worked out exactly, as a share of a board's rows is, to exactly `places` decimal places, a half rounded
    up, with thousands parted by commas and the true minus below 0: 4329/1000 to one place as '4.3', 5 as '5.0', and
    -1/4 as '−0.3'. Its zeros at the end are kept, where `figure` drops them, since a share and its change are each
    given to one place, and '5' beside '4.3' would read as a figure of another kind (#442). The sign is the rounded
    figure's, so -1/25 to one place is '0.0'."""
    exact = Decimal(value.numerator) / Decimal(value.denominator)
    number = exact.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return f"{abs(number) if number == 0 else number:,}".replace("-", MINUS)


def times_shown(score: float) -> Decimal:
    """The number `times` writes for a score, for a count or a median of the multiples a reader sees: 9.96 as 10. A
    page that counted the scores themselves would leave it out of those at 10× or more, beside a table that shows it
    as one (#772)."""
    number = rounded(score, 1)
    return number if abs(number) < 10 else rounded(score, 0)


def times(score: float) -> str:
    """A score as a multiple of a usual pace, without a cap: to one decimal place under 10, and a whole number from
    10, which needs no decimal to read. 8.63 as '8.6', 4.0 as '4', 9.96 as '10', and 1285.9 as '1,286'. Its places go
    by size, so a figure below 0 takes them as the same figure above 0 does: -12.34 as '−12'."""
    return figure(times_shown(score), 1)


def at_a_glance(rows: list[dict], formula: ModuleType) -> dict:
    """What the strip over Baseline's chart sums a board's rows up as (#772), worked out from the multiples as the
    table's Growth column shows them, so that a reader who counts down the column finds the same: how many rows have
    a multiple, as `counted`, since under formula 2 a row may have none; the `median` of those, halfway between the
    middle two where they are even in number, and given in full; how many are at 10 or more and at 100 or more, as
    `tens` and `hundreds`; and the `highest`. The median and the highest are None where no row has a multiple."""
    shown = [times_shown(row["score"]) for row in rows if formula.growth(row)["multiple"]]
    return {
        "counted": len(shown),
        "median": f"{figure(median(shown), 2)}×" if shown else None,
        "tens": sum(number >= 10 for number in shown),
        "hundreds": sum(number >= 100 for number in shown),
        "highest": f"{figure(max(shown), 1)}×" if shown else None,
    }


def signed(written: str) -> str:
    """A gain as the site writes it, from the figure `figure`, `times`, or `fixed` wrote: a plus before a figure above
    0, and a loss and 0 as the figure is, with its true minus or bare. A gain that rounds to 0 is '0', or '0.0' to one
    fixed place, never '+0' (#442)."""
    return written if not written.strip("0.") or written.startswith(MINUS) else "+" + written


def gain_class(number: float | None) -> str:
    """The class a gain's cell takes beside its own (AndrewGodlewsky/RisingRepos#199): ' loss' for a loss, which the
    stylesheet sets in the red, and ' nil' for 0 or no count, which it sets in the second ink, since the green is for
    what a repository gained. Nothing for a gain."""
    if number is None or number == 0:
        return " nil"
    return " loss" if number < 0 else ""


def gained(row: dict) -> str:
    """The growth column when the board's file gives `gained_1_day` (RisingRepos#194): the stars the repository gained
    on the board day, as '+147', '0', or '−600' for a loss, and '–' when the file has no count for the day before."""
    gain = row.get("gained_1_day")
    if gain is None:
        return "–"
    return signed(figure(gain, 0))


def per_day(row: dict) -> str:
    """The growth column when the board's file has no `gained_1_day`: the stars a day the repository gained over its
    recent days, the board day and the day before, or the one of them the loss rule kept, as '+148'. The same unit on
    every row, which its total over the two days would not be when a day is left out. Whole from 10, to one place
    below, as `times` rounds: 295 in 2 days as '+148', and 13 in 2 days as '+6.5'. The contract does not bar a loss
    over the recent days, which is written as a loss is on the board day."""
    return signed(times(row["recent_stars"] / row["recent_days"]))


def per_day_class(row: dict) -> str:
    """The class of `per_day`'s cell, as `gain_class` gives it: a board's growth column, and an opened row's table."""
    return gain_class(row["recent_stars"] / row["recent_days"])


def own_pace(row: dict, formula: ModuleType) -> dict:
    """A row's own pace against what it gained, in words: its `text`, the usual pace to two places and the recent pace
    as the growth column writes stars a day, which the agent copy gives and an opened row's table of days says alike;
    and its `multiple`, which a closed row carries for the order "Biggest multiple first" (#445) and shows while that
    order is chosen. The row's cell drew the two paces until #477 drew its stars over 30 days there instead. `formula`
    is the module of the formula that ranked the row's board (`formulas.formula_of`), which says what its usual pace
    is (#428)."""
    usual = formula.usual_pace(row)
    gained_stars, days = row["recent_stars"], row["recent_days"]
    return {
        "text": f"Usual {figure(usual, 2)} a day, then {times(gained_stars / days)} a day",
        "multiple": formula.growth(row)["multiple"] if "score" in row else None,
    }


def forks_gained(row: dict) -> str | None:
    """The forks a row gained over its recent days, as the order "Most forks gained" sorts by them and shows them
    under the row's line of stars (#458): its `recent_forks` as a gain is written, and its own `recent_days` in words,
    '+976 forks in 2 days', '+1,636 forks in 2 days', or '+1 fork in 3 days'. None for a row whose file gives no
    forks, as formula 2's rows do not, and whose board then offers no such order."""
    forks = row.get("recent_forks")
    if forks is None:
        return None
    days = row["recent_days"]
    return f"{signed(figure(forks, 0))} {'fork' if forks == 1 else 'forks'} in {days} {'day' if days == 1 else 'days'}"


def hours_old(item: dict) -> int:
    """How many hours old a repository of a board day's Just launched section was when RisingRepos read it
    (AndrewGodlewsky/RisingRepos#505, #619): the hours from its `created_at` to its `fetched_at`, the time of the
    reading the section lists it from, rounded half up as a reader rounds. A count of hours and not an age, which the
    glossary gives in whole days before a board day. The contract gives both times for every item."""
    seconds = (datetime.fromisoformat(item["fetched_at"]) - datetime.fromisoformat(item["created_at"])).total_seconds()
    return int(rounded(seconds / 3600, 0))


class BesideFigure(NamedTuple):
    """One figure of a repository in a section beside a board: the field of the agent copy's JSON it is, the figure as
    written, and the words after it."""

    field: str
    figure: str
    words: str


def beside_figures(item: dict, key: str) -> list[BesideFigure]:
    """What a repository in the section `key` shows of why it is there, in order, on the page and in the agent copy
    alike (#619, #621): '+2,200 stars in 2 days', '+24 forks', and '74,000 stars', or '42 hours old', '31 forks', and
    '640 stars'. How old a launch was is in words below an hour. The 2 days of a gain are the contract's, the span its
    `gained` counts, and not the figure of a rule (#626)."""
    stars = BesideFigure("stars", figure(item["stars"], 0), "stars")
    if key == "climbing":
        forks = item["new_forks"]
        return [
            BesideFigure("gained_2_days", signed(figure(item["gained"], 0)), "stars in 2 days"),
            BesideFigure("new_forks", signed(figure(forks, 0)), "fork" if forks == 1 else "forks"),
            stars,
        ]
    hours, forks = hours_old(item), item["forks"]
    return [
        BesideFigure("hours_old", figure(hours, 0), "hour old" if hours == 1 else "hours old")
        if hours
        else BesideFigure("hours_old", "Under an hour", "old"),
        BesideFigure("forks", figure(forks, 0), "fork" if forks == 1 else "forks"),
        stars,
    ]


def stars_line(row: dict) -> dict | None:
    """A row's stars over the last 30 days, as its cell draws them in place of its own pace (#477): a line through
    each count of its `star_history`, its 31 counts to the board day, oldest first, in a box of `STARS_BOX`.

    Each day is one equal step across, the same 31 in every row, so a repository counted for fewer days starts part
    way across, and a day with no count is a gap, never 0 (GLOSSARY.md, "Star history"). A count with no count on
    either side of it has no stretch of line to draw, as an opened row's line of the same counts draws none, but for
    the board day's, which ends the line with a stretch of no length, so that the dot the stylesheet puts at the
    line's end stands on it. Each row has its own scale, from its lowest count at the foot to its highest at the top,
    so that the line shows the shape of its rise and not its size, and the figure under it gives the size.

    `box` is the box's viewBox. `line` is the line's path: its first move is from the box's corner, and each point
    after it from the one before, which keeps the numbers of a row's 31 points short, since every row carries them.
    `fill` is the soft fill under it, each stretch of the line closed down to the floor. `gained` is its last count
    less its first, as the growth column writes a gain, `days` the days between them in words, and `said` what a
    screen reader hears of the drawing. None when the row's file has no star history, or fewer than two days have a
    count, and there is no line to draw.

    The build asks for a row's line more than once: for its cell, twice for its agent copy, and for its entry in
    more-rows.json where it has one. Drawing it each time made the build of site-data/ about a fifth slower, past the
    minute that `tests/test_published_boards.py` gives it on GitHub's runner. So a line is drawn once for each star
    history, and every caller reads the same dict, which none of them changes."""
    counts = row.get("star_history")
    return drawn_line(tuple(counts)) if counts else None


@cache
def drawn_line(counts: tuple[int | None, ...]) -> dict | None:
    """The line `stars_line` gives for the star history `counts`."""
    known = [(day, count) for day, count in enumerate(counts) if count is not None]
    if len(known) < 2:
        return None
    width, foot = STARS_BOX
    step = width // (len(counts) - 1)
    low, high = min(count for _, count in known), max(count for _, count in known)

    def down(count: int) -> int:
        if high == low:
            return foot // 2
        return int(STARS_FOOT - (count - low) / (high - low) * (STARS_FOOT - STARS_TOP) + 0.5)

    def pair(across: int, up: int) -> str:
        return f"{across}{'' if up < 0 else ' '}{up}"

    stretches: list[list[tuple[int, int]]] = []
    previous = None
    for day, count in known:
        point = (day * step, down(count))
        if previous is not None and day == previous + 1:
            stretches[-1].append(point)
        else:
            stretches.append([point])
        previous = day
    line, fill, pen = "", "", None
    for at, stretch in enumerate(stretches):
        if len(stretch) == 1 and at < len(stretches) - 1:
            continue
        (x, y), steps = stretch[0], ""
        for (x0, y0), (x1, y1) in zip(stretch, stretch[1:], strict=False):
            steps += " " + pair(x1 - x0, y1 - y0)
        line += "m" + (pair(x, y) if pen is None else pair(x - pen[0], y - pen[1])) + (steps or "h0")
        if steps:
            fill += f"M{x} {y}l{steps.lstrip()}V{foot}H{x}Z"
        pen = stretch[-1]
    (first_day, first), (last_day, last) = known[0], known[-1]
    days = last_day - first_day
    span = f"{days} {'day' if days == 1 else 'days'}"
    return {
        "box": STARS_VIEWBOX,
        "line": line,
        "fill": fill,
        "gained": signed(figure(last - first, 0)),
        "days": f"in {span}",
        "said": f"From {first:,} to {last:,} stars over {span}",
    }


STAGES = {
    "announced": "Not fully released",
    "experimental": "Experimental",
    "beta": "Beta",
    "stable": "Stable",
    "unmaintained": "Unmaintained",
    "moved": "Moved elsewhere",
}
"""The stage a model read in a repository's README, as an opened row's facts word each `maturity` of a summary
(#659)."""


def licence_label(value: str | None) -> str:
    """A repository's licence as an opened row's facts show it (#239): GitHub's SPDX id as given, plain prose for
    GitHub's `NOASSERTION` sentinel (a licence file GitHub could not identify), and 'None given' when absent."""
    if not value:
        return "None given"
    if value == "NOASSERTION":
        return "Other (not identified)"
    return value


def daily_job(board: dict) -> dict | None:
    """When the day's update that published a board began, and how long it took to publish it, from the file's
    `daily_job_started_at` (RisingRepos#51), as plain values: board.html words them.

    None when the file does not say: one published before the data contract had the field, or a board that no daily
    run published, whose field is null. The page then says nothing about the update. Otherwise `started` is the
    field, `same_day` whether it falls on the publish time's day in UTC, and `seconds` how long the update ran
    before the publish. A start after the publish time never reaches here: the contract gives the field as no later
    than `published_at`, to the second, and the build refuses a file that breaks that (`contract`), so `seconds` is
    never below 0.
    """
    started = board.get("daily_job_started_at")
    if not started:
        return None
    began, published = datetime.fromisoformat(started), datetime.fromisoformat(board["published_at"])
    return {
        "started": started,
        "same_day": began.date() == published.date(),
        "seconds": int((published - began).total_seconds()),
    }


def took(seconds: int) -> str:
    """59 seconds as 'less than a minute', 60 as '1 minute', 125 minutes as '2 hours and 5 minutes'."""
    hours, minutes = divmod(seconds // 60, 60)
    if not hours:
        if not minutes:
            return "less than a minute"
        return "1 minute" if minutes == 1 else f"{minutes} minutes"
    spent = "1 hour" if hours == 1 else f"{hours} hours"
    if not minutes:
        return spent
    return f"{spent} and " + ("1 minute" if minutes == 1 else f"{minutes} minutes")


def made_late(board: dict) -> bool:
    """Whether a board was published `MADE_LATE` days or more after its board day, as the boards made from the
    archive's earlier days were."""
    published = datetime.fromisoformat(board["published_at"]).date()
    return (published - date.fromisoformat(board["board_day"])).days >= MADE_LATE
