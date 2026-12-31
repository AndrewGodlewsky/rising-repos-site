"""Cross-board history, star bands, opened-row facts and history.json, and History's calendar (#252)."""

from collections.abc import Mapping
from datetime import date, timedelta
from functools import cached_property
from types import ModuleType
from typing import NamedTuple

from sitebuild.formatting import (
    STAGES,
    STARS_VIEWBOX,
    WEEKDAYS,
    day_name,
    figure,
    forks_gained,
    gain_class,
    gained,
    licence_label,
    own_pace,
    per_day,
    per_day_class,
    short_date,
    signed,
    stars_line,
    state,
    weekday_date,
)
from sitebuild.formulas import formula_of
from sitebuild.paths import INITIAL_ROWS, summary_bucket

HISTORY_WINDOW = 30
"""How many board days the expanded row's chart covers, its own board included."""

ABOUT = ("license", "created_at", "pushed_at")
"""The facts the data contract gives each row since AndrewGodlewsky/RisingRepos#197, by its names: its licence as an
SPDX id, which the owner chose and the contract marks untrusted, when it was created, and when it was last pushed to.
The opened row shows them from the history file, as text."""

WINDOW = 14
"""How many board days the "Most often" order counts, its own board included: two weeks of boards."""

RAMP = (200, 275, 350)
"""The board days calendar's fixed ramp: a board of fewer rows than the first step
takes the first shade, and each step after takes the next. Fixed, so that a shade means the same count every month."""

NEW_RAMP = (60, 80, 100)
"""The calendar's other fixed ramp, for a reader who asks for the new repositories of each board day (#721): the same
four shades by how many of a board's rows were new, which are about a third of them."""


class Band(NamedTuple):
    """A star band as the board offers it: its number, lowest first; its `label` on its button, '1k–3k' or '30k+';
    the star count it stops `below`, None for the top band; the `word` that names it in the board's address,
    '1k-3k' or '30k-plus', which a reader may have shared, so it is made from the band's limits, not from its label;
    and its `name` in a row's facts, '1k–3k' or '30k or more'."""

    number: int
    label: str
    below: int | None
    word: str
    name: str


def bands_of(board: dict) -> list[Band]:
    """The star bands as the board's filter names them, from the file's `star_bands` (AndrewGodlewsky/RisingRepos#196,
    in the form `holds` uses: each band's `least_stars` and `most_stars`, lowest first). The contract has the site
    keep no limits of its own, so a file from before the field gives none, and its board has no band filter.

    Each band is worded from its own limits, the lowest too: the file's lowest band starts at the star floor, so it
    reads "200–1k", from its least to where the next begins, as every band but the top one does."""
    given = board.get("star_bands", [])

    def short(stars: int) -> str:
        return f"{stars // 1000}k" if stars % 1000 == 0 and stars >= 1000 else f"{stars:,}"

    bands = []
    for number, band in enumerate(given):
        below = None if band["most_stars"] is None else band["most_stars"] + 1
        least = short(band["least_stars"])
        if below is None:
            bands.append(Band(number, f"{least}+", below, f"{least}-plus", f"{least} or more"))
        else:
            label = f"{least}–{short(below)}"
            bands.append(Band(number, label, below, f"{least}-{short(below)}", label))
    return bands


def held_bands(board: dict, bands: list[Band]) -> set[int]:
    """The numbers of the bands in `bands` that the board holds back (`holds`, AndrewGodlewsky/RisingRepos#13), each
    matched by where it stops. A held band has no row on the board, so its filter would show nothing: the page keeps
    its button for the script, which tells a row's band from every band's limits, and hides it from the reader."""
    stops = {None if hold["most_stars"] is None else hold["most_stars"] + 1 for hold in board.get("holds", [])}
    return {band.number for band in bands if band.below in stops}


def band_of(bands: list[Band], stars: int) -> Band:
    """The band in `bands` that `stars` falls in: a count under the lowest band's least is in the lowest band, as the
    contract's `star_bands` says."""
    return next(band for band in bands if band.below is None or stars < band.below)


def band_name(bands: list[Band], stars: int) -> str:
    """The name of the band in `bands` that `stars` falls in, as a row's facts give it."""
    return band_of(bands, stars).name


class Age(NamedTuple):
    """An age the board's Age menu offers (#387): the `word` that names it in the board's address, which a reader may
    have shared, its `label` in the menu, the `marks` of the rows it shows, in the form `ages` writes them, and its
    `count` of the board's rows."""

    word: str
    label: str
    marks: str
    count: int


def _mark(created: str | None, day: date) -> str:
    """One row's age, as `ages` writes it: "n" for a repository created 90 days or less before the board day, "y" for
    one of 91 to 365 days, "o" for one created on or before the same date five years before the board day, and "-"
    for any other, or one whose file does not say when it was created. Each is counted to the board day, so that an
    earlier board's ages never change, and in whole days of UTC, as the file gives the time. A 29 February five years
    before falls on the 28th."""
    if not created:
        return "-"
    made = date.fromisoformat(created[:10])
    days = (day - made).days
    if days <= 90:
        return "n"
    if days <= 365:
        return "y"
    five = day.replace(year=day.year - 5, day=28) if (day.month, day.day) == (2, 29) else day.replace(year=day.year - 5)
    return "o" if made <= five else "-"


