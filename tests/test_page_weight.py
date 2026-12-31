"""Every page stays light: it carries no script but the site's own, requests nothing from another site, and stays
within its size limit. A board's opened rows read its history.json and summary buckets, fetched on hover, touch,
focus, or opening, so those files are not part of the page's initial weight."""

import gzip
import random
import re
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from helpers import SECTION_FIELDS, BuildTest, Page, read_json, write_json

from sitebuild import BOARD, INITIAL_ROWS, board_day_more_page, board_day_page
from sitework import limits

SIZE_LIMIT = limits.limit("page_bytes")
"""The most bytes a page may take, uncompressed, with its styles, its script, and its type. It is read from
limits.json, which gives its reason and every ruling that moved it, so that the keeper's grant or the owner's word
changes one place (#261, #189). README.md gives the measurements."""

LARGEST_BOARD = 316
"""The most rows a daily board of the earlier site held (RisingRepos's data contract, under Size)."""

WIRE_ROWS = 713
"""The board length that the root's transfer size is tested at: 475 rows, the longest board formula 2 made over the
whole snapshot archive (12 August 2026), with half as many again for longer boards to come. The choice is recorded on
AndrewGodlewsky/RisingRepos#122."""

WIRE_BUDGET = limits.limit("root_gzipped_bytes")
"""The most bytes the root of a `WIRE_ROWS` board may take gzipped. It is read from limits.json, which gives its
reason and every ruling that moved it (#261). The zlib-ng of Python 3.14 on Windows packs the root of 22 November to
141,600, so a size measured there reads about 2% low. The eval's own transfer limit, also in limits.json, holds the
real root it measures: 80,871 bytes with zlib 1.3.1 for the 264 rows of 21 November 2026."""

LOADS = {"src", "srcset", "imagesrcset", "poster", "data", "background", "action", "formaction", "manifest", "ping"}
"""The attributes whose address a browser fetches, or sends something to, without following a link."""

CSS_ADDRESS = re.compile(r"""url\(\s*(['"]?)(.*?)\1\s*\)|@import\s+(['"])(.*?)\3""", re.IGNORECASE)


def requests(page: Page) -> list[str]:
    """Every address the page makes the browser fetch: everything but the links a reader follows, and canonical or
    alternate links (such as the Atom feed link, #243), which name related addresses for crawlers and feed readers
    and which no browser fetches (#35). A link whose `rel` names any other word beside those two, as `canonical
    preload` or `alternate stylesheet` does, may be fetched for that word, and is counted (#133). A link with an
    `itemprop` and no `rel` states a value, the site's own address on the root, and asks for nothing (#842)."""
    found = []
    for element in page.all():
        rels = set((element.attrs.get("rel") or "").lower().split())
        non_fetching = rels <= {"canonical", "alternate"} if rels else "itemprop" in element.attrs
        for name, value in element.attrs.items():
            if value is None:
                continue
            if name in ("srcset", "imagesrcset"):
                found += [candidate.split()[0] for candidate in value.split(",") if candidate.strip()]
            elif name in LOADS or (element.tag == "link" and name == "href" and not non_fetching):
                found.append(value)
            elif name == "style":
                found += css_addresses(value)
        if element.tag == "style":
            found += css_addresses(element.text())
        if element.tag == "meta" and (element.attrs.get("http-equiv") or "").lower() == "refresh":
            found.append((element.attrs.get("content") or "").partition("=")[2])
    return found


def css_addresses(css: str) -> list[str]:
    """Every address the stylesheet `css` fetches. A `url()` of a fragment alone, as `url(#dot)`, names an element of
    the page itself, the marker at the end of each row's line of its stars (#477), and fetches nothing."""
    found = [match.group(2) or match.group(4) for match in CSS_ADDRESS.finditer(css)]
    return [address for address in found if not address.strip().startswith("#")]


def on_this_site(address: str) -> bool:
    parts = urlsplit(address.strip())
    return parts.scheme == "data" or not (parts.scheme or parts.netloc)


