"""An opened row's Contributors fact, in a browser (AndrewGodlewsky/RisingRepos#432).

Short facts sit two to a line in an opened row. A count worded with what it covers, "14 people who committed to the
default branch", took three lines in its half where the facts beside it took one or two, and two even on a line of
its own. The owner chose on 18 December 2026 a short value, "14 people", with one note under the Repository facts
that says what the count covers. How many lines a value takes is something only a browser can say, so this opens the
newest board in the Chrome the machine already has, through Playwright, as tests/test_the_move.py does.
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
    facts: [...row.querySelectorAll('.op .fa dl > div')].map(pair => [pair.querySelector('dt').textContent,
      pair.querySelector('dd').textContent, pair.className, lines(pair.querySelector('dd'))]),
    notes: group ? [...group.querySelectorAll('p.drawing-note')].map(note => note.textContent) : [],
  };
}"""
"""Run on an opened row: each fact's term, its words, its kind, and the lines its value takes, and the notes under its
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

    def test_each_row_gives_its_count_on_one_line_and_the_note_only_where_it_has_one(self):
        """On a phone and on a desktop, a row with a count, and a row read with no count, give the value on one line,
        as the paired facts beside them take, with the note under the Repository facts, once; a row the file gives no
        reading of says nothing of contributors and has no note to explain one."""
        rows = [
            ("rising-repos-example/markup-in-description", "14 people", [NOTE]),
            ("rising-repos-example/no-description", "Not counted", [NOTE]),
            ("octocat/Hello-World", None, []),
        ]
        for width in (PHONE, DESKTOP):
            for name, value, notes in rows:
                with self.subTest(width=width, row=name):
                    read = self.opened(width, name)
                    told = {term: (words, lines) for term, words, kind, lines in read["facts"] if not kind}
                    self.assertEqual(told.get("Contributors"), None if value is None else (value, 1))
                    # The note on commits an AI agent signed stands beside it, and tests/test_the_agent_signed.py holds
                    # it (AndrewGodlewsky/RisingRepos#427).
                    self.assertEqual([note for note in read["notes"] if note == NOTE], notes)