def ages(board: dict) -> tuple[str, list[Age]]:
    """Each row's age on the board, one character a row in its order, and the ages the Age menu offers, each with its
    count (#387). The characters go on the board's table as one attribute, since an attribute on every row would
    cost bytes the root's budget cannot spare (P4, P21), and the script reads a row's from its place. A board on
    which no row says when it was created gives no ages, and its page offers no menu that would show nothing (P3)."""
    if not any(row.get("created_at") for row in board["rows"]):
        return "", []
    day = date.fromisoformat(board["board_day"])
    marks = "".join(_mark(row.get("created_at"), day) for row in board["rows"])
    offered = (("90d", "Under 3 months old", "n"), ("1y", "Under a year old", "ny"), ("5y", "5 years old or more", "o"))
    return marks, [Age(word, label, kept, sum(marks.count(mark) for mark in kept)) for word, label, kept in offered]


class Owner(NamedTuple):
    """A kind of owner the board's Ownership menu offers (#637): the `word` that names it in the board's address, which
    a reader may have shared, its `label` in the menu, `who` that is, as a line of the page says it, "owned by an
    organisation" or "Owner: an organisation" (#798), the `mark` of the rows it shows, in the form `owners` writes
    them, and its `count` of the board's rows."""

    word: str
    label: str
    who: str
    mark: str
    count: int


def owners(board: dict) -> tuple[str, list[Owner]]:
    """Each row's owner on the board, one character a row in its order: "o" for an organisation, "p" for a person, and
    "-" where the file does not say; and the owners the Ownership menu offers, each with its count (#637). They go on
    the board's table as one attribute, as the ages do (`ages`). A board on which no row says who owns it, as every one
    before RisingRepos read the owner, gives none, and its page offers no menu that would show nothing (P3, P18). A
    person's word in the address is still "person", as in the addresses shared before the menu said Individuals
    (#792)."""
    written = {True: "o", False: "p"}
    marks = "".join(written.get(row.get("owned_by_organisation"), "-") for row in board["rows"])
    if not marks.strip("-"):
        return "", []
    offered = (
        ("org", "Organisations", "an organisation", "o"),
        ("person", "Individuals", "an individual", "p"),
    )
    return marks, [Owner(word, label, who, mark, marks.count(mark)) for word, label, who, mark in offered]


def comparable(board: dict) -> bool:
    """Whether a board can stand as the board before when telling what is new: it listed its rows as usual. A held
    board left whole star bands off and an empty one listed nothing, so a repository missing from either may have been
    kept off rather than not rising, and the page does not guess which."""
    return state(board) == "rows"


