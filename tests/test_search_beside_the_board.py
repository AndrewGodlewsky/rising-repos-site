"""The board's search, and the two lists beside the board (#797).

A board day can list repositories the board does not rank, in Climbing steadily and in Just launched. The search read
the board's rows alone, so a reader who had just seen a repository in one of the lists searched for it and was told
that no repository on the board matches. Now a search shows the lists' matches too, in a part of their own under the
filter, "Also featured on this day", and changes nothing of the ranked rows or their counts.

What a search shows is for a browser to say, so these open the pages in the Chrome the machine already has. The newest
board has 60 rows, so its last ten come from a second file, and both lists. The day before has Climbing steadily alone,
and the day before that neither. A second build has the same rows and nothing in any list, which is what the rows and
the counts are held to.
"""

import unittest

from helpers import GITHUB, BuildTest, read_json, window
from test_progressive_board import make_rows

from sitebuild import board_day_page
from sitework.layout import chrome, published, served

NEWEST, OLDER, OLDEST = window("2026-11-09", 3)

RANKED_BOARD = "No repository on the ranked board matches the search"
THIS_BOARD = "No repository on this board matches the search"

MARKUP = 'Films a quokka <script>document.title = "ran"</script><b>all night</b>'

CLIMBING = [
    {"full_name": "steady-org/Quokka-Kit", "language": "Zig", "description": "Keeps the animals Happy"},
    {"full_name": "steady-org/bare", "language": "Zig", "description": None},
]
LAUNCHES = [
    {"full_name": "launch-org/camera", "language": "<i>Zig</i>", "description": MARKUP},
    *({"full_name": f"launch-org/filler-{n}", "language": None, "description": "One of many"} for n in range(8)),
]
OLDER_CLIMBING = [{"full_name": "older-org/numbat", "language": "Zig", "description": "Eats like a quokka"}]

SEEN = """() => {
  const part = document.getElementById("also");
  const none = document.getElementById("none-shown");
  const drawn = part && part.checkVisibility();
  return {
    items: !drawn ? [] : [...part.querySelectorAll("li")].filter((item) => item.checkVisibility()).map((item) => ({
      name: item.querySelector("a").textContent,
      href: item.querySelector("a").getAttribute("href"),
      list: item.querySelector(".from").textContent,
      what: (item.querySelector(".what") || {}).textContent,
      figures: item.querySelector(".fig").textContent,
    })),
    says: drawn ? part.querySelector("h3 + p").innerText : null,
    line: none.hidden ? null : none.querySelector("p").textContent,
  };
}"""
"""What the part shows of each repository in it, what it says of them all, and the line in place of the rows."""

RANKED = """() => ({
  rows: [...document.querySelectorAll("table.chart > tbody > tr")].filter((row) => !row.hidden)
    .map((row) => row.querySelector("td.rk").textContent + " " + row.querySelector(".re a").textContent),
  all: document.getElementById("count-all").textContent,
  fresh: document.getElementById("count-new").textContent,
  heard: document.getElementById("shown").textContent,
})"""
"""The ranked rows shown, each with its rank, and what All, New, and the filter's line for a screen reader say."""

BOXES = """() => {
  const box = (element) => {
    const drawn = element.getBoundingClientRect();
    return {left: drawn.left, right: drawn.right, top: drawn.top, bottom: drawn.bottom};
  };
  const part = document.getElementById("also");
  const list = part.querySelector("ul");
  const item = [...list.children].find((item) => !item.hidden);
  return {
    part: box(part),
    filter: box(document.querySelector(".toolbar")),
    board: box(document.querySelector("table.chart")),
    parts: [".what", ".fig", "button"].map((name) => box(item.querySelector(name))),
    list: list.clientHeight,
    held: list.scrollHeight,
    sideways: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""


HEARD = """document.addEventListener("DOMContentLoaded", () => {
  window.heard = [];
  const watch = new MutationObserver((changes) => changes.forEach(({ target }) => {
    window.heard.push([target.id, target.textContent]);
  }));
  ["shown", "also-said"].forEach((id) => watch.observe(document.getElementById(id), { childList: true }));
});"""
"""Keep each change of the two lines a screen reader is told, in turn, from before the board's script first runs."""


def holding(page, address: str) -> list:
    """Keep back every request the page makes to `address`, for the test to answer."""
    held = []
    page.route(address, lambda route: held.append(route))
    return held


