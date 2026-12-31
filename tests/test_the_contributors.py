"""An opened row's Repository facts that come with a note, in a browser: its Contributors
(AndrewGodlewsky/RisingRepos#432) and its share of commits that name an AI coding agent
(AndrewGodlewsky/RisingRepos#427).

Short facts sit two to a line in an opened row. A count worded with what it covers, "14 people who committed to the
default branch", took three lines in its half where the facts beside it took one or two, and two even on a line of
its own. The owner chose on 18 December 2026 a short value, "14 people", with one note under the Repository facts
that says what the count covers. The share of AI-signed commits is short in the same way, "37 of last 100", with the
agents across the line and a note of its own, since it counts only commits that name an agent. How many lines a value
takes is something only a browser can say, so this opens the newest board in the Chrome the machine already has,
through Playwright, as tests/test_the_move.py does.
"""

from helpers import BuildTest

from sitework.layout import chrome, published, served

PHONE, DESKTOP = 390, 1440

CONTRIBUTORS = "Contributors are the people who committed to the default branch, over all its history."
"""What the note on the Contributors count says, word for word."""

AGENT_SIGNED = (
    "Only commits that name an AI coding agent as their author or co-author are counted. Plenty of AI tools leave no "
    "mark, so a repository with none may still use AI."
)
"""What the note on the share of AI-signed commits says, word for word."""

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


class TheRepositoryFacts(BuildTest):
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

    def test_each_row_gives_its_counted_facts_on_one_line_its_agents_across_it_and_each_note_only_where_it_has_one(
        self,
    ):
        """On a phone and on a desktop, each Repository fact that comes with a note takes one line, as the paired facts
        beside it take: the Contributors count, or "Not counted" for a row read with no count, and the share of
        AI-signed commits, with the agents across the whole line where any signed. Under the facts are the notes for
        those the row has, once each and in that order. A row the file gives no reading of says none of it and has no
        note to explain any."""
        rows = [  # the row, its Contributors value, its share, its agents, and its notes
            (
                "rising-repos-example/markup-in-description",
                "14 people",
                "37 of last 100",
                "Claude, Copilot",
                [CONTRIBUTORS, AGENT_SIGNED],
            ),
            ("rising-repos-example/no-description", "Not counted", "0 of last 12", None, [CONTRIBUTORS, AGENT_SIGNED]),
            ("octocat/Hello-World", None, None, None, []),
        ]
        for width in (PHONE, DESKTOP):
            for name, contributors, share, agents, notes in rows:
                with self.subTest(width=width, row=name):
                    read = self.opened(width, name)
                    told = {term: (words, kind, lines) for term, words, kind, lines in read["facts"]}
                    self.assertEqual(told.get("Contributors"), contributors and (contributors, "", 1))
                    self.assertEqual(told.get("AI-signed commits"), share and (share, "", 1))
                    self.assertEqual(told.get("Signed by"), agents and (agents, "wide", 1))
                    self.assertEqual(read["notes"], notes)
