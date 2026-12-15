"""A row's name, the one link on its line, which leads off the site to the repository on GitHub (#30).

The name was the only underlined text in a row, so it looked like the row's own control, and a click on it left the
board for GitHub in the same tab, with nothing to say so, while a click on the rest of the row opened the row. So the
name now carries a mark that it leaves the site, the title "Opens on GitHub", and opens GitHub in a new tab, and the
rest of the row opens the row as before.

The mark is drawn by the stylesheet after the link's text, so the name a reader, the board's search, and a screen
reader read is the name alone. It is Rising Sans's own upwards arrow turned to point up and right: the type holds no
arrow that points that way, and a new character would cut the faces again (P10).

These open the pages in the Chrome the machine already has, through Playwright, as tests/test_opened_row.py does, and
fail without it. They build from the tests' own copy of the data contract's example, serve the pages from this
machine alone, and answer every request to GitHub with a stand-in, so that nothing leaves the machine.
"""

import contextlib
import unittest

from helpers import BuildTest, read_json
from test_months import MonthTest
from test_progressive_board import make_rows

from sitebuild import BOARD, INITIAL_ROWS
from sitebuild.fonts.characters import CHARACTERS
from sitework.layout import chrome, published, served

PHONE, DESKTOP = 390, 1440

GITHUB = "https://github.com/"

TITLE = "Opens on GitHub"

TURNED = "matrix(0.707107, 0.707107, -0.707107, 0.707107, 0, 0)"
"""A turn of 45 degrees clockwise, as a browser computes `rotate(45deg)`: the upwards arrow then points up and right."""

MARKED = (
    """(link) => getComputedStyle(link, "::after").content === "none" ? [...link.querySelectorAll("*")].at(-1) : link"""
)
"""Run on a repository's link: the part of it that the stylesheet draws the mark after, which follows the name's last
letters: the link itself, or, where the link draws nothing after it, the innermost part that ends it (#384)."""

MARK = f"""(link) => {{
  const after = getComputedStyle(({MARKED})(link), "::after");
  const own = getComputedStyle(link);
  return {{
    content: after.content,
    display: after.display,
    transform: after.transform,
    colour: after.color,
    linkColour: own.color,
    type: [after.fontFamily, after.fontSize, after.fontWeight, after.lineHeight],
    linkType: [own.fontFamily, own.fontSize, own.fontWeight, own.lineHeight],
    text: link.innerText,
  }};
}}"""
"""Run on a row's link: what the stylesheet draws after the name and how, in what type, the link's own colour and
type, and the link's text as a reader sees it."""

UNDER = """(link) => {
  const lines = [...link.getClientRects()].filter((box) => box.width > 0);
  const text = document.createRange();
  text.selectNodeContents(link);
  const letters = [...text.getClientRects()].filter((box) => box.width > 0);
  return lines.at(-1).top - letters.at(-1).top;
}"""
"""Run on a repository's link: how far the link's last line lies below the line of its last letters, in pixels. The
link's own boxes hold the mark the stylesheet draws after the name, and a range over its text holds the letters
alone, so a mark that begins a line of its own leaves the first a line below the second, and a mark on the line of
the last letters leaves them level."""

EVERY_WIDTH = range(320, 1441, 2)
"""Every second pixel from a narrow phone's 320 px to a desktop's 1440 px: where a name's last line ends against the
edge of its column, and so whether the mark fits after it, changes with the width, so the mark is read at each."""


NAME_PARTS = """(link) => {
  const probe = document.createElement('span');
  probe.style.cssText = 'color: var(--text-2); text-decoration-color: var(--line-strong)';
  document.body.append(probe);
  const tokens = getComputedStyle(probe);
  const muted = tokens.color, line = tokens.textDecorationColor;
  probe.remove();
  return [...link.children].map(part => {
    const look = getComputedStyle(part);
    return {text: part.textContent, colour: look.color, underline: look.textDecorationLine,
            underlineColour: look.textDecorationColor, muted, line};
  });
}"""
"""Run on a repository's link, a board's row's or a search result's: each part inside it, with its text, its colour,
and its underline, and beside them the colours the page's tokens `--text-2` and `--line-strong` hold in the theme the
page is drawn in."""


