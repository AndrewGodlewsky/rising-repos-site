"""Languages: how many repositories of each language were on each board of the last 30 days (#310).

The board's Language filter shows one board's rows of a language, and no page said whether a language was having a
moment. These build boards of their own, a board a day with the languages each test needs, and read the page the build
writes at /languages/: its rows, the change each gives from the board a week before, and each language's line.
"""

import re
import shutil
from datetime import date, datetime, timedelta

from helpers import EXAMPLE, ROOT, BuildTest, read_json, write_json

from sitebuild import DAYS, LANGUAGES, MINUS, address
from sitework.layout import chrome, published, served

NEWEST = "2026-11-30"
"""The newest board day of the boards these tests write."""

HELD = {
    "state": "held",
    "holds": [{"least_stars": 1000, "most_stars": 2999}],
    "missed_stars": [{"least_stars": 2006, "most_stars": 2051}],
}
"""What a board's file says when it holds a star band back, as the example's newest board says it."""

EMPTY = {"state": "empty", "rows": []}
"""What a board's file says when no repository rose."""


def before(days: int, newest: str = NEWEST) -> str:
    """The board day `days` days before `newest`."""
    return (date.fromisoformat(newest) - timedelta(days=days)).isoformat()


class LanguagesTest(BuildTest):
    def write_boards(self, boards: dict[str, list[str | None] | dict]) -> None:
        """Write one board for each board day of `boards`, in place of the example's, each made from the example's
        newest board, ranked from 1 and published the day after it. A board's value is the language of each of its
        rows, in order, or what its file says beyond them, such as `HELD` with `rows` among them."""
        template = read_json(EXAMPLE / "boards" / "days" / "2026-11-09" / "daily.json")
        row = next(row for row in template["rows"] if row.get("language"))
        shutil.rmtree(self.data / "boards" / "days")
        entries = []
        github_id = 1
        for day, said in sorted(boards.items(), reverse=True):
            said = {"rows": said} if isinstance(said, list) else said
            rows = []
            for rank, language in enumerate(said.get("rows", []), 1):
                rows.append({**row, "rank": rank, "github_id": github_id, "full_name": f"example/r{github_id}"})
                rows[-1]["language"] = language
                github_id += 1
            following = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
            board = {
                **template,
                "state": "rows",
                "holds": [],
                "missed_stars": [],
                **said,
                "board_day": day,
                "rows": rows,
                "daily_job_started_at": f"{following}T00:28:44Z",
                "published_at": f"{following}T00:41:07Z",
            }
            write_json(self.board_file(day), board)
            entries.append({"board_day": day, "row_count": len(rows)})
        write_json(self.index, {**read_json(self.index), "board_days": entries})

    def languages(self):
        """The built Languages page."""
        return self.build_pages()[LANGUAGES]

    def table(self, page):
        """The table of the languages: the first in the page's main part."""
        return page.one("main").all("table")[0]

    def lines(self, page) -> list[dict[str, str]]:
        """Each row of the table, in order, as what each column gives, by its heading, with the line's drawing under
        "Last 30 days" and the language under "Language"."""
        table = self.table(page)
        headings = [th.text() for th in table.all("thead")[0].all("th")]
        found = []
        for tr in table.all("tbody")[0].all("tr"):
            cells = [cell for cell in tr.children if not isinstance(cell, str) and cell.tag in ("th", "td")]
            found.append(dict(zip(headings, cells, strict=True)))
        return found

    def shown(self, page) -> list[tuple[str, str]]:
        """Each row's language and its count on the newest board, in order, without the share under the count."""
        return [(named(line["Language"]), counted(line["Newest board"])) for line in self.lines(page)]

    def note(self, page) -> str:
        """What the page says round its table, in its opening and its notes."""
        return " ".join(
            element.text()
            for element in page.one("main").all()
            if element.tag == "p" and ({"lede", "note"} & set(element.classes()))
        )


def seen(element) -> str:
    """What a reader sees of an element: its text without what is there for a screen reader alone."""
    parts = []
    for child in element.children:
        if isinstance(child, str):
            parts.append(child)
        elif "sr" not in child.classes():
            parts.append(seen(child))
    return " ".join("".join(parts).split())


def counted(cell) -> str:
    """The count a cell of "Newest board" gives: its own text, without the share that stands under it (#442)."""
    return " ".join("".join(child for child in cell.children if isinstance(child, str)).split())


def board(rows: int, **languages: int) -> list[str | None]:
    """A board's rows, by their language: as many of each language as `languages` gives, and then rows with no
    language that GitHub named, to `rows` in all."""
    listed = [language for language, count in languages.items() for _ in range(count)]
    return listed + [None] * (rows - len(listed))


def named(cell) -> str:
    """The language a row's header names: its text, without the leader that a phone shows under it (#375) and the
    place of a language past the tenth beside it (#652)."""
    parts = [
        child if isinstance(child, str) else child.text()
        for child in cell.children
        if isinstance(child, str) or not (child.tag == "p" or "place" in child.classes())
    ]
    return " ".join("".join(parts).split())


def week(newest: list[str | None], week_before: list[str | None] | dict) -> dict:
    """Boards for a test of the change in a week: the newest and the board 7 days before it."""
    return {NEWEST: newest, before(7): week_before}


class TheWayThere(LanguagesTest):
    def test_history_links_to_languages_from_its_opening(self):
        history = self.build_pages()[DAYS]
        (head,) = [element for element in history.one("main").all("div") if "head" in element.classes()]
        self.assertIn(address(LANGUAGES), [a.attrs.get("href") for a in head.all("a")])


class TheLanguages(LanguagesTest):
    def test_it_names_its_30_days_and_says_a_language_is_as_github_named_it_that_board_day(self):
        """The 30 days end on the newest board day, 30 November, and so begin on 1 November. A board from before them
        is not counted: Java, on 31 October alone, is not listed."""
        self.write_boards({NEWEST: ["Rust"], "2026-11-01": ["Rust"], "2026-10-31": ["Java"]})
        page = self.languages()
        self.assertEqual(page.one("h1").text(), "Languages")
        self.assertIn("of the last 30 days, from 1 November 2026 to 30 November 2026", self.note(page))
        self.assertIn("as GitHub named each repository's language on its board day", self.note(page))
        self.assertEqual([language for language, _ in self.shown(page)], ["Rust"])

    def test_it_lists_every_language_of_the_30_days_most_first_with_the_newest_count(self):
        """Over the boards of the 30 days, twelve languages: A has 6, B 5, C to J 4 each, and K and L 1 each. C to J
        tie, and go by name; K and L are the eleventh and the twelfth, and are listed too (#652). B has 0 on the newest
        board and is still listed, with its 0, as is the held board's G, which the held board counts."""
        newest = ["A", "A", "C", "D", "E", "F", "H", "I", "J", "K", "L"]
        older = ["A", "A", "A", "B", "B", "B", "B", "B", "C", "C", "C", "D", "D", "D", "E", "E", "E", "F", "F", "F"]
        held = {**HELD, "rows": ["A", "G", "G", "G", "G", "H", "H", "H", "I", "I", "I", "J", "J", "J"]}
        self.write_boards({NEWEST: newest, before(1): older, before(2): held})
        page = self.languages()
        self.assertEqual(
            self.shown(page),
            [
                ("A", "2"),
                ("B", "0"),
                ("C", "1"),
                ("D", "1"),
                ("E", "1"),
                ("F", "1"),
                ("G", "0"),
                ("H", "1"),
                ("I", "1"),
                ("J", "1"),
                ("K", "1"),
                ("L", "1"),
            ],
        )
        self.assertEqual(page.one("main").all("h2")[0].text(), "The 12 languages on these boards")

    def test_a_language_past_the_tenth_gives_its_place_and_those_level_share_one(self):
        """#652: A to J have 5 to 14 repositories, L and K 3 each, and M 1, so L and K are both the 11th, and M, with
        twelve languages over it, the 13th."""
        many = [language for count, language in enumerate("JIHGFEDCBA", 5) for _ in range(count)]
        self.write_boards({NEWEST: [*many, "L", "L", "L", "K", "K", "K", "M"]})
        cells = [line["Language"] for line in self.lines(self.languages())]
        self.assertEqual(
            [[place.text() for place in cell.all("span") if "place" in place.classes()] for cell in cells],
            [[]] * 10 + [[f"{place} by repositories on these boards"] for place in ("11th", "11th", "13th")],
        )

    def test_a_repository_with_no_language_is_no_line_and_the_page_says_how_many_the_newest_had(self):
        self.write_boards({NEWEST: ["Go", None, None, None], before(1): [None, "Go"]})
        page = self.languages()
        self.assertEqual(self.shown(page), [("Go", "1")])
        self.assertIn(
            "3 repositories on the newest board had no language that GitHub named, and are left out.", self.note(page)
        )