class History:
    """What the boards say about each other, worked out once at build time from the lists the files hold. New goes by
    name: a repository whose name, in any case, was on no earlier board is new, so a renamed or transferred one is new
    under its new name. Everything else follows a repository by its GitHub id, which a rename or a transfer keeps, so
    its run, its return, and its history stay whole: specula-org/Specula, on boards from August, came back as
    specular-org/Specular, which is new and still lists its earlier boards. The site computes no score and no rank: it
    compares lists."""

    def __init__(self, boards: list[dict]):
        self.boards = boards  # newest first, as the index is
        self.by_id = [{row["github_id"]: row for row in board["rows"]} for board in boards]
        self.named = [{row["full_name"].lower() for row in board["rows"]} for board in boards]
        self.latest_name: dict[int, str] = {}
        self.first: dict[int, int] = {}
        self.first_named: dict[str, int] = {}
        for number in range(len(boards) - 1, -1, -1):  # oldest first, so the first number kept is the oldest board
            for github_id in self.by_id[number]:
                self.first.setdefault(github_id, number)
            for row in boards[number]["rows"]:
                self.first_named.setdefault(row["full_name"].lower(), number)
                self.latest_name[row["github_id"]] = row["full_name"]
        self._rows: dict[int, dict] = {}

    @cached_property
    def best(self) -> dict[int, tuple[int, str]]:
        """Each repository's best rank on any board, by its GitHub id, and the first board day that gave it: what its
        README card shows, which the query service draws from the same boards, so that an opened row gives the two on
        every board day's page (#576). Worked out once, when a row first asks, since the calendar and the marks need
        no rank."""
        best: dict[int, tuple[int, str]] = {}
        for board in reversed(self.boards):  # oldest first, so a rank had twice keeps its first day
            for row in board["rows"]:
                github_id, rank = row["github_id"], row["rank"]
                if github_id not in best or rank < best[github_id][0]:
                    best[github_id] = (rank, board["board_day"])
        return best

    def was(self, number: int, row: dict) -> str | None:
        """The name that `row`, on the board at `number`, had on the latest earlier board that listed it under another,
        at any distance, when it has been renamed or moved since: what its opened row says it was listed as before."""
        github_id, name = row["github_id"], row["full_name"]
        earlier = (listed[github_id]["full_name"] for listed in self.by_id[number + 1 :] if github_id in listed)
        return next((was for was in earlier if was != name), None)

    def listed_before(self, number: int, github_id: int) -> list[tuple[str, int]]:
        """Each board older than the one at `number` that listed the repository `github_id`, newest first, as its
        board day and the rank it gave: what the agent copy's earlier boards and an opened row's line of the boards
        before its table are both counted from (#221)."""
        return [
            (self.boards[at]["board_day"], self.by_id[at][github_id]["rank"])
            for at in range(number + 1, len(self.boards))
            if github_id in self.by_id[at]
        ]

    def listed_as(self, number: int, row: dict) -> dict[str, str]:
        """Each board older than the one at `number` that listed `row`'s repository under another name, by its board
        day, with that name: what an opened row's links to those board days name it by in `?open=`, which a board
        matches against its own rows, in any case (#462)."""
        github_id, name = row["github_id"], row["full_name"].lower()
        return {
            self.boards[at]["board_day"]: self.by_id[at][github_id]["full_name"]
            for at in range(number + 1, len(self.boards))
            if github_id in self.by_id[at] and self.by_id[at][github_id]["full_name"].lower() != name
        }

    def earlier_names(self) -> dict[int, list[tuple[str, str]]]:
        """Let Search open a result on each board by the name it held then, storing only changes (#533)."""
        names: dict[int, list[tuple[str, str]]] = {}
        for board in self.boards:
            for row in board["rows"]:
                identity, name = row["github_id"], row["full_name"]
                if self.latest_name[identity].lower() != name.lower():
                    names.setdefault(identity, []).append((board["board_day"], name))
        return names

    def known(self, number: int) -> bool:
        """Whether what is new on the board at `number` can be told: there is a board before it, and it is
        comparable."""
        return number + 1 < len(self.boards) and comparable(self.boards[number + 1])

    def rows(self, number: int) -> dict:
        """For the board at `number`: each row's recent presence, in the board's order (`marks`); how many rows are
        new (`new`, None when that cannot be told); how many boards the window covers (`window`); and the first board
        day the site holds (`since`). A mark holds `on`, how many of those boards listed it, by which the board's
        "Most often in 14 boards" order sorts; and `status`: "new" when its name was on no earlier board, "still" when
        it was on the board before too, with `run` boards in a row, or "back" after a gap, with `last`, the board day it
        was last on. The status is None when it cannot be told."""
        if number in self._rows:
            return self._rows[number]
        span = list(range(min(len(self.boards), number + WINDOW) - 1, number - 1, -1))  # oldest first
        known = self.known(number)
        marks, new = [], 0
        for row in self.boards[number]["rows"]:
            github_id = row["github_id"]
            seen = [github_id in self.by_id[at] for at in span]
            mark = {"on": sum(seen), "status": None, "run": 0, "last": None}
            if known and self.first_named[row["full_name"].lower()] == number:
                mark["status"] = "new"
                new += 1
            elif number + 1 < len(self.boards) and github_id in self.by_id[number + 1]:
                run = 0
                while number + run < len(self.boards) and github_id in self.by_id[number + run]:
                    run += 1
                mark.update(status="still", run=run)
            elif known:
                # Back after a gap: last on a board by its GitHub id or, for a name another repository held, by name.
                name = row["full_name"].lower()
                last = next(
                    at
                    for at in range(number + 1, len(self.boards))
                    if github_id in self.by_id[at] or name in self.named[at]
                )
                mark.update(status="back", last=self.boards[last]["board_day"])
            marks.append(mark)
        result = {
            "marks": marks,
            "new": new if known else None,
            "window": len(span),
            "since": self.boards[-1]["board_day"],
        }
        self._rows[number] = result
        return result


def contributors_words(count: int | None) -> str:
    """How many people committed to the default branch of a row's repository, over all its history, as an opened
    row words it: the count GitHub gave, or that GitHub gave none, which it does for a history it finds too large to
    count and for an empty repository (AndrewGodlewsky/RisingRepos#426). Never 0 for no count. The words are short so
    that the fact fits its half of the row's line as the facts beside it do, and the note the opened row sets under its
    Repository facts says what the count covers (AndrewGodlewsky/RisingRepos#432)."""
    if count is None:
        return "Not counted"
    return f"{count:,} {'person' if count == 1 else 'people'}"


def agent_signed_facts(signed: dict | None) -> list:
    """An opened row's words for the share of its repository's latest commits that name an AI coding agent
    (AndrewGodlewsky/RisingRepos#427): those that name one, of all the file says were read, as "37 of last 100", and
    the agents, where any did. Nothing where the file gives no reading, which it does for a repository it did not
    read, or one with no commit to read. The words are short so that the share fits its half of the row's line, and the
    note the opened row sets under its Repository facts says that only signed work is counted. The counts are parted
    as every number is, though the contract holds them to 100 at most."""
    if signed is None:
        return []
    told = [["AI-signed commits", f"{signed['commits_signed']:,} of last {signed['commits_read']:,}"]]
    if signed["agents"]:
        told.append(["Signed by", ", ".join(signed["agents"])])
    return told


