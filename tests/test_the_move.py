"""How each row moved since the board day before, in a browser (#309).

The board is a ranking, and a closed row gives only its place today. Once a row or a card is opened, its board history
says how it moved since the board day before, and names that day: up or down so many places, from its rank then, in
the accent or the red as a gain or a loss is; that it kept its place; or that it is back after a gap. A New row has its
New mark, and says nothing of a move. The owner chose that the move is shown only once a row or card is opened, and
never on a closed row or card, so the move is in the board day's `history.json`, which the page fetches when a row is
first opened, and adds nothing to a row's markup.

What an opened row shows, and in which colour, is something only a browser can say, so these open the pages in the
Chrome the machine already has, through Playwright, as `tests/test_card_view.py` does, with the browser's clock at the
newest board's publish time, so that no page hides its board.
"""

import unittest

from helpers import BuildTest
from test_history import made_up_moves

from sitework.layout import chrome, published, served

PHONE, DESKTOP = 390, 1440
SCHEMES = ("light", "dark")

SINCE = "Since 8 Nov 2026"
MOVES = [
    ("Up 2 places, from #3", "--accent"),
    ("Kept its place", "--text"),
    ("Down 2 places, from #1", "--loss"),
    ("Back after a gap, last listed 7 Nov 2026", "--text"),
    None,
]
"""What each of the newest board's five rows says of its move, with the token its words are set in: the made-up boards
of `made_up_moves` give a climb, a kept place, a fall, a return, and a New row, which says none."""

MARKS = ("Since ", "from #", "place", "Back after a gap", "\N{UPWARDS ARROW}", "\N{DOWNWARDS ARROW}")
"""What a move is written with, none of which a closed row or card shows."""

FACTS = """(row) => {
  const facts = [...row.querySelectorAll('.op .fa dl > div')];
  const probe = document.createElement('span');
  row.querySelector('.op .fa').appendChild(probe);
  const inks = {};
  for (const token of ['--accent', '--loss', '--text']) {
    probe.style.color = `var(${token})`;
    inks[token] = getComputedStyle(probe).color;
  }
  probe.remove();
  return {
    facts: facts.map(f => [f.querySelector('dt').textContent, f.querySelector('dd').textContent,
                           getComputedStyle(f.querySelector('dd')).color]),
    inks,
  };
}"""
"""An opened row's facts, each its term, its words, and the colour they are drawn in, and the colour each of the three
tokens a move may take is drawn in there."""


class TheMove(BuildTest):
    @classmethod
    def setUpClass(cls):
        """One build of the made-up boards of a move, served once and opened in one Chrome by every test."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        made_up_moves(shared)
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def open(self, width: int, scheme: str, query: str = ""):
        """The newest board, with `query` as its address's query, on a screen `width` pixels wide, in the theme
        `scheme`, once its type is in."""
        page = self.browser.new_page(viewport={"width": width, "height": 900}, color_scheme=scheme)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        page.goto(f"{self.site}/{query}", wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        return page

    def rows(self, page):
        return page.locator("table.chart > tbody > tr")

    def opened_moves(self, page) -> None:
        """Open each of the board's rows by its chevron, and see that each says its move, in its colour."""
        rows = self.rows(page)
        self.assertEqual(rows.count(), len(MOVES))
        for at, expected in enumerate(MOVES):
            with self.subTest(rank=at + 1):
                row = rows.nth(at)
                row.locator("td.wy summary").click()
                row.locator(".op .fa").wait_for()
                seen = row.evaluate(FACTS)
                terms = [fact[0] for fact in seen["facts"]]
                if expected is None:
                    self.assertNotIn(SINCE, terms)
                    continue
                words, token = expected
                self.assertEqual(terms[0], "Best board rank")
                self.assertTrue(terms[1].startswith("On the last "))
                term, said, ink = seen["facts"][2]
                self.assertEqual((term, said), (SINCE, words))
                self.assertEqual(ink, seen["inks"][token])
                self.assertEqual(terms.count(SINCE), 1)
                move = row.get_by_role("group", name="Board history", exact=True).get_by_text(SINCE, exact=True)
                self.assertTrue(
                    move.evaluate(
                        "t => t.nextElementSibling.getBoundingClientRect().top >= t.getBoundingClientRect().bottom"
                    )
                )

    def test_an_opened_row_in_the_list_says_how_it_moved_since_the_board_day_before_in_its_colour(self):
        for width in (PHONE, DESKTOP):
            for scheme in SCHEMES:
                with self.subTest(width=width, scheme=scheme):
                    page = self.open(width, scheme)
                    self.opened_moves(page)
                    page.close()

    def test_an_opened_card_says_how_it_moved_since_the_board_day_before(self):
        for width in (PHONE, DESKTOP):
            for scheme in SCHEMES:
                with self.subTest(width=width, scheme=scheme):
                    page = self.open(width, scheme, "?view=cards")
                    self.assertEqual(page.evaluate("document.documentElement.dataset.layout"), "cards")
                    self.opened_moves(page)
                    page.close()

    def test_no_closed_row_or_card_shows_a_move_or_a_rank_from_the_board_day_before(self):
        """Every row closed, before any is opened, and again once the first has been opened and closed, so that the
        history is in the page and its move drawn in that row."""
        for query in ("", "?view=cards"):
            for width in (PHONE, DESKTOP):
                for scheme in SCHEMES:
                    with self.subTest(query=query, width=width, scheme=scheme):
                        page = self.open(width, scheme, query)
                        rows = self.rows(page)
                        self.assertEqual(rows.count(), len(MOVES))
                        self.assert_no_move(page)
                        first = rows.first
                        first.locator("td.wy summary").click()
                        first.locator(".op .fa").wait_for()
                        first.locator("td.wy summary").click()
                        page.wait_for_function(
                            "() => !document.querySelector('table.chart > tbody > tr details[open]')"
                        )
                        self.assert_no_move(page)
                        page.close()

    def assert_no_move(self, page) -> None:
        """No row of the board, as the page draws it, shows a move or a rank from the board day before."""
        for at, shown in enumerate(self.rows(page).all_inner_texts()):
            for mark in MARKS:
                self.assertNotIn(mark, shown, f"row {at + 1}")


if __name__ == "__main__":
    unittest.main()
