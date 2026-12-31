"""How wide the filter's language and order menus are, on a phone and from 768 px up (#185).

A menu is as wide as its longest option unless the stylesheet sets its width. The language menu's options are the
languages the board lists, so on a board that lists "DIGITAL Command Language" it was 212 px wide where it is 145 px
on most days, and the filter lay differently from one day to the next: on a phone the two menus shared a row on most
days and lay on two lines of different widths on that one, and at 768 and 1024 px a control moved to the next line.
Now the stylesheet sizes them by the layout. On a phone the two are one row of two equal halves, edge to edge with
the search box above them. From 768 px up the language menu is 150 px wide and the order menu, whose options are the
same on every board, keeps the width its longest option asks for. A language too long for its menu is cut with an
ellipsis in the closed menu, and the open list shows it whole.

Where a menu lies, and how wide it is, are things only a browser can say, so these open the root in the Chrome the
machine already has, through Playwright, as `tests/test_star_bands_on_a_phone.py` does, with the browser's clock at
the board's publish time so that the page does not hide its board. They build the example twice, with and without the
long language, so that the two boards differ in nothing else.
"""

import unittest

from helpers import BuildTest, read_json

from sitework.layout import chrome, published, served

LONG = "DIGITAL Command Language"
"""The longest language a published board has listed, on 25 and 26 November 2026."""

PHONES = ((360, 780), (375, 812), (390, 844), (414, 896), (430, 932), (744, 1133))
"""The widths of phone a reader holds, from the narrowest the site is drawn for to the widest, and a small tablet's,
the widest window still laid out as for a phone, each with its height. Below about 706 px a basis of 40% left the
view's switch no room on the menus' row, and above it the switch joined them, so a width there is needed too."""

DESKTOPS = ((768, 1024), (1024, 768), (1440, 900))
"""The width at which the page first lays itself out as for a desktop, a smaller laptop's, and a desktop's."""

BOXES = """() => {
  const box = element => {
    const drawn = element.getBoundingClientRect();
    return {left: drawn.left, right: drawn.right, top: drawn.top, width: drawn.width};
  };
  const sort = document.getElementById('sort');
  const kept = sort.style.cssText;
  sort.style.cssText = 'flex: none; width: max-content';
  const natural = sort.getBoundingClientRect().width;
  sort.style.cssText = kept;
  const search = [...document.querySelectorAll('input[type=search]')].find(field => field.checkVisibility());
  return {
    language: box(document.getElementById('language')),
    sort: {...box(sort), natural},
    search: {...box(search), inFilter: document.querySelector('.toolbar').contains(search)},
    controls: [...document.querySelectorAll('.toolbar > *')]
      .filter(control => control.checkVisibility() && !control.classList.contains('sr') && control !== search)
      .map(control => ({
        id: control.id || control.querySelector('select')?.id || '',
        top: Math.round(control.getBoundingClientRect().top),
      })),
  };
}"""
"""The language menu's box; the order menu's box, and the width it takes when nothing but its longest option sets
it; the search box that is drawn, and whether it is in the filter or in the day bar; and each other control the filter
draws, by its id, a menu in a holder by its own (#457), with the height of its top."""

SHOWN = """() => [...document.querySelectorAll('table.chart tbody tr')]
  .filter(row => row.querySelector('th.re') && row.checkVisibility())
  .map(row => row.querySelector('th.re a').textContent.trim())"""
"""The name of each row the board shows, in the order it shows them."""


def lines(controls: list[dict]) -> dict[str, int]:
    """Each control by its id, with the line of the filter it lies on, counted from 0 at the top."""
    tops = sorted({control["top"] for control in controls})
    return {control["id"]: tops.index(control["top"]) for control in controls}


class TheMenus(BuildTest):
    @classmethod
    def setUpClass(cls):
        """Two builds of the example, served once each and opened in one Chrome by every test: one whose newest board
        gives its first row the long language, and one as the example is, whose longest language is "TypeScript"."""
        cls.sites = {}
        for name, language in (("long", LONG), ("short", None)):
            build = cls()
            build.setUp()
            cls.addClassCleanup(build.doCleanups)
            if language:
                newest = read_json(build.board_file())
                build.write_board(
                    {**newest, "rows": [{**newest["rows"][0], "language": language}, *newest["rows"][1:]]}
                )
                cls.long_rows = [newest["rows"][0]["full_name"]]
            build.build_pages()
            cls.sites[name] = (cls.enterClassContext(served(build.out)), published(build.out))
        cls.browser = cls.enterClassContext(chrome())

    def open(self, name: str, width: int, height: int):
        """The root of the build `name`, on a screen `width` by `height` pixels, once its type is in."""
        site, clock = self.sites[name]
        page = self.browser.new_page(viewport={"width": width, "height": height})
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(clock)
        page.goto(site, wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        self.addCleanup(page.close)
        return page

    def test_at_1440_px_the_search_is_in_the_day_bar_and_the_filter_one_row_whatever_languages_the_board_offers(self):
        for name in self.sites:
            with self.subTest(name):
                seen = self.open(name, 1440, 900).evaluate(BOXES)
                self.assertFalse(seen["search"]["inFilter"], seen["search"])
                ids = [control["id"] for control in seen["controls"]]
                self.assertEqual(ids, ["kinds", "owner", "bands", "language", "sort", "layout"])
                self.assertEqual(set(lines(seen["controls"]).values()), {0}, seen["controls"])

    def test_from_768_px_the_language_menu_is_150_px_wide_and_the_filter_lies_alike_whatever_languages_it_offers(self):
        for width, height in DESKTOPS:
            laid = {}
            for name in self.sites:
                with self.subTest(name, width=width):
                    seen = self.open(name, width, height).evaluate(BOXES)
                    laid[name] = lines(seen["controls"])
                    self.assertAlmostEqual(seen["language"]["width"], 150, delta=0.5)
                    self.assertAlmostEqual(seen["sort"]["width"], seen["sort"]["natural"], delta=0.5)
            with self.subTest("alike", width=width):
                self.assertEqual(laid["long"], laid["short"])

    def test_on_a_phone_the_two_menus_share_one_row_of_equal_halves_edge_to_edge_with_the_search_box(self):
        for width, height in PHONES:
            for name in self.sites:
                with self.subTest(name, width=width):
                    seen = self.open(name, width, height).evaluate(BOXES)
                    language, sort, search = seen["language"], seen["sort"], seen["search"]
                    self.assertTrue(search["inFilter"], search)
                    self.assertAlmostEqual(language["top"], sort["top"], delta=0.5)
                    self.assertAlmostEqual(language["width"], sort["width"], delta=0.5)
                    self.assertAlmostEqual(language["left"], search["left"], delta=0.5)
                    self.assertAlmostEqual(sort["right"], search["right"], delta=0.5)

    def test_the_language_menu_offers_a_long_language_by_its_full_name(self):
        for width, height in ((390, 844), (1440, 900)):
            with self.subTest(width=width):
                page = self.open("long", width, height)
                self.assertIn(f"{LONG} (1)", page.locator("#language option").all_text_contents())

    def test_choosing_a_long_language_still_shows_only_its_rows(self):
        for width, height in ((390, 844), (1440, 900)):
            with self.subTest(width=width):
                page = self.open("long", width, height)
                page.get_by_role("combobox", name="Language").select_option(LONG)
                self.assertEqual(page.evaluate(SHOWN), self.long_rows)
                self.assertEqual(page.evaluate("() => location.search"), "?lang=DIGITAL+Command+Language")


if __name__ == "__main__":
    unittest.main()
