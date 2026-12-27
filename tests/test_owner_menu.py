"""The Owner menu: a board narrowed to the repositories an organisation owns, or to those a person owns (#637).

A board mixes the projects of companies and foundations with those of one person, and only an opened row said which a
repository was. Each row's file says whether an organisation owns its repository, and the menu narrows the board by it:
Any owner, Organisations, and People. It stands after the Age menu, at the end of All and New's group, and is built as
that menu is: the rows' owners are one attribute of the table, and a line under the filter says the choice in words.

The newest board here has the ten rows of `tests/test_age_menu.py`, some an organisation's, some a person's, and two
whose file does not say. What the menu does to them is for a browser to say, so most of these open the pages in the
Chrome the machine already has, with the clock at the newest board's publish time, so that no page hides its board.
"""

import gzip
import itertools
import random
import unittest
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlencode, urlparse

from helpers import BuildTest, Page, read_json, write_json
from test_age_menu import AGES, BANDS, EARLIER, EARLIER_RANKS, FACTS, MOVE, NEWEST, write_boards, written
from test_colour import contrast, rgb
from test_page_weight import (
    LARGEST_BOARD,
    SIZE_LIMIT,
    WIRE_BUDGET,
    WIRE_ROWS,
    made_up_rows,
    page_weight,
    summarise_at_length,
    typical_rows,
)

from sitebuild import BOARD, board_day_page
from sitework.layout import chrome, published, served

OWNERS = {"org": [1, 4, 6], "person": [2, 3, 5, 9, 10]}
"""The ranks of the newest board that each owner leaves, by its word in the address. No file says who owns 7 or 8."""

NO_OWNER = "2026-11-07"
"""A board day whose rows name no owner, as every board had before RisingRepos read one."""

OFFERED = [("", "Any owner"), ("org", "Organisations"), ("person", "People")]
"""The menu's options: each value, which the address holds, and its words."""

SAID = {"org": "owned by an organisation", "person": "owned by a person"}
"""How the line under the filter says each owner."""

EVERY = list(range(1, 11))

SEEN = """() => ({
  shown: [...document.querySelectorAll("table.chart > tbody > tr")].filter((row) => !row.hidden)
    .map((row) => Number(row.querySelector("td.rk").textContent)),
  all: document.getElementById("count-all").textContent,
  fresh: (document.getElementById("count-new") || {}).textContent,
  heard: document.getElementById("shown").textContent,
  said: document.getElementById("none-shown").hidden ? null : document.querySelector("#none-shown p").textContent,
  owner: (document.getElementById("owner") || {}).value,
  search: location.search,
})"""
"""The ranks of the rows shown, in the order shown, what All, New, and the filter's live region say, the line that says
nothing matches when it is shown, the owner chosen, and the address's query."""

LINE = """() => {
  const line = document.getElementById("owner-note");
  if (!line || !line.getClientRects().length) return null;
  const filter = document.querySelector(".toolbar").getBoundingClientRect();
  const board = document.querySelector("table.chart").getBoundingClientRect();
  const drawn = line.getBoundingClientRect();
  return {
    text: line.innerText.replace(/\\s+/g, " ").trim(),
    under: drawn.top >= filter.bottom && drawn.bottom <= board.top,
    live: !!line.closest("[aria-live]"),
  };
}"""
"""What the line about the chosen owner says, whether it lies under the filter and over the board, and whether a screen
reader hears it as it changes. Nothing when it is not drawn."""

LAID = """() => {
  for (const count of document.querySelectorAll("#count-all, #count-new")) count.textContent = "353";
  const filter = document.querySelector(".toolbar");
  const box = (element) => element.getBoundingClientRect();
  const drawn = [...filter.querySelectorAll(":scope > .segments, :scope > .lang-menu, :scope > select")]
    .filter((control) => control.getClientRects().length);
  return {
    middles: drawn.map((control) => Math.round(box(control).top + box(control).height / 2)),
    group: Math.round(box(document.getElementById("kinds")).height),
    kinds: Math.round(box(document.getElementById("kinds")).top),
    layout: Math.round(box(document.getElementById("layout")).top),
    short: Math.round(box(filter).right - box(document.getElementById("layout")).right),
    height: Math.round(box(filter).height),
    over: document.documentElement.scrollWidth - innerWidth,
  };
}"""
"""Where the filter's controls lie, with All and New counting as many as on a published board of three figures, since
their counts take room beside the menu: the middle of each, the height of All and New's group, the tops of that group
and of List and Cards, how far short of the filter's right edge List and Cards end, how tall the filter is, and how far
the page reaches past the window."""

