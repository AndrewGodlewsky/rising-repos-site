"""A board's two headings that sort it, "Stars gained" and "Total stars" (#810).

A press gives the most first, a second the fewest, and a third the board's own order. The order is the menu's, so the
headings, the menu, the address, and the links to other board days always agree. A tiny arrow after each heading's
words says that it can be pressed, and which way the board is sorted by it.
"""

import base64
import unittest
from urllib.parse import parse_qs, urlparse

from helpers import read_json
from test_progressive_board import OLDER, make_rows
from test_reasons import NUMBERS
from test_the_biggest_multiple_order import SEEN, ABrowserOnOneBuild

from sitebuild import board_day_more_page, board_day_page
from sitework.layout import published

NEWEST = "2026-11-09"

GAINED, TOTAL = "Stars gained", "Total stars"
"""The words of the two headings, as a reader sees them."""

ROWS = 65
"""More rows than the page holds, so that the later ones are fetched."""

UNTOLD = (4, 30, 58)
"""The ranks of the rows whose gain on the day the file does not know, one of them past the first 50."""


def the_gain(rank: int) -> int | None:
    """What the row of `rank` gained: 21 gains from a loss up, unlike the ranks, that three rows or so share each."""
    return None if rank in UNTOLD else rank * 8 % 21 - 4


def the_stars(rank: int) -> int:
    """The total stars of the row of `rank`: 31 counts, unlike the ranks and the gains, that two rows or so share."""
    return 500 + rank * 12 % 31 * 100


def by_gain(*, most: bool) -> list[int]:
    """The ranks by the gain, a row whose gain is not told last, and those level in the order of their ranks."""
    told = [rank for rank in range(1, ROWS + 1) if rank not in UNTOLD]
    return [*sorted(told, key=lambda rank: -the_gain(rank) if most else the_gain(rank)), *UNTOLD]


def by_stars(*, most: bool) -> list[int]:
    """The ranks by the total stars, and those level in the order of their ranks."""
    return sorted(range(1, ROWS + 1), key=lambda rank: -the_stars(rank) if most else the_stars(rank))


HEADS = """() => Object.fromEntries([...document.querySelectorAll("table.chart > thead .way")].map((way) => {
  const heading = way.closest("th");
  const drawn = (part) => {
    const style = getComputedStyle(way, part);
    if (style.visibility !== "visible" || !way.getClientRects().length) return "";
    return style.transform === "none" ? "up" : "down";
  };
  return [heading.classList.contains("gr") ? "gained" : "total",
    [drawn("::before") + drawn("::after"), heading.getAttribute("aria-sort")]];
}))"""
"""The way or ways each heading's arrow points, and the way the heading says to a screen reader that it sorts."""

BOTH_WAYS = ["updown", None]
MOST, FEWEST = ["down", "descending"], ["up", "ascending"]
"""What `HEADS` gives of a heading the board is not sorted by, and of one it is, by the most and by the fewest."""

PLACES = """() => [...document.querySelectorAll("table.chart > thead th")].map((heading) => {
  const words = document.createRange();
  words.selectNode(document.createTreeWalker(heading, NodeFilter.SHOW_TEXT).nextNode());
  return [heading, words].flatMap((part) => {
    const box = part.getBoundingClientRect();
    return [box.left, box.right, box.top, box.height];
  });
})"""
"""Where each heading and its words lie."""

UNMAKE = """() => document.querySelectorAll("table.chart > thead button").forEach((button) =>
  button.replaceWith(...button.childNodes))"""
"""Put each heading back as the build wrote it, before the script made its words a button."""

INK = """async (picture) => {
  const image = new Image();
  image.src = "data:image/png;base64," + picture;
  await image.decode();
  const canvas = new OffscreenCanvas(image.width, image.height).getContext("2d");
  canvas.drawImage(image, 0, 0);
  const { data } = canvas.getImageData(0, 0, image.width, image.height);
  return [...Array(data.length / 4).keys()].filter((at) => data[at * 4] < 128);
}"""
"""The dark pixels of a picture, by their places in it."""

FOCUSED = "() => document.activeElement.closest('th')?.textContent"


DRAWN = """() => new Promise((done) =>
  new ResizeObserver(done).observe(document.querySelector("table.chart > thead")))"""
"""Wait until the page has read the size of its headings, as it does before it draws them: it makes them buttons then,
or plain words where they are clipped. A page calls its observers in the order they were made, so this one is last."""