class SearchBesideTheBoard(BuildTest):
    @classmethod
    def setUpClass(cls):
        """The two builds, each served once, and one Chrome for every test."""
        cls.sites = {}
        cls.ranked = make_rows(60)
        cls.ranked[1]["description"] = "Counts each quokka it meets."
        for build in ("lists", "bare"):
            shared = cls()
            shared.setUp()
            cls.addClassCleanup(shared.doCleanups)
            example = read_json(shared.board_file(NEWEST))
            shared.write_board({**example, "state": "rows", "holds": [], "missed_stars": [], "rows": cls.ranked})
            shared.write_window([NEWEST, OLDER, OLDEST], lambda place, day: cls.ranked[1:4])
            lists = {NEWEST: (CLIMBING, LAUNCHES), OLDER: (OLDER_CLIMBING, []), OLDEST: ([], [])}
            for day, (climbing, launches) in lists.items():
                board = {**read_json(shared.board_file(day)), "climbing": [], "launches": []}
                if build == "lists":
                    board["climbing"] = cls.items(example["climbing"][0], climbing, 700000000)
                    board["launches"] = cls.items(example["launches"][0], launches, 710000000)
                shared.write_board(board)
            shared.build_pages("--no-share-images")
            cls.sites[build] = cls.enterClassContext(served(shared.out))
            cls.clock = published(shared.out)
        cls.browser = cls.enterClassContext(chrome())

    @staticmethod
    def items(example: dict, said: list[dict], first: int) -> list[dict]:
        return [{**example, "rank": n + 1, "github_id": first + n, **item} for n, item in enumerate(said)]

    def page(self, *, width: int = 1440, height: int = 900, **settings):
        """A new page, its clock at the newest board's publish time."""
        page = self.browser.new_page(viewport={"width": width, "height": height}, **settings)
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(self.clock)
        return page

    def open(self, path: str = "", *, build: str = "lists", **settings):
        page = self.page(**settings)
        page.goto(f"{self.sites[build]}/{path}", wait_until="load")
        return page

    def settled(self, page) -> None:
        """Wait until a long board's later rows are in."""
        page.wait_for_function("() => !document.querySelector('table.chart').hasAttribute('data-more')")

    def search(self, page, words: str) -> dict:
        page.get_by_role("searchbox").fill(words)
        self.settled(page)
        return page.evaluate(SEEN)

    def names(self, seen: dict) -> list[str]:
        return [item["name"] for item in seen["items"]]

    def test_a_search_shows_the_matches_of_the_two_lists_each_with_its_list_and_as_a_ranked_row_is_matched(self):
        """Any case, all the words, in the name and the description together, and not in the language."""
        for width in (390, 1440):
            with self.subTest(width=width):
                page = self.open(width=width)
                self.assertEqual(self.names(page.evaluate(SEEN)), [])
                kit, camera = self.search(page, "QUOKKA")["items"]
                self.assertEqual(
                    (kit["name"], kit["href"], kit["list"], kit["what"]),
                    (
                        "steady-org/Quokka-Kit",
                        GITHUB + "steady-org/Quokka-Kit",
                        "Climbing steadily",
                        "Zig · Keeps the animals Happy",
                    ),
                )
                self.assertRegex(kit["figures"], r"stars in 2 days · .+ forks? · .+ stars$")
                self.assertEqual((camera["name"], camera["list"]), ("launch-org/camera", "Just launched"))
                self.assertEqual(self.names(self.search(page, "  happy   quokka ")), ["steady-org/Quokka-Kit"])
                self.assertEqual(self.names(self.search(page, "steady-org/bare")), ["steady-org/bare"])
                for words in ("zig", "happy camera", "numbat"):
                    self.assertEqual(self.names(self.search(page, words)), [], words)

    def test_the_ranked_rows_and_their_counts_are_what_the_same_search_gives_with_nothing_in_the_lists(self):
        for query in ("q=quokka", "q=happy", "q=org&show=new", "q=org&sort=small&view=cards", "q=filler&lang=Rust"):
            with self.subTest(query):
                ranked = []
                for build in ("lists", "bare"):
                    page = self.open(f"?{query}", build=build)
                    self.settled(page)
                    ranked.append(page.evaluate(RANKED))
                self.assertEqual(*ranked)

    def test_a_search_only_the_lists_match_says_that_no_repository_on_the_ranked_board_does(self):
        page = self.open()
        self.assertEqual(self.search(page, "happy")["line"], f"{RANKED_BOARD}.")
        page.get_by_role("combobox", name="Language").select_option("Rust")
        self.assertEqual(page.evaluate(SEEN)["line"], f"{RANKED_BOARD} among Rust.")
        self.assertEqual(self.search(page, "zig")["line"], f"{THIS_BOARD} among Rust.")
        self.assertIsNone(self.search(page, "finder-needle")["line"])

    def test_a_filter_leaves_the_lists_matches_and_the_part_says_that_the_filters_do_not_apply(self):
        plain = "Listed beside the board, with no rank and in none of its counts."
        for query, says in (
            ("", plain),
            ("&sort=small&view=cards", plain),
            ("&show=new", f"{plain} The filters do not apply here."),
            ("&lang=Rust", f"{plain} The filters do not apply here."),
            ("&band=3k-10k", f"{plain} The filters do not apply here."),
            ("&owner=org", f"{plain} The filters do not apply here."),
        ):
            with self.subTest(query):
                seen = self.open(f"?q=quokka{query}").evaluate(SEEN)
                self.assertEqual((len(seen["items"]), seen["says"]), (2, says))

    def test_each_way_of_clearing_the_search_takes_the_part_away_and_back_brings_it_again(self):
        ways = {
            "by hand": lambda page: page.get_by_role("searchbox").fill(""),
            "Escape": lambda page: page.get_by_role("searchbox").press("Escape"),
            "the button": lambda page: page.get_by_role("button", name="Clear search and filters").click(),
        }
        for way, clear in ways.items():
            with self.subTest(way):
                page = self.open()
                self.assertEqual(self.names(self.search(page, "happy")), ["steady-org/Quokka-Kit"])
                clear(page)
                seen = page.evaluate(SEEN)
                self.assertEqual((seen["items"], seen["says"], seen["line"]), ([], None, None))
                self.assertEqual(page.evaluate(RANKED)["all"], "60")
                if way != "by hand":
                    page.go_back()
                    self.assertEqual(self.names(page.evaluate(SEEN)), ["steady-org/Quokka-Kit"])

    def test_a_shared_search_shows_the_lists_matches_before_the_later_rows_and_no_match_only_once_they_are_in(self):
        """Opened at an address with a search, the page draws no row until the search is made, so that the part pushes
        down none (P11)."""
        for ends in ("in", "refused"):
            with self.subTest(ends):
                page = self.page(width=390, height=844)
                page.add_init_script(
                    "document.addEventListener('DOMContentLoaded', () => { window.first ="
                    " getComputedStyle(document.querySelector('table.chart')).visibility; });"
                )
                held = holding(page, "**/more-rows.json")
                with page.expect_request("**/more-rows.json"):
                    page.goto(f"{self.sites['lists']}/?q=happy", wait_until="load")
                self.assertEqual(page.evaluate("window.first"), "hidden")
                self.assertEqual(
                    page.evaluate("getComputedStyle(document.querySelector('table.chart')).visibility"), "visible"
                )
                seen = page.evaluate(SEEN)
                self.assertEqual((self.names(seen), seen["line"]), (["steady-org/Quokka-Kit"], None))
                (later,) = held
                if ends == "in":
                    later.continue_()
                else:
                    later.abort()
                page.wait_for_function("() => !document.getElementById('none-shown').hidden")
                seen = page.evaluate(SEEN)
                self.assertEqual((self.names(seen), seen["line"]), (["steady-org/Quokka-Kit"], f"{RANKED_BOARD}."))

    def test_a_screen_reader_is_told_how_many_are_also_featured_after_the_filters_own_count(self):
        """In the order the two lines change, which is the order they are read out in. The filter's count waits for a
        long board's later rows, on a visit's first search and at an address with a search, so the lists' waits too."""
        one = "1 repository also featured on this day"
        for query in ("", "?q=happy"):
            for ends, ranked in (("in", "0 of 60 shown"), ("refused", "0 of 50 shown")):
                with self.subTest(query, ends=ends):
                    page = self.page()
                    page.add_init_script(HEARD)
                    held = holding(page, "**/more-rows.json")
                    with page.expect_request("**/more-rows.json"):
                        page.goto(f"{self.sites['lists']}/{query}", wait_until="load")
                        if not query:
                            page.evaluate("heard.length = 0")
                            page.get_by_role("searchbox").fill("happy")
                    self.assertEqual(self.names(page.evaluate(SEEN)), ["steady-org/Quokka-Kit"])
                    self.assertEqual(page.evaluate("heard"), [])
                    (later,) = held
                    if ends == "in":
                        later.continue_()
                    else:
                        later.abort()
                    page.wait_for_function("() => !document.getElementById('none-shown').hidden")
                    self.assertEqual(page.evaluate("heard"), [["shown", ranked], ["also-said", one]])
        page = self.open()
        polite = page.locator("[aria-live=polite]")
        for words, heard in (
            ("happy", ["0 of 60 shown", one]),
            ("quokka", ["1 of 60 shown", "2 repositories also featured on this day"]),
            ("zig", ["0 of 60 shown", ""]),
            ("", ["All 60 shown", ""]),
        ):
            with self.subTest(words):
                self.search(page, words)
                self.assertEqual(polite.all_text_contents(), heard)

    def test_markup_in_the_words_of_a_repository_the_search_finds_is_shown_as_text(self):
        page = self.open("?q=quokka")
        self.assertEqual(page.evaluate(SEEN)["items"][1]["what"], f"<i>Zig</i> · {MARKUP}")
        self.assertEqual(page.locator("#also :is(script, b, i)").count(), 0)
        self.assertNotEqual(page.title(), "ran")

    def test_the_button_beside_a_match_opens_its_list_and_escape_gives_it_the_keyboard_back(self):
        for width in (390, 1440):
            for title in ("Climbing steadily", "Just launched"):
                with self.subTest(title, width=width):
                    page = self.open("?q=quokka", width=width)
                    button = page.get_by_role("button", name=f"Open {title}", exact=True)
                    button.focus()
                    button.press("Enter")
                    listed = page.get_by_role("region", name=title)
                    self.assertTrue(listed.is_visible())
                    page.keyboard.press("Escape")
                    self.assertFalse(listed.is_visible())
                    self.assertTrue(button.evaluate("button => button === document.activeElement"))

    def test_a_board_days_search_finds_only_what_its_own_lists_hold(self):
        older = self.open(f"{board_day_page(OLDER).removesuffix('index.html')}?q=quokka").evaluate(SEEN)
        self.assertEqual(
            [(item["name"], item["list"]) for item in older["items"]], [("older-org/numbat", "Climbing steadily")]
        )
        oldest = self.open(f"{board_day_page(OLDEST).removesuffix('index.html')}?q=numbat")
        self.assertEqual(oldest.evaluate(SEEN)["line"], f"{THIS_BOARD}.")
        self.assertEqual(oldest.locator("#also").count(), 0)

    def test_the_part_lies_between_the_filter_and_the_board_within_the_page_and_scrolls_past_half_the_window(self):
        for width in (320, 390, 768, 1440):
            for view in ("", "&view=cards"):
                with self.subTest(width=width, view=view):
                    page = self.open(f"?q=org{view}", width=width)
                    self.settled(page)
                    seen = page.evaluate(BOXES)
                    self.assertEqual(seen["sideways"], 0)
                    self.assertGreaterEqual(seen["part"]["top"], seen["filter"]["bottom"])
                    self.assertLessEqual(seen["part"]["bottom"], seen["board"]["top"])
                    self.assertEqual(
                        (seen["part"]["left"], seen["part"]["right"]), (seen["board"]["left"], seen["board"]["right"])
                    )
                    self.assertGreater(seen["held"], seen["list"])
                    self.assertLessEqual(seen["list"], 450)
                    what, figures, button = seen["parts"]
                    if width < 768:
                        self.assertLessEqual(what["bottom"], figures["top"])
                        self.assertLessEqual(figures["bottom"], button["top"])
                    else:
                        self.assertLess(button["top"], figures["bottom"])

    def test_with_scripts_off_the_part_does_not_show(self):
        page = self.open("?q=quokka", java_script_enabled=False)
        self.assertEqual(page.get_by_text("Also featured on this day").filter(visible=True).count(), 0)
        self.assertEqual(page.locator("table.chart > tbody > tr").first.is_visible(), True)


if __name__ == "__main__":
    unittest.main()