SPARE = """() => {
  const menu = document.getElementById("owner");
  const style = getComputedStyle(menu);
  const words = document.createElement("span");
  words.style.cssText = "position: absolute; white-space: nowrap; font: " + style.font;
  words.textContent = menu.options[menu.selectedIndex].text;
  document.body.append(words);
  const wide = words.getBoundingClientRect().width;
  words.remove();
  return menu.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight) - wide;
}"""
"""How much wider the closed Owner menu is inside than the words of the option chosen, in pixels."""

LOOK = """() => {
  const look = (element) => [getComputedStyle(element).backgroundColor, getComputedStyle(element).color];
  return {
    owner: look(document.getElementById("owner")),
    pressed: look(document.querySelector('#kinds button[aria-pressed="true"]')),
    plain: look(document.querySelector('#kinds button[aria-pressed="false"]')),
  };
}"""
"""The background and the ink of the Owner menu, of the pressed button of All and New, and of the other."""

LISTED = """() => [...document.querySelectorAll("#owner option")].map((option) => {
  const style = getComputedStyle(option);
  return [option.textContent, style.color, style.backgroundColor];
})"""
"""Each option of the Owner menu, as its open list draws it: its words, its ink, and its background."""

BEFORE_THE_SCRIPT = """document.addEventListener("DOMContentLoaded", () => {
  const line = document.getElementById("owner-note");
  window.drawnFirst = {
    line: line && line.getClientRects().length ? line.innerText.replace(/\\s+/g, " ").trim() : null,
    owner: document.getElementById("owner").value,
  };
}, { once: true });"""
"""Run before the page's own script, so that its listener is the first the parsed page calls: what the line about an
owner says before the board's script has read the address, and what the Owner menu holds."""


def owned(ranks: dict[str, list[int]], rank: int) -> bool | None:
    """A row's `owned_by_organisation`, by its rank and the ranks each owner has."""
    return True if rank in ranks["org"] else False if rank in ranks["person"] else None


def with_owners(rows: list[dict]) -> list[dict]:
    """The rows of the size tests with an owner named for each, which theirs do not name: four in ten an
    organisation's, about as on a published board, in no order, so that the owners pack as real ones do (P4)."""
    draw = random.Random(637)
    return [{**row, "owned_by_organisation": draw.random() < 0.4} for row in rows]


def write_owned_boards(test: BuildTest) -> None:
    """Write the boards of `tests/test_age_menu.py` with an owner for each row, and one more, older than both, whose
    rows name none."""
    write_boards(test)
    newest, earlier = read_json(test.board_file(NEWEST)), read_json(test.board_file(EARLIER))
    for row in newest["rows"]:
        row["owned_by_organisation"] = owned(OWNERS, row["rank"])
    for row, rank in zip(earlier["rows"], EARLIER_RANKS, strict=True):
        row["owned_by_organisation"] = owned(OWNERS, rank)
    write_json(test.board_file(NEWEST), newest)
    write_json(test.board_file(EARLIER), earlier)
    test.board_file(NO_OWNER).parent.mkdir(parents=True, exist_ok=True)
    at = "2026-11-08T00:41:07Z"
    old = {**earlier, "board_day": NO_OWNER, "published_at": at, "daily_job_started_at": at}
    write_json(
        test.board_file(NO_OWNER), {**old, "rows": [{**row, "owned_by_organisation": None} for row in earlier["rows"]]}
    )
    index = read_json(test.index)
    entry = {"board_day": NO_OWNER, "row_count": len(earlier["rows"])}
    write_json(test.index, {**index, "board_days": [*index["board_days"], entry]})