class ADrawnBoard(ABrowserOnOneBuild):
    def open(self, *args, **kwargs):
        page = super().open(*args, **kwargs)
        page.evaluate(DRAWN)
        return page


class ALongBoard(ADrawnBoard):
    """A board of 65 rows, and the board before it with the same rows."""

    @classmethod
    def write(cls, shared) -> None:
        rows = make_rows(ROWS)
        for row in rows:
            row["gained_1_day"] = the_gain(row["rank"])
            row["stars"] = row["star_history"][-1] = the_stars(row["rank"])
            row["language"] = "Rust" if row["rank"] % 4 == 0 else "Python"
        shared.write_board({**read_json(shared.board_file(NEWEST)), "rows": rows})
        shared.write_board({**read_json(shared.board_file(OLDER)), "state": "rows", "rows": rows})

    def heading(self, page, words: str):
        return page.locator("table.chart > thead").get_by_role("button", name=words)

    def press(self, page, words: str) -> None:
        """Press the heading whose words begin with `words`, and wait until every row of the board is in."""
        self.heading(page, words).click()
        page.wait_for_function("() => !document.querySelector('table.chart').hasAttribute('data-more')")

    def shown(self, page) -> list[int]:
        return page.evaluate(SEEN)["shown"]

    def test_a_heading_pressed_gives_the_most_first_then_the_fewest_then_the_boards_own_order(self):
        """Every row takes its place, those past the first 50 too, and keeps its rank. A row that does not say its
        gain is last both ways, and rows that are level keep the order of their ranks."""
        for words, orders in ((GAINED, by_gain), (TOTAL, by_stars)):
            page = self.open()
            for press, expected in (
                ("the first", orders(most=True)),
                ("the second", orders(most=False)),
                ("the third", list(range(1, ROWS + 1))),
            ):
                with self.subTest(words, press=press):
                    self.press(page, words)
                    self.assertEqual(self.shown(page), expected)

    def test_a_heading_pressed_in_another_order_starts_at_the_most_and_leaves_nothing_of_that_order(self):
        for order in ("gained", "least-gained", "multiple", "forks", "often"):
            with self.subTest(order):
                page = self.open(query=f"?sort={order}")
                self.press(page, TOTAL)
                self.assertEqual(self.shown(page), by_stars(most=True))
                self.assertEqual(page.evaluate(HEADS), {"gained": BOTH_WAYS, "total": MOST})
                self.assertNotRegex(page.locator("table.chart").get_attribute("class"), "by-")

    def test_each_headings_arrow_is_there_from_the_first_frame_and_moves_nothing_as_it_changes(self):
        for width in (768, 1440):
            with self.subTest(width=width):
                page = self.open(width=width)
                self.assertEqual(page.evaluate(HEADS), {"gained": BOTH_WAYS, "total": BOTH_WAYS})
                places = page.evaluate(PLACES)
                for words, expected in (
                    (GAINED, {"gained": MOST, "total": BOTH_WAYS}),
                    (GAINED, {"gained": FEWEST, "total": BOTH_WAYS}),
                    (TOTAL, {"gained": BOTH_WAYS, "total": MOST}),
                    (TOTAL, {"gained": BOTH_WAYS, "total": FEWEST}),
                    (TOTAL, {"gained": BOTH_WAYS, "total": BOTH_WAYS}),
                ):
                    self.press(page, words)
                    self.assertEqual(page.evaluate(HEADS), expected)
                    self.assertEqual(page.evaluate(PLACES), places)
                page.evaluate(UNMAKE)
                self.assertEqual(page.evaluate(HEADS), {"gained": BOTH_WAYS, "total": BOTH_WAYS})
                self.assertEqual(page.evaluate(PLACES), places)

    def test_in_forced_colours_the_three_looks_of_the_arrow_differ(self):
        """Every ink is one colour there, so the arrow's shape alone tells them apart: the one that points both ways
        has every dark pixel of the one that points down and of the one that points up."""
        page = self.open()
        page.emulate_media(forced_colors="active")
        looks = []
        for _ in range(3):
            self.press(page, TOTAL)
            page.mouse.move(0, 0)
            picture = page.locator("table.chart > thead .st .way").screenshot()
            looks.append(set(page.evaluate(INK, base64.b64encode(picture).decode())))
        down, up, both = looks
        self.assertTrue(down - up and up - down)
        self.assertLessEqual(down | up, both)

    def test_the_menu_offers_the_fewest_gained_and_each_order_shows_on_its_own_heading_alone(self):
        page = self.open()
        offered = page.eval_on_selector_all("#sort option", "all => all.map((o) => [o.value, o.textContent])")
        at = offered.index(["gained", "Most stars gained"])
        self.assertEqual(offered[at + 1], ["least-gained", "Fewest stars gained"])
        on_a_heading = {
            "gained": {"gained": MOST, "total": BOTH_WAYS},
            "least-gained": {"gained": FEWEST, "total": BOTH_WAYS},
            "large": {"gained": BOTH_WAYS, "total": MOST},
            "small": {"gained": BOTH_WAYS, "total": FEWEST},
        }
        self.assertEqual(len(offered), 8)
        for order, _ in reversed(offered):
            with self.subTest(order):
                page.select_option("#sort", order)
                expected = on_a_heading.get(order, {"gained": BOTH_WAYS, "total": BOTH_WAYS})
                self.assertEqual(page.evaluate(HEADS), expected)

    def test_the_address_back_and_forward_a_shared_link_and_a_step_to_another_day_keep_a_headings_order(self):
        page = self.open()

        def seen() -> tuple:
            return parse_qs(urlparse(page.url).query), page.evaluate(HEADS)["gained"], self.shown(page)

        views = [({}, BOTH_WAYS, list(range(1, ROWS + 1)))]
        for order, way, ranks in (
            ("gained", MOST, by_gain(most=True)),
            ("least-gained", FEWEST, by_gain(most=False)),
        ):
            self.press(page, GAINED)
            views.append(({"sort": [order]}, way, ranks))
            self.assertEqual(seen(), views[-1])
        for step, view in (("go_back", 1), ("go_back", 0), ("go_forward", 1), ("go_forward", 2)):
            getattr(page, step)()
            with self.subTest(step, view=view):
                self.assertEqual(seen(), views[view])
        for step in ("a reload", "the board day before"):
            if step == "a reload":
                page.reload()
            else:
                page.locator('.strip a[rel="prev"]').click()
                page.wait_for_url(f"**/days/{OLDER}/?sort=least-gained")
            page.mouse.wheel(0, 200)
            page.wait_for_function("() => !document.querySelector('table.chart').hasAttribute('data-more')")
            with self.subTest(step):
                self.assertEqual(seen(), views[2])

    def test_the_keyboard_reaches_each_heading_with_a_ring_sorts_by_it_and_stays_there(self):
        page = self.open()
        page.locator("#layout button").last.focus()
        for words, key, order in ((GAINED, "Enter", "gained"), (TOTAL, "Space", "large")):
            with self.subTest(words):
                page.keyboard.press("Tab")
                page.keyboard.press(key)
                self.assertTrue(page.evaluate(FOCUSED).startswith(words))
                self.assertEqual(page.evaluate(SEEN)["sort"], order)
                ring = "(s => [s.outlineStyle, s.outlineWidth])(getComputedStyle(document.activeElement))"
                self.assertEqual(page.evaluate(ring), ["solid", "2px"])

    def test_where_the_headings_are_not_drawn_none_is_a_button_or_a_stop_of_the_keyboard_and_each_keeps_its_words(self):
        """On a phone and in the cards, and as the window or the layout changes under a reader."""
        page = self.open(width=390)

        def stops() -> list[str]:
            page.locator("#layout button").last.focus()
            met = []
            for _ in range(5):
                page.keyboard.press("Tab")
                met.append(page.evaluate(FOCUSED) or "")
            return [words for words in met if words.startswith((GAINED, TOTAL))]

        def change(width: int, layout: str) -> None:
            page.set_viewport_size({"width": width, "height": 900})
            page.locator("#layout").get_by_role("button", name=layout, exact=True).click()
            page.evaluate(DRAWN)

        for width, layout, count in ((390, "List", 0), (1440, "List", 2), (1440, "Cards", 0), (390, "Cards", 0)):
            with self.subTest(width=width, layout=layout):
                change(width, layout)
                self.assertEqual(len(stops()), count)
                self.assertEqual(page.locator("table.chart > thead button").count(), count)
                for words in (GAINED, TOTAL):
                    self.assertEqual(page.get_by_role("columnheader", name=words).count(), 1)

    def test_with_scripts_off_and_on_the_continuation_page_no_heading_looks_as_if_it_sorted(self):
        """The continuation page runs the site's script but not the board's. It hides a board more than seven days
        old, so its clock is set to the newest board's day, and the headings are seen before their arrows are not."""
        for path, scripts in (("", False), (board_day_page(NEWEST), False), (board_day_more_page(NEWEST), True)):
            with self.subTest(path, scripts=scripts):
                page = self.browser.new_page(java_script_enabled=scripts, viewport={"width": 1440, "height": 900})
                self.addCleanup(page.close)
                page.clock.set_fixed_time(published(self.built))
                page.goto(f"{self.site}/{path.removesuffix('index.html')}")
                head = page.locator("table.chart > thead")
                self.assertTrue(head.get_by_text(TOTAL).is_visible())
                self.assertEqual(head.get_by_role("button").count(), 0)
                self.assertEqual([way for way in head.locator(".way").all() if way.is_visible()], [])

    def test_a_heading_pressed_far_down_the_board_brings_the_first_rows_of_the_new_order_into_view(self):
        page = self.open()
        page.locator("#sort").focus()
        page.wait_for_function("() => !document.querySelector('table.chart').hasAttribute('data-more')")
        self.assertGreater(page.evaluate("scrollTo(0, document.body.scrollHeight), scrollY"), 2000)
        self.press(page, GAINED)
        gap = """() => document.querySelector("table.chart > tbody > tr").getBoundingClientRect().top
          - document.querySelector("table.chart > thead").getBoundingClientRect().bottom"""
        self.assertEqual(self.shown(page), by_gain(most=True))
        self.assertGreaterEqual(page.evaluate(gap), 0)
        self.assertLess(page.evaluate(gap), 10)

    def test_a_heading_sorts_the_rows_a_filter_and_a_search_leave_and_keeps_both(self):
        page = self.open(query="?lang=Rust&q=number")
        self.press(page, TOTAL)
        self.assertEqual(self.shown(page), [rank for rank in by_stars(most=True) if rank % 4 == 0 and rank != 60])
        self.assertEqual(parse_qs(urlparse(page.url).query), {"lang": ["Rust"], "q": ["number"], "sort": ["large"]})


