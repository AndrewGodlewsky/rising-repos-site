"""The page's one script: the notice of an old board (AndrewGodlewsky/RisingRepos#56), and the theme.

Every board day's page, the root among them, the list of board days, and the Baseline page carry the notice. It
compares the newest board's publish time with the reader's clock when the page is opened, so it needs no new build:
from 26 hours the page says how old the newest board is, and from 7 days it shows no board and says why. Younger than
26 hours, or with scripts turned off, the page is as it was built.

Each page carries one script, the site's own, in its head (AndrewGodlewsky/RisingRepos#199): the theme on every page,
then the notice on the pages that carry it, then a board's filters, or the Baseline page's readout. These tests lift
that script out of a built page, exactly as the page holds it, and hand it to Node with a clock and a browser of their
choosing (tests/run_page_script.js). Without Node they fail, never skip.
"""

import base64
import hashlib
import json
import re
import shutil
import subprocess
import unittest
from datetime import UTC, datetime, timedelta

from helpers import ROOT, BuildTest, Page, read_json, shipped

from sitebuild import (
    ABOUT_PAGE,
    BASELINE,
    BOARD,
    DAYS,
    FOR_AGENTS,
    HOW_IT_WORKS,
    LANGUAGES,
    NOT_FOUND,
    README_CARD,
    SEARCH,
    TESTERS,
    board_day_page,
    long_date,
)

NODE = shutil.which("node")
RUNNER = ROOT / "tests" / "run_page_script.js"

NEWEST, OLDER = "2026-11-09", "2026-11-08"
"""The example's two board days, newest first."""

PUBLISHED = datetime(2026, 11, 10, 0, 41, 7, tzinfo=UTC)
"""When the example's newest board was published: the moment every page's script measures from."""

CARRIERS = (BOARD, board_day_page(NEWEST), board_day_page(OLDER), DAYS, BASELINE, LANGUAGES)
"""The pages that carry the notice, as the example builds them: the root, the newest and the earlier board day's
pages, the list, the Baseline page, which shows the newest board's chart, and Languages, which gives the newest
board's counts (#310)."""

PARTS = {
    BOARD: ("theme.js", "pilot.js", "old-board.js", "sections.js", "filters.js", "likes.js"),
    board_day_page(NEWEST): ("theme.js", "pilot.js", "old-board.js", "sections.js", "filters.js", "likes.js"),
    board_day_page(OLDER): ("theme.js", "pilot.js", "old-board.js"),
    DAYS: ("theme.js", "pilot.js", "old-board.js", "days.js"),
    BASELINE: ("theme.js", "pilot.js", "old-board.js", "baseline.js"),
    LANGUAGES: ("theme.js", "pilot.js", "old-board.js", "languages.js"),
    HOW_IT_WORKS: ("theme.js", "pilot.js", "how-it-works.js"),
    FOR_AGENTS: ("theme.js", "pilot.js", "for-agents.js"),
    SEARCH: ("theme.js", "pilot.js", "search.js"),
    README_CARD: ("theme.js", "pilot.js", "readme-card.js"),
    TESTERS: ("theme.js", "pilot.js"),
    ABOUT_PAGE: ("theme.js", "pilot.js"),
    NOT_FOUND: ("theme.js", "pilot.js", "not-found.js"),
}
"""The parts of each page's one script, in order, as the example builds them: the theme on every page; the notice
where the page carries it; the position of a section where there is one; a board's filters where it has rows, and
the likes of a tester's browser (#663);
History's choice of count (#721); the Baseline page's readout; Languages' sorts and filter (#652); How it works's
examples (#214); and the not-found page's message for a board day's address that holds no page (#411)."""

NOTICE, TITLE, TEXT = "old-board", "old-board-title", "old-board-text"
"""The ids of the notice and of its two parts: the bold sentence, and the rest."""

TOUCHES = {
    f"document.getElementById({NOTICE})",
    f"document.getElementById({TITLE})",
    f"document.getElementById({TEXT})",
    f"{NOTICE}.getAttribute(data-newest-board-day)",
    f"{NOTICE}.getAttribute(data-newest-published-at)",
    f"{TITLE}.textContent=",
    f"{TEXT}.textContent=",
    f"{NOTICE}.removeAttribute(hidden)",
    "document.documentElement",
    "root.setAttribute(data-withheld)",
}
"""Everything the notice's part may read or write, as tests/run_page_script.js records it: the notice's two
attributes, the text of its two parts, its hidden attribute, and one attribute on the root element. It reads no other
value, so none an owner wrote, and it writes text, never markup."""