def gain_words(row: dict, gain: int | None, count: int, board_day: str) -> str:
    """A row's gain over the `count` days to `board_day`, as an opened row words it: signed, as the board writes a gain,
    or, where the file gives it no count, the row's stars as its gain since it was created, for a repository created
    inside the days, and otherwise "Not known" (#672).

    The contract gives no gain when the day it is counted from has no count, and a repository that did not yet exist
    then had none, so every star it has came since. A board day's count is read during that day, at an hour the site
    is not told, so a repository created at any hour of the day the days start from may have had stars by then: only
    one created on a later UTC day counts as created inside them. The words name the shorter span, so that they claim
    no gain over all the days."""
    if gain is not None:
        return signed(figure(gain, 0))
    created = row.get("created_at")
    if created and date.fromisoformat(created[:10]) > date.fromisoformat(board_day) - timedelta(days=count):
        return signed(figure(row["stars"], 0)) + " since created"
    return "Not known"


def facts(
    row: dict,
    on: list[list],
    days: list[str],
    first: str,
    best: tuple[int, str],
    was: str | None,
    about: bool,
    bands: list[Band],
    formula: ModuleType,
    readme_language: str | None = None,
    maturity: str | None = None,
) -> list:
    """An opened row's facts, each [term, value], or [term, value, 'loss'] for a gain that is a loss, which the
    stylesheet sets in the red: every one worded here, from the file, as the board words the same figures. The best
    board rank gives a fourth, the words of its day, which stand under it (#576), and so does the stage, which says
    after it that a model read it, since a reader would take it for the owner's own word (#659). `on` is the row's
    entries in its history and `days` the board days they are placed in; `first` is the first board that listed it,
    `best` its best rank on any board and the first board day that gave it, and `was` its earlier name, as `History`
    finds them. The best may be on a board after the one shown, as its README card's is, and the day says so. `about`
    says whether the board gives a licence, creation, or last push for any row, `bands` are the board's star bands, and
    `formula` is the module of the formula that ranked the board, whose own facts follow the row's multiple (#428).
    `readme_language` is the language its README is written in, where its summary gives it, which follows its language
    (#487). `maturity` is the stage a model read in its README, where its summary gives one, which follows its licence
    in the words of `STAGES` (#659). A stage RisingRepos adds before it has words there is left out, so that a publish
    does not wait on them. The row's owner and contributors follow its star band, from a file that carries them
    (AndrewGodlewsky/RisingRepos#426), and how much of its recent work an AI agent signed follows them
    (AndrewGodlewsky/RisingRepos#427)."""
    told = []
    if "score" in row:
        grew = formula.growth(row)
        told.append(["Multiple", grew["multiple"] or "None: " + grew["note"]])
        told += formula.extra_facts(row)
    if "star_history" in row:
        for count, name in ((7, "gained_7_days"), (30, "gained_30_days")):
            gain = row.get(name)
            said = [f"Gained in {count} days", gain_words(row, gain, count, days[-1])]
            told.append([*said, "loss"] if gain is not None and gain < 0 else said)
    told.append(["Language", row.get("language") or "Not given"])
    if readme_language:
        told.append(["README language", readme_language])
    if about:
        told.append(["Licence", licence_label(row.get("license"))])
    if maturity in STAGES:
        # No line breaks inside the note, so that it goes under a long stage whole.
        told.append(["Stage in its README", STAGES[maturity], "", "(read\u00a0by\u00a0AI)"])
    if bands:
        told.append(["Star band", band_name(bands, row["stars"])])
    # Whether an organisation owns the repository, and how many people contributed to it (RisingRepos#426): both null
    # where RisingRepos has no reading of the row, which says nothing, and a reading with no count says so. A count with
    # no owner, where GitHub gave the owner as neither kind, is still said, alone.
    owned = row.get("owned_by_organisation")
    if owned is not None:
        told.append(["Owner", "An organisation" if owned else "An individual"])
    if row.get("contributors") is not None or owned is not None:
        told.append(["Contributors", contributors_words(row.get("contributors"))])
    told += agent_signed_facts(row.get("agent_signed"))
    for name, term in (("created_at", "Created"), ("pushed_at", "Last pushed")):
        if about and row.get(name):
            told.append([term, day_name(row[name][:10])])
    told.append(["First on a board", "This board" if first == days[-1] else day_name(first)])
    if was:
        told.append(["Listed before as", was])
    told.append([f"On the last {len(days)} boards", f"{len(on)} of {len(days)}"])
    told.append(["Best board rank", str(best[0]), "", f"on {day_name(best[1])}"])
    return told


class Measure(NamedTuple):
    """One of the four counts of a row's activity (AndrewGodlewsky/RisingRepos#405), held in one record so that its
    words cannot fall out of step with its field (#475): its field in the row's `activity`, its button's label, its
    name for one and for more than one, and what its view says when GitHub gave no counts of it."""

    field: str
    label: str
    one: str
    many: str
    none: str


MEASURES = (
    Measure(
        "commits",
        "Commits",
        "commit",
        "commits",
        "No commits to count: the repository is empty or has no default branch.",
    ),
    Measure(
        "prs_merged",
        "PRs merged",
        "pull request merged",
        "pull requests merged",
        "No merged pull requests to count: the repository is empty or has no default branch.",
    ),
    Measure(
        "issues_opened",
        "Issues opened",
        "issue opened",
        "issues opened",
        "No issues to count: the repository has issues turned off.",
    ),
    Measure(
        "issues_closed",
        "Issues closed",
        "issue closed",
        "issues closed",
        "No issues to count: the repository has issues turned off.",
    ),
)
"""The four counts of a row's activity, in the order an opened row's `act` gives them after the level."""