LED = {NEWEST: ["Go", "Rust", "C++", "Rust", "C#", "Jupyter Notebook", "C++"], before(1): ["Java", "Java", "Java"]}
"""Boards for the links (#375): a newest board whose rows are r1 to r7, ranked 1 to 7, with Rust first at rank 2 and
again at 4, and C++ first at 3 and again at 7, and the board before it, of Java alone, which the newest does not
list."""

BOARDS = {
    "Go": "/?lang=Go",
    "Rust": "/?lang=Rust",
    "C++": "/?lang=C%2B%2B",
    "C#": "/?lang=C%23",
    "Jupyter Notebook": "/?lang=Jupyter%20Notebook",
}
"""Where the row of each language that `LED`'s newest board lists leads: that board filtered to it, the language
percent-encoded."""


class TheLinks(LanguagesTest):
    """Each language's name leads to the newest board filtered to it, and its leader to the newest board on that
    language with the leader's row opened (#375). Its count on the newest board led there too, until the whole row
    did (#430)."""

    def leading(self, line) -> list[tuple[str, str]]:
        """A row's leader, as each link of the column says it and where it leads."""
        return [(a.text(), a.attrs.get("href")) for a in line["Leading on the newest board"].all("a")]

    def test_a_languages_name_links_to_the_board_filtered_to_it_percent_encoded(self):
        """C++ is `/?lang=C%2B%2B`, C# is `/?lang=C%23`, and Jupyter Notebook is `/?lang=Jupyter%20Notebook`."""
        self.write_boards(LED)
        found = {
            named(line["Language"]): [
                a.attrs.get("href") for a in line["Language"].all("a") if a.parent is line["Language"]
            ]
            for line in self.lines(self.languages())
        }
        self.assertEqual(
            {language: found[language] for language in BOARDS}, {language: [href] for language, href in BOARDS.items()}
        )

    def test_the_leader_is_the_languages_lowest_rank_on_the_newest_board_linked_to_open_its_row(self):
        self.write_boards(LED)
        page = self.languages()
        self.assertEqual(
            {named(line["Language"]): self.leading(line) for line in self.lines(page) if line["Language"].all("a")},
            {
                "Go": [("#1 example/r1", "/?lang=Go&open=example/r1")],
                "Rust": [("#2 example/r2", "/?lang=Rust&open=example/r2")],
                "C++": [("#3 example/r3", "/?lang=C%2B%2B&open=example/r3")],
                "C#": [("#5 example/r5", "/?lang=C%23&open=example/r5")],
                "Jupyter Notebook": [("#6 example/r6", "/?lang=Jupyter%20Notebook&open=example/r6")],
            },
        )

    def test_a_language_with_no_row_on_the_newest_board_shows_a_dash_and_links_nowhere(self):
        self.write_boards(LED)
        (java,) = [line for line in self.lines(self.languages()) if named(line["Language"]) == "Java"]
        self.assertEqual([named(java["Language"]), counted(java["Newest board"])], ["Java", "0"])
        self.assertEqual([a for cell in java.values() for a in cell.all("a")], [])
        leader = java["Leading on the newest board"]
        self.assertEqual((seen(leader), leader.heard()), ("—", "No repository on the newest board"))

    def test_the_note_says_each_language_opens_the_board_filtered_to_it_only_when_one_does(self):
        said = "Each language opens the newest board filtered to it."
        self.write_boards(LED)
        self.assertIn(said, self.note(self.languages()))
        shutil.rmtree(self.out)
        self.write_boards({NEWEST: EMPTY, before(1): ["Rust"]})
        page = self.languages()
        self.assertEqual(self.shown(page), [("Rust", "0")])
        self.assertNotIn(said, self.note(page))


CHANGE = "Share in a week, points"
"""The heading of the column that gives each language's change in share since the board a week before (#442)."""


class TheChange(LanguagesTest):
    def change(self, page) -> list[tuple[str, str, str]]:
        """Each row's language, the change it shows in a week, and what a screen reader hears of it."""
        return [(named(line["Language"]), seen(line[CHANGE]), line[CHANGE].heard()) for line in self.lines(page)]

    def changes(self, boards: dict) -> dict[str, str]:
        """Each language's change in a week, as a reader sees it, on a build of `boards`."""
        shutil.rmtree(self.out, ignore_errors=True)
        self.write_boards(boards)
        return {language: shown for language, shown, _ in self.change(self.languages())}

    def test_the_change_is_the_newest_share_less_the_share_7_days_before_in_points_to_one_decimal(self):
        """#442: a share is a language's rows over every row of its board, and the change is the newest share less
        the share 7 days before, in percentage points, rounded half up to one place only once worked out. On a board
        of 200 against one of 400: Python 50 against 80 is 25% against 20%, +5.0; Go 2 against 32 is 1% against 8%,
        −7.0; Rust 40 against 80 is 20% both times, 0.0; Java 1 against 1 is 0.5% against 0.25%, +0.25, which rounds
        half up to +0.3; and C 0 against 1, −0.25, to −0.3. On a board of 234 against one of 301, Swift 7 against 9
        is +0.0014, and Kotlin 10 against 13 is −0.045: each rounds to 0, which takes no sign. The board of the day
        after the week before, with 9 of Python, is not the one measured from."""
        newest = board(200, Python=50, Go=2, Rust=40, Java=1)
        week_before = board(400, Python=80, Go=32, Rust=80, Java=1, C=1)
        cases = {
            "200 against 400": (
                {**week(newest, week_before), before(6): ["Python"] * 9},
                {"Python": "+5.0", "Go": f"{MINUS}7.0", "Rust": "0.0", "Java": "+0.3", "C": f"{MINUS}0.3"},
            ),
            "234 against 301": (
                week(board(234, Swift=7, Kotlin=10), board(301, Swift=9, Kotlin=13)),
                {"Swift": "0.0", "Kotlin": "0.0"},
            ),
        }
        for case, (boards, expected) in cases.items():
            with self.subTest(case):
                self.assertEqual(self.changes(boards), expected)

    def test_a_language_whose_count_fell_on_a_smaller_board_while_its_share_rose_gains_points(self):
        """The issue's own figures, which the boards no longer give, since RisingRepos published them again:
        TypeScript from 50 of 301 to 49 of 234 is +4.3 points, Python from 80 of 301 to 63 of 234 +0.3, and Rust from
        26 of 247 to 16 of 120 +2.8."""
        cases = {
            "301 to 234": (
                week(board(234, TypeScript=49, Python=63), board(301, TypeScript=50, Python=80)),
                {"TypeScript": "+4.3", "Python": "+0.3"},
            ),
            "247 to 120": (week(board(120, Rust=16), board(247, Rust=26)), {"Rust": "+2.8"}),
        }
        for case, (boards, expected) in cases.items():
            with self.subTest(case):
                self.assertEqual(self.changes(boards), expected)

    def test_a_screen_reader_hears_the_change_in_points_with_the_earlier_share_and_its_day(self):
        """#442: TypeScript's 50 of 301 on 23 November is 16.6%, and its 49 of 234 on the newest board +4.3 points on
        it; Go's 3 of 301 is 1.0%, and its 0 of 234 −1.0 points on it."""
        self.write_boards(week(board(234, TypeScript=49), board(301, TypeScript=50, Go=3)))
        self.assertEqual(
            self.change(self.languages()),
            [
                ("TypeScript", "+4.3", "+4.3 points from 16.6% on 23 November 2026"),
                ("Go", f"{MINUS}1.0", f"{MINUS}1.0 points from 1.0% on 23 November 2026"),
            ],
        )

    def test_with_no_whole_board_7_days_before_or_on_the_newest_no_change_is_told_and_it_says_why(self):
        newest, other = ["Python", "Python", "Go"], ["Python", "Python", "Go"]
        cases = {
            "No board was published for 23 November, so no change in a week is told.": {
                NEWEST: newest,
                before(6): other,
                before(8): other,
            },
            "The board of 23 November held some star bands back, so no change in a week is told.": week(
                newest, {**HELD, "rows": other}
            ),
            "The board of 23 November listed no repository, so no change in a week is told.": week(newest, EMPTY),
            "The newest board holds some star bands back: its counts leave out their repositories, and no change in a"
            " week is told.": {
                NEWEST: {**HELD, "rows": newest},
                before(7): other,
            },
            "The newest board listed no repository, so no change in a week is told.": {
                NEWEST: EMPTY,
                before(6): newest,
                before(7): other,
            },
        }
        for said, boards in cases.items():
            with self.subTest(said):
                shutil.rmtree(self.out, ignore_errors=True)
                self.write_boards(boards)
                page = self.languages()
                self.assertIn(said, self.note(page))
                self.assertEqual(self.change(page), [("Python", "—", "No change told"), ("Go", "—", "No change told")])


