"""Languages: how many repositories of each language were on each board of the last 30 days (#310).

The board's Language filter shows one board's rows of a language, and could not say whether a language was having a
moment. This page counts each board's rows by the language its file gives, as GitHub named it on that board day, and
draws each language as a line across the days, with its count and its share on the newest board and the change in its
share from the board a week before. Every figure is a count of the boards' own rows, as a month's page
counts its languages (#320), or a share worked out from two such counts, and the order is by the count, then by name:
the site ranks no repository (B1). A language is owner-written, and the template shows it as text (P5).

Until #652 the page listed the ten languages with the most repositories and no other. Now it holds a row for every
language on the boards of its days, and one past the tenth gives its place in that count, "11th", which languages with
as many repositories share.

A count's change in a week read a larger or a smaller board as every language rising or falling: on 19 December 2026
every language counted more than a week before, on a board of 265 rows against 120, though five of the ten had a
smaller share of it (#442). So under each count on the newest board stands the language's share of every row of that
board, those with no language that GitHub named among them, as the owner chose, and the change in a week is of that
share, in percentage points. Each share is worked out exactly from the two counts, and the change from the two exact
shares, so that it is rounded once, half up, to the one place each is given to.

A board that held a star band back lists only the rows of the bands it kept, and an empty one lists none, so a count on
either set against a whole board's would read the hold as a fall, which B3 asks a page never to do. So such a board,
and a day with no board, is a gap in a line, and no change is told across one. The held board's rows still count
towards which languages are listed, since each was on the board.

A reader who follows one language was given a trend and nothing to follow it to (#375). So a language the newest board
lists leads to that board filtered to it, by the `?lang=` the board's script already reads, and its leader, the row of
it that the file ranks first, leads there with that row opened, by `?open=`. A language the newest board does not list
leads nowhere, since the board's filter does not offer it, and its address would show the whole board.
"""

from datetime import date, timedelta
from fractions import Fraction
from typing import NamedTuple
from urllib.parse import quote

from sitebuild.formatting import fixed, holds, long_date, signed
from sitebuild.history import comparable
from sitebuild.paths import BOARD, address

DAYS = 30
"""How many days the page covers, the newest board day's included."""
SHOWN = 10
"""How many languages the page shows until a reader asks for the rest, those with the most repositories on the boards
of its days. It holds a row for every one (#652)."""
WEEK = 7
"""How many days before the newest board the board that a change is measured from is."""


class Line(NamedTuple):
    """One language over the page's days: its name, its count on the newest board and its share of that board's rows,
    when it ranked every band, its highest and lowest counts on a board that ranked every band, each with the first
    board day it had it, its change in share since the board a week before, in points, when one is told, with the
    share it is measured from (#442), its drawing as two paths, its runs of boards on days one after another and its
    boards alone between two gaps, with the newest board's point, the drawing in words, for a screen reader (P13),
    and, when the newest board lists the language, the address of that board filtered to it, and its leader there:
    the rank and the name of the language's first row, with the address that opens that row (#375). A language past
    the first `SHOWN` has its place by its repositories on the boards of the page's days, "11th" (#652)."""

    language: str
    newest: int
    share: str | None
    highest: tuple[int, str] | None
    lowest: tuple[int, str] | None
    change: str | None
    since: str | None
    path: str
    alone: str
    last: str
    words: str
    board: str | None
    leader: tuple[int, str] | None
    opens: str | None
    place: str | None


class Languages(NamedTuple):
    """The page: its first day and the newest board day, every language of its boards, how many of the newest board's
    rows had no language, the board day a change is measured from, why no change is told, when none is, and, when one
    is, the first language listed worked through as an example of a change in share (#442)."""

    first: str
    newest: str
    lines: list[Line]
    unnamed: int
    week: str
    untold: str | None
    example: str | None


class OnBoard(NamedTuple):
    """One board's rows by their language: each language its rows give, in the order of its name, with how many give
    it, how many give no language that GitHub named, and the word that chooses those in the Language menu and the
    address."""

    named: list[tuple[str, int]]
    unnamed: int
    unnamed_word: str