ACTIVITY = ("level", *(measure.field for measure in MEASURES))
"""The arrays of a row's `activity` (AndrewGodlewsky/RisingRepos#405), in the order an opened row's `act` gives them:
the day's combined level, then the four counts."""

ACTIVITY_WINDOW = 30
"""The days a row's activity covers: the 30 UTC days that end the day before its board day."""


def activity_words(board_day: str, read: bool) -> dict:
    """The words of every opened row's activity calendar on the board of `board_day`, once for the board's history.json
    (AndrewGodlewsky/RisingRepos#405). `title` heads the activity calendar and `none` is what a row with no reading
    says. On a board where some row was `read`, the rest follows: `first` is the weekday of the window's first day, 0
    for Monday, so that the activity calendar's first week starts with blank days and every day sits under its weekday;
    `weekdays` heads its columns; `labels` names the buttons of its five views, all activity and each of the four
    measures, and `pick` the buttons together; `views` names the two ways a box shows its day, by its shade alone or
    with its count written in it too, and `view` those two together (#487); `nothing` is what each view says when the
    row has no counts of it; `quiet` is what a view with none on any day says; and `list` names the screen reader's list
    of the days, which each row's `act_said` words. `dates` names each day in its box, by its day of the month, and the
    first day and each 1st by its month as well, so that a reader can tell which line is which week; `key` gives the two
    ends of the key under the days, from a day with none to the darkest shade, and which 30 UTC days the calendar
    covers (#495). #487 took a key out, as a reader sees what the shades mean, and #495, the owner's later wish, brought
    one back with the dates."""
    words = {
        "title": "GitHub activity · last 30 days",
        "none": "Its activity on GitHub was not read for this board day.",
    }
    if not read:
        return words
    window = activity_window(board_day)
    return words | {
        "first": date.fromisoformat(window[0]).weekday(),
        "weekdays": [name[:3] for name in WEEKDAYS],
        "labels": ["All activity", *(measure.label for measure in MEASURES)],
        "pick": "Show all activity or one measure",
        "views": ["Shade", "Count"],
        "view": "Show each day by",
        "nothing": ["No counts to shade: GitHub gave none for it.", *(measure.none for measure in MEASURES)],
        "quiet": "None on any of the 30 days.",
        "list": "Its activity, day by day",
        "dates": [
            short_date(day) if n == 0 or day.endswith("-01") else str(date.fromisoformat(day).day)
            for n, day in enumerate(window)
        ],
        "key": [
            "Less",
            "More",
            f"{weekday_date(window[0])} – {weekday_date(window[-1])}, the 30 days before this board (UTC)",
        ],
    }


def activity_window(board_day: str) -> list[str]:
    """The 30 UTC days a row's activity covers, oldest first: those that end the day before `board_day`."""
    start = date.fromisoformat(board_day) - timedelta(days=ACTIVITY_WINDOW)
    return [(start + timedelta(days=n)).isoformat() for n in range(ACTIVITY_WINDOW)]


def activity_said(activity: dict, board_day: str) -> list[str] | None:
    """Each day of a row's activity in words, for the line under the activity calendar's days and the screen
    reader's list (#495): the day, and each count GitHub gave for it, its thousands parted by commas, as 'Thu 12 Nov:
    2,144 commits, 1 pull request merged'. None for a row with no count of any measure, which draws no days
    (AndrewGodlewsky/RisingRepos#405)."""
    counted = [measure for measure in MEASURES if activity[measure.field][0] is not None]
    if not counted:
        return None
    return [
        weekday_date(day)
        + ": "
        + ", ".join(
            f"{activity[measure.field][n]:,} {measure.one if activity[measure.field][n] == 1 else measure.many}"
            for measure in counted
        )
        for n, day in enumerate(activity_window(board_day))
    ]


def star_days(board_day: str) -> list[str]:
    """The 31 days a row's `star_history` counts its stars on, oldest first, ending on `board_day`, each as 'Mon 9
    Nov', which an opened row's candles give for the day a reader points at (#487)."""
    end = date.fromisoformat(board_day)
    return [weekday_date((end - timedelta(days=30 - n)).isoformat()) for n in range(31)]


def month_words(counts: list[int | None], day: str) -> list[str] | None:
    """The words of an opened row's candles of its stars over the 31 days `counts` gives, to the board day `day`:
    [its first count and the day of it, its last count and the board day, and the whole of it in a sentence for a
    screen reader, which is all the candles read since #487]. None when fewer than two days have a count, since there
    are no candles to draw."""
    known = [count for count in counts if count is not None]
    if len(known) < 2:
        return None
    first = next(at for at, count in enumerate(counts) if count is not None)
    start = (date.fromisoformat(day) - timedelta(days=len(counts) - 1 - first)).isoformat()
    missing = len(counts) - len(known)
    uncounted = f", with {missing} {'day' if missing == 1 else 'days'} uncounted." if missing else "."
    return [
        f"{short_date(start)}: {counts[first]:,}",
        f"{short_date(day)}: {known[-1]:,}",
        f"From {counts[first]:,} stars on {day_name(start)} to {known[-1]:,} on {day_name(day)}{uncounted}",
    ]