class TheMenu(BuildTest):
    def built(self) -> Page:
        """The newest board's page at the root, built from the boards `write_owned_boards` writes."""
        write_owned_boards(self)
        return self.build_pages()["index.html"]

    def test_all_and_new_end_in_a_menu_named_owner_offering_any_owner_organisations_and_people(self):
        page = self.built()
        (kinds,) = [element for element in page.all("div") if element.attrs.get("id") == "kinds"]
        controls = [element for element in kinds.all() if element.tag in ("button", "select")]
        self.assertEqual([control.attrs.get("id") for control in controls][-2:], ["age", "owner"])
        (label,) = [element for element in page.all("label") if element.attrs.get("for") == "owner"]
        self.assertEqual(label.text(), "Owner")
        options = controls[-1].all("option")
        self.assertEqual([(option.attrs.get("value"), option.text()) for option in options], OFFERED)

    def test_a_row_whose_owner_is_known_carries_only_the_attributes_it_did(self):
        rows = self.built().rows()
        self.assertEqual(len(rows), 10)
        for row in rows:
            with self.subTest(row.text()[:20]):
                self.assertLessEqual(set(row.attrs), {"role", "data-o", "data-l"})

    def test_the_root_of_a_long_board_that_names_each_rows_owner_stays_within_its_gzipped_budget(self):
        """The size tests' own 713 rows name no owner, so their root draws no Owner menu (P4)."""
        self.write_board({**read_json(self.board_file()), "rows": with_owners(typical_rows(WIRE_ROWS))})
        self.build_pages()
        root = (self.out / BOARD).read_bytes()
        self.assertIn(b"<select id=owner", root)
        self.assertLess(len(gzip.compress(root, compresslevel=6, mtime=0)), WIRE_BUDGET)


class Browsing(BuildTest):
    @classmethod
    def serve(cls, write) -> None:
        """Build once the boards that `write` writes, and serve them to every test of the class in one Chrome, as
        `tests/test_age_menu.py` does (#213)."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        write(shared)
        cls.pages = shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def open(
        self,
        path: str = "index.html",
        query: str = "",
        dark: bool = False,
        width: int = 1440,
        scripts: bool = True,
        first: str = "",
    ):
        """The page at `path`, with `query` as its address's query, in the light theme or the dark, on a screen
        `width` pixels wide, with scripts on or off, and with the clock at the newest board's publish time. `first`,
        when given, is a script the browser runs before any of the page's own."""
        page = self.browser.new_page(
            viewport={"width": width, "height": 900},
            color_scheme="dark" if dark else "light",
            reduced_motion="reduce",
            java_script_enabled=scripts,
        )
        page.set_default_timeout(10_000)
        self.addCleanup(page.close)
        if first:
            page.add_init_script(first)
        page.clock.set_fixed_time(datetime.fromisoformat(published(self.built)) + timedelta(minutes=5))
        page.goto(f"{self.site}/{path.removesuffix('index.html')}{query}", wait_until="load")
        return page


