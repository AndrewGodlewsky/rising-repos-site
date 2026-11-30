"""What a board's page shows between its day bar and its rows (#331).

A board's page opened its main part with one sentence that said what the board is, for a crawler's snippet and a
visiting agent's first passage (#314). A reader on a board already knows what it is, from the site's name, the day
bar, and the columns, so the sentence only pushed the board down the page, and it was taken off. Its words stay in
the head, the feed, and the agent copy.

What a page shows is what a browser draws, at a phone's width and a desktop's, with its script and without it, so
these open the pages in the Chrome the machine already has, through Playwright, and fail without it.
"""

from helpers import BuildTest

from sitebuild import board_day_page
from sitework.layout import chrome, published, served

NEWEST, OLDER = "2026-11-09", "2026-11-08"
"""The example's two board days, newest first. The older lists no row."""

SCREENS = {390: 844, 1440: 900}
"""A phone's width and a desktop's, each with its height."""

SENTENCE = "GitHub repositories gaining stars faster than their own pace predicts, ranked for"
"""How the board's opening sentence began, before its board day."""


class TheTopOfABoard(BuildTest):
    @classmethod
    def setUpClass(cls):
        """One build of the example, served once and opened in one Chrome by every test."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def main_text(self, path: str, width: int, scripts: bool) -> str:
        """The words a reader sees in the main part of the page at `path`, on a screen `width` pixels wide, with the
        page's script on or off. With it on, the clock is the newest board's publish time, so that no board is hidden
        for its age."""
        context = self.browser.new_context(
            viewport={"width": width, "height": SCREENS[width]}, java_script_enabled=scripts
        )
        self.addCleanup(context.close)
        page = context.new_page()
        page.set_default_timeout(10_000)
        if scripts:
            page.clock.set_fixed_time(published(self.built))
        page.goto(f"{self.site}/{path.removesuffix('index.html')}", wait_until="load")
        return page.locator("main").inner_text()

    def test_no_boards_page_says_what_the_board_is_in_a_sentence_at_390_or_1440_px_with_scripts_on_or_off(self):
        """The root, the newest board day's page, and an earlier board's page with no rows, which once each opened
        with the sentence (#314), show the day bar and then the notes and the board (#331)."""
        for path in ("index.html", board_day_page(NEWEST), board_day_page(OLDER)):
            for width in SCREENS:
                for scripts in (True, False):
                    with self.subTest(path, width=width, scripts=scripts):
                        self.assertNotIn(SENTENCE, self.main_text(path, width, scripts))