def biggest_day(row: dict, day: str) -> list | None:
    """The day of an opened row's candles of its stars over 30 days on which it gained the most, to the board day
    `day` (#419): [its place among the row's 31 counts, the label that stood beside its dot on the line the candles
    took the place of in #487, and the sentence under the candles], which a screen reader hears after the chart's own
    words, and a fourth, what it hears in the sentence's place, where the
    sentence does not name the day and the gain. A day's gain is its count less the day before's, and only where both
    days have a count, since a gain across a day with none could have come on either. So where the stars gained across a
    run of days with no count are more than the largest gain of a day, a day of that run could have gained more, and the
    biggest day is not known: it is left out, as B1 has a fact the file does not give left out, and not guessed. The
    loss rule sets aside only a loss, which is never the biggest gain. Of two days with the same gain the later is
    taken, so that a line that rose as much on the board day as ever before says the board day brought it. A day on the
    board day or the day before it, the two the score counts, was brought by this board day. An earlier one is a second
    surge, and its sentence compares it with the board day's own gain, as the board writes it, where the file gives that
    gain. None when no day gained a star, or when its biggest day is not known."""
    counts = row["star_history"]
    steps = [(counts[at] - counts[at - 1], at) for at in range(1, len(counts)) if None not in counts[at - 1 : at + 1]]
    known = [at for at, count in enumerate(counts) if count is not None]
    across = [counts[end] - counts[start] for start, end in zip(known, known[1:], strict=False) if end - start > 1]
    if not steps or max(steps)[0] <= 0 or max(across, default=0) > max(steps)[0]:
        return None
    gain, at = max(steps)
    when = short_date((date.fromisoformat(day) - timedelta(days=len(counts) - 1 - at)).isoformat())
    written = signed(figure(gain, 0))
    label = f"{written} on {when}, its biggest day"
    if at >= len(counts) - 2:
        sentence = "This board day brought its biggest gain of the 30."
        return [at, label, sentence, f"{sentence[:-1]}, {written} on {when}."]
    than = "" if row["gained_1_day"] is None else f", more than the {gained(row)} of this board day"
    sentence = f"Its biggest day in the 30 was {when}, {written}{than}: a second surge, not its first."
    return [at, label, sentence]


def before_words(older: list[tuple[str, int]], days: list[str], best: tuple[int, str]) -> str:
    """The line under an opened row's table of the boards it was on, for a repository that was also on `older`, the
    boards before the first of the window's board `days`, newest first, as `History.listed_before` gives them: how
    many, the first, worded as the row's "First on a board" fact words it, and `best`, its best rank on any board and
    the first board day that gave it, as the row's "Best board rank" fact gives them (#221, #576). The line gives that
    day only where the table over it, which covers `days`, does not: a best on an older board, or on one after the
    board shown, which a reader could not tell apart without it."""
    start, first = days[0], day_name(older[-1][0])
    if len(older) == 1:
        said = f"And 1 board before {short_date(start)}, on {first}."
    else:
        said = f"And {len(older)} boards before {short_date(start)}, the first on {first}."
    rank, day = best
    return f"{said} Its best rank on any board: {rank}{'' if day in days else f', on {day_name(day)}'}."


def move_words(mark: dict, rank: int, before: dict | None, day: str, ranked: bool) -> list | None:
    """A row's move since the board day before, `day`, as the first of its opened row's facts (#309): [the term,
    which names that day, the move in words, and "gain" or "loss" for the class that colours a climb or a fall], or
    the two words alone for a row that kept its place or is back after a gap. `mark` is the row's mark from
    `History.rows`, `rank` its rank on this board, and `before` the same repository's row on the board day before,
    by its GitHub id, when that board listed it. A New row says no move, since its New mark says what it is, and so
    does a row whose status cannot be told, after a board that held a band back or listed nothing, or on the first
    board day: the site does not guess where a row it cannot see was. The move compares the two ranks the files
    give, and makes none, and only when `ranked` says both boards ranked every band: a held board ranks only the
    rows of the bands it kept, so a rank on it set against a rank on a whole board would read the hold as a rise or
    a fall, which B3 asks a board never to do."""
    term = f"Since {day_name(day)}"
    if mark["status"] == "back":
        return [term, f"Back after a gap, last listed {day_name(mark['last'])}"]
    if mark["status"] != "still" or not ranked:
        return None
    places = before["rank"] - rank
    if places == 0:
        return [term, "Kept its place"]
    count = abs(places)
    said = f"{count} {'place' if count == 1 else 'places'}, from #{before['rank']}"
    return [term, f"Up {said}", "gain"] if places > 0 else [term, f"Down {said}", "loss"]