THEME_TOUCHES = {
    "document.documentElement",
    "root.setAttribute(data-js)",
    "localStorage.getItem(theme)",
    "root.setAttribute(data-theme)",
    "window.matchMedia",
    "window.matchMedia((prefers-color-scheme: dark))",
    "document.addEventListener(DOMContentLoaded)",
}
"""Everything the script's other parts touch while the page loads: the theme marks the root element as running the
script (data-js), reads the theme kept in this browser and the browser's own colour scheme, applies a kept theme
(data-theme), and waits for the page to be parsed to wire its switch, as a board's filters and the Baseline page's
readout wait too. Nothing else runs before the page is parsed."""

LAYOUT_TOUCHES = {
    "location.search",
    "localStorage.getItem(layout)",
    "root.setAttribute(data-layout)",
    "localStorage.getItem(pilot)",
}
"""What a board with rows also touches while the page loads (#227): it reads the address's query and the layout kept
in this browser, and marks the root element for the cards when either asks for them, before the board is parsed. It
also reads whether this browser signed in to the testers' pilot (#661), which none of these runs did."""

WATCHED = (
    "fetch",
    "XMLHttpRequest",
    "WebSocket",
    "WebTransport",
    "EventSource",
    "RTCPeerConnection",
    "Image",
    "Audio",
    "FontFace",
    "Worker",
    "SharedWorker",
    "caches",
    "navigator",
    "open",
    "navigation",
    "self",
    "top",
    "parent",
    "frames",
)
"""The names that tests/run_page_script.js watches: some of the names by which a script in a browser makes a request,
opens a connection, or leaves for another address, and the names other than `window` by which it reaches the window
that holds them (AndrewGodlewsky/RisingRepos#151). They are a selection of what a script is likely to reach for, and
not every way a browser has to make a request: a worklet's module, which loads an address, is one that is not here.
Image, Audio, FontFace, Worker and SharedWorker each load what their address names, caches.add fetches it, navigator
holds sendBeacon and the service worker, open loads an address in a new window, and navigation.navigate leaves for
one, as a write to the address does. Every run of the harness is given these, and records each read of one as the
name alone. A name that is not here goes unseen by these tests."""

POLICY = (
    "default-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data: 'self'; "
    "manifest-src 'self'; base-uri 'none'; form-action 'none'"
)
"""Every page may load the site's icons and manifest. The hash of its script and the permission to fetch data
depend on the page."""

HOUR, DAY, SECOND = timedelta(hours=1), timedelta(days=1), timedelta(seconds=1)


def script_of(page: Page) -> str:
    """The text of the page's one script element, exactly as the page holds it."""
    (text,) = re.findall(r"<script>(.*?)</script>", page.html, flags=re.DOTALL)
    return text


def by_id(page: Page, name: str):
    (element,) = [element for element in page.all() if element.attrs.get("id") == name]
    return element


def stand_ins(page: Page, names=(NOTICE, TITLE, TEXT)) -> dict:
    """The elements the script may look up, as the built page has them, each by its id: its attributes and its text."""
    return {
        name: {
            "attributes": {key: value or "" for key, value in by_id(page, name).attrs.items()},
            "text": by_id(page, name).text(),
        }
        for name in names
    }


def loaded(page: Page) -> dict:
    """The root element's attributes once the script has run on a fresh page: the page's own, and the mark the theme
    sets so that the stylesheet shows the controls that need the script."""
    return {**page.one("html").attrs, "data-js": ""}


def run(page: Page, *moments: datetime, **browser) -> list[dict]:
    """Run the page's script under Node once for each of `moments`, with the clock at that moment, and return what each
    run did. `browser` is the rest of each run, as tests/run_page_script.js reads it."""
    return run_with(page, [(moment, None) for moment in moments], **browser)


def run_with(
    page: Page, cases: list[tuple[datetime, dict | None]], names=(NOTICE, TITLE, TEXT), **browser
) -> list[dict]:
    """Run the page's script under Node once for each case: the clock's moment, and attributes that replace the
    notice's, as a page that held others would have them, or None to keep the page's own."""
    root = {"attributes": {key: value or "" for key, value in page.one("html").attrs.items()}}
    runs = []
    for moment, notice in cases:
        elements = stand_ins(page, names)
        if notice is not None:
            elements[NOTICE]["attributes"] = notice
        runs.append({"now": round(moment.timestamp() * 1000), "elements": elements, "root": root, **browser})
    return under_node(script_of(page), runs)