def on_board(board: dict) -> OnBoard:
    """How many of a board's rows give each language, and how many give none, which its Language menu offers each
    with its count (#457), and Languages tells for the newest board. Each is a count of the board's own rows (B1)."""
    counted: dict[str, int] = {}
    for row in board["rows"]:
        if row.get("language"):
            counted[row["language"]] = counted.get(row["language"], 0) + 1
    named = sorted(counted.items(), key=lambda item: (item[0].casefold(), item[0]))
    # The rows with no language are chosen by "none". A repository's owner can name its language anything, "None"
    # among them, and the board's script reads the address in any case, so a board that lists such a language
    # chooses those rows by the first of "none-1", "none-2", and on, that none of its languages is, in any case.
    taken = {language.casefold() for language in counted}
    word, number = "none", 0
    while word in taken:
        number += 1
        word = f"none-{number}"
    return OnBoard(named, len(board["rows"]) - sum(counted.values()), word)


def _day(day: str, days: int) -> str:
    """The day `days` days before `day`."""
    return (date.fromisoformat(day) - timedelta(days=days)).isoformat()


def _point(at: int, count: int, highest: int) -> str:
    """A point of a line, `at` days into the page's days, on a scale from 0 at its foot to `highest` at its top, as
    percentages of the drawing, which the page stretches to its cell."""
    across = round(at * 100 / (DAYS - 1), 2)
    up = round(100 - count * 100 / highest, 2) if highest else 100
    return f"{across:g} {up:g}"


def filtered(language: str, opened: str | None = None) -> str:
    """The address of the newest board filtered to `language`, with the row of the repository `opened` opened when one
    is given: '/?lang=C%2B%2B'. The language is its owner's to word, so every character of it is percent-encoded, a
    '#' or a '&' among them, and it cannot end the address or reach past its own value (P5). The name is held by the
    data contract to owner/name, and keeps its '/'."""
    query = "lang=" + quote(language, safe="")
    if opened:
        query += "&open=" + quote(opened, safe="/")
    return f"{address(BOARD)}?{query}"


def share(count: int, rows: int) -> Fraction:
    """A language's share of a board, in percent: its `count` of the board's `rows`, every row of the board, those with
    no language that GitHub named among them (#442)."""
    return Fraction(count * 100, rows)


def percent(part: Fraction) -> str:
    """A share as the page writes it, to one place: '26.9%'."""
    return fixed(part, 1) + "%"


def ordinal(number: int) -> str:
    """A place in words' short form: 11 as '11th', 21 as '21st', and 112 as '112th'."""
    last = "th" if number % 100 in (11, 12, 13) else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{last}"


def in_month(day: str) -> str:
    """'2026-11-23' as '23 November', as the page names a day of its own 30."""
    return long_date(day).rsplit(" ", 1)[0]


def _untold(newest: dict, measured: dict | None, day: str) -> str | None:
    """Why no change in a week is told, in words, or None when one is: the newest board, or the one a week before it,
    did not rank every band, or there is no board a week before it."""
    end = ", so no change in a week is told."
    if holds(newest) is not None:
        return (
            "The newest board holds some star bands back: its counts leave out their repositories, and no change"
            " in a week is told."
        )
    if not comparable(newest):
        return "The newest board listed no repository" + end
    if measured is None:
        return f"No board was published for {in_month(day)}" + end
    if not comparable(measured):
        listed = "held some star bands back" if holds(measured) is not None else "listed no repository"
        return f"The board of {in_month(day)} {listed}" + end
    return None


