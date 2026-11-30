"""Languages: how many repositories of each language were on each board of the last 30 days (#310).

The board's Language filter shows one board's rows of a language, and could not say whether a language was having a
moment. This page counts each board's rows by the language its file gives, as GitHub named it on that board day, and
draws each of the main languages as a line across the days, with its count on the newest board and its change from
the board a week before. Every figure is a count of the boards' own rows, as a month's page counts its languages
(#320), and the order is by that count, then by name: the site makes no rank (B1). A language is owner-written, and
the template shows it as text (P5).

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
from typing import NamedTuple
from urllib.parse import quote

from sitebuild.formatting import figure, long_date, signed
from sitebuild.history import comparable
from sitebuild.paths import BOARD, address

DAYS = 30
"""How many days the page covers, the newest board day's included."""
SHOWN = 10
"""How many languages the page lists, those with the most repositories on the boards of its days."""
WEEK = 7
"""How many days before the newest board the board that a change is measured from is."""


class Line(NamedTuple):
    """One language over the page's days: its name, its count on the newest board, its highest and lowest counts on a
    board that ranked every band, each with the first board day it had it, its change since the board a week before,
    when one is told, with the count it is measured from, its drawing as two paths, its runs of boards on days one
    after another and its boards alone between two gaps, with the newest board's point, the drawing in words, for
    a screen reader (P13), and, when the newest board lists the language, the address of that board filtered to it,
    and its leader there: the rank and the name of the language's first row, with the address that opens that row
    (#375)."""

    language: str
    newest: int
    highest: tuple[int, str] | None
    lowest: tuple[int, str] | None
    change: str | None
    since: int | None
    path: str
    alone: str
    last: str
    words: str
    board: str | None
    leader: tuple[int, str] | None
    opens: str | None


class Languages(NamedTuple):
    """The page: its first day and the newest board day, the languages it lists, how many of the newest board's rows
    had no language, the board day a change is measured from, and why no change is told, when none is."""

    first: str
    newest: str
    lines: list[Line]
    unnamed: int
    week: str
    untold: str | None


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


def in_month(day: str) -> str:
    """'2026-11-23' as '23 November', as the page names a day of its own 30."""
    return long_date(day).rsplit(" ", 1)[0]


def _untold(newest: dict, measured: dict | None, day: str) -> str | None:
    """Why no change in a week is told, in words, or None when one is: the newest board, or the one a week before it,
    did not rank every band, or there is no board a week before it."""
    end = ", so no change in a week is told."
    if newest.get("state") == "held":
        return (
            "The newest board holds some star bands back: its counts leave out their repositories, and no change"
            " in a week is told."
        )
    if not comparable(newest):
        return "The newest board listed no repository" + end
    if measured is None:
        return f"No board was published for {in_month(day)}" + end
    if not comparable(measured):
        listed = "held some star bands back" if measured.get("state") == "held" else "listed no repository"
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
        counted = counts.setdefault(board["board_day"], {})
        for row in board["rows"]:
            if row.get("language"):
                counted[row["language"]] = counted.get(row["language"], 0) + 1
                totals[row["language"]] = totals.get(row["language"], 0) + 1
    shown = sorted(totals, key=lambda language: (-totals[language], language.casefold(), language))[:SHOWN]
    whole = [board["board_day"] for board in reversed(within) if comparable(board)]
    week = _day(newest["board_day"], WEEK)
    measured = next((board for board in within if board["board_day"] == week), None)
    untold = _untold(newest, measured, week)
    lines = []
    for language in shown:
        series = [(day, counts[day].get(language, 0)) for day in whole]
        top = max((count for _, count in series), default=0)
        highest = max(series, key=lambda point: point[1], default=None)
        lowest = min(series, key=lambda point: point[1], default=None)
        runs: list[str] = []
        for number, (day, count) in enumerate(series):
            at = (date.fromisoformat(day) - date.fromisoformat(first)).days
            if number and series[number - 1][0] == _day(day, 1):
                runs[-1] += f"L{_point(at, count, top)}"
            else:
                runs.append(f"M{_point(at, count, top)}")
        # A run of one board, between two gaps, is a dot: a stroke of no length, which its round cap draws, in a path
        # of its own, drawn wider than the line, since a dot as wide as the line is too small to see.
        path = "".join(run for run in runs if "L" in run)
        alone = "".join(run + "h0" for run in runs if "L" not in run)
        today = counts[newest["board_day"]].get(language, 0)
        last = f"M{_point(DAYS - 1, today, top)}h0" if comparable(newest) else ""
        since = None if untold else counts[week].get(language, 0)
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
                highest and (highest[1], highest[0]),
                lowest and (lowest[1], lowest[0]),
                None if since is None else signed(figure(today - since, 0)),
                since,
                path,
                alone,
                last,
                told,
                leading and filtered(language),
                leading and (leading["rank"], leading["full_name"]),
                leading and filtered(language, leading["full_name"]),
            )
        )
    unnamed = sum(1 for row in newest["rows"] if not row.get("language"))
    return Languages(first, newest["board_day"], lines, unnamed, week, untold)