def history_file(
    boards: list[dict],
    history: History,
    number: int,
    *,
    summaries: Mapping[int, dict] | None = None,
    described: Mapping[int, dict] | None = None,
) -> dict:
    """What a board's opened rows show beyond their line, as the file `days/<board day>/history.json`, which the
    board's script fetches from the site's own address on row hover, touch, focus, or opening. Every word and figure
    the row shows is written here, as the board writes the same ones, and the script places it: it keeps numbers only
    where it draws a line. When `summaries` holds an entry for a repository, its row carries a compact `br` pair
    `[bucket, github_id]` resolving to `/summaries/<bucket>.json` instead of inlining summary prose
    (AndrewGodlewsky/RisingRepos#387). Of the fields in `described`, which the buckets leave out, a row's facts give
    `maturity` alone (#659).

    `days` are the last `HISTORY_WINDOW` board days, oldest first, ending with this one, for the addresses of their
    boards, and `dates` name each as [its short name, its long name]. `rows`, in the board's order, give in `on` one
    entry for each of those board days whose board listed the row: [the day's place in `days`, its rank, its total
    stars, its stars a day over its recent days, the class that colours those (AndrewGodlewsky/RisingRepos#199), and
    its multiple], each figure as the board writes it and '—' where that board gave none. A day it was off the board has
    no entry, so the strip leaves it quiet, never a zero. Each figure is worded by the formula that ranked its own
    board (#428). Each row gives its `facts`, as `facts` words them. Until #487 a row with a score gave the sum behind
    its reason and the words of its drawing of its own pace, and the file named the formula that drew it; the redesign
    of the opened row took those out. A row whose
    repository was on a board older than the first of `days` gives `before`, the line under its table that says how
    many, the first, and its best rank on any board, with its day where the table does not list it, from
    `before_words`, since the table lists those board days alone (#221, #576). From a file that carries them
    (RisingRepos#193 to #197), `stars` is its star count on each of the 31 days to the board day, oldest first, null
    where there is none, `month` the words of its candles, from `month_words`, and `best` its biggest day, from
    `biggest_day` (#419); and the file names, once, in `spans`, each of those 31 days as the hover over a candle
    reads it (#487). A row's facts open with its move since the board day before, from `move_words`, where that
    can be told (#309). A row whose repository an earlier board listed under another name gives `named`, each such
    board day with that name, in the window or before it, so that the row's links to those board days open it there by
    `?open=` (#462).
    From a file that carries it (AndrewGodlewsky/RisingRepos#405), `act` is the row's activity over the 30 days before
    the board day, its arrays in `ACTIVITY`'s order, or null where it was not read, and `act_said` each day in words,
    from `activity_said`, where it has a count; the file gives the activity calendar's words once, as `activity`, from
    `activity_words`; the board page itself carries none of it."""
    span = list(range(min(len(boards), number + HISTORY_WINDOW) - 1, number - 1, -1))  # oldest first
    days = [boards[at]["board_day"] for at in span]
    by_id = [history.by_id[at] for at in span]
    formulas = [formula_of(boards[at]) for at in span]
    formula = formulas[-1]
    about = any(name in row for row in boards[number]["rows"] for name in ABOUT)
    bands = bands_of(boards[number])
    marks = history.rows(number)["marks"]
    before = boards[number + 1]["board_day"] if number + 1 < len(boards) else None
    ranked = before is not None and comparable(boards[number]) and comparable(boards[number + 1])
    rows = []
    for row, mark in zip(boards[number]["rows"], marks, strict=True):
        on = []
        for place, listed in enumerate(by_id):
            seen = listed.get(row["github_id"])
            if not seen:
                continue
            if "score" in seen:
                on.append(
                    [
                        place,
                        seen["rank"],
                        f"{seen['stars']:,}",
                        per_day(seen),
                        per_day_class(seen).strip(),
                        formulas[place].growth(seen)["multiple"] or "—",
                    ]
                )
            else:
                on.append([place, seen["rank"], f"{seen['stars']:,}", "—", "nil", "—"])
        first = boards[history.first[row["github_id"]]]["board_day"]
        summary = (summaries or {}).get(row["github_id"], {})
        told = facts(
            row,
            on,
            days,
            first,
            history.best[row["github_id"]],
            history.was(number, row),
            about,
            bands,
            formula,
            summary.get("readme_language"),
            (described or {}).get(row["github_id"], {}).get("maturity"),
        )
        listed = history.by_id[number + 1].get(row["github_id"]) if before else None
        move = before and move_words(mark, row["rank"], listed, before, ranked)
        entry = {"on": on, "facts": [move, *told] if move else told}
        older = history.listed_before(span[0], row["github_id"])
        if older:
            entry["before"] = before_words(older, days, history.best[row["github_id"]])
        # A card on an older board still asks for the latest name of that GitHub ID (#536).
        latest = history.latest_name[row["github_id"]]
        if latest != row["full_name"]:
            entry["latest"] = latest
        named = history.listed_as(number, row)
        if named:
            entry["named"] = named
        if "star_history" in row:
            entry["stars"] = row["star_history"]
            month = month_words(row["star_history"], days[-1])
            if month:
                entry["month"] = month
            best = biggest_day(row, days[-1])
            if best:
                entry["best"] = best
        if summaries and row["github_id"] in summaries:
            entry["br"] = [summary_bucket(row["github_id"]), str(row["github_id"])]
        if "activity" in row:
            activity = row["activity"]
            entry["act"] = None if activity is None else [activity[name] for name in ACTIVITY]
            said = None if activity is None else activity_said(activity, days[-1])
            if said:
                entry["act_said"] = said
        rows.append(entry)
    made = {
        "days": days,
        "dates": [[short_date(day), day_name(day)] for day in days],
        "rows": rows,
    }
    if any("stars" in entry for entry in rows):
        made["spans"] = star_days(days[-1])
    if any("act" in entry for entry in rows):
        made["activity"] = activity_words(days[-1], any(entry.get("act") for entry in rows))
    return made