def languages(boards: list[dict]) -> Languages:
    """The page, from every board the data holds, newest first, as the data's index lists them."""
    newest = boards[0]
    first = _day(newest["board_day"], DAYS - 1)
    within = [board for board in boards if board["board_day"] >= first]
    totals: dict[str, int] = {}
    counts: dict[str, dict[str, int]] = {}
    for board in within:
        counts[board["board_day"]] = dict(on_board(board).named)
        for language, count in counts[board["board_day"]].items():
            totals[language] = totals.get(language, 0) + count
    listed = sorted(totals, key=lambda language: (-totals[language], language.casefold(), language))
    whole = [board["board_day"] for board in reversed(within) if comparable(board)]
    week = _day(newest["board_day"], WEEK)
    measured = next((board for board in within if board["board_day"] == week), None)
    untold = _untold(newest, measured, week)
    lines = []
    for number, language in enumerate(listed):
        series = [(day, counts[day].get(language, 0)) for day in whole]
        top = max((count for _, count in series), default=0)
        highest = max(series, key=lambda point: point[1], default=None)
        lowest = min(series, key=lambda point: point[1], default=None)
        runs: list[str] = []
        for nth, (day, count) in enumerate(series):
            at = (date.fromisoformat(day) - date.fromisoformat(first)).days
            if nth and series[nth - 1][0] == _day(day, 1):
                runs[-1] += f"L{_point(at, count, top)}"
            else:
                runs.append(f"M{_point(at, count, top)}")
        # A run of one board, between two gaps, is a dot: a stroke of no length, which its round cap draws, in a path
        # of its own, drawn wider than the line, since a dot as wide as the line is too small to see.
        path = "".join(run for run in runs if "L" in run)
        alone = "".join(run + "h0" for run in runs if "L" not in run)
        today = counts[newest["board_day"]].get(language, 0)
        last = f"M{_point(DAYS - 1, today, top)}h0" if comparable(newest) else ""
        # A held board leaves whole bands off and an empty one lists nothing, so the share of every row of either is
        # not known, and none is given (B3). A change is told only when both boards ranked every band.
        now = share(today, len(newest["rows"])) if comparable(newest) else None
        since = None if untold else counts[week].get(language, 0)
        then = None if since is None else share(since, len(measured["rows"]))
        told = f"{language} on the boards of the last {DAYS} days: {today:,} on the newest, "
        if highest and lowest:
            told += f"at most {highest[1]:,} on {long_date(highest[0])}, "
            told += f"and at least {lowest[1]:,} on {long_date(lowest[0])}."
        else:
            told += "and no board among them that ranked every band, to draw."
        # The language's first row on the newest board by the rank its file gives, which the site does not make (B1).
        ranked = [row for row in newest["rows"] if row.get("language") == language]
        leading = min(ranked, key=lambda row: row["rank"], default=None)
        lines.append(
            Line(
                language,
                today,
                None if now is None else percent(now),
                highest and (highest[1], highest[0]),
                lowest and (lowest[1], lowest[0]),
                None if then is None else signed(fixed(now - then, 1)),
                None if then is None else percent(then),
                path,
                alone,
                last,
                told,
                leading and filtered(language),
                leading and (leading["rank"], leading["full_name"]),
                leading and filtered(language, leading["full_name"]),
                ordinal(1 + sum(total > totals[language] for total in totals.values())) if number >= SHOWN else None,
            )
        )
    return Languages(
        first,
        newest["board_day"],
        lines,
        on_board(newest).unnamed,
        week,
        untold,
        _example(newest, measured, lines, counts),
    )


def _example(newest: dict, measured: dict | None, lines: list[Line], counts: dict[str, dict[str, int]]) -> str | None:
    """The note's worked example of a change in share, in words, from the first language listed, or None when no
    change is told (#442). The language is its owner's to word, and the template shows the sentence as text (P5)."""
    if not lines or lines[0].change is None or measured is None:
        return None
    line, day = lines[0], measured["board_day"]
    since = counts[day].get(line.language, 0)
    return (
        f"Share in a week is the newest board's share less the share on the board of {in_month(day)}, in percentage"
        f" points, worked out before either is rounded: {line.language} had {line.newest:,} of the newest board's"
        f" {len(newest['rows']):,} repositories, {line.share}, and {since:,} of the {len(measured['rows']):,} of"
        f" {in_month(day)}, {line.since}, so its share changed by {line.change} points."
    )