def page_weight(out: Path, path: str, page: Page) -> int:
    """The page's bytes, and those of each file on this site that it makes the browser fetch."""
    files = [address for address in requests(page) if not address.strip().startswith("data:")]
    folder = (out / path).parent
    return len(page.html.encode("utf-8")) + sum(
        ((out / address.lstrip("/")) if address.startswith("/") else (folder / address)).stat().st_size
        for address in files
    )


def assert_no_script_but_the_sites_own(test: unittest.TestCase, page: Page) -> None:
    """The page carries at most one script, written in it, and nothing else that runs one: no handler in an attribute
    and no javascript: address. Its policy forbids every script but that one, which it names by its hash. `PageWeight`
    holds this of the example's pages, and tests/test_published_boards.py of every page built from site-data/."""
    test.assertLessEqual(len(page.all("script")), 1)
    test.assertEqual([script.attrs for script in page.all("script")], [{}] * len(page.all("script")))
    attributes = [(name, value or "") for element in page.all() for name, value in element.attrs.items()]
    test.assertEqual([name for name, _ in attributes if name.startswith("on")], [])
    test.assertEqual([value for _, value in attributes if value.strip().lower().startswith("javascript:")], [])
    test.assertTrue(page.policy().startswith("default-src 'none';"), page.policy())
    if page.all("script"):
        (source,) = page.directives()["script-src"]  # one source: the script's hash
        test.assertRegex(source, r"^'sha256-[A-Za-z0-9+/]{43}='$")
    else:
        test.assertNotIn("script-src", page.directives())


def assert_no_notes_on_the_stylesheet_or_the_script(test: unittest.TestCase, page: Page) -> None:
    """The page's stylesheet and its script carry no comment. `PageWeight` holds this of the example's pages, and
    tests/test_published_boards.py of every page built from site-data/."""
    (style,) = page.all("style")
    test.assertNotIn("/*", "".join(style.children))
    for script in page.all("script"):
        test.assertNotRegex("".join(script.children), r"(?m)^\s*//|\s//\s")  # a note on its own line or after code


LONGEST_NUMBERS = {
    "baseline": 0.0,
    "divided_by": 3.943,
    "recent_stars": 29869,
    "recent_days": 2,
    "days_left_out": 0,
    "excess": 29861.114,
    "score": 29869 / 2 / 3.943,
    "recent_forks": 2773,
}
"""The numbers of the row whose reason is the longest the site writes for any of formula 3's 32,178 rows from 29 July
to 29 November 2026, 53 bytes: a repository with no count before its recent days, held to the pace for its size
alone, whose line gives five figures of stars above its own trend and four of its multiple. Formula 3
(AndrewGodlewsky/RisingRepos#339) took the place of formula 2, whose made-up rows the build refused once the example
was formula 3's, so the owner let this file change for #428, on 5 December 2026, which AndrewGodlewsky/RisingRepos#339
records: the rows are formula 3's, its longest, and the test still weighs a board of them against the same limits."""


LONGEST_SECTION = 10
"""The items the made-up boards list in each section beside the board (#622). The most a board day had listed by
27 December 2026 was 6 in Climbing steadily and 8 in Just launched, both on 23 December."""


LICENSES = ["MIT", "Apache-2.0", None, "GPL-3.0", "NOASSERTION"]


LONGEST_ABOUT = {
    "license": "BSD-3-Clause-Clear",
    "created_at": "2024-03-21T09:30:00Z",
    "pushed_at": "2026-10-31T18:47:03Z",
}
"""The longest a row's licence and its two times are in practice, which the made-up rows of the largest board carry
(AndrewGodlewsky/RisingRepos#205). The contract sets no length on a licence, only its characters, and the longest of
the 33 licence ids in the 41,339 rows of site-data/ from 29 July to 30 December 2026 is this one, of 18 characters. The
contract gives both times as YYYY-MM-DDTHH:MM:SSZ, 20 characters, and every one of those rows gives both, so neither is
null here. Each falls on a day of the month of two figures, so that the date an opened row gives it is as long as
such a date gets."""


