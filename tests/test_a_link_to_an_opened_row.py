"""A link to an opened row, to copy or to share, at the top of what the row opens on (#491).

An opened row has much to pass on, and the only way to pass it on was to copy the address from the bar by hand.
So every opened row, in the list and the cards, begins with a group named "Link to this row": a button "Copy link to
this row", which copies the board day's own address with the row opened, `/days/<board day>/?open=<owner>/<name>`
on the live site, also when the row was opened on the root, whose address names the row only until the next board
day is out (#490); a button "Share…", only where the browser has a share sheet; and the address itself, under them,
as text. A copy says "Copied" on the button and to a screen reader, and one the browser refuses selects the address
and says to copy it.

What a press does is a thing only a browser can say, so these open the example's pages in the Chrome the machine
already has. The browser's clipboard and its share sheet are each made a recorder before the page is parsed, so that
no test writes to this machine's clipboard or opens a share sheet on it: `window.copied` holds what was copied, and
`window.shared` what was shared.
"""

import unittest
from datetime import datetime, timedelta

from helpers import BuildTest, read_json
from playwright.sync_api import expect

from sitework.layout import chrome, published, served

NEWEST = "2026-11-09"
"""The example's newest board day, which its root shows."""

SITE = "https://risingrepos.com"

COPIES = (
    "Object.defineProperty(navigator, 'clipboard', {value: {writeText: async (value) => { window.copied = value; }}})"
)
REFUSES = "Object.defineProperty(navigator, 'clipboard', {value: {writeText: async () => { throw new Error('No'); }}})"
NO_CLIPBOARD = "Object.defineProperty(navigator, 'clipboard', {value: undefined})"
SHARES = "Navigator.prototype.share = async function (data) { window.shared = {title: data.title, url: data.url}; };"
NO_SHARE = "delete Navigator.prototype.share;"

PARTS_ABOVE = """(group) => {
  const opened = group.closest('.op');
  const top = group.getBoundingClientRect().top;
  return [...opened.querySelectorAll('*')]
    .filter((part) => !group.contains(part) && !part.contains(group) && part.checkVisibility())
    .filter((part) => part.getBoundingClientRect().height > 0 && part.getBoundingClientRect().top < top - 1)
    .map((part) => part.tagName + '.' + part.className);
}"""
"""Each part of what the row opens on that is drawn above the top of the group."""