def held() -> set[int]:
    """Each character the site's type holds, from the list `sitebuild/fonts/subset.py` cuts the faces to, which is
    kept in a file of its own so that a test can import it (#102)."""
    points = set()
    for part in CHARACTERS.split(","):
        first, _, last = part.removeprefix("U+").partition("-")
        points.update(range(int(first, 16), int(last or first, 16) + 1))
    return points


def drawn(content: str) -> str:
    """The characters a computed `content` draws: what is inside its first pair of quotes. What follows a slash is
    the text a screen reader is given in their place."""
    return content.split('"')[1] if content.count('"') >= 2 else ""


class TheReferrer(MonthTest):
    def test_only_github_repository_links_on_every_built_page_share_the_origin(self):
        """Include a completed month and a board long enough to have a continuation page (RisingRepos#424)."""
        self.october()
        self.write_board({**read_json(self.board_file()), "rows": make_rows(INITIAL_ROWS + 1)})
        for path, page in self.build_pages().items():
            with self.subTest(path=path):
                for link in page.all("a"):
                    if link.attrs.get("href", "").startswith(GITHUB):
                        self.assertEqual(link.attrs.get("referrerpolicy"), "strict-origin")
                        self.assertNotIn("noreferrer", link.attrs.get("rel", "").split())
                    else:
                        self.assertNotIn("referrerpolicy", link.attrs)


class LinkTest(BuildTest):
    def setUp(self):
        super().setUp()
        self.build_pages()
        self.names = [row["full_name"] for row in read_json(self.board_file())["rows"]]

    @contextlib.contextmanager
    def board(self, width: int, scripts: bool = True, query: str = ""):
        """The root, the newest board, loaded in a browser of its own on a screen `width` pixels wide, with its
        scripts on or off, its type in place, and `query` after its address, `?view=cards` for the cards. GitHub
        answers with a stand-in that says which page was asked."""
        with served(self.out) as site, chrome() as browser:
            context = browser.new_context(viewport={"width": width, "height": 900}, java_script_enabled=scripts)
            context.route(
                GITHUB + "**",
                lambda route: route.fulfill(content_type="text/html", body="<title>GitHub stand-in</title>"),
            )
            page = context.new_page()
            if scripts:
                page.clock.set_fixed_time(published(self.out))
            page.goto(f"{site}/{BOARD.removesuffix('index.html')}{query}", wait_until="load")
            if scripts:
                page.evaluate("document.fonts.ready.then(() => true)")
            try:
                yield page
            finally:
                context.close()

    def links(self, page):
        return page.locator("table.chart > tbody > tr th.re a")