SHARES = (
    "Under each count is the language's share of every repository on the newest board, those with no language that"
    " GitHub named among them."
)
"""What the note says of the share under each count (#442)."""


class TheShare(LanguagesTest):
    def test_under_each_newest_count_is_its_share_of_every_row_of_the_board_to_one_decimal(self):
        """#442: of the newest board's 234 rows, 63 are Python's, 26.923%, 49 TypeScript's, 20.940%, and 122 have no
        language, and are counted among the 234. Go, on the board before alone, has 0 of them, 0.0%."""
        self.write_boards({NEWEST: board(234, Python=63, TypeScript=49), before(1): ["Go"]})
        page = self.languages()
        self.assertEqual(
            [(named(line["Language"]), seen(line["Newest board"])) for line in self.lines(page)],
            [("Python", "63 26.9%"), ("TypeScript", "49 20.9%"), ("Go", "0 0.0%")],
        )

    def test_the_note_says_a_share_counts_every_row_and_works_the_first_language_through(self):
        """#442: Python is listed first, with the most rows on the boards of the 30 days. It has 63 of the newest
        board's 234 rows, 26.9%, and 80 of the 301 of 23 November, 26.6%: +0.345 points, +0.3. TypeScript, listed
        second, from 50 of 301 to 49 of 234, is not the example."""
        self.write_boards(week(board(234, Python=63, TypeScript=49), board(301, Python=80, TypeScript=50)))
        note = self.note(self.languages())
        self.assertIn(SHARES, note)
        self.assertIn(
            "Share in a week is the newest board's share less the share on the board of 23 November, in percentage"
            " points, worked out before either is rounded: Python had 63 of the newest board's 234 repositories,"
            " 26.9%, and 80 of the 301 of 23 November, 26.6%, so its share changed by +0.3 points.",
            note,
        )

    def test_a_newest_board_that_is_held_or_empty_gives_no_share_and_no_example(self):
        """B3 and #442: a held board leaves whole star bands off, and an empty one lists nothing, so the share of
        every row of either is not known. Under each count there is no share, and the note names none."""
        other = board(10, Python=4, Go=2)
        cases = {"held": {**HELD, "rows": ["Python", "Python", "Go"]}, "empty": EMPTY}
        for case, newest in cases.items():
            with self.subTest(case):
                shutil.rmtree(self.out, ignore_errors=True)
                self.write_boards(week(newest, other))
                page = self.languages()
                self.assertEqual(
                    [seen(line["Newest board"]) for line in self.lines(page)],
                    [counted(line["Newest board"]) for line in self.lines(page)],
                )
                self.assertNotIn("%", self.table(page).text())
                self.assertNotIn("share", self.note(page))


POINT = re.compile(r"([ML])(-?[\d.]+) (-?[\d.]+)")


def drawn(path: str) -> list[list[tuple[float, float]]]:
    """A line's path as its runs: each run a list of the points it joins, a run of one point a dot."""
    runs: list[list[tuple[float, float]]] = []
    for move, x, y in POINT.findall(path.replace("h0", "")):
        if move == "M":
            runs.append([])
        runs[-1].append((float(x), float(y)))
    return runs


class TheLine(LanguagesTest):
    def line_of(self, page, language: str):
        (line,) = [line for line in self.lines(page) if named(line["Language"]) == language]
        return line

    def test_each_line_runs_by_date_from_0_to_its_highest_with_a_gap_where_no_whole_board_is(self):
        """Over the 30 days, 1 to 30 November, a day is 100 / 29 of the line across. Rust has 4 on its highest board,
        so 4 is the line's top, at 0, and 0 its foot, at 100. The board of 2 November held a band back, 4 November
        listed nothing, and 7 November had no board: each leaves a gap, and the board of 3 November, alone between
        two of them, is a dot."""
        boards = {
            "2026-11-01": ["Rust", "Rust"],
            "2026-11-02": {**HELD, "rows": ["Rust"]},
            "2026-11-03": ["Rust", "Rust", "Rust", "Rust"],
            "2026-11-04": EMPTY,
            "2026-11-05": ["Rust", "Rust", "Rust"],
            "2026-11-06": ["Go"],
            "2026-11-08": ["Rust"],
            NEWEST: ["Rust", "Rust"],
        }
        self.write_boards(boards)
        page = self.languages()
        line = self.line_of(page, "Rust")
        self.assertEqual(seen(line["Highest"]), "4")
        paths = [path.attrs["d"] for path in line["Last 30 days"].all("path") if "last" not in path.classes()]

        def at(day: int, count: int) -> tuple[float, float]:
            return (round((day - 1) * 100 / 29, 2), round(100 - count * 100 / 4, 2))

        self.assertEqual(
            sorted(run for path in paths for run in drawn(path)),
            [[at(1, 2)], [at(3, 4)], [at(5, 3), at(6, 0)], [at(8, 1)], [at(30, 2)]],
        )
        self.assertIn(
            "A day with no board, and a board that held a star band back or listed no repository, leave a gap.",
            self.note(page),
        )
        self.assertIn(
            "Each line runs from 0, at its foot, to the language's highest count, at its top.", self.note(page)
        )

    def test_a_screen_reader_hears_each_lines_newest_highest_and_lowest_counts_with_their_days(self):
        """Rust's highest, 4, was first on 3 November and again on 5 November, and its lowest, 1, on 2 November and
        on 30 November: each is told on its first day."""
        self.write_boards(
            {
                "2026-11-02": ["Rust"],
                "2026-11-03": ["Rust"] * 4,
                "2026-11-05": ["Rust"] * 4,
                NEWEST: ["Rust"],
            }
        )
        cell = self.line_of(self.languages(), "Rust")["Last 30 days"]
        (svg,) = cell.all("svg")
        self.assertEqual(svg.attrs["role"], "img")
        (name,) = [element for element in cell.all() if element.attrs.get("id") == svg.attrs["aria-labelledby"]]
        self.assertEqual(
            name.text(),
            "Rust on the boards of the last 30 days: 1 on the newest, at most 4 on 3 November 2026, and at least 1 on"
            " 2 November 2026.",
        )

    def test_in_forced_colours_the_line_and_each_of_its_dots_take_the_texts_colour(self):
        """P16: a stroke keeps the colour it was given in forced colours, so each rule that gives a mark of a line its
        ink, the line's or a dot's, has its own selector in the forced colours rule that gives it `CanvasText`. A rule
        for the line alone is outranked there by the rule that gives the newest board's dot its ink."""
        (style,) = self.languages().all("style")
        css = style.text()
        forced = css.split("@media (forced-colors: active) {", 1)[1].split("}", 1)[0]
        inked = {
            selector.strip()
            for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css.replace(forced, ""))
            if "stroke:" in body
            for selector in selectors.split(",")
            if selector.strip().startswith(".langs .line path")
        }
        given = {selector.strip() for selector in forced.split("{", 1)[0].split(",")}
        self.assertIn(".langs .line path", inked)
        self.assertIn("stroke: CanvasText", forced)
        self.assertLessEqual(inked, given)


NOVEMBER = read_json(ROOT / "tests" / "fixtures" / "languages-of-november.json")
"""Under `languages`, the language of each row, in rank order, of each of the 30 boards to 29 November 2026 as formula
2 ranked them, and under `names`, the name of each row of the last. They were copied from `site-data/` on 6 December
2026, and are kept here because a change of formula publishes every board day again: formula 3 ranks other rows on
these days (#428)."""