def summary_buckets(summaries: Mapping[int, dict]) -> dict[str, dict[str, dict]]:
    """Partition repository summaries into deterministic hex-keyed buckets so each repository's summary is written
    once under `/summaries/<bucket>.json` instead of duplicated into every board day's `history.json`
    (AndrewGodlewsky/RisingRepos#387)."""
    buckets: dict[str, dict[str, dict]] = {}
    for github_id in sorted(summaries):
        bucket = summary_bucket(github_id)
        buckets.setdefault(bucket, {})[str(github_id)] = summaries[github_id]
    return dict(sorted(buckets.items()))


def more_rows_file(
    boards: list[dict], history: History, number: int, *, headlines: Mapping[int, str] | None = None
) -> dict:
    """Pre-worded tail rows past `INITIAL_ROWS` for `days/<board day>/more-rows.json`, fetched on first user
    interaction so initial board HTML stays fast while search, filters, sort, and scrolling cover the full board
    (docs/adr/0011, AndrewGodlewsky/RisingRepos#387). Every figure is worded here so the script writes text alone
    (P5, P6), and each row's line of its stars over 30 days is drawn here, so that the script draws the line the
    continuation page draws (#477): `ml` its line and `mf` its fill, `mt` what a screen reader hears, and `mg` and
    `md` what it gained and over how many days, and `f` the forks it gained, which the order "Most forks gained"
    sorts by and shows (#458). `box` is the viewBox every row's line is drawn in. `d` is the line under its name:
    the headline of its summary in `headlines`, by its id, or else its own description, and `dd` its own description
    where a headline took its place, which the search reads as well (#487)."""
    board = boards[number]
    board_rows = board["rows"]
    explained = bool(board_rows) and "score" in board_rows[0]
    gains = bool(board_rows) and "gained_1_day" in board_rows[0]
    formula = formula_of(board)
    marks = history.rows(number)["marks"]
    tail = []
    for row, mark in zip(board_rows[INITIAL_ROWS:], marks[INITIAL_ROWS:], strict=True):
        item: dict[str, object] = {
            "r": row["rank"],
            "n": row["full_name"],
            "d": (headlines or {}).get(row["github_id"]) or row.get("description") or "",
            "l": row.get("language") or "",
            "o": mark["on"],
            "s": f"{row['stars']:,}",
        }
        if row.get("description") and item["d"] != row["description"]:
            item["dd"] = row["description"]
        if mark["status"] == "new":
            item["nw"] = 1
        if explained:
            pace, line = own_pace(row, formula), stars_line(row)
            item["g"] = gained(row) if gains else per_day(row)
            item["gc"] = (f"g{gain_class(row.get('gained_1_day'))}" if gains else per_day_class(row)).strip()
            if line:
                item.update(ml=line["line"], mf=line["fill"], mt=line["said"], mg=line["gained"], md=line["days"])
            if pace["multiple"]:
                item["pm"] = pace["multiple"]
            if forks := forks_gained(row):
                item["f"] = forks
        tail.append(item)
    made = {"explained": explained, "rows": tail}
    if any("ml" in item for item in tail):
        made["box"] = STARS_VIEWBOX
    return made


def calendar(boards: list[dict], history: History) -> list[dict]:
    """The board days as month calendars, newest month first: each month's weeks from Monday, and each day a cell
    holding its board, its count of rows, its shade on the fixed `RAMP` (0 for a board with none), and how many of its
    rows were new (None when that cannot be told, and for a board with none, which has no row that could be new:
    #91), with the shade of that count on the fixed `NEW_RAMP` (0 for None: #721); a cell with no count for a day
    between the first board and the newest that has none; and None outside them."""
    by_day = {board["board_day"]: number for number, board in enumerate(boards)}
    months = sorted({board["board_day"][:7] for board in boards}, reverse=True)
    oldest, newest = boards[-1]["board_day"], boards[0]["board_day"]
    result = []
    for month in months:
        year, number = (int(part) for part in month.split("-"))
        first = date(year, number, 1)
        following = date(year + number // 12, number % 12 + 1, 1)
        cells: list[dict | None] = [None] * first.weekday()
        day = first
        while day < following:
            iso = day.isoformat()
            if iso in by_day:
                at = by_day[iso]
                count = len(boards[at]["rows"])
                new = history.rows(at)["new"] if count else None
                cells.append(
                    {
                        "day": iso,
                        "date": day.day,
                        "count": count,
                        "shade": (1 + sum(count >= step for step in RAMP)) if count else 0,
                        "new": new,
                        "new_shade": 0 if new is None else 1 + sum(new >= step for step in NEW_RAMP),
                        "newest": at == 0,
                        "held": state(boards[at]) == "held",
                    }
                )
            elif oldest <= iso <= newest:
                cells.append({"day": iso, "date": day.day, "count": None})
            else:
                cells.append(None)
            day = date.fromordinal(day.toordinal() + 1)
        cells += [None] * (-len(cells) % 7)
        result.append({"month": month, "weeks": [cells[at : at + 7] for at in range(0, len(cells), 7)]})
    return result
