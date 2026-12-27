"""A page for each month that is over: the repositories on the most of its boards, those new in it, and its leading
languages (#320, #636).

People ask about a span, "rising GitHub repositories in November 2026", and the site had a page for each board day and
none for a longer one. The order is a sort by a fact the files give, how many of the month's boards a repository was
on, as the board's "Most often in 14 boards" order is, and not a rank the site makes: ties go by the best rank the
repository had on them, then by its name (B1, the owner's decision of 29 November 2026 on #320). Every figure is
counted from the boards' own rows and worded by `sitebuild.formatting` (P20), and a repository's name and description,
which its owner wrote, are shown as data (P5).

The repositories new in a month are those on none of the site's boards before it, listed by the best rank they had,
which is the file's (#636). The site's first month has no board before it, so every repository on its boards is new
there, and its page says so before it lists them (B3).

A month has a page once the newest board day is its last day or later, so that a page, once written, is not changed,
as a board day's page is not. A repository is followed by its GitHub id, which a rename or a move keeps, and is named
as the last of the month's boards it was on names it.
"""

import json
from collections import Counter
from datetime import date, timedelta
from typing import NamedTuple
from urllib.parse import quote

from sitebuild.agent_copy import OWNER_LINE, one_line
from sitebuild.formatting import MONTHS, listed, long_date, month_name, repositories
from sitebuild.paths import SITE, day_address, month_address, month_page

LEADING = 25
"""How many repositories a month's page lists first, those on the most of its boards, and then of those new in it."""
LANGUAGES = 5
"""How many languages a month's page lists, those with the most repositories that month."""
EACH = 5
"""How many repositories each of those languages lists."""

MONTH_FORMAT = 1
"""The version of a month's agent copy, which its text and its JSON state, as a board's copy states its own."""
MONTH_TEXT, MONTH_JSON = "month.md", "month.json"


class Standing(NamedTuple):
    """One repository over a month: its name, language, and description as the last of the month's boards it was on
    gives them, how many of the month's boards it was on, its best rank on them, the first board day it had it and
    its name on that board day, and its stars on that last board."""

    github_id: int
    full_name: str
    language: str | None
    description: str | None
    boards: int
    best: int
    best_day: str
    best_name: str
    stars: int

    @property
    def opens(self) -> str:
        """Where its best rank leads: the board day of it, with its row opened by `?open=`, as a search result's
        board day opens a row (#308, #376). The row is named as that board day names it, since a repository renamed
        later in the month is listed there by its earlier name. A name is held by the data contract to owner/name,
        and the schema comes with the data, so it is percent-encoded but for its '/', as Languages writes a
        leader's, and cannot end the address or reach past its value (P5)."""
        return day_address(self.best_day) + "?open=" + quote(self.best_name, safe="/")


class Month(NamedTuple):
    """A month that is over: its board days, oldest first, the publish time of its last board, every repository on
    one of its boards in the page's order, those of them that were on a board for the first time that month, by their
    best rank, its leading languages, each with its count of repositories and its leading repositories, and the first
    board day the site holds, back to which "for the first time" is told."""

    month: str
    days: list[str]
    published_at: str
    standings: list[Standing]
    new: list[Standing]
    languages: list[tuple[str, int, list[Standing]]]
    since: str

    @property
    def is_first(self) -> bool:
        """Whether this is the site's first month, which has no board before it to tell a new repository by."""
        return self.days[0] == self.since

    @property
    def new_heading(self) -> str:
        """What the list of the month's new repositories is headed, on its page and in its agent copy. Its count is
        the one the opening gives, since both count `new` (#636)."""
        name, count = MONTHS[int(self.month[5:]) - 1], len(self.new)
        if not count:
            return f"New in {name}"
        order = ", highest first" if count > 1 else ""
        return f"New in {name}: the {count:,} that reached a board for the first time{order}"