def varied_history(row: dict) -> list[int | None]:
    """A star history that varies as the published boards' do (#477), by the row's rank, ending at its stars: of
    their 36,046 rows on 13 December 2026, a quarter were counted for 7 days or fewer, most of the rest for 30 or
    31, and 43 in 100 had a day with no count between two that had one. So one row in four is counted for its last 4
    days alone, one for 12 days with a day uncounted, one for all 31, and one for all but three days. Each day gains
    a different count, about its recent pace, as a real repository's days do. Its last four days always have a
    count, as a ranked row's recent days have."""
    per_day = max(min(row["recent_stars"] // row["recent_days"], row["stars"] // 62), 1)
    history: list[int | None] = [row["stars"]]
    for day in range(30, 0, -1):
        history.insert(0, max(history[0] - per_day * (1 + (row["rank"] * 7 + day * 13) % 9) // 5, 1))
    kind = row["rank"] % 4
    if kind == 1:
        history[:27] = [None] * 27
    elif kind == 0:
        history[:19] = [None] * 19
        history[23] = None
    elif kind == 3:
        for day in (6, 7, 19):
            history[day] = None
    return history


def longest_history(stars: int) -> list[int]:
    """A star history whose line is the longest a row writes, ending at `stars` (P4): counted all 31 days, its count
    rising over them and swinging up and down each day by more than its rise, so that every step of its line is two
    figures long."""
    return [stars - 4000 * (30 - day) + (150_000 if day % 2 else 0) for day in range(31)]


def with_redesign_fields(row: dict, history: list[int | None] | None = None) -> dict:
    """`row` with the fields that AndrewGodlewsky/RisingRepos#193 to #197 added to a row: its star history,
    `history` or one that varies as real ones do (`varied_history`), the gains that history gives, a license, and when
    the repository was created and last pushed to; and its pace for size, which formula 3 added (#428), from its count
    where its recent days start; and no activity, as a row of a board published before AndrewGodlewsky/RisingRepos#405
    read it carries, and no contributors, as one read before AndrewGodlewsky/RisingRepos#426 carries. Its owner is an
    organisation for four rows in ten, about as on a published board, in no order, so that the owners pack as real
    ones do and the board offers its Ownership menu (#637, #622). The page shows the day's gain and the line of the star
    history (#477); the rest is in the board day's history.json. They are worked out from the row, not drawn, so a
    seeded generator draws the rows it drew before them."""
    history = history or varied_history(row)

    def since(days: int) -> int | None:
        return None if history[30 - days] is None else history[30] - history[30 - days]

    return {
        **row,
        "license": LICENSES[row["rank"] % len(LICENSES)],
        "created_at": "2024-03-01T09:30:00Z",
        "pushed_at": "2026-11-09T18:47:03Z",
        "star_history": history,
        "gained_1_day": since(1),
        "gained_7_days": since(7),
        "gained_30_days": since(30),
        "pace_for_size": row["recent_stars"] / row["recent_days"] / max(history[30 - row["recent_days"]], 1) ** 0.75,
        "activity": None,
        "owned_by_organisation": random.Random(row["rank"]).random() < 0.4,
        "contributors": None,
    }


def with_sections(board: dict, described: list[str]) -> dict:
    """`board` with `LONGEST_SECTION` items in each section beside it, made from the example's one item in each, with
    the descriptions `described` gives, Climbing steadily's and then Just launched's (#622)."""
    descriptions = iter(described)
    sections = {}
    for place, key in enumerate(SECTION_FIELDS):
        (example,) = board[key]
        sections[key] = [
            {
                **example,
                "rank": rank,
                "github_id": 800000000 + 1000 * place + rank,
                "full_name": f"rising-repos-example/a-made-up-repository-beside-the-board-{key}-{rank:02d}",
                "description": next(descriptions),
                "language": "Jupyter Notebook",
            }
            for rank in range(1, LONGEST_SECTION + 1)
        ]
    return {**board, **sections}


def largest_board(board: dict) -> dict:
    """`board` with as many rows as the largest published and with its sections at their longest, each row and each
    item as long as it can be, which the size test holds each page of to its limit."""
    rows = made_up_rows(LARGEST_BOARD)
    return {**with_sections(board, [rows[0]["description"]] * 2 * LONGEST_SECTION), "rows": rows}


def long_board(board: dict) -> dict:
    """`board` with `WIRE_ROWS` typical rows and with its sections at their longest, whose root the size test holds to
    its gzipped budget. An item's description is a typical row's, from the rows after those, so that none is repeated
    and packed away."""
    rows = typical_rows(WIRE_ROWS + 2 * LONGEST_SECTION)
    described = [row["description"] for row in rows[WIRE_ROWS:]]
    return {**with_sections(board, described), "rows": rows[:WIRE_ROWS]}


def made_up_rows(count: int) -> list[dict]:
    """Rows as long as the contract lets a row be in practice: a description of the most characters it may hold,
    with characters that escaping makes longer, the numbers whose reason is the longest the site has written, and the
    fields of the redesign at their longest (AndrewGodlewsky/RisingRepos#205). Their star history is counted all 31
    days, and its line is the longest a row draws (#477). The gains that history gives, of 146,000 stars lost in a day,
    122,000 lost in 7, and 120,000 gained in 30, have as many figures as the longest of site-data/'s rows from 29 July
    to 30 December 2026, of 52,324, 243,549, and 267,384 stars, or one more. Their licence and their two times are
    `LONGEST_ABOUT`'s."""
    description = ("A made-up row of the largest board, with <markup> & characters escaping lengthens. " * 5)[:349]
    return [
        with_redesign_fields(
            {
                "rank": rank,
                "github_id": 900000000 + rank,
                "full_name": f"rising-repos-example/a-made-up-repository-of-the-largest-board-{rank:03d}",
                "description": description + "…",
                "language": "Jupyter Notebook",
                "stars": 123456 + rank,
                **LONGEST_NUMBERS,
            },
            longest_history(123456 + rank),
        )
        | LONGEST_ABOUT
        for rank in range(1, count + 1)
    ]


def summarise_at_length(data: Path, rows: list[dict]) -> None:
    """Give every row a summary whose headline is as long as the contract lets one be, 1,000 characters, with
    characters that escaping makes longer, in the example's month of summaries (#487). A row with a summary shows its
    headline, cut to 350 characters, in place of its description, and a page its script runs keeps the description
    beside it for the search, so a summarised row carries both."""
    headline = ("A made-up headline of the largest board, with <markup> & characters escaping lengthens. " * 12)[:1000]
    shard_path = data / "summaries" / "months" / "2026-11" / "summaries.json"
    shard = read_json(shard_path)
    ids = {row["github_id"] for row in rows}
    # The example summarises two of the made-up board's ids already, and each id is summarised once.
    shard["summaries"] = [item for item in shard["summaries"] if item["github_id"] not in ids]
    for row in rows:
        shard["summaries"].append(
            {
                "github_id": row["github_id"],
                "board_day": "2026-11-09",
                "headline": headline,
                "what_it_is": "What it is.",
                "how": "How it works.",
                "groups": ["none_fit"],
                "model": "meta/muse-ember",
                "summarised_at": "2026-11-09T12:00:00Z",
            }
        )
    shard["summaries"].sort(key=lambda item: item["github_id"])
    write_json(shard_path, shard)


def typical_numbers(draw: random.Random) -> dict:
    """A rising row's numbers as formula 3 works them out (AndrewGodlewsky/RisingRepos#339), drawn at random to the
    spread its 32,178 rows from 29 July to 29 November 2026 had. They were drawn to formula 2's until the owner let
    this file change for #428, on 5 December 2026, as AndrewGodlewsky/RisingRepos#339 records. The usual pace a score
    divides by was a star a day or more for 96 in 100, at a median
    of 4.9, 36 at the 90th percentile, and 228 at the 99th, and under it, down to 0.4, for the rest; one row in 26 was
    read over three recent days; and every row gained 20 new stars or more. The scores had a median of 5.8, 30 at the
    90th percentile, and 211 at the 99th, which the draw formula 2's were made with, at 7.6, 29, and 105, stands near.
    A row's page shows its usual pace and not its own, so its own is taken as its usual, and each is a whole number of
    stars over 21 days, which leaves the long decimals the files carry."""
    kind = draw.random()
    if kind < 0.964:
        divided_by = max(round(10 ** abs(draw.gauss(0, 0.95)) * 21), 21) / 21
    else:
        divided_by = draw.randint(9, 20) / 21
    days = 3 if draw.random() < 0.039 else 2
    recent_stars = max(round(3 * 10 ** abs(draw.gauss(0, 0.6)) * divided_by * days), 20)
    return {
        "baseline": divided_by,
        "divided_by": divided_by,
        "recent_stars": recent_stars,
        "recent_days": days,
        "days_left_out": 0,
        "excess": recent_stars - divided_by * days,
        "score": recent_stars / days / divided_by,
        "recent_forks": 1,
    }


def typical_rows(count: int) -> list[dict]:
    """Rows of about the length that formula 3's rows have, from a seeded generator, so every run builds the same
    page. Each description is 105 characters, about the mean among those rows that have one, and the names and words
    are random letters, which gzip packs less tightly than the prose of a real description."""
    draw = random.Random(47)
    letters = "abcdefghijklmnopqrstuvwxyz"
    languages = ["Python", "TypeScript", "Go", "Rust", "C++", "Java", "Shell", None]

    def word() -> str:
        return "".join(draw.choice(letters) for _ in range(draw.randint(2, 9)))

    def text(length: int) -> str:
        words = []
        while len(" ".join(words)) < length:
            words.append(word())
        return " ".join(words)[: length - 1].rstrip().capitalize() + "."

    return [
        with_redesign_fields(
            {
                "rank": rank,
                "github_id": 700000000 + rank,
                "full_name": f"{word()}-{word()}/{word()}-{word()}",
                "description": text(105),
                "language": draw.choice(languages),
                "stars": draw.randrange(200, 250_000),
                **typical_numbers(draw),
            }
        )
        for rank in range(1, count + 1)
    ]


class PageWeight(BuildTest):
    def assert_whole(self, root: Page) -> None:
        """The made-up board's root draws its two sections at their longest and the Ownership menu, so that a field the
        made-up board lacks cannot leave a part of the page unweighed (#622)."""
        items = [len(section.all("li")) for section in root.all("section") if section.attrs.get("id") in SECTION_FIELDS]
        self.assertEqual(items, [LONGEST_SECTION] * len(SECTION_FIELDS))
        self.assertIn("owner", [menu.attrs.get("id") for menu in root.all("select")])

    def test_no_page_carries_a_script_but_the_sites_own_and_each_page_forbids_every_other(self):
        """The site's one script is site.js, inline, and the policy lets it run by its hash alone.
        tests/test_old_board.py checks the hash, and which parts of it each page carries."""
        for path, page in self.build_pages().items():
            with self.subTest(path):
                assert_no_script_but_the_sites_own(self, page)

    def test_no_page_carries_the_notes_on_its_stylesheet_or_its_script(self):
        """They are Jinja comments, which the build leaves out (AndrewGodlewsky/RisingRepos#199): as CSS and JS
        comments they took 9,531 bytes of a board's page, and 4,044 of the long board's root gzipped below."""
        for path, page in self.build_pages().items():
            with self.subTest(path):
                assert_no_notes_on_the_stylesheet_or_the_script(self, page)
                self.assertNotIn("{#", page.html)

    def test_no_page_requests_anything_from_another_site(self):
        for path, page in self.build_pages().items():
            with self.subTest(path):
                self.assertEqual([address for address in requests(page) if not on_this_site(address)], [])

    def test_each_page_of_the_example_is_within_the_size_limit(self):
        for path, page in self.build_pages().items():
            with self.subTest(path):
                self.assertLessEqual(page_weight(self.out, path, page), SIZE_LIMIT)

    def test_each_page_of_the_largest_board_published_is_within_the_size_limit(self):
        board = largest_board(read_json(self.board_file()))
        self.write_board(board)
        summarise_at_length(self.data, board["rows"])
        pages = self.build_pages()
        more_path = board_day_more_page("2026-11-09")
        more_rows = read_json(self.out / board_day_page("2026-11-09").replace("index.html", "more-rows.json"))["rows"]
        self.assertEqual(len(pages[BOARD].rows()), INITIAL_ROWS)
        self.assertEqual(len(pages[board_day_page("2026-11-09")].rows()), INITIAL_ROWS)
        self.assertEqual(len(pages[more_path].rows()), LARGEST_BOARD - INITIAL_ROWS)
        self.assertEqual(len(more_rows), LARGEST_BOARD - INITIAL_ROWS)
        self.assert_whole(pages[BOARD])
        for path, page in pages.items():
            with self.subTest(path):
                self.assertLessEqual(page_weight(self.out, path, page), SIZE_LIMIT)

    def test_a_long_boards_root_stays_within_its_transfer_budget_once_gzipped(self):
        """AndrewGodlewsky/RisingRepos#122 and #199. gzip at level 6 packs it a little less tightly than the server
        does. The budget is no lower than the eval's own limit, which a root of the real board meets."""
        self.assertGreaterEqual(
            WIRE_BUDGET, max(limits.limit(f"eval.{profile}.transfer_size") for profile in ("phone", "desktop"))
        )
        self.write_board(long_board(read_json(self.board_file())))
        pages = self.build_pages()
        more_path = board_day_more_page("2026-11-09")
        more_rows = read_json(self.out / board_day_page("2026-11-09").replace("index.html", "more-rows.json"))["rows"]
        self.assertEqual(len(pages[BOARD].rows()), INITIAL_ROWS)
        self.assertEqual(len(pages[more_path].rows()), WIRE_ROWS - INITIAL_ROWS)
        self.assertEqual(len(more_rows), WIRE_ROWS - INITIAL_ROWS)
        self.assert_whole(pages[BOARD])
        packed = gzip.compress((self.out / BOARD).read_bytes(), compresslevel=6, mtime=0)
        self.assertLess(len(packed), WIRE_BUDGET)


class TheChecks(unittest.TestCase):
    """The two checks above, on pages written to break them, since the built pages give them nothing to find."""

    def test_the_check_for_requests_finds_each_address_on_another_site_and_no_link(self):
        page = Page(
            '<html><head><link rel="preconnect" href="https://fonts.example">'
            "<style>@font-face { src: url(https://fonts.example/a.woff2) } @import 'https://cdn.example/x.css';</style>"
            '</head><body><img srcset="https://img.example/a.png 2x, b.png 1x"><a href="https://github.com/o/n">o/n</a>'
            "</body></html>"
        )
        self.assertEqual(
            [address for address in requests(page) if not on_this_site(address)],
            [
                "https://fonts.example",
                "https://fonts.example/a.woff2",
                "https://cdn.example/x.css",
                "https://img.example/a.png",
            ],
        )

    def test_a_canonical_or_alternate_link_is_counted_once_when_its_rel_also_names_a_word_that_downloads(self):
        """A plain one is fetched by no browser, and is not counted (#35, #243, #133)."""
        for rel, counted in (
            ("canonical", 0),
            ("alternate", 0),
            ("canonical preload", 1),
            ("alternate stylesheet", 1),
        ):
            with self.subTest(rel=rel):
                page = Page(f'<html><head><link rel="{rel}" href="https://cdn.example/a"></head><body></body></html>')
                self.assertEqual(requests(page), ["https://cdn.example/a"] * counted)

    def test_the_size_counts_each_file_on_this_site_that_a_page_loads(self):
        out = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (out / "day").mkdir()
        (out / "site.css").write_bytes(b"a" * 100)
        (out / "day" / "day.css").write_bytes(b"b" * 50)
        html = (
            '<html><head><link rel="stylesheet" href="/site.css"><link rel="stylesheet" href="day.css">'
            '<link rel="icon" href="data:,"><style>path { marker-end: url(#dot) }</style></head><body></body></html>'
        )
        # A url() of a fragment alone names an element of the page, and loads no file (#477).
        self.assertEqual(page_weight(out, "day/index.html", Page(html)), len(html) + 150)


if __name__ == "__main__":
    unittest.main()