def under_node(script: str, runs: list[dict]) -> list[dict]:
    """Run `script` under Node once for each of `runs`, as tests/run_page_script.js reads them, with a read of each
    name in `WATCHED` recorded, and return what each run did."""
    if NODE is None:
        raise AssertionError("Node is needed to run the page's script, and none is on the PATH.")
    result = subprocess.run(
        [NODE, str(RUNNER)],
        input=json.dumps({"script": script, "watched": WATCHED, "runs": runs}),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    if result.returncode != 0:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


def stale(age: str) -> dict:
    return {
        TITLE: f"The newest board is {age} old.",
        TEXT: "It is the board for 9 November 2026. A board is due every day, and none has come out since.",
    }


def withheld(age: str) -> dict:
    return {
        TITLE: f"No board is shown: the newest is {age} old.",
        TEXT: "It is the board for 9 November 2026. When a week passes with no new board, the site stops showing its "
        "boards, so that an old ranking is not taken for a current one.",
    }


def assert_one_script_of_the_sites_own_parts(test: unittest.TestCase, page: Page, parts: tuple[str, ...]) -> None:
    """The page carries one script, written in it, whose text is `parts`, each a part of the site's own script as the
    build writes it, in that order, and nothing more. `ThePolicy` holds this of the example's pages, and
    tests/test_published_boards.py of every page built from site-data/, as it holds the two checks below."""
    test.assertEqual(len(page.all("script")), 1)
    test.assertEqual(page.one("script").attrs, {})  # inline, so it requests nothing
    expected = "".join(shipped(part) for part in parts)
    test.assertEqual(script_of(page), expected)


def assert_script_allowed(test: unittest.TestCase, page: Page) -> None:
    """The policy's `script-src` names one source: the SHA-256 of the exact text of the page's one script."""
    digest = base64.b64encode(hashlib.sha256(script_of(page).encode("utf-8")).digest()).decode("ascii")
    test.assertEqual(page.directives()["script-src"], [f"'sha256-{digest}'"])


def may_fetch(parts: tuple[str, ...]) -> bool:
    """Only a board with rows, Search and the README card builder may fetch from the site (#242, #333)."""
    return not {"filters.js", "search.js", "readme-card.js"}.isdisjoint(parts)


def assert_policy_is_otherwise_as_it_was(test: unittest.TestCase, page: Page, *, fetches: bool) -> None:
    """The page's policy is `POLICY` but for the directive that lets its script run and, only where `fetches` says
    the page may fetch from the site's own address, the one that lets it. Any other page has no `connect-src` at all,
    whatever address one would name (#193)."""
    policy = page.policy()
    test.assertEqual(page.directives().get("connect-src"), ["'self'"] if fetches else None)
    test.assertEqual(re.sub(r" (script|connect)-src [^;]*;", "", policy), POLICY)
    test.assertTrue(policy.startswith("default-src 'none'; script-src 'sha256-"), policy)


class TheNotice(BuildTest):
    def setUp(self):
        super().setUp()
        self.pages = self.build_pages()

    def assertAsBuilt(self, page: Page, outcomes: list[dict]):
        """Each run left the page as it was built: the notice hidden and empty, and the root as it was, but for the
        theme's mark."""
        for outcome in outcomes:
            self.assertIsNone(outcome["error"])
            self.assertEqual(outcome["elements"], stand_ins(page))
            self.assertEqual(outcome["root"], loaded(page))
            self.assertLessEqual(set(outcome["operations"]), TOUCHES | THEME_TOUCHES | LAYOUT_TOUCHES)

    def assertNotice(self, outcome: dict, words: dict, *, hides_boards: bool):
        self.assertIsNone(outcome["error"])
        self.assertLessEqual(set(outcome["operations"]), TOUCHES | THEME_TOUCHES | LAYOUT_TOUCHES)
        elements = outcome["elements"]
        self.assertNotIn("hidden", elements[NOTICE]["attributes"])
        self.assertEqual({name: elements[name]["text"] for name in (TITLE, TEXT)}, words)
        self.assertEqual("data-withheld" in outcome["root"], hides_boards)

    def test_each_page_with_a_board_or_the_list_carries_the_newest_boards_day_and_publish_time_for_the_script(self):
        """An earlier board day's page, the list, and the Baseline page measure from the newest board too. The build
        writes the day as it writes every other date on the page, and the script puts it in the notice unchanged."""
        for path in CARRIERS:
            with self.subTest(path):
                notice = by_id(self.pages[path], NOTICE)
                self.assertEqual(notice.attrs["data-newest-board-day"], long_date(NEWEST))
                self.assertEqual(notice.attrs["data-newest-published-at"], "2026-11-10T00:41:07Z")
                self.assertIn("hidden", notice.attrs)
                self.assertEqual(notice.text(), "")

    def test_a_board_younger_than_26_hours_leaves_the_page_as_it_was_built(self):
        for path in CARRIERS:
            with self.subTest(path):
                page = self.pages[path]
                self.assertAsBuilt(page, run(page, PUBLISHED, PUBLISHED + HOUR, PUBLISHED + 26 * HOUR - SECOND))

    def test_a_clock_set_behind_the_publish_time_leaves_the_page_as_it_was_built(self):
        for path in CARRIERS:
            with self.subTest(path):
                page = self.pages[path]
                self.assertAsBuilt(page, run(page, PUBLISHED - SECOND, PUBLISHED - DAY, PUBLISHED - 400 * DAY))

    def test_from_26_hours_the_page_says_how_old_the_newest_board_is_in_hours_and_then_in_days(self):
        """26 hours exactly is old, as it is for the stale check. The age is in hours while it is under two days."""
        cases = {
            26 * HOUR: "26 hours",
            48 * HOUR - SECOND: "47 hours",
            48 * HOUR: "2 days",
            3 * DAY + 5 * HOUR: "3 days",
            7 * DAY - SECOND: "6 days",
        }
        for path in CARRIERS:
            page = self.pages[path]
            outcomes = run(page, *(PUBLISHED + age for age in cases))
            for outcome, words in zip(outcomes, cases.values(), strict=True):
                with self.subTest(path, age=words):
                    self.assertNotice(outcome, stale(words), hides_boards=False)

    def test_from_7_days_the_page_shows_no_board_and_says_why(self):
        cases = {7 * DAY: "7 days", 10 * DAY: "10 days", 400 * DAY: "400 days"}
        for path in CARRIERS:
            page = self.pages[path]
            outcomes = run(page, *(PUBLISHED + age for age in cases))
            for outcome, words in zip(outcomes, cases.values(), strict=True):
                with self.subTest(path, age=words):
                    self.assertNotice(outcome, withheld(words), hides_boards=True)

    def test_a_malformed_or_impossible_publish_time_changes_nothing(self):
        """The last value is a moment that Date.parse reads and that reads back as the same text, in a shape the page
        never writes: a year of six digits, and no seconds."""
        built = {key: value or "" for key, value in by_id(self.pages[BOARD], NOTICE).attrs.items()}
        name = "data-newest-published-at"
        unreadable = [
            "",
            "Z",
            "not a time",
            "2026-11-10 00:41:07Z",
            "2026-11-10T00:41:07+00:00",
            "2026-11-10T00:41:07.000Z",
            "2026-11-10T00:41Z",
            "2026-13-10T00:41:07Z",
            "2026-02-30T00:41:07Z",
            "2026-11-10T24:00:00Z",
            "-000001-01-01T00:00Z",
        ]
        notices = []  # each value in place of the page's own, and the attribute left out (None)
        for value in [*unreadable, None]:
            attributes = {key: text for key, text in built.items() if key != name}
            if value is not None:
                attributes[name] = value
            notices.append((value, attributes))
        for path in CARRIERS:
            page = self.pages[path]
            outcomes = run_with(page, [(PUBLISHED + 30 * DAY, attributes) for _, attributes in notices])
            for (value, attributes), outcome in zip(notices, outcomes, strict=True):
                with self.subTest(path, value=value):
                    self.assertIsNone(outcome["error"])
                    self.assertEqual(outcome["elements"][NOTICE]["attributes"], attributes)
                    self.assertEqual([outcome["elements"][part]["text"] for part in (TITLE, TEXT)], ["", ""])
                    self.assertEqual(outcome["root"], loaded(page))
                    self.assertLessEqual(set(outcome["operations"]), TOUCHES | THEME_TOUCHES | LAYOUT_TOUCHES)

    def test_the_notice_is_filled_the_moment_the_parser_reaches_it_when_the_script_runs_before_it(self):
        """The script runs in the head, before the notice is parsed. It watches the document, and fills and shows the
        notice once the parser has inserted it, as it does when the notice is already there, then stops watching."""
        watching = ["new MutationObserver", "MutationObserver.observe", "MutationObserver.disconnect"]
        for path in CARRIERS:
            page = self.pages[path]
            for age, words, hides in ((30 * HOUR, stale("30 hours"), False), (10 * DAY, withheld("10 days"), True)):
                with self.subTest(path, age=age):
                    (late,) = run(page, PUBLISHED + age, late=True)
                    (at_once,) = run(page, PUBLISHED + age)
                    self.assertEqual([op for op in late["operations"] if "MutationObserver" in op], watching)
                    late["operations"] = [op for op in late["operations"] if op not in watching]
                    self.assertNotice(late, words, hides_boards=hides)
                    self.assertEqual((late["elements"], late["root"]), (at_once["elements"], at_once["root"]))
            with self.subTest(path, age="fresh"):
                (late,) = run(page, PUBLISHED + HOUR, late=True)
                self.assertIsNone(late["error"])
                self.assertEqual(late["elements"], stand_ins(page))
                self.assertEqual([op for op in late["operations"] if "MutationObserver" in op], watching)

    def test_the_script_reads_only_what_it_needs_and_writes_only_the_notices_text_and_the_roots_attributes(self):
        """It inserts no value an owner wrote, reads none of the names in `WATCHED` as the page loads, and keeps
        nothing but the reader's theme and, on a board with rows, the board's layout (#227). The context it runs in
        records each read of one of those names, even one made only by `typeof` (`TheContext`,
        AndrewGodlewsky/RisingRepos#151), as it records each property of the document, of window, and of the address
        that the script reads, and none of those names is among what the script may touch. `WATCHED` is a selection,
        so a name that the context neither holds nor lists goes unseen."""
        self.assertTrue(set(WATCHED).isdisjoint(TOUCHES | THEME_TOUCHES | LAYOUT_TOUCHES))
        page = self.pages[BOARD]
        outcomes = run(page, PUBLISHED, PUBLISHED + 30 * HOUR, PUBLISHED + 10 * DAY)
        for outcome in outcomes:
            self.assertIsNone(outcome["error"])
            self.assertLessEqual(set(outcome["operations"]), TOUCHES | THEME_TOUCHES | LAYOUT_TOUCHES)
        self.assertEqual(
            sorted(set(outcomes[-1]["operations"])),
            sorted(
                (TOUCHES | THEME_TOUCHES | LAYOUT_TOUCHES)
                - {"root.setAttribute(data-theme)", "root.setAttribute(data-layout)"}
            ),
            "a run from 7 days should touch each thing the script may touch as the page loads, with no theme or"
            " layout kept",
        )
        for path in CARRIERS:
            with self.subTest(path):
                text = script_of(self.pages[path])
                self.assertNotRegex(text, r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|cookie|eval\(")
                # The board a tester comes back to after signing in is the one thing kept for a tab (docs/adr/0014).
                kept = re.findall(r"sessionStorage\.\w+\(\s*([^,)]*)", text)
                self.assertEqual(kept, ['"pilot-return"'] if "likes.js" in PARTS[path] else [])
                # It keeps the reader's theme, and on a board with rows the board's layout, and reads on every page
                # whether the browser is a tester's: every call to localStorage names one of those keys and no other.
                keys = re.findall(r"localStorage\.\w+\(\s*([^,)]*)", text)
                self.assertEqual(keys.count('"theme"'), 3)
                self.assertLessEqual(
                    set(keys) - {'"theme"', '"pilot"'}, {'"layout"'} if "filters.js" in PARTS[path] else set()
                )

    def test_a_board_requests_only_its_rows_history_summaries_badges_and_earlier_boards_from_its_own_site(self):
        """A board with rows may fetch only same-origin files: its tail rows (more-rows.json) on interaction, its
        board day's history.json, its bucketed summary chunk (/summaries/<hex>.json) on hover or open, the selected
        README card (/api/badge/) once a row opens (#536), and /api/repo/
        when a reader expands earlier boards (#242, AndrewGodlewsky/RisingRepos#387). In a tester's browser alone
        it also asks the pilot for that tester's likes (#663). Search and the README card
        builder may fetch from the site's own address too (#333)."""
        page = self.pages[BOARD]
        self.assertEqual(
            re.findall(r"\bfetch\(([^,]*),", script_of(page)),
            [
                'table.getAttribute("data-more")',
                'table.getAttribute("data-history")',
                '"/summaries/" + bucket + ".json"',
                "path",
                '"/api/repo/" + row.name + "?format=json"',
                '"/pilot/api/likes" + query',
            ],
        )
        self.assertIn('var path = "/api/badge/" + repo + "?style=" + style + "&rank=" + rank;', script_of(page))
        self.assertIn('fetch(path, { mode: "same-origin" })', script_of(page))
        (table,) = page.all("table")
        self.assertEqual(table.attrs["data-history"], f"/days/{NEWEST}/history.json")
        for path, page in self.pages.items():
            with self.subTest(path):
                self.assertEqual("fetch(" in script_of(page), may_fetch(PARTS[path]))


class TheTheme(BuildTest):
    """The theme follows the browser's own setting until the reader presses the switch. A choice is kept in this
    browser alone, and is set before the page is first drawn, so the page never flashes the other theme. A press back to
    the browser's own setting clears the kept choice. Without the script the switch is hidden and the page follows the
    browser by the stylesheet alone."""

    def setUp(self):
        super().setUp()
        self.pages = self.build_pages()

    def opened(self, path: str, **browser) -> dict:
        page = self.pages[path]
        (outcome,) = run_with(page, [(PUBLISHED, None)], names=(NOTICE, TITLE, TEXT, "theme"), **browser)
        self.assertIsNone(outcome["error"])
        return outcome

    def test_a_kept_choice_is_set_on_the_root_before_the_page_is_parsed_and_nothing_else_is(self):
        for stored, theme in (("dark", "dark"), ("light", "light"), (None, None), ("blue", None), ("", None)):
            with self.subTest(stored):
                (outcome,) = run(self.pages[BOARD], PUBLISHED, stored=stored, late=True)
                self.assertIsNone(outcome["error"])
                self.assertEqual(outcome["root"].get("data-theme"), theme)
                self.assertEqual(outcome["root"]["data-js"], "")

    def test_the_switch_says_whether_the_page_is_dark_and_a_press_keeps_the_other_theme(self):
        for dark in (False, True):
            with self.subTest(dark=dark):
                shown = self.opened(BOARD, dark=dark, ready=True)
                self.assertEqual(shown["elements"]["theme"]["attributes"]["aria-pressed"], "true" if dark else "false")
                pressed = self.opened(BOARD, dark=dark, ready=True, clicks=["theme"])
                self.assertEqual(pressed["stored"], "light" if dark else "dark")
                self.assertEqual(pressed["root"]["data-theme"], "light" if dark else "dark")
                self.assertEqual(
                    pressed["elements"]["theme"]["attributes"]["aria-pressed"], "false" if dark else "true"
                )

    def test_a_press_back_to_the_browsers_own_setting_clears_the_kept_choice(self):
        for dark in (False, True):
            with self.subTest(dark=dark):
                back = self.opened(BOARD, dark=dark, ready=True, clicks=["theme", "theme"])
                self.assertIsNone(back["stored"])
                self.assertNotIn("data-theme", back["root"])
                self.assertEqual(back["elements"]["theme"]["attributes"]["aria-pressed"], "true" if dark else "false")

    def test_every_page_carries_the_switch_for_the_script_to_show_and_the_stylesheet_hides_it_without_the_script(self):
        for path, page in self.pages.items():
            with self.subTest(path):
                button = by_id(page, "theme")
                self.assertEqual((button.tag, button.attrs["aria-pressed"]), ("button", "false"))
                self.assertIn("js-only", button.classes())
                self.assertEqual(button.text(), "Dark theme")
                self.assertIn(":root:not([data-js]) .js-only { display: none !important; }", page.one("style").text())


class ThePolicy(BuildTest):
    """The Content-Security-Policy lets the page's one script run by the hash of its text, and nothing else in it
    changes."""

    def setUp(self):
        super().setUp()
        self.pages = self.build_pages()

    def test_each_page_carries_one_script_the_sites_own_parts_that_it_uses_and_no_other(self):
        """AndrewGodlewsky/RisingRepos#199 made the theme, the notice, and a board's filters one script a page, each
        page carrying only the parts it uses, in the order site.js includes them."""
        self.assertEqual(set(PARTS), set(self.pages))
        for path, parts in PARTS.items():
            with self.subTest(path):
                assert_one_script_of_the_sites_own_parts(self, self.pages[path], parts)

    def test_the_policy_lets_the_script_run_by_the_hash_of_its_exact_text(self):
        for path, page in self.pages.items():
            with self.subTest(path):
                assert_script_allowed(self, page)

    def test_each_page_allows_local_icons_and_only_pages_that_use_data_may_fetch_it(self):
        for path, page in self.pages.items():
            with self.subTest(path):
                assert_policy_is_otherwise_as_it_was(self, page, fetches=may_fetch(PARTS[path]))

    def test_the_not_found_page_and_how_it_works_carry_no_notice(self):
        """The notice hides what an old board's page holds, and none of these pages holds a board. How it works carries
        its examples besides the theme (#214), Search carries its search client (#242), the not-found page its message
        for a board day's address that holds no page (#411), and the page for agents the theme alone."""
        for path in (NOT_FOUND, HOW_IT_WORKS, FOR_AGENTS, ABOUT_PAGE, SEARCH, README_CARD):
            with self.subTest(path):
                page = self.pages[path]
                self.assertEqual(PARTS[path][0], "theme.js")
                self.assertEqual([element for element in page.all() if element.attrs.get("id") == NOTICE], [])
                self.assertNotIn("old-board", script_of(page))

    def test_a_script_changed_without_its_hash_in_the_policy_fails_the_check(self):
        """The build computes the hash, so a change to the script's text alone keeps them in step. A change that put
        the old hash in the policy, such as text added around the script in a template, would leave the browser to
        refuse the script, and the check above fails on it."""
        page = self.pages[BOARD]
        changed = Page(page.html.replace("<script>", "<script> ", 1))
        self.assertNotEqual(script_of(changed), script_of(page))
        self.assertEqual(changed.policy(), page.policy())
        with self.assertRaises(AssertionError):
            assert_script_allowed(self, changed)


class WithoutScripts(BuildTest):
    """With scripts turned off a page is the fresh page: its board, or the list, and its publish time in plain text."""

    def setUp(self):
        super().setUp()
        self.pages = self.build_pages()

    def test_with_scripts_off_a_boards_page_holds_its_rows_and_its_publish_time_and_no_notice(self):
        for path, day in ((BOARD, NEWEST), (board_day_page(NEWEST), NEWEST), (board_day_page(OLDER), OLDER)):
            with self.subTest(path):
                page, board = self.pages[path], read_json(self.board_file(day))
                self.assertEqual(len(page.rows()), len(board["rows"]))
                (published,) = [time for time in page.all("time") if time.attrs["datetime"] == board["published_at"]]
                self.assertIn(f"Published {published.text()}.", page.body_text())
                self.assertNoNotice(page)

    def test_with_scripts_off_a_boards_page_shows_no_clear_search_and_filters_button(self):
        """Without the script no view is ever narrowed, so the line that says nothing matches, and the button that
        clears the view, are hidden in the markup, as every control of the filter is (#33)."""

        def unseen(element) -> bool:
            while element is not None:
                if "hidden" in element.attrs or "js-only" in element.classes():
                    return True
                element = element.parent
            return False

        for path in (BOARD, board_day_page(NEWEST), board_day_page(OLDER)):
            with self.subTest(path):
                page = self.pages[path]
                shown = [button.text() for button in page.all("button") if not unseen(button)]
                self.assertEqual(shown, [])

    def test_with_scripts_off_the_list_holds_every_board_day_and_no_notice(self):
        page = self.pages[DAYS]
        days = [entry["board_day"] for entry in read_json(self.index)["board_days"]]
        self.assertEqual(
            sorted(
                link.attrs["href"] for link in page.one("main").all("a") if link.attrs["href"].startswith("/days/2")
            ),
            sorted(f"/days/{day}/" for day in days),
        )
        self.assertNoNotice(page)

    def assertNoNotice(self, page: Page):
        """The notice is hidden and holds no words, so no word of it is on a fresh page."""
        notice = by_id(page, NOTICE)
        self.assertIn("hidden", notice.attrs)
        self.assertEqual(notice.text(), "")
        for words in ("The newest board is", "No board is shown", "none has come out since"):
            self.assertNotIn(words, page.body_text())

    def test_from_7_days_the_stylesheet_hides_the_main_content_which_holds_the_board_or_the_list(self):
        """What is in <main> is hidden, and <main> stays, so the page keeps its main landmark: Lighthouse's
        accessibility check fails a page with none."""
        for path in CARRIERS:
            with self.subTest(path):
                page = self.pages[path]
                style = page.one("style").text()
                self.assertIn(":root[data-withheld] main > * { display: none; }", style)
                self.assertNotRegex(style, r"data-withheld\] main\s*\{")
                main = page.one("main")
                inside = set(main.all())
                # The list's days, a board's rows, the Baseline page's chart, or, for the example's earlier board,
                # which has none, its message.
                held = (
                    [link for link in main.all("a") if link.attrs["href"].startswith("/days/2")]
                    if path == DAYS
                    else page.all("figure")
                    if path == BASELINE
                    else page.rows() or [element for element in main.all("div") if "message" in element.classes()]
                )
                self.assertTrue(held)
                self.assertLessEqual(set(held), inside, "the board's rows, or the list, should be in <main>")
                self.assertNotIn(by_id(page, NOTICE), inside)

    def test_the_script_is_in_the_head_and_the_notice_before_everything_it_could_move(self):
        """The script runs in the head, before the notice is parsed, and fills the notice as the parser inserts it
        (above). The notice comes right after the site's bar, before the date, the strip, and the main content, so
        everything the notice could push down is parsed after it is filled, and nothing on the screen moves when it
        is shown."""
        for path in CARRIERS:
            with self.subTest(path):
                page = self.pages[path]
                head, body = page.html.split("<body>", 1)
                self.assertIn("<script>", head)
                self.assertNotIn("<script", body)
                order = page.all()
                notice, site = by_id(page, NOTICE), page.one("header")
                self.assertEqual(site.classes(), ["site"])
                after_site = order[order.index(site) + len(site.all()) + 1 :]  # what follows the bar and all it holds
                self.assertIs(
                    [element for element in after_site if element.tag in ("p", "nav", "main", "h1")][0], notice
                )
                (strip,) = [element for element in page.all() if "strip" in element.classes()]
                for later in (page.one("h1"), strip, page.one("main")):
                    self.assertLess(order.index(notice), order.index(later))


class TheView(BuildTest):
    """A board's layout, the list or the cards (#227). The list is the board as it was. A reader who presses Cards
    keeps that choice in the address, as `view=cards`, and in this browser, under "layout", and the script marks the
    root element for the cards before the board is parsed, so that the first frame drawn is the cards and never the
    list. Only `cards` is read as the cards: any other value, in the address or kept, is the list."""

    def setUp(self):
        super().setUp()
        self.page = self.build_pages()[BOARD]

    def laid(self, search: str = "", kept: str | None = None) -> dict:
        """What the root's script did on the board, run before the page is parsed, with `search` as the address's
        query and `kept` as the layout this browser keeps."""
        (outcome,) = run(self.page, PUBLISHED, search=search, layout=kept, late=True)
        self.assertIsNone(outcome["error"])
        return outcome

    def test_cards_kept_or_in_the_address_are_set_on_the_root_before_the_board_is_parsed(self):
        for search, kept in (("", "cards"), ("?view=cards", None), ("?show=new&view=cards&sort=gained", None)):
            with self.subTest(search=search, kept=kept):
                self.assertEqual(self.laid(search, kept)["root"].get("data-layout"), "cards")

    def test_view_cards_in_the_address_wins_and_any_other_value_in_the_address_or_the_browser_gives_the_list(self):
        cases = (
            ("?view=cards", "list", "cards"),
            ("?view=cards", "", "cards"),
            ("?view=cards", "Cards", "cards"),
            ("?view=list", None, None),
            ("?view=Cards", None, None),
            ("?view=", None, None),
            ("?view=cards%20", None, None),
            ("", "list", None),
            ("", "Cards", None),
            ("", "", None),
            ("", None, None),
        )
        for search, kept, layout in cases:
            with self.subTest(search=search, kept=kept):
                self.assertEqual(self.laid(search, kept)["root"].get("data-layout"), layout)

    def test_the_script_keeps_cards_under_a_key_of_its_own_and_nothing_but_that_and_the_theme(self):
        text = script_of(self.page)
        calls = re.findall(r"localStorage\.(\w+)\(\s*([^,)]*)", text)
        self.assertEqual({key for _, key in calls}, {'"theme"', '"layout"', '"pilot"'})
        # The board only reads and removes the mark of a tester's browser: signing in is what sets it (#661).
        self.assertEqual({method for method, key in calls if key == '"pilot"'}, {"getItem", "removeItem"})
        layout = sorted({method for method, key in calls if key == '"layout"'})
        self.assertEqual(layout, ["getItem", "removeItem", "setItem"])
        # The one word it keeps under "layout" is the cards': the list is kept as nothing.
        self.assertEqual(re.findall(r'localStorage\.setItem\(\s*"layout",\s*([^)]*)\)', text), ['"cards"'])
        for search, kept in (("", None), ("", "cards"), ("?view=cards", None)):
            with self.subTest(search=search, kept=kept):
                outcome = self.laid(search, kept)
                touched = {op for op in outcome["operations"] if op.startswith("localStorage.")}
                self.assertLessEqual(touched, {f"localStorage.getItem({key})" for key in ("theme", "layout", "pilot")})
                self.assertEqual(outcome["kept"], kept, "loading the page should keep nothing new")


class TheContext(unittest.TestCase):
    """What tests/run_page_script.js shows of a script that reaches for a way to make a request, which the tests of
    what the script touches rely on (AndrewGodlewsky/RisingRepos#151)."""

    def test_a_script_that_reaches_for_a_way_to_make_a_request_is_recorded_even_when_it_checks_for_it_first(self):
        """In a browser that offers a name in `WATCHED`, a script that tests for it with `typeof` goes on to use it.
        The context gives nothing for any of them, so the script's test finds nothing and nothing throws, and only the
        record shows that the script reached for it."""
        probe = "".join(f'if (typeof {name} !== "undefined") {name}("https://example.invalid/");\n' for name in WATCHED)
        (outcome,) = under_node(probe, [{"now": 0, "elements": {}, "root": {"attributes": {}}}])
        self.assertIsNone(outcome["error"])
        self.assertEqual(outcome["operations"], list(WATCHED))


if __name__ == "__main__":
    unittest.main()