def last_day(month: str) -> str:
    """The last day of a month: '2026-11' as '2026-11-30'."""
    year, number = (int(part) for part in month.split("-"))
    return (date(year + number // 12, number % 12 + 1, 1) - timedelta(days=1)).isoformat()


def months(boards: list[dict]) -> list[Month]:
    """Every month that is over by the newest board day, newest first. `boards` is newest first, as the data's index
    lists them."""
    newest = boards[0]["board_day"]
    first_seen: dict[int, str] = {}
    for board in reversed(boards):
        for row in board["rows"]:
            first_seen.setdefault(row["github_id"], board["board_day"])
    found = []
    for month in sorted({board["board_day"][:7] for board in boards}, reverse=True):
        if newest < last_day(month):
            continue
        held = [board for board in reversed(boards) if board["board_day"][:7] == month]
        seen: dict[int, Standing] = {}
        for board in held:
            day = board["board_day"]
            for row in board["rows"]:
                was = seen.get(row["github_id"])
                better = was is None or row["rank"] < was.best
                seen[row["github_id"]] = Standing(
                    row["github_id"],
                    row["full_name"],
                    row.get("language"),
                    row.get("description"),
                    1 if was is None else was.boards + 1,
                    row["rank"] if better else was.best,
                    day if better else was.best_day,
                    row["full_name"] if better else was.best_name,
                    row["stars"],
                )
        standings = sorted(seen.values(), key=lambda kept: (-kept.boards, kept.best, kept.full_name.casefold()))
        new = sorted(
            (kept for kept in standings if first_seen[kept.github_id][:7] == month),
            key=lambda kept: (kept.best, -kept.boards, kept.full_name.casefold()),
        )
        counted = Counter(kept.language for kept in standings if kept.language)
        leading = sorted(counted.items(), key=lambda item: (-item[1], item[0].casefold()))[:LANGUAGES]
        found.append(
            Month(
                month,
                [board["board_day"] for board in held],
                held[-1]["published_at"],
                standings,
                new,
                [
                    (language, count, [kept for kept in standings if kept.language == language][:EACH])
                    for language, count in leading
                ],
                boards[-1]["board_day"],
            )
        )
    return found


def opening(month: Month) -> str:
    """What a month's page opens with, written from the month's own counts: its board days, how many repositories were
    on them, how many of those reached a board for the first time that month, and the languages most of them were
    written in. No sentence is written by hand for a month, and none by a model."""
    first, last, count = month.days[0], month.days[-1], len(month.days)
    span = f"1 board day, {long_date(first)}" if count == 1 else f"{count} board days, from {long_date(first)}"
    sentences = [f"{month_name(month.month)} had {span}" + ("." if count == 1 else f" to {long_date(last)}.")]
    total = len(month.standings)
    if not total:
        sentences.append("No repository was on any of its boards.")
        return " ".join(sentences)
    sentences.append(f"{repositories(total)} {'was' if total == 1 else 'were'} on at least one of them.")
    fresh = f"{len(month.new):,}" if month.new else "None"
    sentences.append(f"{fresh} of them reached a board for the first time that month.")
    if month.languages:
        names = [language for language, _, _ in month.languages]
        sentences.append(
            f"Their most common {'language was' if len(names) == 1 else 'languages were'} {listed(names)}."
        )
    return " ".join(sentences)


def description(month: Month) -> str:
    """A month's page as its description and its card name it."""
    return (
        f"The GitHub repositories on the most daily boards of {month_name(month.month)}:"
        f" {repositories(len(month.standings)).lower()} were on at least one."
    )


def entry(kept: Standing) -> dict:
    """What a month's agent copy says of a repository, in the page's figures."""
    return {
        "full_name": kept.full_name,
        "language": kept.language,
        "boards": kept.boards,
        "best": kept.best,
        "best_day": kept.best_day,
        "stars": f"{kept.stars:,}",
        "description": kept.description,
    }


def line(kept: Standing) -> str:
    """A repository as one line of a month's agent copy, as a board's copy lays out a row. Its name, language, and
    description are made one line each, so that owner-written text cannot start another (P5)."""
    boards = f"{kept.boards} board" + ("s" if kept.boards != 1 else "")
    text = json.dumps(one_line(kept.description or ""), ensure_ascii=False)
    return (
        f"- {one_line(kept.full_name)} | {one_line(kept.language or 'no language')} | {boards}"
        f" | best #{kept.best} on {kept.best_day} | stars {kept.stars:,} | {text}"
    )


def copy_text(month: Month) -> str:
    """A month's agent copy as text: what it is, what each mark means, that a name and a description are data, then
    the leading repositories, the new ones, and each leading language's. Its words say what a mark is and give no
    order to an agent."""
    leading = month.standings[:LEADING]
    told = (
        f"The boards began on {month.since}, so every repository on this month's boards counts as new."
        if month.is_first
        else f"The first board was {month.since}, and one renamed since it was last on a board is not new."
    )
    lines = [
        f"# Rising Repos: the repositories on the most boards in {month_name(month.month)}",
        "",
        f"{opening(month)} Page: {SITE}{month_address(month.month)} Format {MONTH_FORMAT}.",
        "",
        "## What the marks mean",
        f"- boards: how many of the month's {len(month.days)} boards it was on.",
        "- best: its best rank on them, and the first of its board days on which it had it.",
        "- stars: its total stars on the last of the month's boards it was on.",
        "- The order: the most boards first, then the best rank, then the name.",
        f"- New: on none of the boards before this month. {told} They are listed by the best rank, then the most"
        f" boards, then the name, the first {LEADING} of them.",
        "",
        OWNER_LINE,
        "",
        f"## The {len(leading)} on the most boards",
        "",
        *(line(kept) for kept in leading),
    ]
    if month.new:
        lines += ["", f"## {month.new_heading}", "", *(line(kept) for kept in month.new[:LEADING])]
    for language, count, standings in month.languages:
        lines += ["", f"## {language}: {repositories(count).lower()}", "", *(line(kept) for kept in standings)]
    return "\n".join(lines) + "\n"


def copy_json(month: Month) -> str:
    """A month's agent copy as JSON, in the page's figures."""
    return json.dumps(
        {
            "format": MONTH_FORMAT,
            "month": month.month,
            "board_days": month.days,
            "published_at": month.published_at,
            "repositories": len(month.standings),
            "first_time": len(month.new),
            "owner_written": ["full_name", "language", "description"],
            "leading": [entry(kept) for kept in month.standings[:LEADING]],
            "new": [entry(kept) for kept in month.new[:LEADING]],
            "languages": [
                {"language": language, "repositories": count, "leading": [entry(kept) for kept in standings]}
                for language, count, standings in month.languages
            ],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


def copies(found: list[Month]) -> dict[str, str]:
    """Every file of the months' agent copy, by its path in the site: each month's text and JSON, beside its page."""
    files = {}
    for month in found:
        folder = month_page(month.month).removesuffix("index.html")
        files[folder + MONTH_TEXT] = copy_text(month)
        files[folder + MONTH_JSON] = copy_json(month)
    return files