class TheBoardsOfNovember(LanguagesTest):
    def test_built_to_28_november_it_gives_the_counts_and_changes_since_21_november(self):
        """The counts #310 gave, from the boards of 21 and 28 November 2026 as `NOVEMBER` holds them: Python 75 and
        then 80, TypeScript 38 and 50, Rust 21 and 27, JavaScript 24 and 22, and Go 10 and 15. The board of 21
        November has 264 rows and that of 28 November 301, so each change in share (#442) is in points: Python from
        28.409% to 26.578%, −1.8, TypeScript from 14.394% to 16.611%, +2.2, Rust from 7.955% to 8.970%, +1.0,
        JavaScript from 9.091% to 7.309%, −1.8, and Go from 3.788% to 4.983%, +1.2. The build is given those boards
        and the six between them, so that 28 November is the newest."""
        days = [before(back, "2026-11-28") for back in range(8)]
        self.write_boards({day: NOVEMBER["languages"][day] for day in days})
        page = self.languages()
        shown = {
            named(line["Language"]): (counted(line["Newest board"]), seen(line[CHANGE])) for line in self.lines(page)
        }
        self.assertEqual(
            {language: shown[language] for language in ("Python", "TypeScript", "Rust", "JavaScript", "Go")},
            {
                "Python": ("80", f"{MINUS}1.8"),
                "TypeScript": ("50", "+2.2"),
                "Rust": ("27", "+1.0"),
                "JavaScript": ("22", f"{MINUS}1.8"),
                "Go": ("15", "+1.2"),
            },
        )

    def test_built_to_29_november_each_language_is_led_by_the_repository_the_issue_names(self):
        """The leaders #375 names, from the board of 29 November 2026 as `NOVEMBER` holds it, its rows named, built with
        the boards of the 30 days that end on it, so that the ten languages are the page's first of that day."""
        self.write_boards(NOVEMBER["languages"])
        board = read_json(self.board_file("2026-11-29"))
        rows = [{**row, "full_name": name} for row, name in zip(board["rows"], NOVEMBER["names"], strict=True)]
        self.write_board({**board, "rows": rows})
        page = self.languages()
        self.assertEqual(
            {named(line["Language"]): line["Leading on the newest board"].text() for line in self.lines(page)[:10]},
            {
                "Python": "#4 xuliang2024/minitv",
                "TypeScript": "#24 vuejs/vue",
                "Rust": "#6 iterative-computer/powermove",
                "JavaScript": "#10 n0de-sudo/Perfect-Rules",
                "Go": "#1 zzet/gortex",
                "C++": "#64 wici-ai/inferssd",
                "HTML": "#3 dwmkerr/hacker-laws",
                "Swift": "#112 tang1693/KIKUmap",
                "C": "#29 r3xmax/PhantomCtx",
                "Kotlin": "#27 jedzqer/manga-translator-android",
            },
        )


LONG_OWNER = "an-owner-of-thirty-nine-characters-long"
"""A GitHub owner's name as long as GitHub allows, 39 characters, for the widest leader a phone has to fit."""