class TheMark(LinkTest):
    def test_every_rows_name_is_followed_by_the_mark_that_it_leaves_the_site_with_scripts_on_or_off(self):
        """The mark is drawn after the name, inside the link and in the link's colour, so it dims with the name once
        the repository is visited, and it is no part of the link's text. Where on its line it falls is the next
        test's."""
        for width in (PHONE, DESKTOP):
            for scripts in (True, False):
                with self.subTest(width=width, scripts=scripts), self.board(width, scripts) as page:
                    seen = [link.evaluate(MARK) for link in self.links(page).all()]
                    self.assertEqual(len(seen), len(self.names))
                    for name, mark in zip(self.names, seen, strict=True):
                        self.assertEqual(drawn(mark["content"]), "\N{UPWARDS ARROW}", name)
                        self.assertEqual(mark["display"], "inline-block", name)
                        self.assertEqual(mark["transform"], TURNED, name)
                        self.assertEqual(mark["colour"], mark["linkColour"], name)
                        self.assertEqual(mark["text"], name)

    def test_no_rows_mark_begins_a_line_without_its_names_last_letters_in_the_list_or_the_cards_at_any_width(self):
        """A line may break before a part that is turned, so where a name ended at the edge of its column the mark
        dropped onto a line of its own (#384). The list is read with scripts on and off, and the cards, which only
        the script lays out, with them on."""
        for query, scripts in (("", True), ("", False), ("?view=cards", True)):
            with self.subTest(query=query, scripts=scripts), self.board(DESKTOP, scripts, query) as page:
                alone = []
                for width in EVERY_WIDTH:
                    page.set_viewport_size({"width": width, "height": 900})
                    below = self.links(page).evaluate_all(f"(links) => links.map({UNDER})")
                    alone += [(width, name) for name, by in zip(self.names, below, strict=True) if by > 4]
                self.assertEqual(alone, [])

    def test_the_mark_is_set_in_the_links_own_type_and_not_in_the_names(self):
        """The link's own type is 15 px Rising Sans at its regular weight, and the name inside it is larger and
        heavier. The mark was drawn after the link, in the link's type, and the look keeps it so wherever it is
        drawn from (#384)."""
        for width in (PHONE, DESKTOP):
            with self.subTest(width=width), self.board(width) as page:
                for name, link in zip(self.names, self.links(page).all(), strict=True):
                    mark = link.evaluate(MARK)
                    self.assertEqual(mark["type"], mark["linkType"], name)
                    self.assertEqual(mark["type"][1:3], ["15px", "400"], name)

    def test_the_mark_is_a_character_the_type_holds(self):
        with self.board(DESKTOP) as page:
            content = self.links(page).first.evaluate(
                f"(link) => getComputedStyle(({MARKED})(link), '::after').content"
            )
        mark = drawn(content)
        self.assertTrue(mark, content)
        self.assertEqual([character for character in mark if ord(character) not in held()], [])


LONG = "rising-repos-example/AnameMadeOfOneWordWithNoPlaceToBreakFarWiderThanAPhonesColumn"
"""A name the data contract allows, with no hyphen or dot to break at, too wide for one line of a phone's column."""

LINES = """(link) => {
  const text = document.createRange();
  text.selectNodeContents(link);
  const letters = [...text.getClientRects()].filter((box) => box.width > 0);
  const column = link.closest("th").getBoundingClientRect();
  return {
    lines: new Set(letters.map((box) => Math.round(box.top))).size,
    past: Math.max(...[...link.getClientRects()].map((box) => box.right)) - column.right,
  };
}"""
"""Run on a row's link: on how many lines its letters lie, and how far its widest line reaches past its column's
right edge, in pixels, which is below 0 for a link inside its column."""


class TheWrap(LinkTest):
    def setUp(self):
        """The newest board, with its first row's name made too wide for one line of a phone's column."""
        BuildTest.setUp(self)
        board = read_json(self.board_file())
        board["rows"][0]["full_name"] = LONG
        self.write_board(board)
        self.build_pages()
        self.names = [row["full_name"] for row in read_json(self.board_file())["rows"]]

    def test_a_name_too_long_for_its_line_on_a_phone_still_wraps_inside_its_column(self):
        """A name breaks where it has to, inside a word if it holds no other place, and keeps the mark with its
        last letters without holding the rest of it on one line (#384)."""
        with self.board(PHONE) as page:
            link = self.links(page).first
            self.assertEqual(link.inner_text(), LONG)
            seen = link.evaluate(LINES)
            self.assertGreater(seen["lines"], 1)
            self.assertLessEqual(seen["past"], 0)