class OnABoardFromBeforeTheDaysGains(ADrawnBoard):
    """A file that gives no row's gain on the day, whose board heads that column "Stars a day"."""

    @classmethod
    def write(cls, shared) -> None:
        shared.as_formula_2()
        shared.drop_fields(row_fields=("gained_1_day", "gained_7_days", "gained_30_days", "star_history"))
        board = read_json(shared.board_file())
        for row, stars in zip(board["rows"], (200, 900, 400, 30, 600), strict=True):
            row["recent_stars"], row["recent_days"] = stars, 2
        shared.write_board(board)

    def test_its_stars_a_day_sort_by_their_heading_and_the_menu_names_the_order_for_them(self):
        page = self.open()
        heading = page.locator("table.chart > thead").get_by_role("button", name="Stars a day over the last 2 days")
        for chosen, ranks in (
            ("Most stars a day", [2, 5, 3, 1, 4]),
            ("Fewest stars a day", [4, 1, 3, 5, 2]),
            ("By rank", [1, 2, 3, 4, 5]),
        ):
            with self.subTest(chosen):
                heading.click()
                self.assertEqual(page.evaluate(SEEN)["shown"], ranks)
                self.assertEqual(page.locator("#sort").evaluate("menu => menu.selectedOptions[0].text"), chosen)


class OnABoardFromBeforeTheRowsNumbers(ADrawnBoard):
    """A file whose rows give no gain of any kind, so that the board has no column for one."""

    @classmethod
    def write(cls, shared) -> None:
        shared.drop_fields(row_fields=NUMBERS)

    def test_its_total_stars_sort_and_no_heading_or_order_is_offered_for_a_gain_it_does_not_show(self):
        page = self.open()
        head = page.locator("table.chart > thead")
        self.assertEqual(head.get_by_role("button").all_text_contents(), [TOTAL])
        stars = "all => all.map((cell) => Number(cell.textContent.replace(/\\D/g, '')))"
        counts = page.eval_on_selector_all("td.st", stars)
        for most in (True, False):
            head.get_by_role("button").click()
            self.assertEqual(page.eval_on_selector_all("td.st", stars), sorted(counts, reverse=most))
        orders = page.eval_on_selector_all("#sort option", "all => all.map((option) => option.value)")
        self.assertNotIn("least-gained", orders)


if __name__ == "__main__":
    unittest.main()
