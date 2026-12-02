"""How the site's bar shows the page a reader is on (#385).

The bar marked the link to the page it is on only by a darker ink, `--text` against the other links' `--text-2`:
2.23:1 apart in the light theme and 1.88:1 in the dark, under the 3:1 that WCAG 1.4.1 asks of a difference told by
colour alone. A link under the pointer took the same ink, so with the pointer over another link two of them looked
like the page, and in forced colours, where every link takes the one system colour, nothing marked it at all. The
link to the page is now underlined with a 2 px line in the accent, which a link under the pointer never takes.

What a reader sees is what the browser draws, so these open the pages in the Chrome the machine already has,
through Playwright, and fail without it.
"""

from helpers import BuildTest

from sitebuild import BASELINE, DAYS, FOR_AGENTS, HOW_IT_WORKS, LANGUAGES, SEARCH
from sitework.layout import chrome, published, served

SECTIONS = (DAYS, BASELINE, LANGUAGES, SEARCH, HOW_IT_WORKS, FOR_AGENTS)
"""The six pages the site's bar links to, each of which its link marks as the page it is on."""

SCREENS = {390: 844, 1440: 900}
"""A phone's width and a desktop's, each with its height."""

LINKS = """() => [...document.querySelector('nav[aria-label="Site"]').querySelectorAll('a')].map(link => {
  const drawn = getComputedStyle(link);
  const box = link.getBoundingClientRect();
  return {
    href: link.getAttribute('href'),
    line: drawn.textDecorationLine,
    thickness: drawn.textDecorationThickness,
    colour: drawn.textDecorationColor,
    box: [box.x, box.y, box.width, box.height],
  };
})"""
"""Each link of the site's bar, in order: where it leads, the line drawn under it, and its box on the screen."""

ACCENT = """() => {
  const probe = document.createElement('span');
  probe.style.color = 'var(--accent)';
  document.body.append(probe);
  const colour = getComputedStyle(probe).color;
  probe.remove();
  return colour;
}"""
"""The accent, as the browser resolves it in the page's theme."""

UNMARK = """() => document.querySelector('nav[aria-label="Site"] [aria-current]').removeAttribute('aria-current')"""
"""Take the mark of the page it is on off the bar's link to it, as if the page were none of the six."""


class TheMarkOfThePageYouAreOn(BuildTest):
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

    def opened(self, width: int = 1440, scheme: str = "light", forced: str = "none"):
        """A new page on a screen `width` pixels wide, in the theme the browser asks for, with forced colours on or
        off, its clock at the newest board's publish time, so that no board is hidden for its age."""
        context = self.browser.new_context(
            viewport={"width": width, "height": SCREENS[width]}, color_scheme=scheme, forced_colors=forced
        )
        self.addCleanup(context.close)
        page = context.new_page()
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        return page

    def visit(self, page, path: str) -> str:
        """Load the page at `path`, with its type in place and the pointer off the bar, and give its address."""
        address = "/" + path.removesuffix("index.html")
        page.goto(f"{self.site}{address}", wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        page.mouse.move(1, SCREENS[page.viewport_size["width"]] - 1)
        return address

    def test_on_each_section_page_only_the_link_to_it_is_underlined_2_px_in_the_accent_at_both_widths_and_themes(self):
        """A reader who lands on an inner page sees where they are in the site by a mark that is not a shade of the
        ink, and the mark is not the 1 px line in `--line-strong` of a link in running text."""
        for width in SCREENS:
            for scheme in ("light", "dark"):
                page = self.opened(width, scheme)
                for path in SECTIONS:
                    with self.subTest(path, width=width, scheme=scheme):
                        address = self.visit(page, path)
                        underlined = [link for link in page.evaluate(LINKS) if link["line"] == "underline"]
                        self.assertEqual([link["href"] for link in underlined], [address])
                        self.assertEqual(underlined[0]["thickness"], "2px")
                        self.assertEqual(underlined[0]["colour"], page.evaluate(ACCENT))

    def test_with_the_pointer_over_another_link_of_the_sites_bar_that_link_takes_no_underline(self):
        """Only the darker ink marks a link under the pointer, so it never looks like the page the reader is on."""
        page = self.opened()
        for path in SECTIONS:
            address = self.visit(page, path)
            for other in page.get_by_role("navigation", name="Site").get_by_role("link").all():
                if other.get_attribute("href") == address:
                    continue
                with self.subTest(path, hovered=other.get_attribute("href")):
                    other.hover()
                    (drawn,) = [link for link in page.evaluate(LINKS) if link["href"] == other.get_attribute("href")]
                    self.assertEqual(drawn["line"], "none")

    def test_in_forced_colours_the_link_to_the_page_is_still_the_only_one_underlined(self):
        """Forced colours give every link one system colour, so a mark made of ink alone is lost there, and the
        underline is not."""
        page = self.opened(forced="active")
        for path in SECTIONS:
            with self.subTest(path):
                address = self.visit(page, path)
                underlined = [link["href"] for link in page.evaluate(LINKS) if link["line"] == "underline"]
                self.assertEqual(underlined, [address])

    def test_marking_the_link_to_the_page_moves_nothing_its_box_is_the_one_it_has_unmarked(self):
        """The mark takes no room: the links of the bar lie where they would if no link were marked."""
        for width in SCREENS:
            page = self.opened(width)
            for path in SECTIONS:
                with self.subTest(path, width=width):
                    self.visit(page, path)
                    marked = [link["box"] for link in page.evaluate(LINKS)]
                    page.evaluate(UNMARK)
                    unmarked = [link["box"] for link in page.evaluate(LINKS)]
                    self.assertEqual(marked, unmarked)