class InABrowser(LanguagesTest):
    """Where a link of Languages leads, and how its table lies, are things only a browser can say, so these open the
    built pages in the Chrome the machine already has, as `tests/test_card_view.py` does, with the browser's clock at
    the newest board's publish time, so that no page hides its board."""

    @classmethod
    def setUpClass(cls):
        """One build of `LED`, served once and opened in one Chrome by every test of the class (#213). The newest
        board's first row, Go's leader, and its second, Rust's, have an owner's name as long as GitHub allows, and a
        long repository's name after it."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        shared.write_boards(LED)
        newest = read_json(shared.board_file(NEWEST))
        for row in newest["rows"][:2]:
            row["full_name"] = f"{LONG_OWNER}/a-repository-of-a-long-name-{row['rank']}"
        write_json(shared.board_file(NEWEST), newest)
        cls.rows = newest["rows"]
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    @classmethod
    def serve(cls, boards: dict[str, list[str | None] | dict]) -> None:
        """One build of `boards`, served once and opened in one Chrome by every test of the class."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        shared.write_boards(boards)
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def open(self, address: str = "/languages/", width: int = 1440, height: int = 900):
        """The page at `address`, on a screen `width` by `height` pixels, once its type is in."""
        page = self.browser.new_page(viewport={"width": width, "height": height})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(datetime.fromisoformat(published(self.built)) + timedelta(minutes=5))
        page.goto(self.site + address, wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        return page

    def board_shows(self, page) -> dict:
        """The board a link led to, once it has loaded and its script has read the address: the language its filter
        has chosen, the names of the rows it shows, and the names of those it has opened."""
        page.wait_for_load_state("load")
        return page.evaluate(
            """() => {
                const shown = [...document.querySelectorAll("table.chart > tbody > tr")].filter(row => !row.hidden);
                const name = row => row.querySelector("th a").textContent.trim();
                return {
                    language: document.getElementById("language").value,
                    shown: shown.map(name),
                    opened: shown.filter(row => row.querySelector("details[open]")).map(name),
                };
            }"""
        )

    def by_language(self, language: str) -> list[str]:
        """The names of the newest board's rows of `language`, in their order."""
        return [row["full_name"] for row in self.rows if row["language"] == language]

    def row_of(self, page, language: str):
        """The row of Languages' table whose header is `language`."""
        return page.locator("table.langs tbody tr").filter(
            has=page.locator("th").get_by_role("link", name=language, exact=True)
        )


LINKED = ("Go", "Rust", "C++", "C#", "Jupyter Notebook")
"""The languages that `LED`'s newest board lists, and so link."""


class FollowingALink(InABrowser):
    def test_following_a_language_chooses_it_on_the_newest_board_and_shows_as_many_rows(self):
        """C++, C#, and Jupyter Notebook among them, the link of a language's name leads to the board with that
        language chosen, showing its rows alone."""
        for language in LINKED:
            with self.subTest(language=language):
                page = self.open()
                self.row_of(page, language).locator("th").get_by_role("link").first.click()
                page.wait_for_url(lambda url: "?lang=" in url)
                shows = self.board_shows(page)
                self.assertEqual((shows["language"], shows["shown"]), (language, self.by_language(language)))

    def test_following_a_leader_shows_the_newest_board_on_its_language_with_its_row_opened(self):
        for language in LINKED:
            with self.subTest(language=language):
                page = self.open()
                leader = self.by_language(language)[0]
                self.row_of(page, language).locator("td.leader").get_by_role("link").click()
                page.wait_for_url(lambda url: "open=" in url)
                page.wait_for_selector("table.chart details[open]")
                shows = self.board_shows(page)
                self.assertEqual(
                    (shows["language"], shows["shown"], shows["opened"]),
                    (language, self.by_language(language), [leader]),
                )


PLACES = """() => {
    const box = element => element && element.getClientRects().length ? element.getBoundingClientRect() : null;
    const table = document.querySelector("table.langs");
    const headings = [...table.querySelectorAll("thead th")];
    const heading = headings.find(th => th.textContent === "Leading on the newest board");
    return {
        wide: document.documentElement.scrollWidth,
        screen: document.documentElement.clientWidth,
        table: table.getBoundingClientRect().width,
        heading: !!box(heading),
        rows: [...table.querySelectorAll("tbody tr")].map(row => {
            const th = row.querySelector("th");
            const name = th.querySelector(":scope > a, :scope > bdi");
            const folded = [...th.querySelectorAll("p a")].find(a => box(a));
            const column = [...row.querySelectorAll("td a")].find(a => a.textContent.startsWith("#") && box(a));
            return {
                language: name.textContent,
                folded: folded ? {top: box(folded).top, below: box(name).bottom, left: box(folded).left,
                                  from: box(th).left, right: box(folded).right, to: box(th).right} : null,
                column: !!column,
            };
        }),
    };
}"""
"""Where the parts of Languages' table lie: how wide the page is against the screen, how wide the table is, whether
the leader's heading shows, and for each row where the leader folded under the language lies, when it shows, and
whether the leader in a column of its own shows."""


LEADERS = """() => {
    const box = element => element.getBoundingClientRect();
    const contents = element => {
        const range = document.createRange();
        range.selectNodeContents(element);
        return range.getBoundingClientRect();
    };
    const words = element => {
        const range = document.createRange();
        range.selectNodeContents(element);
        return range.getClientRects();
    };
    const table = document.querySelector("table.langs");
    return {
        wide: document.documentElement.scrollWidth,
        screen: document.documentElement.clientWidth,
        table: {left: box(table).left, right: box(table).right},
        rows: [...table.querySelectorAll("tbody tr")].map(row => {
            const th = row.querySelector("th");
            const name = th.querySelector(":scope > a, :scope > bdi");
            const leader = th.querySelector("p");
            const shown = [...row.querySelectorAll("td")].filter(td => td.getClientRects().length);
            const style = getComputedStyle(leader);
            return {
                language: name.textContent,
                height: box(row).height,
                lines_of_name: new Set([...words(name)].map(line => Math.round(line.top))).size,
                above: Math.max(box(name).bottom, ...shown.map(td => contents(td).bottom)),
                leader: leader.getClientRects().length ? {
                    top: box(leader).top + parseFloat(style.paddingTop),
                    left: box(leader).left + parseFloat(style.paddingLeft),
                    right: box(leader).right - parseFloat(style.paddingRight),
                    lines: Math.round(
                        (box(leader).height - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom))
                        / parseFloat(style.lineHeight)
                    ),
                    cut: leader.scrollWidth > leader.clientWidth, ends: style.textOverflow,
                } : null,
            };
        }),
    };
}"""
"""Where each language's leader lies on a phone, under its name: the box of its text, inside the room its line keeps
for a focus ring, how many lines it takes, and whether it is cut and how a cut line ends; and, for each row, how tall
it is, how many lines the language's name takes, and the lowest edge of the name and of what each cell that shows
holds, which the leader has to lie under."""


RING = """a => {
    const style = getComputedStyle(a);
    const out = parseFloat(style.outlineWidth) + parseFloat(style.outlineOffset);
    const link = a.getBoundingClientRect();
    const line = a.closest("p").getBoundingClientRect();
    return [
        {left: link.left - out, top: link.top - out, right: link.right + out, bottom: link.bottom + out},
        {left: line.left, top: line.top, right: line.right, bottom: line.bottom},
    ];
}"""
"""The box a focused link's ring takes, its outline's width and offset round the link, and the box of the line that
holds it, past whose edges nothing shows."""


class OnAScreen(InABrowser):
    def on_a_phone(self) -> dict:
        """Where the parts of Languages' table lie on a phone 390 px wide, with the page's own width and the
        table's edges."""
        return self.open(width=390, height=844).evaluate(LEADERS)

    def test_on_a_phone_each_leader_is_one_line_under_its_rows_figures_within_the_table(self):
        """#410: on a phone a leader had the language's column alone, 7 em, and took three or four lines."""
        places = self.on_a_phone()
        self.assertLessEqual(places["wide"], places["screen"])
        self.assertEqual(len(places["rows"]), len(LINKED) + 1)
        for row in places["rows"]:
            with self.subTest(row["language"]):
                leader = row["leader"]
                self.assertEqual(leader["lines"], 1)
                self.assertGreaterEqual(leader["top"], row["above"])
                self.assertGreaterEqual(leader["left"], places["table"]["left"])
                self.assertLessEqual(leader["right"], places["table"]["right"])

    def test_on_a_phone_a_leader_too_long_for_its_line_ends_in_an_ellipsis(self):
        """Go's leader and Rust's have an owner's name of 39 characters and a long name after it, which no phone's
        line holds whole. Every other leader fits, and is not cut."""
        cut = {row["language"]: (row["leader"]["cut"], row["leader"]["ends"]) for row in self.on_a_phone()["rows"]}
        self.assertEqual({language for language, (shorter, _) in cut.items() if shorter}, {"Go", "Rust"})
        self.assertEqual({cut["Go"][1], cut["Rust"][1]}, {"ellipsis"})

    def test_on_a_phone_a_row_whose_language_keeps_one_line_is_at_most_75_px_tall(self):
        rows = [row for row in self.on_a_phone()["rows"] if row["lines_of_name"] == 1]
        self.assertTrue(rows)
        for row in rows:
            with self.subTest(row["language"]):
                self.assertLessEqual(row["height"], 75)

    def test_on_a_phone_a_leaders_focus_ring_shows_whole_but_where_an_ellipsis_cuts_its_name(self):
        """P14 and the review of #412: the line that cuts a long leader with an ellipsis hides what passes its edges,
        so it keeps room inside them for the ring round a link that the keyboard reaches. C++'s leader fits its line,
        and its ring shows on every side. Go's is cut, and its ring shows but at its end, which the ellipsis hides."""
        for language, sides in (("C++", ("left", "top", "right", "bottom")), ("Go", ("left", "top", "bottom"))):
            with self.subTest(language):
                page = self.open(width=390, height=844)
                link = self.row_of(page, language).locator("p.folded a")
                for _ in range(100):
                    page.keyboard.press("Tab")
                    if link.evaluate("a => a === document.activeElement"):
                        break
                self.assertTrue(link.evaluate("a => a === document.activeElement"), "the keyboard reached it")
                ring, line = link.evaluate(RING)
                for side in sides:
                    inside = line[side] <= ring[side] if side in ("left", "top") else ring[side] <= line[side]
                    self.assertTrue(
                        inside, f"the ring's {side} side, at {ring[side]}, passes its line's, at {line[side]}"
                    )

    def test_at_768_px_the_leader_is_a_column_of_its_own_and_none_lies_under_a_language(self):
        places = self.open(width=768, height=1024).evaluate(PLACES)
        self.assertLessEqual(places["wide"], places["screen"])
        self.assertTrue(places["heading"])
        self.assertEqual(
            {row["language"]: row["column"] for row in places["rows"]}, {**dict.fromkeys(LINKED, True), "Java": False}
        )
        self.assertEqual([row["folded"] for row in places["rows"]], [None] * (len(LINKED) + 1))

    def test_at_a_phones_width_and_a_desktops_a_screen_reader_meets_each_leader_once(self):
        """Languages carries each leader twice, in a column of its own and under the language's name, and the
        stylesheet shows one of the two, so that a screen reader, which reads what shows, meets it once (#375)."""
        for width in (390, 1440):
            page = self.open(width=width)
            for language in LINKED:
                leader = next(row for row in self.rows if row["language"] == language)
                with self.subTest(width=width, language=language):
                    links = self.row_of(page, language).get_by_role(
                        "link", name=f"#{leader['rank']} {leader['full_name']}", exact=True
                    )
                    self.assertEqual(links.count(), 1)

    def test_on_a_desktop_the_leader_is_a_column_of_its_own_and_the_table_is_at_most_880_px(self):
        places = self.open(width=1440, height=900).evaluate(PLACES)
        self.assertLessEqual(places["wide"], places["screen"])
        self.assertLessEqual(places["table"], 880)
        self.assertTrue(places["heading"])
        self.assertEqual(
            {row["language"]: row["column"] for row in places["rows"]}, {**dict.fromkeys(LINKED, True), "Java": False}
        )
        self.assertEqual([row["folded"] for row in places["rows"]], [None] * (len(LINKED) + 1))


TAPS = """row => {
    const shown = [...row.querySelectorAll("a")].filter(a => a.getClientRects().length);
    const leaders = shown.filter(a => a.textContent.startsWith("#"));
    const on = (box, x, y) => box.left - 1 <= x && x <= box.right + 1 && box.top - 1 <= y && y <= box.bottom + 1;
    const box = row.getBoundingClientRect();
    const lands = [];
    for (let x = box.left + 1; x < box.right; x += 5) {
        for (let y = box.top + 1; y < box.bottom; y += 5) {
            if (leaders.some(leader => on(leader.getBoundingClientRect(), x, y))) continue;
            const link = document.elementFromPoint(x, y)?.closest("a");
            lands.push(link ? link.getAttribute("href") : null);
        }
    }
    return lands;
}"""
"""Where a tap lands at each point of a grid 5 px apart over a row, but on its leader's link and a pixel round it:
the address of the link the point is part of, or None where it is part of no link."""


class TheWholeRow(InABrowser):
    """On a phone, the name of a language was the only place in its row that a tap opened, and "C" was 9 px wide, so
    the whole row of a language the newest board lists is the link of its name, under the leader's link (#430)."""

    def scroll_to(self, page, language: str):
        """The row of `language`, scrolled to the middle of the screen, so that a point of it can be tapped: at the
        screen's foot, the browser gives nothing at a point on the row's last half pixel."""
        row = self.row_of(page, language)
        row.evaluate("row => row.scrollIntoView({block: 'center', behavior: 'instant'})")
        return row

    def test_a_tap_anywhere_in_a_languages_row_but_its_leader_opens_the_board_filtered_to_it(self):
        """Its name, "Leading:" on a phone, its line, its figures, and the room between them all land on the link of
        its name, and a tap on its line opens the board on it."""
        for width in (390, 1440):
            for language, board in BOARDS.items():
                with self.subTest(width=width, language=language):
                    page = self.open(width=width)
                    row = self.scroll_to(page, language)
                    lands = row.evaluate(TAPS)
                    self.assertTrue(lands)
                    self.assertEqual(set(lands), {board})
                    line = row.locator("td.line").bounding_box()
                    page.mouse.click(line["x"] + line["width"] / 2, line["y"] + line["height"] / 2)
                    page.wait_for_url(lambda url: "?lang=" in url)
                    shows = self.board_shows(page)
                    self.assertEqual((shows["language"], shows["shown"]), (language, self.by_language(language)))

    def test_a_tap_on_a_leader_opens_the_board_on_its_language_with_its_row_opened(self):
        """On a phone the leader is the line under its row's figures, and a tap on it still opens its own row."""
        for language in LINKED:
            with self.subTest(language=language):
                page = self.open(width=390, height=844)
                leader = self.by_language(language)[0]
                self.scroll_to(page, language).locator("p.folded").get_by_role("link").click()
                page.wait_for_url(lambda url: "open=" in url)
                page.wait_for_selector("table.chart details[open]")
                shows = self.board_shows(page)
                self.assertEqual(
                    (shows["language"], shows["shown"], shows["opened"]),
                    (language, self.by_language(language), [leader]),
                )

    def test_tab_meets_each_listed_languages_name_and_then_its_leader_and_no_count(self):
        """The count on the newest board is no link of its own, since its row leads where it led."""
        leaders = {row["language"]: row for row in reversed(self.rows)}
        focused = (
            "() => document.activeElement.closest('table.langs tbody') ? document.activeElement.textContent : null"
        )
        for width in (390, 1440):
            with self.subTest(width=width):
                page = self.open(width=width)
                met = []
                for _ in range(40):
                    page.keyboard.press("Tab")
                    text = page.evaluate(focused)
                    if text is None and met:
                        break
                    if text is not None:
                        met.append(text)
                expected = [
                    text
                    for language in page.locator("table.langs tbody th > a").all_inner_texts()
                    for text in (language, f"#{leaders[language]['rank']} {leaders[language]['full_name']}")
                ]
                self.assertEqual([" ".join(text.split()) for text in met], expected)

    def test_a_row_that_leads_to_the_board_takes_the_soft_accent_under_the_pointer_and_a_press(self):
        """The tint a board's row takes under the pointer, at 1440 px, and under a finger's tap on a phone, whose way
        to the board is stopped here so that the row can still be read, in the light theme and the dark. Java's row
        leads nowhere, and takes none."""
        for scheme in ("light", "dark"):
            desktop = self.open()
            phone = self.browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
            self.addCleanup(phone.close)
            phone.set_default_timeout(10_000)
            phone.clock.set_fixed_time(datetime.fromisoformat(published(self.built)) + timedelta(minutes=5))
            phone.goto(self.site + "/languages/", wait_until="load")
            phone.evaluate("document.addEventListener('click', event => event.preventDefault())")
            for page, act in ((desktop, desktop.mouse.move), (phone, phone.touchscreen.tap)):
                page.emulate_media(color_scheme=scheme)
                tint = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accent-soft')")
                for language in (*LINKED, "Java"):
                    with self.subTest(scheme=scheme, width=page.viewport_size["width"], language=language):
                        row = page.locator("table.langs tbody tr").filter(
                            has=page.locator("th").get_by_text(language, exact=True)
                        )
                        row.scroll_into_view_if_needed()
                        line = row.locator("td.line").bounding_box()
                        act(line["x"] + line["width"] / 2, line["y"] + line["height"] / 2)
                        self.assertEqual(
                            row.evaluate("row => getComputedStyle(row).backgroundColor"),
                            "rgba(0, 0, 0, 0)" if language == "Java" else tint.strip(),
                        )


def orders(page) -> dict[str, tuple[str | None, str | None]]:
    """The words of the two orders each heading of Languages' table offers, up and then down, by the heading's own."""
    headings = page.one("main").all("table")[0].all("thead")[0].all("th")
    return {th.text(): (th.attrs.get("data-ascending"), th.attrs.get("data-descending")) for th in headings}


class TheControls(LanguagesTest):
    """What the page offers to sort, filter, and show its languages by (#652)."""

    def test_a_change_that_is_not_told_offers_no_sort(self):
        """With no board a week before the newest, every language's change is a dash, and there is nothing to sort."""
        self.write_boards({NEWEST: ["Go", "Go", "Rust"], before(1): ["Rust"]})
        offered = orders(self.languages())
        self.assertEqual(offered[CHANGE], (None, None))
        self.assertEqual(
            [heading for heading, words in offered.items() if None not in words],
            ["Language", "Highest", "Newest board"],
        )

    def test_ten_languages_or_fewer_offer_no_filter_and_no_show_all(self):
        for count, offered in ((10, []), (11, ["languages-find", "languages-all"])):
            with self.subTest(languages=count):
                shutil.rmtree(self.out, ignore_errors=True)
                self.write_boards({NEWEST: list("ABCDEFGHIJK"[:count])})
                ids = [element.attrs.get("id") for element in self.languages().one("main").all()]
                self.assertEqual([name for name in ids if name in ("languages-find", "languages-all")], offered)

    def test_on_the_newest_board_is_offered_only_when_it_would_leave_some_languages_and_hide_others(self):
        """A control that would do nothing is not offered (P3), and nor is one that would leave no language (#770)."""
        eleven = list("ABCDEFGHIJK")
        for newest, week_before, offered in (
            (eleven[:1], eleven, True),
            (eleven, eleven, False),
            (EMPTY, eleven, False),
            (eleven[:1], eleven[:10], False),
        ):
            with self.subTest(newest=newest, week_before=len(week_before)):
                shutil.rmtree(self.out, ignore_errors=True)
                self.write_boards({NEWEST: newest, before(7): week_before})
                buttons = [button.text() for button in self.languages().one("main").all("button")]
                self.assertEqual("On the newest board" in buttons, offered)


MANY = {
    "Python": (9, 6, 12),
    "TypeScript": (7, 8, 8),
    "Rust": (6, 4, 9),
    "Go": (5, 6, 6),
    "C++": (4, 4, 7),
    "JavaScript": (3, 5, 5),
    "Kotlin": (2, 2, 8),
    "Swift": (2, 1, 7),
    "C": (1, 3, 5),
    "HTML": (1, 1, 6),
    "C#": (4, 1, 2),
    "Java": (3, 0, 4),
    "Zig": (6, 0, 0),
    "Shell": (0, 2, 1),
}
"""Fourteen languages, each with its repositories on the newest board, on the board 7 days before it, and on the one
14 days before it, the most over the three first. C# and Java have 7 each. Zig, the thirteenth, is on the newest board
alone, with 6, and its share rose the most; Shell, the last, is not on the newest board."""

SHOWN_ROWS = """() => [...document.querySelectorAll("table.langs tbody tr")].filter(row => row.getClientRects().length)
    .map(row => row.querySelector("th").firstChild.textContent)"""
"""The language of each row a reader sees, in the order seen."""

SORTS = """() => Object.fromEntries([...document.querySelectorAll("table.langs thead th")]
    .map(th => [th.textContent, th.getAttribute("aria-sort")]).filter(([, way]) => way))"""
"""Each heading that says which way the table is sorted by it, and the way."""


class EveryLanguage(InABrowser):
    """A page of more than ten languages (#652), opened once in one Chrome."""

    @classmethod
    def setUpClass(cls):
        cls.serve(
            {
                day: [language for language, counts in MANY.items() for _ in range(counts[at])]
                for at, day in enumerate((NEWEST, before(7), before(14)))
            }
        )

    def shows(self, page) -> list[str]:
        """The languages of the rows a reader sees, in the order seen."""
        return page.evaluate(SHOWN_ROWS)

    def sort(self, page, heading: str) -> None:
        """Press the heading whose words are `heading`."""
        page.locator("table.langs thead").get_by_role("button", name=heading, exact=True).click()

    def said(self, page) -> str:
        """The line over the table, which a screen reader hears when it changes."""
        line = page.locator("#languages-shown")
        self.assertEqual(line.get_attribute("aria-live"), "polite")
        return line.inner_text()

    def test_with_scripts_off_every_language_shows_and_no_control_does(self):
        page = self.browser.new_page(java_script_enabled=False)
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.goto(self.site + "/languages/")
        main = page.get_by_role("main")
        self.assertEqual(main.get_by_role("rowheader").count(), len(MANY))
        self.assertTrue(main.get_by_role("row").last.is_visible())
        for role in ("button", "searchbox"):
            self.assertEqual(main.get_by_role(role).count(), 0, role)
        self.assertEqual(self.said(page), "Showing 14, most repositories first")

    def test_show_all_shows_every_language_and_pressed_again_the_first_ten(self):
        page = self.open()
        button = page.get_by_role("button", name="Show all 14", exact=True)
        for pressed, shown in (("false", list(MANY)[:10]), ("true", list(MANY)), ("false", list(MANY)[:10])):
            with self.subTest(pressed=pressed):
                self.assertEqual((button.get_attribute("aria-pressed"), self.shows(page)), (pressed, shown))
                button.click()

    def test_a_heading_pressed_sorts_every_language_by_it_then_the_other_way_then_as_it_was(self):
        """The first ten of every language are shown, and not the first ten sorted: Zig, the thirteenth, is the third
        by its count on the newest board. Languages level in a column keep the order the page was built in."""
        most = {language: max(counts) for language, counts in MANY.items()}
        newest = {language: counts[0] for language, counts in MANY.items()}
        rows = [sum(counts[at] for counts in MANY.values()) for at in (0, 1)]
        share = {language: counts[0] / rows[0] - counts[1] / rows[1] for language, counts in MANY.items()}
        for heading, value in (("Highest", most), ("Newest board", newest), (CHANGE, share)):
            with self.subTest(heading):
                page = self.open()
                for expected in (
                    sorted(MANY, key=lambda language: -value[language]),
                    sorted(MANY, key=lambda language: value[language]),
                    list(MANY),
                ):
                    self.sort(page, heading)
                    self.assertEqual(self.shows(page), expected[:10])
        with self.subTest("Language"):
            page = self.open()
            names = sorted(MANY, key=str.lower)
            for expected in (names, names[::-1], list(MANY)):
                self.sort(page, "Language")
                self.assertEqual(self.shows(page), expected[:10])

    def test_a_screen_reader_hears_how_many_languages_show_and_in_what_order(self):
        page = self.open()
        heard = [(self.said(page), page.evaluate(SORTS))]
        for heading in ("Newest board", "Newest board", "Language"):
            self.sort(page, heading)
            heard.append((self.said(page), page.evaluate(SORTS)))
        page.get_by_role("button", name="Show all 14").click()
        heard.append((self.said(page), page.evaluate(SORTS)))
        self.assertEqual(
            heard,
            [
                ("Showing 10 of 14, most repositories first", {}),
                ("Showing 10 of 14, by newest board, largest first", {"Newest board": "descending"}),
                ("Showing 10 of 14, by newest board, smallest first", {"Newest board": "ascending"}),
                ("Showing 10 of 14, by name, A to Z", {"Language": "ascending"}),
                ("Showing 14, by name, A to Z", {"Language": "ascending"}),
            ],
        )

    def test_the_keyboard_sorts_by_a_heading_and_stays_on_it_with_a_ring(self):
        page = self.open()
        focused = "() => document.activeElement.textContent"
        page.locator(".langs-bar button").last.focus()
        met = []
        for _ in range(4):
            page.keyboard.press("Tab")
            met.append(page.evaluate(focused))
        self.assertEqual(met, ["Language", "Highest", "Newest board", CHANGE])
        page.keyboard.press("Enter")
        self.assertEqual((page.evaluate(focused), page.evaluate(SORTS)), (CHANGE, {CHANGE: "descending"}))
        self.assertEqual(
            page.evaluate("(s => [s.outlineStyle, s.outlineWidth])(getComputedStyle(document.activeElement))"),
            ["solid", "2px"],
        )

    def test_part_of_a_name_shows_every_language_that_holds_it_past_the_tenth_too(self):
        page = self.open()
        find = page.get_by_role("searchbox", name="Filter languages by name")
        for words, shown, said in (
            ("JAVA", ["JavaScript", "Java"], "Showing 2 of 14, most repositories first"),
            (" shell ", ["Shell"], "Showing 1 of 14, most repositories first"),
            ("cobol", [], "No language on these boards has a name like that."),
            ("", list(MANY)[:10], "Showing 10 of 14, most repositories first"),
        ):
            with self.subTest(words=words):
                find.fill(words)
                self.assertEqual((self.shows(page), self.said(page)), (shown, said))
                self.assertEqual(page.locator("#languages-all button").is_disabled(), bool(words))

    def test_on_the_newest_board_leaves_the_languages_it_lists_and_pressed_again_those_shown_before(self):
        """#770: the newest board lists every language but Shell, so 13 are left, whether ten or every one showed."""
        page = self.open()
        every = page.get_by_role("button", name="Show all 14", exact=True)
        newest = page.get_by_role("button", name="On the newest board", exact=True)
        ten = (list(MANY)[:10], "Showing 10 of 14, most repositories first")
        whole = (list(MANY), "Showing 14, most repositories first")
        left = (list(MANY)[:13], "Showing 13 of 14, on the newest board, most repositories first")
        for before_it, pressed in ((ten, "false"), (whole, "true")):
            with self.subTest(show_all=pressed):
                for shown, on, off in ((before_it, "false", False), (left, "true", True), (before_it, "false", False)):
                    self.assertEqual((self.shows(page), self.said(page)), shown)
                    self.assertEqual((newest.get_attribute("aria-pressed"), every.is_disabled()), (on, off))
                    self.assertEqual(every.get_attribute("aria-pressed"), pressed)
                    newest.click()
                newest.click()
                every.click()

    def test_the_languages_on_the_newest_board_are_sorted_by_a_heading_and_found_by_name(self):
        page = self.open()
        find = page.get_by_role("searchbox", name="Filter languages by name")
        page.get_by_role("button", name="On the newest board", exact=True).click()
        self.sort(page, "Newest board")
        self.sort(page, "Newest board")
        listed = [language for language in MANY if MANY[language][0]]
        self.assertEqual(self.shows(page), sorted(listed, key=lambda language: MANY[language][0]))
        self.assertEqual(self.said(page), "Showing 13 of 14, on the newest board, by newest board, smallest first")
        for words, shown, said in (
            ("s", ["TypeScript", "Rust", "JavaScript", "Swift"], "Showing 4 of 14, on the newest board, "),
            ("shell", [], "No language on the newest board has a name like that."),
        ):
            with self.subTest(words=words):
                find.fill(words)
                self.assertEqual(sorted(self.shows(page)), sorted(shown))
                self.assertTrue(self.said(page).startswith(said), self.said(page))

    def test_the_keyboard_presses_on_the_newest_board_which_then_looks_as_show_all_does_pressed(self):
        looks = """button => {
            const style = getComputedStyle(button);
            const names = ["color", "backgroundColor", "fontWeight", "height", "outlineStyle", "outlineWidth",
                           "outlineColor", "outlineOffset"];
            return names.map(name => style[name]);
        }"""
        page = self.open()
        every = page.get_by_role("button", name="Show all 14", exact=True)
        newest = page.get_by_role("button", name="On the newest board", exact=True)
        for media in ({"color_scheme": "light"}, {"color_scheme": "dark"}, {"forced_colors": "active"}):
            with self.subTest(**media):
                page.emulate_media(reduced_motion="reduce", **media)
                plain = every.evaluate(looks)
                every.click()
                page.mouse.move(1, 1)
                every.evaluate("button => button.blur()")
                pressed = every.evaluate(looks)
                self.assertNotEqual(pressed, plain)
                every.focus()
                page.keyboard.press("Space")
                every.focus()
                page.keyboard.press("Tab")
                self.assertTrue(newest.evaluate("button => button === document.activeElement"))
                self.assertEqual(newest.evaluate(looks)[4:6], ["solid", "2px"])
                page.keyboard.press("Space")
                self.assertEqual(newest.get_attribute("aria-pressed"), "true")
                newest.evaluate("button => button.blur()")
                self.assertEqual(newest.evaluate(looks), pressed)
                newest.click()

    def test_in_forced_colours_show_all_loses_its_pressed_outline_while_on_the_newest_board_disables_it(self):
        """A button that cannot be pressed must not look pressed beside the one that is (#785). The keyboard's ring
        still takes the place of a pressed button's outline."""
        outline = "button => (s => [s.outlineStyle, s.outlineOffset])(getComputedStyle(button))"
        page = self.open()
        page.emulate_media(forced_colors="active")
        every = page.get_by_role("button", name="Show all 14", exact=True)
        newest = page.get_by_role("button", name="On the newest board", exact=True)
        every.click()
        newest.click()
        page.evaluate("document.activeElement.blur()")
        self.assertTrue(every.is_disabled())
        self.assertEqual(every.evaluate(outline)[0], "none")
        self.assertEqual(newest.evaluate(outline), ["solid", "-3px"])
        page.get_by_role("searchbox", name="Filter languages by name").focus()
        page.keyboard.press("Tab")
        self.assertTrue(newest.evaluate("button => button === document.activeElement"))
        self.assertEqual(newest.evaluate(outline), ["solid", "2px"])
        page.keyboard.press("Space")
        page.evaluate("document.activeElement.blur()")
        self.assertEqual(every.evaluate(outline), ["solid", "-3px"])

    def test_from_320_px_up_the_buttons_lie_side_by_side_and_leave_the_filter_its_room(self):
        """#770 put a third control in the bar, for which a phone has no room beside the filter, and a tablet none
        beside the heading. 305 px is what a scrollbar of 15 px leaves of a window 320 px wide (#769)."""
        bar = """() => {
            const [every, newest] = [...document.querySelectorAll(".langs-bar button")].map(button => {
                const words = document.createRange();
                words.selectNodeContents(button);
                return {box: button.getBoundingClientRect(), lines: words.getClientRects().length};
            });
            return {
                past: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                inside: newest.box.right <= document.querySelector(".langs-bar").getBoundingClientRect().right,
                beside: every.box.top === newest.box.top && every.box.right < newest.box.left,
                lines: [every.lines, newest.lines],
                filter: document.getElementById("languages-find").getBoundingClientRect().width >= 180,
            };
        }"""
        fits = {"past": 0, "inside": True, "beside": True, "lines": [1, 1], "filter": True}
        for width in (305, 320, 340, 390, 768, 900, 1440):
            page = self.open(width=width)
            for pressed in (False, True):
                with self.subTest(width=width, pressed=pressed):
                    self.assertEqual(page.evaluate(bar), fits)
                page.get_by_role("button", name="On the newest board", exact=True).click()

    def test_a_share_that_rose_is_in_the_ink_at_the_heavier_weight_and_no_other_is(self):
        page = self.open()
        page.get_by_role("button", name="Show all 14").click()
        drawn = page.evaluate(
            """() => {
                const probe = document.body.appendChild(document.createElement("i"));
                probe.style.color = "var(--text)";
                const ink = getComputedStyle(probe).color;
                return [...document.querySelectorAll("table.langs tbody tr")].map(row => {
                    const cell = getComputedStyle(row.cells[4]);
                    return [row.cells[4].firstChild.data, cell.color === ink && cell.fontWeight === "500"];
                });
            }"""
        )
        self.assertEqual({rose for _, rose in drawn}, {True, False})
        for change, rose in drawn:
            with self.subTest(change):
                self.assertEqual(rose, change.startswith("+"))

    def test_with_every_language_shown_the_page_fits_its_screen_and_no_heading_has_moved(self):
        """A heading's button is as large as the words it takes the place of, so the page lies as it did before the
        script made it, and the arrow of the heading sorted by takes no room."""
        places = """() => [...document.querySelectorAll("table.langs thead th")].map(th => {
            const words = document.createRange();
            words.selectNodeContents((th.querySelector("button") || th).firstChild);
            const [cell, held] = [th.getBoundingClientRect(), words.getBoundingClientRect()];
            return [cell.left, cell.width, cell.height, held.left, held.right, held.top].map(Math.round);
        })"""
        plain = "() => document.querySelectorAll('table.langs thead button').forEach(b => b.replaceWith(b.textContent))"
        for width in (390, 1440):
            with self.subTest(width=width):
                page = self.open(width=width)
                page.get_by_role("button", name="Show all 14").click()
                self.sort(page, "Highest")
                self.sort(page, "Highest")
                sorted_by = page.evaluate(places)
                wide = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                self.assertLessEqual(wide[0], wide[1])
                page.evaluate(plain)
                self.assertEqual(page.evaluate(places), sorted_by)


class TheNames(InABrowser):
    """The names of languages longer than any of the ten the page used to show (#652)."""

    LONGEST = "W" * 37
    """One word wider than the column can be."""

    @classmethod
    def setUpClass(cls):
        cls.serve({NEWEST: ["SystemVerilog", cls.LONGEST]})

    def test_a_languages_words_are_kept_whole_and_one_too_wide_for_its_column_breaks_within_the_screen(self):
        """At 390 px and at 1440 px "SystemVerilog" was broken into "SystemVeri" and "log"."""
        lines = """() => Object.fromEntries([...document.querySelectorAll("table.langs tbody th")].map(th => {
            const words = document.createRange();
            words.selectNodeContents(th.firstChild);
            return [th.firstChild.textContent, new Set([...words.getClientRects()].map(line => line.top)).size];
        }))"""
        for width in (360, 390, 768, 1440):
            with self.subTest(width=width):
                page = self.open(width=width)
                found = page.evaluate(lines)
                self.assertEqual(found["SystemVerilog"], 1)
                self.assertGreater(found[self.LONGEST], 1)
                wide = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                self.assertLessEqual(wide[0], wide[1])


class OnTheNarrowestPhones(InABrowser):
    """Phones narrower than 360 px, where the table was wider than the page and pushed a share's change off the
    screen (#769). The last language is one word wider than any column, the one before it is a name of three words,
    and shares rose and fell by more than ten points, so that a change is as wide as a real board could make it. The
    tests' Chrome shows no scrollbar, so 305 px stands for a window 320 px wide whose scrollbar takes 15."""

    LONGEST = "W" * 37
    NEWEST_BOARD = ["Python"] * 24 + ["Go"] * 9 + ["Rust"] * 8 + ["TypeScript"] * 7 + ["SystemVerilog"] * 6
    WEEK_BEFORE = ["Python"] * 50

    @classmethod
    def setUpClass(cls):
        few = ["C", "C++", "Java", "Kotlin", "Swift", "PowerShell", "Adblock Filter List", cls.LONGEST]
        cls.serve({NEWEST: cls.NEWEST_BOARD + few, before(7): cls.WEEK_BEFORE + few})

    def test_below_360_px_the_page_fits_its_screen_with_every_change_whole_and_every_name_inside_its_column(self):
        laid = """() => {
            const box = node => {
                const words = document.createRange();
                words.selectNodeContents(node);
                return words.getBoundingClientRect();
            };
            const screen = document.documentElement.clientWidth;
            const table = document.querySelector("table.langs");
            const rows = [...table.tBodies[0].rows].filter(row => row.getClientRects().length);
            return {
                past: document.documentElement.scrollWidth - screen,
                inside: table.getBoundingClientRect().right <= table.parentElement.getBoundingClientRect().right,
                shown: rows.length,
                changes: [table.querySelector("thead .change button").firstChild,
                          ...rows.map(row => row.cells[4].firstChild)]
                    .filter(node => box(node).left < 0 || box(node).right > screen).map(node => node.textContent),
                names: rows.map(row => row.cells[0])
                    .filter(cell => box(cell.firstChild).right > cell.getBoundingClientRect().right
                        || cell.firstChild.scrollWidth > cell.firstChild.clientWidth)
                    .map(cell => cell.firstChild.textContent),
            };
        }"""
        for width in (305, 320, 340):
            page = self.open(width=width, height=760)
            for shown in (10, 13):
                with self.subTest(width=width, shown=shown):
                    self.assertEqual(
                        page.evaluate(laid),
                        {"past": 0, "inside": True, "shown": shown, "changes": [], "names": []},
                    )
                page.get_by_role("button", name="Show all 13").click()