class InABrowser(Browsing):
    @classmethod
    def setUpClass(cls):
        cls.serve(write_owned_boards)

    def test_choosing_an_owner_shows_only_its_rows_with_their_ranks_and_all_and_new_count_them(self):
        for view in ("", "?view=cards"):
            page = self.open(query=view)
            for owner, ranks in OWNERS.items():
                with self.subTest(owner, view=view):
                    page.select_option("#owner", owner)
                    seen = page.evaluate(SEEN)
                    self.assertEqual(seen["shown"], ranks)
                    self.assertEqual(seen["all"], str(len(ranks)))
                    self.assertEqual(seen["fresh"], str(len([rank for rank in ranks if rank not in EARLIER_RANKS])))
                    self.assertEqual(seen["heard"], f"{len(ranks)} of 10 shown")
            page.select_option("#owner", "")
            seen = page.evaluate(SEEN)
            self.assertEqual((seen["shown"], seen["all"], seen["fresh"]), (EVERY, "10", "8"))

    def test_an_owner_with_new_a_band_an_age_a_language_and_a_search_shows_the_rows_all_let_by(self):
        page = self.open()
        facts = page.evaluate(FACTS)
        bands = page.evaluate(BANDS)

        def band_of(stars: int) -> str:
            return next(band["word"] for band in bands if band["below"] is None or stars < band["below"])

        band = band_of(facts[0]["stars"])
        language = next(row["language"] for row in facts if row["language"])
        word = facts[2]["words"].split()[0]
        values = {
            "owner": ["org", "person"],
            "age": ["", "1y", "5y"],
            "show": ["", "new"],
            "band": ["", band],
            "lang": ["", language],
            "q": ["", word],
        }
        left = set()
        for chosen in itertools.product(*values.values()):
            view = {name: value for name, value in zip(values, chosen, strict=True) if value}
            with self.subTest(**view):
                expected = [
                    row["rank"]
                    for row in facts
                    if row["rank"] in OWNERS[view["owner"]]
                    and ("age" not in view or row["rank"] in AGES[view["age"]])
                    and ("show" not in view or row["fresh"])
                    and ("band" not in view or band_of(row["stars"]) == band)
                    and ("lang" not in view or row["language"] == language)
                    and ("q" not in view or word in row["words"])
                ]
                page.evaluate(MOVE, "?" + urlencode(view))
                self.assertEqual(page.evaluate(SEEN)["shown"], expected)
                left.add(tuple(expected))
        self.assertGreater(len(left), 4, "the filters leave too few different views to tell them apart")

    def test_the_owner_is_kept_in_the_address_and_chosen_again_from_it(self):
        page = self.open()
        for owner in OWNERS:
            page.select_option("#owner", owner)
            self.assertEqual(parse_qs(urlparse(page.url).query), {"owner": [owner]})
        page.go_back()
        seen = page.evaluate(SEEN)
        self.assertEqual((seen["owner"], seen["shown"]), ("org", OWNERS["org"]))
        page.go_forward()
        seen = page.evaluate(SEEN)
        self.assertEqual((seen["owner"], seen["shown"]), ("person", OWNERS["person"]))
        for owner, ranks in OWNERS.items():
            with self.subTest(owner):
                seen = self.open(query=f"?owner={owner}").evaluate(SEEN)
                self.assertEqual((seen["owner"], seen["shown"]), (owner, ranks))
        for unknown in ("company", "<b>", "ORG"):
            with self.subTest(unknown):
                seen = self.open(query="?" + urlencode({"owner": unknown})).evaluate(SEEN)
                self.assertEqual((seen["owner"], seen["shown"]), ("", EVERY))

    def test_the_links_to_another_board_day_carry_the_owner(self):
        links = self.open(board_day_page(EARLIER), "?owner=org").locator('[rel="next"], .latest, .earlier a')
        self.assertGreater(links.count(), 2)
        for href in [link.get_attribute("href") for link in links.all()]:
            with self.subTest(href):
                self.assertEqual(parse_qs(urlparse(href).query), {"owner": ["org"]})

    def test_a_row_with_no_owner_in_its_file_shows_under_any_owner_alone(self):
        page = self.open()
        unsaid = {7, 8}
        self.assertLessEqual(unsaid, set(page.evaluate(SEEN)["shown"]))
        for owner in OWNERS:
            with self.subTest(owner):
                page.select_option("#owner", owner)
                self.assertEqual(unsaid & set(page.evaluate(SEEN)["shown"]), set())
        page.select_option("#owner", "")
        self.assertLessEqual(unsaid, set(page.evaluate(SEEN)["shown"]))

    def test_a_board_whose_rows_name_no_owner_offers_no_menu_and_ignores_an_owner_in_the_address(self):
        self.assertEqual(self.open(board_day_page(EARLIER)).locator("#owner").count(), 1)
        page = self.open(board_day_page(NO_OWNER), "?owner=org")
        self.assertEqual(page.locator("#owner, label[for=owner]").count(), 0)
        self.assertEqual(page.evaluate(SEEN)["shown"], [1, 2])
        self.assertIsNone(page.evaluate(LINE))
        # The rest of the filter still works there.
        page.select_option("#age", "5y")
        self.assertEqual(page.evaluate(SEEN)["shown"], [2])

    def test_a_chosen_owner_is_said_under_the_filter_and_show_any_owner_keeps_the_rest_of_the_view(self):
        for width in (390, 1440):
            for owner, words in SAID.items():
                count = len(OWNERS[owner])
                said = {
                    "text": f"Only repositories {words}: {count} of 10. Show any owner",
                    "under": True,
                    "live": False,
                }
                with self.subTest(owner, width=width):
                    page = self.open(width=width)
                    self.assertIsNone(page.evaluate(LINE))
                    page.select_option("#owner", owner)
                    self.assertEqual(page.evaluate(LINE), said)
                    # An age and New beside it, whose line and rows stay when the owner is given back.
                    page = self.open(query=f"?show=new&age=1y&owner={owner}", width=width)
                    self.assertEqual(page.evaluate(LINE), said)
                    page.get_by_role("button", name="Show any owner", exact=True).click()
                    seen = page.evaluate(SEEN)
                    self.assertEqual((seen["owner"], seen["shown"]), ("", AGES["1y"]))
                    self.assertEqual(parse_qs(urlparse(page.url).query), {"show": ["new"], "age": ["1y"]})
                    self.assertIsNone(page.evaluate(LINE))
                    self.assertTrue(page.locator("#age-note").is_visible())
                    self.assertEqual(page.evaluate("() => document.activeElement.id"), "owner")

    def test_an_owner_in_the_address_draws_its_line_before_the_boards_script_runs(self):
        """P11: a line that opens with the page is drawn with it, and pushes down no row once the rows are drawn."""
        for owner, words in SAID.items():
            with self.subTest(owner):
                page = self.open(query=f"?owner={owner}", first=BEFORE_THE_SCRIPT)
                self.assertEqual(
                    page.evaluate("() => window.drawnFirst"),
                    {
                        "line": f"Only repositories {words}: {len(OWNERS[owner])} of 10. Show any owner",
                        "owner": "",
                    },
                )
        for unknown in ("company", "<b>", "ORG", ""):
            with self.subTest(unknown):
                page = self.open(query="?" + urlencode({"owner": unknown}), first=BEFORE_THE_SCRIPT)
                self.assertEqual(page.evaluate("() => window.drawnFirst"), {"line": None, "owner": ""})
                self.assertIsNone(page.evaluate(LINE))

    def test_when_nothing_matches_the_line_names_the_owner_and_clear_sets_any_owner(self):
        page = self.open(query="?show=new&age=5y&owner=person")
        seen = page.evaluate(SEEN)
        self.assertEqual(seen["shown"], [])
        self.assertEqual(
            seen["said"],
            "No repository on this board matches the filters: New, 5 years old or more, and owned by a person.",
        )
        page.locator("#none-shown button").click()
        seen = page.evaluate(SEEN)
        self.assertEqual((seen["owner"], seen["search"], seen["shown"]), ("", "", EVERY))

    def test_from_1024_px_the_menu_shows_the_chosen_owner_whole_and_the_filter_keeps_one_line(self):
        for width in (1024, 1280, 1440):
            for query in ("", "?owner=org", "?owner=person"):
                with self.subTest(query, width=width):
                    page = self.open(query=query, width=width)
                    self.assertGreaterEqual(page.evaluate(SPARE), 0)
                    laid = page.evaluate(LAID)
                    self.assertEqual(len(laid["middles"]), 5, laid)
                    self.assertEqual(len(set(laid["middles"])), 1, laid)
                    self.assertEqual((laid["group"], laid["short"], laid["over"]), (38, 0, 0), laid)

    def test_on_a_phone_the_owner_menu_adds_no_line_to_the_filter_whichever_owner_is_chosen(self):
        """List and Cards share All and New's line there (#270), which the menu's words would push them off."""
        for width in (390, 360):
            plain = self.open(board_day_page(NO_OWNER), width=width).evaluate(LAID)
            for query in ("", "?owner=org", "?owner=person"):
                with self.subTest(query, width=width):
                    page = self.open(query=query, width=width)
                    self.assertTrue(page.locator("#owner").is_visible())
                    laid = page.evaluate(LAID)
                    self.assertEqual(laid["kinds"], laid["layout"], laid)
                    self.assertEqual((laid["height"], laid["over"]), (plain["height"], 0), laid)

    def test_a_chosen_owner_gives_the_menu_the_pressed_look_and_its_open_list_meets_4_5_to_1(self):
        """The browser draws the open list apart from the page, so each option sets an opaque background of its own
        (P7)."""
        for dark in (False, True):
            page = self.open(dark=dark)
            for owner in ("", *OWNERS):
                with self.subTest(owner, dark=dark):
                    page.select_option("#owner", owner)
                    seen = page.evaluate(LOOK)
                    self.assertNotEqual(seen["pressed"], seen["plain"])
                    self.assertEqual(seen["owner"], seen["pressed"] if owner else seen["plain"])
                    listed = page.evaluate(LISTED)
                    self.assertEqual(len(listed), 3)
                    for words, ink, background in listed:
                        with self.subTest(words):
                            self.assertEqual(rgb(written(background))[1], 1.0, background)
                            self.assertGreaterEqual(contrast(written(ink), written(background)), 4.5)

    def test_with_scripts_off_no_owner_menu_and_no_line_is_drawn_and_every_row_is(self):
        page = self.open(query="?owner=org", scripts=False)
        self.assertEqual(page.locator("#owner").count(), 1)
        self.assertFalse(page.locator("#owner").is_visible())
        self.assertIsNone(page.evaluate(LINE))
        self.assertEqual(page.evaluate(SEEN)["shown"], EVERY)


