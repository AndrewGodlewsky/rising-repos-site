"""Every published board, held to what the other tests hold of the example's five rows (STANDARDS.md, C19).

The other tests build from the data contract's example, so that the day's data does not change what they check. A fault
that only real data shows is beyond them: the reviews of the redesign found, by running every row in site-data/,
thousands of rows that wrote a pace in two ways. These tests build the pages once from site-data/, the boards that were
really published, as the build job does, and check every page and every row the build wrote (docs/workflow-plan.md,
section 6).

The data changes each day, so nothing here names a board day, a row, or a figure. Each check is one that any row
passes whatever its data: a figure is written one way wherever it is shown, a row's parts agree with one another, and
nothing unfilled reaches a page. A repository's owner may write anything, a name with "undefined" in it or a
description that ends "-1", so a check of the site's words leaves out what an owner wrote, and what an owner wrote is
compared with the file it came from.

A failure names the page in its subTest and the row in its message. It is a finding about the site, and the check
stays as it is.
"""

import calendar
import re
import tempfile
import unittest
from collections.abc import Iterator
from datetime import date, timedelta
from pathlib import Path
from typing import NamedTuple
from urllib.parse import parse_qs, urlsplit

from helpers import GITHUB, Element, Page, build, links_off_the_site, read_json
from test_build import ICONS, LICENCE, history_file, strings, wrong_signs
from test_catalogue import HEADER as CATALOGUE_HEADER
from test_catalogue import PART_PATH as CATALOGUE_PART_PATH
from test_history import told
from test_llms import TASK_LINKS
from test_old_board import (
    assert_one_script_of_the_sites_own_parts,
    assert_policy_is_otherwise_as_it_was,
    assert_script_allowed,
    may_fetch,
)
from test_page_weight import (
    SIZE_LIMIT,
    assert_no_notes_on_the_stylesheet_or_the_script,
    assert_no_script_but_the_sites_own,
    on_this_site,
    page_weight,
    requests,
)

from sitebuild import (
    BASELINE,
    BOARD,
    DATA,
    DAYS,
    FOR_AGENTS,
    HOW_IT_WORKS,
    INITIAL_ROWS,
    LANGUAGES,
    MINUS,
    NOT_FOUND,
    README_CARD,
    SEARCH,
    TESTERS,
    WINDOW,
    address,
    board_day_more_page,
    board_day_page,
    day_address,
    day_name,
    repositories,
    summary_bucket,
    summary_bucket_path,
    summary_buckets,
)
from sitebuild.agent_copy import BOARD_JSON, REPO_EXAMPLE, SEARCH_EXAMPLE, SOURCE_INDEX, WINDOWS_EXAMPLE
from sitebuild.contract import boards as published_boards
from sitebuild.contract import summaries as published_summaries
from sitebuild.repo_list import FIELDS

DISCOVERY_LINKS = {
    TESTERS: {"https://risingrepos.com/pilot/"},
    SEARCH: {
        "https://risingrepos.com/api/discover?format=html",
        "https://risingrepos.com/api/topics?format=html",
        *TASK_LINKS,
    },
    FOR_AGENTS: {
        "https://risingrepos.com/api/discover?format=html",
        REPO_EXAMPLE,
        SEARCH_EXAMPLE,
        SOURCE_INDEX,
        WINDOWS_EXAMPLE,
        "https://risingrepos.com/api/",
        "https://risingrepos.com/api/openapi.json",
        *TASK_LINKS,
        "https://risingrepos.com/api/topics?format=html",
        "https://risingrepos.com/api/profile/pallets/flask?format=html",
        "https://risingrepos.com/api/profile/datalab-to/lift?format=html",
        "https://risingrepos.com/api/discover?lang=Rust&since=1&order=newest&format=html",
        # Established repositories beside rising ones, and the full detail of each result (#612, #616).
        "https://risingrepos.com/api/discover?q=notion+alternative&view=tracks&format=html",
        "https://risingrepos.com/api/discover?q=self-hosted+photo+library&detail=full&format=html",
    },
}

ACTIVITY_COUNTS = ("commits", "prs_merged", "issues_opened", "issues_closed")
"""The four counts of a row's activity, in the order its file and its opened row give them
(AndrewGodlewsky/RisingRepos#405)."""

COUNT = re.compile(r"\d[\d,]*(?= )")
"""A count as a day's words write it, before the name of what it counts."""

FIGURE = r"(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)(?:\.[0-9]*[1-9])?"
"""A figure as the site writes one, without its sign: its thousands parted by commas, and no 0 at the end of its
decimal places. "None", "nan", "1e+16", and "12.50" are not figures."""

GAIN = re.compile(rf"[+{MINUS}]{FIGURE}|0")
"""A gain as the site writes one: a figure with its plus or its true minus, or 0."""

SET_ASIDE = re.compile(
    rf"The loss of ({FIGURE}) the day before was set aside as bad data, so the line runs flat across it\."
)
"""The clause the note under an opened row's drawing adds where the ranking set aside the day before the board day."""

BIGGEST_DAY = re.compile(rf"\+({FIGURE}) on ([0-9]{{1,2}} [A-Z][a-z]{{2}}), its biggest day")
"""The label beside the dot on an opened row's 30-day line: its biggest day's gain and the day (#419)."""

SECOND_SURGE = re.compile(
    rf"Its biggest day in the 30 was ([0-9]{{1,2}} [A-Z][a-z]{{2}}), \+({FIGURE})"
    rf"(?:, more than the ((?:[+{MINUS}])?{FIGURE}) of this board day)?: a second surge, not its first\."
)
"""The sentence under an opened row's 30-day line whose biggest day came before the board day's two (#419)."""

NO_COUNT = "\N{EN DASH}"
"""What a board's growth column shows where its file has no count for the day before."""

NO_FIGURE = "\N{EM DASH}"
"""What a table shows where a row has no multiple, and where an earlier board gave no figure."""

MONTH_PAGE = re.compile(r"months/[0-9]{4}-[0-9]{2}/index\.html")
"""The path of a month's page, which lists the repositories on the most of its boards (#320)."""


def month_end(month: str) -> str:
    """The last day of `month`, '2026-11' as '2026-11-30', by the calendar, so that a month is over by a board day
    on it or later."""
    year, number = (int(part) for part in month.split("-"))
    return f"{month}-{calendar.monthrange(year, number)[1]:02d}"


PACES = re.compile(rf"Usual ({MINUS}?{FIGURE}) a day, then ({MINUS}?{FIGURE}) a day")
"""What a row's agent copy says of its pace: its usual pace, then its recent pace, in stars a day."""

MULTIPLE = re.compile(rf"{MINUS}?{FIGURE}×")
"""A row's recent pace as a multiple of its usual pace, as the site writes one: "26×"."""

UNFILLED = re.compile(r"\{\{|\}\}|\{%|%\}|\{#|#\}|\b(?:None|nan|NaN|inf|Infinity|undefined|null|True|False)\b")
"""What a page shows in place of a value that was never filled in: a template's own marks, or the word that Python,
JSON, or the page's script writes for no value, for a number that is none, or for a yes or a no."""

OWNERS_FACTS = ("Language", "Licence", "Listed before as")
"""The facts of an opened row whose value a repository's owner wrote."""


def uncounted(counts: list[int | None]) -> list[int]:
    """The stars gained across each run of days with no count between two days that have one, in a row's daily
    counts, oldest first."""
    known = [at for at, count in enumerate(counts) if count is not None]
    return [counts[end] - counts[start] for start, end in zip(known, known[1:], strict=False) if end > start + 1]


