"""An opened row's Contributors fact, in a browser (AndrewGodlewsky/RisingRepos#432).

Short facts sit two to a line in an opened row. A count worded with what it covers, "14 people who committed to the
default branch", took three lines in its half where the facts beside it took one or two, and two even on a line of
its own. The owner chose a short value, "14 people", with one note under the Repository facts that says what the
count covers. How many lines a value takes is something only a browser can say, so these open the newest board in the
Chrome the machine already has, through Playwright, as tests/test_the_move.py does.
"""

from helpers import BuildTest

from sitework.layout import chrome, published, served

PHONE, DESKTOP = 390, 1440

NOTE = "Contributors are the people who committed to the default branch, over all its history."
"""What the note under an opened row's Repository facts says, word for word."""

READ = """(row) => {
  const group = row.querySelector('.op .fa [aria-label="Repository"]');
  const lines = el => {
    const range = document.createRange();
    range.selectNodeContents(el);
    return new Set([...range.getClientRects()].map(box => Math.round(box.top))).size;
  };
  return {
    facts: [...row.querySelectorAll('.op .fa dl > div')].map(pair =>
      [pair.querySelector('dt').textContent, pair.className, lines(pair.querySelector('dd'))]),
    notes: group ? [...group.querySelectorAll('p.drawing-note')].map(note => note.textContent) : [],
  };
}"""
"""Run on an opened row: each fact's term, its kind, and the lines its value takes, and the notes under its
Repository facts."""


class TheContributors(BuildTest):
    @classmethod
    def setUpClass(cls):
        """One build of the made-up boards, served once and opened in one Chrome by every test."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def opened(self, width: int, name: str) -> dict:
        """The row of the newest board whose repository is `name`, opened on a screen `width` pixels wide, read."""
        page = self.browser.new_page(viewport={"width": width, "height": 900})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        page.goto(f"{self.site}/", wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        row = page.locator("table.chart > tbody > tr").filter(has=page.locator(f'a[href="https://github.com/{name}"]'))
        row.locator("summary").first.click()
        row.locator("details[data-drawn]").wait_for(state="attached")
        return row.evaluate(READ)

    def test_a_count_fits_its_half_of_the_line_and_the_note_says_what_it_covers(self):
        """The count takes one line, and no more than the longest of the other facts that share a line, on a phone
        and on a desktop; the note under the Repository facts says what it covers, once."""
        for width in (PHONE, DESKTOP):
            with self.subTest(width=width):
                read = self.opened(width, "rising-repos-example/markup-in-description")
                lines = {term: count for term, kind, count in read["facts"] if not kind}
                count = lines.pop("Contributors")
                self.assertEqual(count, 1)
                self.assertLessEqual(count, max(lines.values()))
                self.assertEqual(read["notes"], [NOTE])

    def test_a_row_with_no_count_says_it_was_not_counted_on_one_line_with_the_note(self):
        """A row read with no count says "Not counted" on one line, and still carries the note, since its term
        still names the fact."""
        for width in (PHONE, DESKTOP):
            with self.subTest(width=width):
                read = self.opened(width, "rising-repos-example/no-description")
                self.assertIn(("Contributors", "", 1), [tuple(fact) for fact in read["facts"]])
                self.assertEqual(read["notes"], [NOTE])

    def test_a_row_the_file_gives_no_reading_of_has_no_note(self):
        """A row with neither fact says nothing of contributors, so it has no note to explain one."""
        read = self.opened(DESKTOP, "octocat/Hello-World")
        self.assertNotIn("Contributors", [term for term, _, _ in read["facts"]])
        self.assertEqual(read["notes"], [])