class TheLinkToARow(BuildTest):
    @classmethod
    def setUpClass(cls):
        """The example, built once and served once, with one Chrome for every test."""
        made = cls()
        made.setUp()
        cls.addClassCleanup(made.doCleanups)
        made.build_pages()
        cls.rows = read_json(made.board_file(NEWEST))["rows"]
        cls.name = cls.rows[0]["full_name"]
        cls.clock = datetime.fromisoformat(published(made.out)) + timedelta(minutes=5)
        cls.site = cls.enterClassContext(served(made.out))
        cls.browser = cls.enterClassContext(chrome())

    def open(self, path: str = "/", width: int = 1440, cards: bool = False, clipboard=COPIES, share=SHARES):
        """A page of the example, `width` pixels wide, in the list or the cards, with the clock just after its newest
        board was published, and its clipboard and its share sheet as asked."""
        page = self.browser.new_page(viewport={"width": width, "height": 900})
        page.set_default_timeout(10_000)
        self.addCleanup(page.close)
        page.clock.set_fixed_time(self.clock)
        page.add_init_script(clipboard)
        page.add_init_script(share)
        page.goto(self.site + path + ("?view=cards" if cards else ""), wait_until="load")
        return page

    def opened(self, page, at: int = 0):
        """Open the row at `at` by its chevron, wait until what it opens on is drawn, and give its group."""
        row = page.locator("table.chart > tbody > tr").nth(at)
        row.locator("td.wy summary").click()
        row.locator("td.wy details[data-drawn]").wait_for()
        return row.get_by_role("group", name="Link to this row", exact=True)

    def address(self, day: str = NEWEST, name: str | None = None) -> str:
        return f"{SITE}/days/{day}/?open={name or self.name}"

    def test_every_opened_row_in_the_list_and_the_cards_on_a_phone_and_a_desktop_starts_with_copy_link(self):
        for cards in (False, True):
            for width in (390, 1440):
                with self.subTest(cards=cards, width=width):
                    page = self.open(width=width, cards=cards)
                    group = self.opened(page)
                    expect(group.get_by_role("button", name="Copy link to this row", exact=True)).to_be_visible()
                    self.assertEqual(group.evaluate(PARTS_ABOVE), [])

    def test_copy_link_copies_the_board_days_own_address_on_the_root_and_on_the_board_days_page(self):
        for path in ("/", f"/days/{NEWEST}/"):
            with self.subTest(path):
                page = self.open(path)
                self.opened(page).get_by_role("button", name="Copy link to this row").click()
                page.wait_for_function("() => window.copied !== undefined")
                self.assertEqual(page.evaluate("window.copied"), self.address())

    def test_under_the_buttons_the_opened_row_shows_the_address_it_copies_in_rising_mono(self):
        page = self.open()
        group = self.opened(page)
        shown = group.get_by_text(self.address(), exact=True)
        expect(shown).to_be_visible()
        self.assertTrue(shown.evaluate("(e) => getComputedStyle(e).fontFamily").startswith('"Rising Mono"'))
        # Opening the row scrolls it into view, smoothly, so the button and the address are measured in one frame
        # (#357): on GitHub's runner the page moved between two measurements.
        button_bottom, address_top = group.evaluate(
            "(group) => [group.querySelector('button').getBoundingClientRect().bottom,"
            " group.querySelector('.row-link-address').getBoundingClientRect().top]"
        )
        self.assertGreaterEqual(address_top, button_bottom)

    def test_a_copy_says_copied_on_the_button_and_to_a_screen_reader_and_the_button_comes_back(self):
        page = self.open()
        group = self.opened(page)
        # The button is found by its place, since it is named by its words, and they are what changes.
        button = group.get_by_role("button").first
        expect(button).to_have_text("Copy link to this row")
        width = button.bounding_box()["width"]
        status = group.get_by_role("status")
        self.assertEqual(status.get_attribute("aria-live"), "polite")
        button.click()
        expect(button).to_have_text("Copied")
        self.assertAlmostEqual(button.bounding_box()["width"], width, delta=0.5)
        expect(status).to_have_text("Copied")
        expect(button).to_have_text("Copy link to this row", timeout=5_000)

    def test_where_the_clipboard_cannot_be_written_the_address_is_selected_and_it_says_so(self):
        for cards, clipboard in ((False, REFUSES), (True, NO_CLIPBOARD)):
            with self.subTest(cards=cards):
                page = self.open(cards=cards, clipboard=clipboard)
                group = self.opened(page)
                group.get_by_role("button", name="Copy link to this row").click()
                expect(group.get_by_role("status")).to_have_text("Copy the selected link.")
                expect(group.get_by_role("status")).to_be_visible()
                self.assertEqual(page.evaluate("() => String(getSelection())"), self.address())

    def test_a_browser_without_navigator_share_shows_no_share_button(self):
        page = self.open(share=NO_SHARE)
        group = self.opened(page)
        expect(group.get_by_role("button", name="Copy link to this row")).to_be_visible()
        expect(group.get_by_role("button", name="Share…")).to_have_count(0)

    def test_share_gives_the_share_sheet_the_repositorys_name_as_title_and_the_same_address(self):
        page = self.open()
        self.opened(page).get_by_role("button", name="Share…", exact=True).click()
        page.wait_for_function("() => window.shared !== undefined")
        self.assertEqual(page.evaluate("window.shared"), {"title": self.name, "url": self.address()})

    def test_from_the_keyboard_both_buttons_are_reached_and_pressed_in_the_list_and_the_cards(self):
        focused = "() => document.activeElement.textContent"
        for cards in (False, True):
            with self.subTest(cards=cards):
                page = self.open(cards=cards)
                group = self.opened(page)
                page.locator("table.chart > tbody > tr").first.locator("td.wy summary").focus()
                page.keyboard.press("Tab")
                self.assertEqual(page.evaluate(focused), "Copy link to this row")
                page.keyboard.press("Enter")
                expect(group.get_by_role("status")).to_have_text("Copied")
                self.assertEqual(page.evaluate("window.copied"), self.address())
                page.keyboard.press("Tab")
                self.assertEqual(page.evaluate(focused), "Share…")
                page.keyboard.press(" ")
                page.wait_for_function("() => window.shared !== undefined")
                self.assertEqual(page.evaluate("window.shared.url"), self.address())

    def test_the_links_group_is_not_inside_the_readme_card(self):
        page = self.open()
        group = self.opened(page)
        card = page.get_by_role("group", name=f"README card for {self.name}")
        expect(card).to_be_visible()
        self.assertEqual(group.locator(".readme-preview").count(), 0)
        self.assertFalse(group.evaluate("(group) => !!group.closest('.readme-preview')"))


if __name__ == "__main__":
    unittest.main()