class TheLink(LinkTest):
    def test_a_click_or_enter_on_a_name_opens_github_in_a_new_tab_and_the_board_stays_with_scripts_on_or_off(self):
        """The new tab has no hold on the board's: its `window.opener` is null, so GitHub's page cannot move it."""
        for scripts in (True, False):
            for how in ("click", "Enter"):
                with self.subTest(scripts=scripts, how=how), self.board(DESKTOP, scripts) as page:
                    board = page.url
                    link = self.links(page).first
                    with page.context.expect_page() as opening:
                        if how == "click":
                            link.click()
                        else:
                            link.focus()
                            page.keyboard.press("Enter")
                    tab = opening.value
                    tab.wait_for_load_state()
                    self.assertEqual(tab.url, GITHUB + self.names[0])
                    self.assertTrue(tab.evaluate("() => window.opener === null"))
                    self.assertEqual(page.url, board)
                    self.assertEqual(self.links(page).count(), len(self.names))

    def test_the_name_is_titled_and_described_opens_on_github(self):
        """The title is what the browser shows under the pointer, and what it gives a screen reader as the link's
        description, read after its name."""
        with self.board(DESKTOP) as page:
            links = self.links(page)
            self.assertEqual([link.get_attribute("title") for link in links.all()], [TITLE] * len(self.names))
            tree = page.context.new_cdp_session(page)
            document = tree.send("DOM.getDocument")["root"]["nodeId"]
            found = tree.send("DOM.querySelectorAll", {"nodeId": document, "selector": "table.chart th.re a"})
            for name, node in zip(self.names, found["nodeIds"], strict=True):
                (link, *_) = tree.send("Accessibility.getPartialAXTree", {"nodeId": node, "fetchRelatives": False})[
                    "nodes"
                ]
                self.assertEqual(link["role"]["value"], "link", name)
                self.assertEqual(link["name"]["value"], name)
                self.assertEqual(link.get("description", {}).get("value"), TITLE, name)


class TheRow(LinkTest):
    def test_a_click_on_a_rows_line_away_from_its_name_opens_and_closes_it_and_opens_no_tab(self):
        with self.board(DESKTOP) as page:
            row = page.locator("table.chart > tbody > tr").first
            details = row.locator("td.wy details")
            row.locator("td.de").click()
            # Opening a row waits for the board day's history, so the row is open once it has arrived.
            page.wait_for_function("(details) => details.open", arg=details.element_handle())
            row.locator("td.de").click()
            page.wait_for_function("(details) => !details.open", arg=details.element_handle())
            self.assertEqual(len(page.context.pages), 1)


class TheLook(LinkTest):
    def test_a_rows_owner_is_muted_and_its_name_underlined_in_the_strong_line_and_in_the_links_colour_under_the_pointer(
        self,
    ):
        """The look a Search result's name now takes from the same rules (#383). With reduced motion the underline's
        colour does not transition, so it is read at once under the pointer."""
        with self.board(DESKTOP) as page:
            page.emulate_media(reduced_motion="reduce")
            link = self.links(page).first
            self.assertEqual(link.evaluate("(a) => getComputedStyle(a).textDecorationLine"), "none")
            owner, name = link.evaluate(NAME_PARTS)
            self.assertEqual(owner["text"] + name["text"], self.names[0])
            self.assertEqual(owner["colour"], owner["muted"])
            self.assertEqual(owner["underline"], "none")
            self.assertEqual(name["underline"], "underline")
            self.assertEqual(name["underlineColour"], name["line"])
            link.hover()
            owner, name = link.evaluate(NAME_PARTS)
            self.assertEqual(name["underlineColour"], link.evaluate("(a) => getComputedStyle(a).color"))
            self.assertNotEqual(name["underlineColour"], name["line"])


class TheName(LinkTest):
    def test_the_links_text_and_accessible_name_are_owner_slash_name_alone(self):
        """The board's search and every reader's tools read the name as before, with no mark or arrow in it."""
        with self.board(DESKTOP) as page:
            links = self.links(page)
            self.assertEqual(links.all_inner_texts(), self.names)
            board = page.locator("table.chart")
            for name in self.names:
                self.assertEqual(board.get_by_role("link", name=name, exact=True).count(), 1, name)


if __name__ == "__main__":
    unittest.main()