class OnALongBoard(Browsing):
    @classmethod
    def setUpClass(cls):
        """A newest board of 70 rows, of which the page holds 50, whose every third row is an organisation's."""

        def write(test: BuildTest) -> None:
            write_boards(test)
            board = read_json(test.board_file(NEWEST))
            rows = [{**row, "owned_by_organisation": row["rank"] % 3 == 0} for row in typical_rows(70)]
            write_json(test.board_file(NEWEST), {**board, "rows": rows})
            index = read_json(test.index)
            index["board_days"][0]["row_count"] = len(rows)
            write_json(test.index, index)

        cls.serve(write)

    def test_an_owner_narrows_the_ranks_from_51_that_arrive_later(self):
        for how in ("in the menu", "in the address"):
            for owner, wanted in (("org", True), ("person", False)):
                with self.subTest(owner, chosen=how):
                    page = self.open(query=f"?owner={owner}" if how == "in the address" else "")
                    if how == "in the menu":
                        self.assertEqual(page.locator("table.chart > tbody > tr").count(), 50)
                        page.select_option("#owner", owner)
                    page.locator("table.chart:not([data-more]):not([aria-busy])").wait_for()
                    ranks = [rank for rank in range(1, 71) if (rank % 3 == 0) == wanted]
                    seen = page.evaluate(SEEN)
                    self.assertEqual((seen["shown"], seen["all"]), (ranks, str(len(ranks))))