def number(written: str) -> float:
    """A figure the site wrote, read back as a number, as the board's script reads one to order its rows: without its
    plus and its commas, and with its true minus as a hyphen."""
    return float(written.replace("+", "").replace(",", "").replace(MINUS, "-"))


def colour(written: str) -> str:
    """The class that colours a gain written as `written`: "loss" for a figure below 0, which the stylesheet sets in
    the red, "nil" for 0 and for no figure, which it sets in the second ink, and none for a gain."""
    if written.startswith(MINUS):
        return "loss"
    return "nil" if written in ("0", NO_COUNT, NO_FIGURE) else ""


def cells(line: Element) -> dict[str, Element]:
    """A row's cells, in order, each by the first of its classes, which names its column: rk its rank, re its
    repository, de the line under its name, wy its chevron, gr its growth, mo its stars over the last 30 days, and
    st its stars."""
    return {cell.classes()[0]: cell for cell in line.children if isinstance(cell, Element)}


class Row(NamedTuple):
    """A row of a published board, in each place that gives it: `filed`, as its board day's file has it; `line`, its
    <tr> on the page, and `cells`, that row's cells; `opened`, its entry in the board day's history.json, which the
    page shows once a reader opens the row; and `copied`, its entry in the board day's agent copy, as JSON."""

    filed: dict
    line: Element
    cells: dict[str, Element]
    opened: dict
    copied: dict

    @property
    def name(self) -> str:
        return self.filed["full_name"]

    def paces(self) -> tuple[str, str]:
        """The row's usual pace and its recent pace, as its agent copy writes them. Its own cell wrote them until its
        stars over the last 30 days took its place (#477)."""
        return PACES.fullmatch(self.copied["pace"]).groups()


def owner_wrote(element: Element) -> bool:
    """Whether what `element` holds is a repository owner's words and not the site's: a row's description; its name,
    where it is a link and where the row's disclosure repeats it; the line of language and description under a name
    that is not a board's row, on a month's page and beside a board; and the languages the language filter lists."""
    return (
        (element.tag == "td" and element.classes() in (["de"], ["lang"]))
        or (element.tag == "a" and element.attrs["href"].startswith(GITHUB))
        or (element.tag == "p" and "what" in element.classes())
        or element.tag == "summary"
        or (element.tag == "select" and element.attrs.get("id") == "language")
    )


def repository(element: Element) -> str:
    """The name of the repository that `element` is the row of, in a board or in the Baseline page's table, and
    nothing for any other element."""
    if element.tag != "tr":
        return ""
    addresses = [link.attrs["href"] for link in element.all("a")]
    return next((href.removeprefix(GITHUB) for href in addresses if href.startswith(GITHUB)), "")


def site_wrote(element: Element, row: str = "") -> Iterator[tuple[str, str, str]]:
    """Everything inside `element` that the site wrote and no owner did: each attribute's value, under the attribute's
    name, and each run of text, under "text". Each comes with the name of the repository whose row it is in, which is
    empty outside a row, so that a fault names its row. A row's language, in its data-l, is its owner's."""
    for name, value in element.attrs.items():
        if value and name != "data-l":
            yield row, name, value
    for child in element.children:
        if isinstance(child, str):
            yield row, "text", child
        elif not owner_wrote(child):
            yield from site_wrote(child, row or repository(child))


def own_strings(entry: dict) -> list[str]:
    """Every string of an opened row that the site wrote: all but the values of the facts an owner wrote."""
    return strings({**entry, "facts": [fact for fact in entry["facts"] if fact[0] not in OWNERS_FACTS]})


class EveryPublishedBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Build once from site-data/, which the generator reads when it is given no other folder, and read every
        page, every board day's file, and the history of each board day that has rows. `shows` gives each page that
        shows a board, and the board it shows: the root, which shows the newest, and each board day's own page."""
        cls.out = Path(cls.enterClassContext(tempfile.TemporaryDirectory())) / "dist"
        result = build(cls.out)
        if result.returncode != 0:
            raise AssertionError(result.stderr)
        cls.pages = {
            path.relative_to(cls.out).as_posix(): Page(path.read_text(encoding="utf-8"))
            for path in sorted(cls.out.rglob("*.html"))
        }
        cls.boards = published_boards(DATA)
        cls.summaries = published_summaries(DATA)
        cls.summary_buckets = (
            {bucket: read_json(cls.out / summary_bucket_path(bucket)) for bucket in summary_buckets(cls.summaries)}
            if cls.summaries
            else {}
        )
        cls.shows = {BOARD: cls.boards[0], **{board_day_page(board["board_day"]): board for board in cls.boards}}
        cls.more_shows = {
            board_day_more_page(board["board_day"]): board for board in cls.boards if len(board["rows"]) > INITIAL_ROWS
        }
        cls.histories = {
            board["board_day"]: read_json(cls.out / history_file(board["board_day"]))
            for board in cls.boards
            if board["rows"]
        }
        cls.more_rows = {
            board["board_day"]: read_json(
                cls.out / board_day_page(board["board_day"]).replace("index.html", "more-rows.json")
            )
            for board in cls.boards
            if len(board["rows"]) > INITIAL_ROWS
        }

    def with_rows(self) -> list[tuple[str, dict]]:
        """Each page that shows a board with rows, and that board."""
        return [(path, board) for path, board in self.shows.items() if board["rows"]]

    def all_row_lines(self, path: str, board: dict) -> list[Element]:
        """All `<tr>` elements of `board`, combining the leading inline rows and any continuation page rows."""
        inline = self.pages[path].rows()
        if len(board["rows"]) <= INITIAL_ROWS:
            return inline
        self.assertEqual(len(inline), INITIAL_ROWS, path)
        more_lines = self.pages[board_day_more_page(board["board_day"])].rows()
        self.assertEqual(len(self.more_rows[board["board_day"]]["rows"]), len(board["rows"]) - INITIAL_ROWS)
        return inline + more_lines

    def rows(self, path: str, board: dict) -> list[Row]:
        """The rows of `board` as the page at `path` (and its continuation page when split) shows them, each with its
        row in the file and its entry in the board day's history. A page or a history that holds another number of
        rows than the file fails here."""
        lines, opened = self.all_row_lines(path, board), self.histories[board["board_day"]]["rows"]
        copied = read_json(self.out / board_day_page(board["board_day"]).replace("index.html", BOARD_JSON))["rows"]
        self.assertEqual((len(lines), len(opened)), (len(board["rows"]), len(board["rows"])))
        return [
            Row(filed, line, cells(line), entry, copy)
            for filed, line, entry, copy in zip(board["rows"], lines, opened, copied, strict=True)
        ]

    def opened(self) -> Iterator[tuple[str, list[tuple[str, dict]]]]:
        """Each board day's history, by its path in the site, with the name and the entry of each of its rows."""
        for board in self.boards:
            if board["rows"]:
                entries = self.histories[board["board_day"]]["rows"]
                names = [row["full_name"] for row in board["rows"]]
                yield history_file(board["board_day"]), list(zip(names, entries, strict=True))

    def parts(self, path: str) -> tuple[str, ...]:
        """The parts of the site's script that the page at `path` carries, in the order site.js includes them: the
        theme on every page, and a signed-in person's link (#665); the notice of an old board on every page but those
        that hold no board, a month's page among them (#320); the position of a board's sections where it has any;
        its filters where it has rows, and with them a tester's likes (#663); History's choice of count (#721); the
        Baseline page's readout where the newest board has rows to place; Languages' sorts and filter (#652); How it
        works's examples (#214); and the not-found page's message (#411)."""
        parts = ["theme.js", "pilot.js"]
        without = (NOT_FOUND, HOW_IT_WORKS, FOR_AGENTS, SEARCH, README_CARD, TESTERS)
        if path not in without and not MONTH_PAGE.fullmatch(path):
            parts.append("old-board.js")
        if path in self.shows:
            board = self.shows[path]
            if board["climbing"] or board["launches"]:
                parts.append("sections.js")
            if board["rows"]:
                parts += ["filters.js", "likes.js"]
        if path == DAYS:
            parts.append("days.js")
        if path == BASELINE and self.boards[0]["rows"]:
            parts.append("baseline.js")
        if path == LANGUAGES:
            parts.append("languages.js")
        if path == HOW_IT_WORKS:
            parts.append("how-it-works.js")
        if path == SEARCH:
            parts.append("search.js")
        if path == README_CARD:
            parts.append("readme-card.js")
        if path == NOT_FOUND:
            parts.append("not-found.js")
        return tuple(parts)

    def test_the_build_writes_the_sites_pages_a_page_for_each_board_day_and_the_history_of_each_that_has_rows(self):
        """Each board day has its share image too, an empty one included (#35)."""
        # A board's text goes in as many parts as its length needs, so its later parts, `board-2.md` on, are left out
        # here, and tests/test_agent_copy.py holds that each row is in one (#176).
        written = sorted(
            path.relative_to(self.out).as_posix()
            for path in self.out.rglob("*")
            if path.is_file() and not re.fullmatch(r"board-\d+\.md", path.name)
        )
        days = [board["board_day"] for board in self.boards]
        expected = [
            BOARD,
            DAYS,
            HOW_IT_WORKS,
            FOR_AGENTS,
            BASELINE,
            LANGUAGES,
            SEARCH,
            README_CARD,
            TESTERS,
            NOT_FOUND,
            LICENCE,
            *ICONS,
            "sitemap.xml",
            "robots.txt",
            "feed.xml",
        ]
        catalogue_manifest = read_json(self.out / "catalogue" / "index.json")
        expected += [
            "latest.md",
            "latest.json",
            "repos.tsv",
            "catalogue/index.json",
            *(path.lstrip("/") for path in catalogue_manifest["parts"]),
            "llms.txt",
        ]
        expected += [
            board_day_page(day).replace("index.html", name) for day in days for name in ("board.md", "board.json")
        ]
        expected += [board_day_page(day) for day in days]
        expected += [board_day_more_page(day) for day in self.more_rows]
        expected += [board_day_page(day).replace("index.html", "more-rows.json") for day in self.more_rows]
        expected += [board_day_page(day).replace("index.html", "share.png") for day in days]
        expected += [history_file(day) for day in self.histories]
        expected += [f"days/{day}/repositories.json" for day in self.histories]
        expected += [summary_bucket_path(bucket) for bucket in self.summary_buckets]
        # Each month that is over by the newest board day has its page, and its text and JSON beside it (#320).
        over = [month for month in {day[:7] for day in days} if days[0] >= month_end(month)]
        expected += [f"months/{month}/{name}" for month in over for name in ("index.html", "month.md", "month.json")]
        self.assertEqual(written, sorted(expected))

    def test_no_page_is_over_the_size_limit(self):
        """The limit is tests/test_page_weight.py's, which says what set it."""
        for path, page in self.pages.items():
            with self.subTest(path):
                self.assertLessEqual(page_weight(self.out, path, page), SIZE_LIMIT)

    def test_each_published_catalogue_part_matches_the_manifest_stays_under_10_mib_and_lists_each_id_once(self):
        """#647: every published catalogue part stays well below Cloudflare Pages' 25 MiB per-file limit, matches
        the manifest contract of AndrewGodlewsky/rising-repos-api#34, and repeats no GitHub id across parts."""
        self.assertFalse((self.out / "catalogue.tsv").exists())
        manifest = read_json(self.out / "catalogue" / "index.json")
        self.assertIs(type(manifest["format"]), int)
        self.assertEqual(manifest["format"], 4)
        parts = manifest["parts"]
        self.assertGreaterEqual(len(parts), 1)
        self.assertLessEqual(len(parts), 20)
        self.assertEqual(len(parts), len(set(parts)))
        seen_ids: set[str] = set()
        for part in parts:
            with self.subTest(part):
                self.assertRegex(part, CATALOGUE_PART_PATH)
                file = self.out / part.lstrip("/")
                self.assertTrue(file.is_file())
                raw = file.read_bytes()
                self.assertLessEqual(len(raw), 10 * 1024 * 1024)
                text = raw.decode("utf-8")
                self.assertTrue(text.startswith(CATALOGUE_HEADER))
                for line in text.split("\n")[2:-1]:
                    fields = line.split("\t")
                    self.assertEqual(len(fields), 37)
                    self.assertNotIn(fields[7], seen_ids)
                    seen_ids.add(fields[7])
        self.assertTrue(seen_ids)

    def test_no_page_requests_anything_from_another_site(self):
        for path, page in self.pages.items():
            with self.subTest(path):
                self.assertEqual([asked for asked in requests(page) if not on_this_site(asked)], [])

    def test_each_page_carries_one_script_the_sites_own_parts_that_it_uses_and_nothing_else_that_runs_one(self):
        """The text an owner wrote is escaped, so the page's source opens a script element once too, however a
        browser reads the rest of it."""
        for path, page in self.pages.items():
            with self.subTest(path):
                assert_no_script_but_the_sites_own(self, page)
                assert_one_script_of_the_sites_own_parts(self, page, self.parts(path))
                assert_no_notes_on_the_stylesheet_or_the_script(self, page)
                self.assertEqual(page.html.lower().count("<script"), 1)

    def test_each_pages_policy_lets_its_script_run_by_its_hash_and_only_a_board_with_rows_fetch_from_the_site(self):
        for path, page in self.pages.items():
            with self.subTest(path):
                assert_script_allowed(self, page)
                parts = self.parts(path)
                assert_policy_is_otherwise_as_it_was(self, page, fetches=may_fetch(parts))

    def test_every_link_within_the_site_leads_to_a_file_the_build_wrote_or_to_a_place_on_its_own_page(self):
        """So does the address a board's table gives its script for the history that an opened row fetches. A link to
        a place on another page, as For agents links the answer on How it works to what Rising Repos is (#315), leads
        to that page's file, and the place has to be an id on that page. A link with a query, as Languages links a
        language to the newest board filtered to it (#375), leads to the file of its address without the query, which
        the server does not read: it sends the same page whatever the query says, and the page's script reads it."""
        written = {address(path.relative_to(self.out).as_posix()) for path in self.out.rglob("*") if path.is_file()}

        def places(page) -> set[str]:
            return {"#" + element.attrs["id"] for element in page.all() if "id" in element.attrs}

        elsewhere = {address(path) + place for path, page in self.pages.items() for place in places(page)}
        for path, page in self.pages.items():
            with self.subTest(path):
                examples = DISCOVERY_LINKS.get(path, set())
                if path in self.shows:
                    examples = {"https://risingrepos.com/api/discover?format=html"}
                asked = [
                    href.split("?", 1)[0]
                    for href, _ in page.links()
                    if not href.startswith(GITHUB) and href not in examples
                ]
                asked += [table.attrs["data-history"] for table in page.all("table") if "data-history" in table.attrs]
                asked += [table.attrs["data-more"] for table in page.all("table") if "data-more" in table.attrs]
                self.assertEqual([href for href in asked if href not in written | places(page) | elsewhere], [])

    def test_external_links_are_only_board_repositories_and_the_fixed_agent_examples(self):
        """On a board, a split board's continuation page, and the Baseline page, which lists the newest board's rows.
        A board's page holds the links `links_off_the_site` gives, its sections' and its first rows' (#645). The first
        board day whose file listed a section failed the build until they were counted here
        (AndrewGodlewsky/RisingRepos#514). A month's page links each repository it lists, and each was on one of that
        month's boards (#320). No other page has one, so no value an owner wrote is made a link."""

        def on_github(rows: list[dict]) -> list[tuple[str, str]]:
            return [(GITHUB + row["full_name"], row["full_name"]) for row in rows]

        lists = {
            **{path: links_off_the_site(board) for path, board in self.shows.items()},
            **{path: on_github(board["rows"][INITIAL_ROWS:]) for path, board in self.more_shows.items()},
            BASELINE: on_github(self.boards[0]["rows"]),
        }
        for path, page in self.pages.items():
            if path in DISCOVERY_LINKS:
                self.assertEqual(
                    {href for href, _ in page.links() if not href.startswith(("/", "#"))},
                    DISCOVERY_LINKS[path],
                )
                continue
            if MONTH_PAGE.fullmatch(path):
                month = path.split("/")[1]
                named = {row["full_name"] for b in self.boards if b["board_day"][:7] == month for row in b["rows"]}
                with self.subTest(path):
                    off = [(href, text) for href, text in page.links() if not href.startswith(("/", "#"))]
                    self.assertTrue(off)
                    self.assertEqual([(href, text) for href, text in off if text not in named], [])
                    self.assertEqual([text for href, text in off if href != GITHUB + text], [])
                continue
            with self.subTest(path):
                self.assertEqual(
                    [(href, text) for href, text in page.links() if not href.startswith(("/", "#"))],
                    lists.get(path, []),
                )

    def test_each_rows_link_opens_github_in_a_new_tab_and_is_titled_opens_on_github(self):
        """So that a reader who follows a row's name leaves the board where it was (#30)."""
        for path, board in self.with_rows():
            with self.subTest(path):
                for row in self.rows(path, board):
                    (link,) = [element for element in row.line.all("a") if element.attrs["href"].startswith(GITHUB)]
                    self.assertEqual(
                        (link.attrs.get("target"), link.attrs.get("title")),
                        ("_blank", "Opens on GitHub"),
                        row.filed["full_name"],
                    )

    def months(self) -> Iterator[tuple[str, list[Element]]]:
        """Each month's page, by its path, with the rows of all its tables."""
        for path, page in self.pages.items():
            if MONTH_PAGE.fullmatch(path):
                yield path, [row for body in page.all("tbody") for row in body.all("tr")]

    def test_each_best_rank_on_a_months_page_opens_a_row_its_board_day_lists_at_that_rank(self):
        """A best rank leads to its board day with `?open=` naming a repository, and that board day lists it at the
        rank the link shows, as "#31", so that the board opens the row that had it, under the name it had there
        (#376)."""
        ranked = {board["board_day"]: {row["full_name"]: row["rank"] for row in board["rows"]} for board in self.boards}
        for path, rows in self.months():
            with self.subTest(path):
                self.assertTrue(rows)
                for row in rows:
                    # The one link among a row's figures, whichever column its table gives the best rank (#636).
                    (link,) = [link for cell in row.all("td") for link in cell.all("a")]
                    address = urlsplit(link.attrs["href"])
                    day = address.path.removeprefix("/days/").removesuffix("/")
                    (opened,) = parse_qs(address.query).get("open", [None])
                    shown = link.text().split()[0]
                    self.assertEqual(f"#{ranked.get(day, {}).get(opened)}", shown, link.attrs["href"])

    def test_each_name_on_a_months_page_opens_github_in_a_new_tab_and_is_titled_so(self):
        """As a board's names do, so that a reader who follows one leaves the month's page where it was (#30, #376)."""
        for path, rows in self.months():
            with self.subTest(path):
                self.assertTrue(rows)
                for row in rows:
                    (link,) = [a for a in row.all("th")[0].all("a") if a.attrs.get("href", "").startswith(GITHUB)]
                    self.assertEqual(
                        (link.attrs.get("target"), link.attrs.get("title")), ("_blank", "Opens on GitHub"), link.text()
                    )

    def test_the_root_shows_the_newest_board_as_that_board_days_own_page_does(self):
        own = self.pages[board_day_page(self.boards[0]["board_day"])]
        self.assertEqual(self.pages[BOARD].one("main").text(), own.one("main").text())

    def test_each_board_lists_its_files_rows_in_order_with_the_rank_name_description_language_and_stars_of_each(self):
        """A description is compared as a reader sees it, its runs of white space as one, and its cell holds text
        alone: an owner's markup makes no element. The line is the summary's headline where the repository has one,
        and its own description where it has none (#487)."""
        for path, board in self.with_rows():
            with self.subTest(path):
                shown = [
                    (
                        row.cells["rk"].text(),
                        [(link.attrs["href"], link.text()) for link in row.line.all("a")],
                        row.cells["de"].text(),
                        [element.tag for element in row.cells["de"].all()],
                        row.line.attrs.get("data-l"),
                        row.cells["lang"].text(),
                        row.cells["st"].text(),
                    )
                    for row in self.rows(path, board)
                ]
                filed = [
                    (
                        str(row["rank"]),
                        [(GITHUB + row["full_name"], row["full_name"])],
                        " ".join(
                            (
                                self.summaries.get(row["github_id"], {}).get("headline")
                                or row["description"]
                                or "No description"
                            ).split()
                        ),
                        [],
                        row["language"],
                        row["language"] or "No language",
                        f"{row['stars']:,}",
                    )
                    for row in board["rows"]
                ]
                self.assertEqual(shown, filed)

    def test_each_row_has_a_cell_under_every_heading_of_its_board_and_no_cell_the_site_fills_is_empty(self):
        """The description's cell is its owner's to fill, and the test above compares it with the file. A row of the
        continuation page leaves its cell under the heading of the disclosure empty, since that page runs no script to
        draw what a row would open on (#487)."""
        for path, board in self.with_rows():
            with self.subTest(path):
                headings = [heading.classes()[0] for heading in self.pages[path].one("thead").all("th")]
                faults = []
                for place, row in enumerate(self.rows(path, board)):
                    left = ("de", "wy") if place >= INITIAL_ROWS else ("de",)
                    empty = [name for name, cell in row.cells.items() if name not in left and not cell.text()]
                    if list(row.cells) != headings or empty:
                        faults.append((row.name, list(row.cells), empty))
                self.assertEqual(faults, [])

    def test_each_rows_gain_on_its_board_day_is_its_files_count_with_its_sign_and_a_dash_where_the_file_has_none(self):
        for path, board in self.with_rows():
            with self.subTest(path):
                faults = []
                for row in self.rows(path, board):
                    text, gain = row.cells["gr"].text(), row.filed["gained_1_day"]
                    shown = text.removesuffix(" on the day")
                    if shown == text:
                        faults.append((row.name, text, "missing day"))
                    counted = gain is not None and GAIN.fullmatch(shown) and number(shown) == gain
                    if not (counted or (gain is None and shown == NO_COUNT)):
                        faults.append((row.name, shown, gain))
                self.assertEqual(faults, [])

    def test_each_gain_on_a_board_and_in_an_opened_row_is_coloured_by_the_sign_of_the_figure_it_is_written_as(self):
        """A board's growth cell and each board in an opened row's table take the red for a loss and the second ink for
        0 and for no figure. An opened row's gains over 7 and 30 days are in the ink, so only a loss is marked."""
        for path, board in self.with_rows():
            with self.subTest(path):
                faults = []
                for row in self.rows(path, board):
                    cell = row.cells["gr"]
                    shown = cell.text().removesuffix(" on the day")
                    marked = [(shown, " ".join(sorted(set(cell.classes()) - {"gr", "g"})))]
                    marked += [(seen[3], seen[4]) for seen in row.opened["on"]]
                    wrong = [(written, mark) for written, mark in marked if mark != colour(written)]
                    gains = [fact for fact in row.opened["facts"] if fact[0].startswith("Gained in")]
                    wrong += [fact for fact in gains if fact[2:] != (["loss"] if fact[1].startswith(MINUS) else [])]
                    if wrong:
                        faults.append((row.name, wrong))
                self.assertEqual(faults, [])

    def test_each_rows_multiple_is_the_same_on_its_closed_row_among_its_facts_and_in_its_table_or_none_in_each(self):
        """The multiple a closed row carries, in its cell of its stars over 30 days, is the one among the opened row's
        facts and in its table of boards, and where one gives none, none does. The line of the opened row's reason held
        this until the redesign took it out (#487)."""
        for path, board in self.with_rows():
            with self.subTest(path):
                faults = []
                for row in self.rows(path, board):
                    opened = row.opened
                    places = (row.cells["mo"].attrs.get("data-m") or "", told(opened)["Multiple"], opened["on"][-1][5])
                    multiples = {found.group() if (found := MULTIPLE.search(place)) else None for place in places}
                    if len(multiples) != 1:
                        faults.append((row.name, places))
                self.assertEqual(faults, [])

    def test_each_row_states_only_the_rules_and_figures_of_the_formula_that_ranked_its_board(self):
        """#428: a board that formula 3 ranked gives each row's pace for size and the forks it gained among its facts,
        as its file gives them, and states no rule of formula 2. A board that formula 2 ranked says nothing of formula
        3's. The sum behind a row's reason said where a row was held to the pace expected of its size alone, until the
        redesign took it out (#487). site-data/ holds one formula's boards, or both while a publish
        of every board day with formula 3 is under way."""
        formula_2_words = ("floor", "losing stars", "left out", "12 days", "counts as 1")
        formula_3_words = ("new stars", "expected of a repository of its size", "Pace for size", "Forks gained")
        faults = []
        for board in self.boards:
            if not board["rows"] or "score" not in board["rows"][0]:
                continue
            three = board["formula_version"] >= 3
            for row, entry in zip(board["rows"], self.histories[board["board_day"]]["rows"], strict=True):
                words = " ".join(fact[0] for fact in entry["facts"])
                if not three:
                    if any(word in words for word in formula_3_words):
                        faults.append((board["board_day"], row["full_name"], words))
                    continue
                facts = told(entry)
                right = (
                    abs(number(facts["Pace for size"]) - row["pace_for_size"]) <= 0.0005 + 1e-12
                    and facts["Forks gained"] == f"{row['recent_forks']:,} in {row['recent_days']} days"
                    and not any(word in words for word in formula_2_words)
                )
                if not right:
                    faults.append((board["board_day"], row["full_name"], entry["facts"][:4]))
        self.assertEqual(faults, [])

    def test_each_row_writes_its_recent_pace_one_way_in_its_agent_copy_and_its_opened_table(self):
        """The recent pace is in the agent copy and in the opened row's table of boards, which signs it. The row's own
        cell gave it until its stars over 30 days took its place (#477), and the opened drawing and the sum behind the
        row's reason gave its usual pace, which the agent copy still gives, until the redesign took both out (#487)."""
        for path, board in self.with_rows():
            with self.subTest(path):
                faults = []
                for row in self.rows(path, board):
                    if not PACES.fullmatch(row.copied["pace"] or ""):
                        faults.append((row.name, row.copied["pace"]))
                        continue
                    _, recent = row.paces()
                    if row.opened["on"][-1][3].removeprefix("+") != recent:
                        faults.append((row.name, recent, row.opened["on"][-1]))
                self.assertEqual(faults, [])

    def test_each_rows_figure_and_words_give_its_first_and_last_counts_and_the_days_between_them(self):
        """STANDARDS.md C19 (#477): every row of every published board draws its stars over the last 30 days, and
        under the line gives its last count less its first, with the days between them, as a gain is written, and a
        screen reader hears its first and last counts and those days. Its agent copy gives what the line gives."""
        for path, board in self.with_rows():
            with self.subTest(path):
                faults = []
                for row in self.rows(path, board):
                    counts = [(day, count) for day, count in enumerate(row.filed["star_history"]) if count is not None]
                    (first_day, first), (last_day, last) = counts[0], counts[-1]
                    days = last_day - first_day
                    span = f"{days} {'day' if days == 1 else 'days'}"
                    gain = f"{last - first:,}".replace("-", MINUS)
                    gain = gain if gain == "0" or gain.startswith(MINUS) else "+" + gain
                    cell = row.cells["mo"]
                    said = [part.text() for part in cell.all("span") if "sr" in part.classes()]
                    under = [p.text() for p in cell.all("p")]
                    paths = [shape.attrs.get("d") for shape in cell.all("path")]
                    right = (
                        said == [f"From {first:,} to {last:,} stars over {span}"]
                        and under == [f"{gain} in {span}"]
                        and len(paths) == 2
                        and all(paths)
                        and row.copied["last_30_days"] == under[0]
                    )
                    if not right:
                        faults.append((row.name, said, under, paths, row.copied["last_30_days"]))
                self.assertEqual(faults[:5], [])

    def test_each_opened_rows_biggest_day_is_its_largest_gain_between_two_counted_days(self):
        """#419: the day an opened row's 30-day line gained the most stars, where it gained any, counting a day's
        gain only from a day before it that has a count too, and taking the later of two days with the same gain.
        Its label gives that gain and day. Its sentence says this board day brought it, where it is the board day
        or the day before, and otherwise names it, and compares it with the board day's gain as the file gives it,
        where the file gives one. A screen reader hears the day and the gain in its place only where it does not
        name them. The published boards hold both kinds, and while formula 2's are among them, rows that gained on
        no day: under formula 3 each of a row's two steps gains a fifth of its new stars, so every row gained on some
        day (#428). A row whose days with no count could have held a bigger day is left to the test after this one."""
        faults, kinds = [], set()
        for board in self.boards:
            if not board["rows"]:
                continue
            for row, entry in zip(board["rows"], self.histories[board["board_day"]]["rows"], strict=True):
                counts = row.get("star_history")
                if counts is None:
                    continue
                steps = [
                    (counts[at] - counts[at - 1], at) for at in range(1, 31) if None not in counts[at - 1 : at + 1]
                ]
                gain, at = max(steps) if steps else (0, None)
                if gain > 0 and any(across > gain for across in uncounted(counts)):
                    continue
                if gain <= 0:
                    kinds.add("none")
                    if "best" in entry:
                        faults.append((board["board_day"], row["full_name"], entry["best"]))
                    continue
                when = day_name((date.fromisoformat(board["board_day"]) - timedelta(days=30 - at)).isoformat())[:-5]
                place, label, sentence, *heard = entry.get("best", [None] * 3)
                said = BIGGEST_DAY.fullmatch(label or "")
                right = place == at and said and number(said[1]) == gain and said[2] == when
                if at >= 29:
                    kinds.add("this board day")
                    right = right and sentence == "This board day brought its biggest gain of the 30."
                    right = right and heard == [f"{sentence[:-1]}, {label.removesuffix(', its biggest day')}."]
                else:
                    kinds.add("before")
                    surge = SECOND_SURGE.fullmatch(sentence or "")
                    told = surge and (surge[1], number(surge[2])) == (when, gain) and heard == []
                    board_day = row["gained_1_day"]
                    compared = surge and (surge[3] and number(surge[3])) == board_day
                    right = right and told and compared
                if not right:
                    faults.append((board["board_day"], row["full_name"], counts, entry.get("best")))
        self.assertEqual(faults, [])
        formula_2 = any(board["formula_version"] < 3 and board["rows"] for board in self.boards)
        self.assertEqual(kinds, {"this board day", "before"} | ({"none"} if formula_2 else set()))

    def test_no_opened_row_names_a_biggest_day_that_days_with_no_count_could_have_beaten(self):
        """#419's review: the stars a row gained across a run of days with no count could all have come on one of
        them, so no row names a biggest day whose gain is below what such a run gained. trypost/trypost, rank 16 on
        the board of 19 November 2026, gained 513 over the board day and the day before, which had no count, and its
        largest gain of a counted day was 32. A row whose every run of days with no count gained no more than its
        largest gain of a counted day still names it, and the published boards hold both kinds."""
        faults, kinds = [], set()
        for board in self.boards:
            if not board["rows"]:
                continue
            for row, entry in zip(board["rows"], self.histories[board["board_day"]]["rows"], strict=True):
                counts = row.get("star_history")
                runs = counts and uncounted(counts)
                if not runs:
                    continue
                if "best" in entry:
                    kinds.add("named")
                    named = number(BIGGEST_DAY.fullmatch(entry["best"][1])[1])
                    if max(runs) > named:
                        faults.append((board["board_day"], row["full_name"], counts, entry["best"][1]))
                    continue
                largest = max(
                    (counts[at] - counts[at - 1] for at in range(1, 31) if None not in counts[at - 1 : at + 1]),
                    default=0,
                )
                if largest > 0 and max(runs) <= largest:
                    faults.append((board["board_day"], row["full_name"], counts, None))
                kinds.add("untold" if largest > 0 else "none")
        self.assertEqual(faults, [])
        self.assertLessEqual({"named", "untold"}, kinds)

    def test_the_baseline_page_lists_the_newest_boards_rows_with_the_rank_usual_pace_and_multiple_of_each(self):
        """As the row on the board, and its agent copy, give them. Its table's columns are the rank, the repository,
        the baseline a day, the recent pace a day, which it writes to two places where a board writes it whole from
        10, and the growth."""
        newest = self.boards[0]
        listed = []
        for line in self.pages[BASELINE].rows():
            rank, usual, _, multiple = (cell.text() for cell in line.all("td"))
            listed.append((rank, [link.attrs["href"] for link in line.all("a")], usual, multiple))
        ranked = [
            (
                f"#{row.cells['rk'].text()}",
                [f"{day_address(newest['board_day'])}?open={row.name}", GITHUB + row.name],
                row.paces()[0],
                found.group() if (found := MULTIPLE.search(row.cells["mo"].attrs.get("data-m") or "")) else NO_FIGURE,
            )
            for row in (self.rows(BOARD, newest) if newest["rows"] else [])
        ]
        self.assertEqual(listed, ranked)

    def test_each_opened_row_lists_its_own_board_last_with_the_rank_and_the_stars_its_row_shows(self):
        """Its line of stars over the month ends at that count too, where the row has one."""
        for path, board in self.with_rows():
            with self.subTest(path):
                history = self.histories[board["board_day"]]
                self.assertEqual(history["days"][-1], board["board_day"])
                faults = []
                for row in self.rows(path, board):
                    rank, stars = row.cells["rk"].text(), row.cells["st"].text()
                    place, listed_rank, listed_stars = row.opened["on"][-1][:3]
                    month = row.opened.get("month")
                    agree = (
                        (place, str(listed_rank), listed_stars) == (len(history["days"]) - 1, rank, stars)
                        and row.opened["stars"][-1] == number(stars)
                        and (month is None or month[1].endswith(f": {stars}"))
                    )
                    if not agree:
                        faults.append((row.name, rank, stars, row.opened["on"][-1], row.opened["stars"][-1], month))
                self.assertEqual(faults, [])

    def test_each_boards_table_says_how_many_boards_its_most_often_order_counted(self):
        """#186: a row's count says "on N of W boards", and W is the table's: `WINDOW`, or, on the site's first board
        days, every board so far, its own included."""
        boards = [board["board_day"] for board in self.boards]  # newest first
        for path, board in self.with_rows():
            with self.subTest(path):
                (table,) = [table for table in self.pages[path].all("table") if "chart" in table.classes()]
                so_far = len(boards) - boards.index(board["board_day"])
                self.assertEqual(table.attrs.get("data-w"), str(min(WINDOW, so_far)))

    def test_each_row_is_counted_on_the_boards_its_opened_row_lists_in_its_facts_and_for_the_most_often_order(self):
        """An opened row's facts count the boards its table lists. The board's "Most often" order, in the row's
        data-o, counts those among the last `WINDOW` board days, worked out apart."""
        for path, board in self.with_rows():
            with self.subTest(path):
                days = len(self.histories[board["board_day"]]["days"])
                faults = []
                for row in self.rows(path, board):
                    on, facts = row.opened["on"], told(row.opened)
                    said = (facts.get(f"On the last {days} boards"), row.line.attrs.get("data-o"))
                    counted = (f"{len(on)} of {days}", str(sum(seen[0] >= days - WINDOW for seen in on)))
                    if said != counted:
                        faults.append((row.name, said, counted))
                self.assertEqual(faults, [])

    def test_each_opened_rows_best_board_rank_and_its_day_are_those_of_the_list_the_readme_card_is_drawn_from(self):
        """#576: the query service draws a repository's README card from `/repos.tsv`, its best rank and the first
        board day that gave it, so every board day's opened row, whose card stands beside the fact, gives the two. A
        row's line of the list is the one that holds its board day and its rank there."""
        best = {}
        for line in (self.out / "repos.tsv").read_text(encoding="utf-8").splitlines()[2:]:
            seen = [listed.split(":") for listed in line.split("\t")[FIELDS.index("history")].split(",")]
            rank, day = min((int(rank), day) for day, rank in seen)
            best.update({(day_on, int(rank_on)): (rank, day) for day_on, rank_on in seen})
        for board in self.boards:
            if not board["rows"]:
                continue
            with self.subTest(board["board_day"]):
                faults = []
                for row, entry in zip(board["rows"], self.histories[board["board_day"]]["rows"], strict=True):
                    said = [fact for fact in entry["facts"] if fact[0] == "Best board rank"]
                    rank, day = best[board["board_day"], row["rank"]]
                    if said != [["Best board rank", str(rank), "", f"on {day_name(day)}"]]:
                        faults.append((row["full_name"], said, rank, day))
                self.assertEqual(faults, [])

    def test_each_opened_rows_line_of_earlier_boards_counts_with_its_table_the_earlier_boards_its_agent_copy_gives(
        self,
    ):
        """#221: a row has the line exactly when it was on a board older than the boards its table covers. Its count,
        added to the boards its table lists other than this one, is the agent copy's count of earlier boards, its
        first board day is the agent copy's first, and its best rank the row's own "Best board rank", with the
        day under that where no row of the table is of that day (#576). The agent copy is read as the build wrote it,
        beside the board day's page."""
        for board in self.boards:
            if not board["rows"]:
                continue
            day = board["board_day"]
            with self.subTest(history_file(day)):
                history = self.histories[day]
                copy = read_json(self.out / board_day_page(day).replace("index.html", BOARD_JSON))["rows"]
                faults = []
                for row, entry, agent in zip(board["rows"], history["rows"], copy, strict=True):
                    found = agent["earlier"]
                    older = found and found["boards"] - (len(entry["on"]) - 1)
                    if not older:
                        expected = None
                    elif older == 1:
                        expected = f"And 1 board before {history['dates'][0][0]}, on {day_name(found['first'])}."
                    else:
                        expected = (
                            f"And {older} boards before {history['dates'][0][0]}, the first on "
                            f"{day_name(found['first'])}."
                        )
                    if expected:
                        (rank, on) = next((best[1], best[3]) for best in entry["facts"] if best[0] == "Best board rank")
                        listed = on.removeprefix("on ") in [name for _, name in history["dates"]]
                        expected += f" Its best rank on any board: {rank}{'' if listed else f', {on}'}."
                    if entry.get("before") != expected:
                        faults.append((row["full_name"], entry.get("before"), expected))
                self.assertEqual(faults, [])

    def test_a_board_that_an_opened_row_lists_is_written_there_as_that_boards_own_history_writes_it(self):
        """A row's rank, stars, stars a day, and multiple on an earlier board are the ones that board's own opened row
        gives, whichever board day's page shows them. A repository is followed by its GitHub id, as the build does."""
        own = {
            board["board_day"]: {
                row["github_id"]: entry["on"][-1][1:]
                for row, entry in zip(board["rows"], self.histories[board["board_day"]]["rows"], strict=True)
            }
            for board in self.boards
            if board["rows"]
        }
        for board in self.boards:
            if not board["rows"]:
                continue
            with self.subTest(history_file(board["board_day"])):
                history = self.histories[board["board_day"]]
                faults = [
                    (row["full_name"], history["days"][seen[0]], seen[1:])
                    for row, entry in zip(board["rows"], history["rows"], strict=True)
                    for seen in entry["on"]
                    if own.get(history["days"][seen[0]], {}).get(row["github_id"]) != seen[1:]
                ]
                self.assertEqual(faults, [])

    def test_each_board_gives_one_count_of_its_rows_and_one_of_its_new_rows_on_its_page_and_in_the_calendar(self):
        """Its rows: the rows it lists, the count on its All button, the count in About this board, and the count in
        its day of History's calendar. Its new rows: the rows it marks New, the count on its New button, the count at
        its foot, and the count in the calendar, which gives one exactly where the board's foot does, but for a board
        with no repository, which has none that could be new and says no count in its cell (#91). A board that cannot
        tell what is new gives no count and marks no row."""
        calendar = {link.attrs["href"]: link for link in self.pages[DAYS].one("main").all("a")}
        for path, board in self.shows.items():
            with self.subTest(path):
                page, count = self.pages[path], len(board["rows"])
                ids = {element.attrs["id"]: element for element in page.all() if "id" in element.attrs}
                day = calendar[day_address(board["board_day"])]
                (published,) = [p for p in page.all("p") if "published" in p.classes()]
                (counted,) = [span for span in day.all("span") if "count" in span.classes()]
                self.assertEqual(len(self.all_row_lines(path, board)), count)
                self.assertTrue(published.text().startswith(f"{repositories(count)}. "), published.text())
                self.assertEqual(number(counted.text().split()[0]), count)
                if count:  # a board with no row has no filter, and so no button
                    self.assertEqual(number(ids["count-all"].text()), count)
                new = sum(
                    1
                    for row in self.all_row_lines(path, board)
                    if any("new" in mark.classes() for mark in row.all("b"))
                )
                foot = [strong.text() for strong in ids["new-means"].all("strong")] if "new-means" in ids else []
                button = [ids["count-new"].text()] if "count-new" in ids else []
                cell = [span.text() for span in day.all("span") if "fresh" in span.classes()]
                if foot:
                    self.assertEqual(
                        (foot, cell, button),
                        ([f"{new} new."], [f"{new} new"] if count else [], [str(new)] if count else []),
                    )
                else:
                    self.assertEqual((new, cell, button), (0, [], []))

    def test_no_page_and_no_opened_row_writes_a_figure_with_a_hyphen_two_signs_or_a_sign_on_a_0(self):
        """In the words the site gives a reader: its text, and the titles and labels its elements carry."""
        for path, page in self.pages.items():
            with self.subTest(path):
                found = [
                    (row, text, wrong)
                    for row, name, text in site_wrote(page.one("body"))
                    if name in ("text", "title", "aria-label") and (wrong := wrong_signs(text))
                ]
                self.assertEqual(found, [])
        for path, rows in self.opened():
            with self.subTest(path):
                found = [
                    (row, text, wrong)
                    for row, entry in rows
                    for text in own_strings(entry)
                    if (wrong := wrong_signs(text))
                ]
                self.assertEqual(found, [])

    def test_no_page_and_no_opened_row_shows_a_templates_marks_or_a_value_that_was_never_filled_in(self):
        """In everything the site wrote: its text and each attribute's value on a page, and each string of an opened
        row. A row with no multiple says "None: " and why among its facts, which is the site's own word and is taken
        off before the search."""
        for path, page in self.pages.items():
            with self.subTest(path):
                found = [wrote for wrote in site_wrote(page.one("body")) if UNFILLED.search(wrote[2])]
                self.assertEqual(found, [])
        for path, rows in self.opened():
            with self.subTest(path):
                found = [
                    (row, text)
                    for row, entry in rows
                    for text in own_strings(entry)
                    if UNFILLED.search(text.removeprefix("None: "))
                ]
                self.assertEqual(found, [])

    def test_each_opened_row_carries_its_published_summary_and_resolved_groups_when_available(self):
        """AndrewGodlewsky/RisingRepos#374 and #387: when site-data/summaries/ holds a summary for a repository, its
        opened row entry carries a compact `br` bucket pointer resolving to the exact headline, what_it_is, how, and
        resolved group labels in /summaries/<hex>.json (omitting groups on none_fit); otherwise it carries no `br`."""
        for board in self.boards:
            if not board["rows"]:
                continue
            with self.subTest(history_file(board["board_day"])):
                faults = []
                for row, entry in zip(board["rows"], self.histories[board["board_day"]]["rows"], strict=True):
                    source = self.summaries.get(row["github_id"])
                    if "summary" in entry:
                        faults.append((row["full_name"], "inline summary should be decoupled into /summaries/"))
                    ref = entry.get("br")
                    if source is None:
                        if ref is not None:
                            faults.append((row["full_name"], ref, None))
                        continue
                    expected_ref = [summary_bucket(row["github_id"]), str(row["github_id"])]
                    if ref != expected_ref:
                        faults.append((row["full_name"], ref, expected_ref))
                        continue
                    bucket_entry = self.summary_buckets.get(ref[0], {}).get(ref[1])
                    if bucket_entry != source:
                        faults.append((row["full_name"], bucket_entry, source))
                self.assertEqual(faults, [])

    def test_each_opened_rows_activity_words_each_day_with_its_own_counts_and_their_thousands_parted(self):
        """AndrewGodlewsky/RisingRepos#405, P6 and P12: a row whose file carries its activity is worded by the build,
        each of its 30 days as that UTC day, oldest first, then each count GitHub gave for it in the file's order, with
        its thousands parted by commas; a row with no count of any measure is not worded, and a board on which no row
        was read carries no more of the activity calendar's words than its rows' note. Every board day in site-data/ is
        tried, whatever its rows' counts."""
        for board in self.boards:
            if not board["rows"] or "activity" not in board["rows"][0]:
                continue
            history = self.histories[board["board_day"]]
            first = date.fromisoformat(board["board_day"]) - timedelta(days=30)
            with self.subTest(history_file(board["board_day"])):
                faults = []
                for row, entry in zip(board["rows"], history["rows"], strict=True):
                    read = row["activity"]
                    measures = (
                        [] if read is None else [read[name] for name in ACTIVITY_COUNTS if read[name][0] is not None]
                    )
                    said = entry.get("act_said")
                    if not measures:
                        if said is not None:
                            faults.append((row["full_name"], "worded with no count"))
                        continue
                    for n, words in enumerate(said or [None] * 30):
                        day = first + timedelta(days=n)
                        label = f"{day:%a} {day.day} {day:%b}: "
                        counts = [measure[n] for measure in measures]
                        if words is None or not words.startswith(label):
                            faults.append((row["full_name"], n, words))
                        elif [int(figure.replace(",", "")) for figure in COUNT.findall(words[len(label) :])] != counts:
                            faults.append((row["full_name"], n, words, counts))
                        elif re.search(r"\d{4}", words[len(label) :]):
                            faults.append((row["full_name"], n, words, "thousands not parted"))
                if not any(row.get("activity") for row in board["rows"]):
                    self.assertEqual(sorted(history["activity"]), ["none", "title"])
                self.assertEqual(faults[:5], [])

    def test_each_opened_row_says_its_owner_and_its_contributors_as_its_file_gives_them(self):
        """STANDARDS.md C19 (AndrewGodlewsky/RisingRepos#426): a row whose file says who owns its repository says
        "An organisation" or "One person", and its contributors as the count with its thousands parted, "1 person" or
        that many people (AndrewGodlewsky/RisingRepos#432), or "Not counted" where the file gives no count; a row whose
        file gives a count and no owner says the count alone, and a row whose file gives neither says neither. Every
        board day in site-data/ whose rows carry the fields is tried, whatever its counts."""
        for board in self.boards:
            if not board["rows"] or "contributors" not in board["rows"][0]:
                continue
            history = self.histories[board["board_day"]]
            with self.subTest(history_file(board["board_day"])):
                faults = []
                for row, entry in zip(board["rows"], history["rows"], strict=True):
                    said = told(entry)
                    owned, count = row["owned_by_organisation"], row["contributors"]
                    owner = None if owned is None else "An organisation" if owned else "One person"
                    if owned is None and count is None:
                        contributors = None
                    elif count is None:
                        contributors = "Not counted"
                    else:
                        people = "person" if count == 1 else "people"
                        contributors = f"{count:,} {people}"
                    if (said.get("Owner"), said.get("Contributors")) != (owner, contributors):
                        faults.append((row["full_name"], said.get("Owner"), said.get("Contributors")))
                self.assertEqual(faults[:5], [])

    def test_each_opened_row_says_how_many_of_its_last_commits_ai_agents_signed_as_its_file_gives_them(self):
        """STANDARDS.md C19 (AndrewGodlewsky/RisingRepos#427): a row whose file gives how many of its last commits an
        AI agent signed says so as that many of the commits read, with their thousands parted, and names the agents, in
        the file's order, where any signed; a row whose file gives none says neither. Every board day in site-data/
        whose rows carry the field is tried, whatever its counts."""
        for board in self.boards:
            if not board["rows"] or "agent_signed" not in board["rows"][0]:
                continue
            history = self.histories[board["board_day"]]
            with self.subTest(history_file(board["board_day"])):
                faults = []
                for row, entry in zip(board["rows"], history["rows"], strict=True):
                    said, signed = told(entry), row["agent_signed"]
                    share = agents = None
                    if signed is not None:
                        share = f"{signed['commits_signed']:,} of last {signed['commits_read']:,}"
                        agents = ", ".join(signed["agents"]) or None
                    if (said.get("AI-signed commits"), said.get("Signed by")) != (share, agents):
                        faults.append((row["full_name"], said.get("AI-signed commits"), said.get("Signed by")))
                self.assertEqual(faults[:5], [])

    def test_each_split_boards_more_rows_json_matches_its_continuation_page_rows(self):
        """STANDARDS.md C19 (AndrewGodlewsky/RisingRepos#387): every field in each published board's more-rows.json
        matches the corresponding static row rendered on its continuation page."""
        for path, board in self.more_shows.items():
            day = board["board_day"]
            with self.subTest(day):
                payload = self.more_rows[day]
                html_rows = self.pages[path].rows()
                self.assertEqual(len(payload["rows"]), len(html_rows))
                faults = []
                for filed, item, line in zip(board["rows"][INITIAL_ROWS:], payload["rows"], html_rows, strict=True):
                    row_cells = cells(line)
                    expected = {
                        "r": int(row_cells["rk"].text()),
                        "n": filed["full_name"],
                        "d": self.summaries.get(filed["github_id"], {}).get("headline")
                        or filed.get("description")
                        or "",
                        "l": filed.get("language") or "",
                        "o": int(line.attrs["data-o"]),
                        "s": row_cells["st"].text(),
                    }
                    for key, value in expected.items():
                        if item.get(key) != value:
                            faults.append((filed["full_name"], key, item.get(key), value))
                    is_new = any("new" in mark.classes() for mark in row_cells["re"].all("b"))
                    if bool(item.get("nw")) != is_new:
                        faults.append((filed["full_name"], "nw", item.get("nw"), is_new))
                    if payload["explained"]:
                        if f"{item.get('g')} on the day" != row_cells["gr"].text():
                            faults.append((filed["full_name"], "g", item.get("g"), row_cells["gr"].text()))
                        gr_extra = " ".join(c for c in row_cells["gr"].classes() if c != "gr")
                        if (item.get("gc") or "") != gr_extra:
                            faults.append((filed["full_name"], "gc", item.get("gc"), gr_extra))
                        month = row_cells["mo"]
                        (fill, line) = month.all("path")
                        (said,) = [span.text() for span in month.all("span") if "sr" in span.classes()]
                        (under,) = month.all("p")
                        drawn = {
                            "ml": line.attrs["d"],
                            "mf": fill.attrs["d"],
                            "mt": said,
                            "mg": under.children[0].strip(),
                            "md": under.all("span")[0].text(),
                            "pm": month.attrs.get("data-m"),
                        }
                        for key, value in drawn.items():
                            if item.get(key) != value:
                                faults.append((filed["full_name"], key, item.get(key), value))
                        if payload["box"] != month.all("svg")[0].attrs["viewbox"]:
                            faults.append((filed["full_name"], "box", payload["box"]))
                self.assertEqual(faults, [])


if __name__ == "__main__":
    unittest.main()