class OnTheLargestBoard(Browsing):
    @classmethod
    def setUpClass(cls):
        """The size tests' board of the most rows, each at its longest, with an owner named for each, on a day that
        follows a board with rows, so that it tells which are New and its filter holds every control."""

        def write(test: BuildTest) -> None:
            write_boards(test)
            rows = with_owners(made_up_rows(LARGEST_BOARD))
            test.write_board({**read_json(test.board_file(NEWEST)), "rows": rows})
            summarise_at_length(test.data, rows)

        cls.serve(write)

    def test_each_page_of_the_largest_board_that_names_each_rows_owner_is_within_the_size_limit(self):
        self.assertIn("<select id=owner", self.pages[BOARD].html)
        for path, page in self.pages.items():
            with self.subTest(path):
                self.assertLessEqual(page_weight(self.built, path, page), SIZE_LIMIT)

    def test_the_filter_is_one_line_at_900_and_1024_px_and_at_768_px_only_list_and_cards_leave_the_first(self):
        """As it lay before the Owner menu came: at 768 px the Order menu ends the first line (#634)."""
        for width, first in ((768, 4), (900, 5), (1024, 5)):
            for query in ("", "?owner=org", "?owner=person&show=new"):
                with self.subTest(query, width=width):
                    page = self.open(query=query, width=width)
                    self.assertTrue(page.locator("#owner").is_visible())
                    self.assertTrue(page.locator("#count-new").is_visible())
                    laid = page.evaluate(LAID)
                    middles = laid["middles"]
                    self.assertEqual(
                        [middle == middles[0] for middle in middles], [True] * first + [False] * (5 - first)
                    )
                    self.assertEqual((laid["group"], laid["short"], laid["over"]), (38, 0, 0), laid)


if __name__ == "__main__":
    unittest.main()
