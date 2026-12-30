"""An opened row's share of commits an AI agent signed, in a browser (AndrewGodlewsky/RisingRepos#427).

An opened row gives how many of its repository's last commits an AI coding agent signed, and the agents, among its
Repository facts. Only signed work is counted, and a repository with none signed may still have been written with AI,
so a note under those facts says so wherever the share is. The note is the script's, and how many lines a value takes
is something only a browser can say, so this opens the newest board in the Chrome the machine already has, through
Playwright, as tests/test_the_contributors.py does.
"""

from helpers import BuildTest

from sitework.layout import chrome, published, served

PHONE, DESKTOP = 390, 1440

NOTE = (
    "AI-signed commits name an AI coding agent as their author or co-author. Plenty of AI tools leave no mark, so a "
    "repository with none may still use AI."
)
"""What the note under an opened row's Repository facts says of the share, word for word."""

CONTRIBUTORS = "Contributors are the people who committed to the default branch, over all its history."
"""The note on the count of contributors that stands before it, for each row of the example that has a reading."""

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


class TheAgentSigned(BuildTest):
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

    def test_each_row_gives_its_share_on_one_line_its_agents_on_a_line_of_their_own_and_the_note_where_it_has_one(
        self,
    ):
        """On a phone and on a desktop, a row whose file gives a share shows it on one line, as the paired facts
        beside it take, and the agents that signed, where any did, on one line across the whole width, with the note
        that only signed work is counted under the Repository facts, once; a row the file gives no reading of says
        nothing of either and has no note to explain one."""
        rows = [
            (
                "rising-repos-example/markup-in-description",
                ("37 of last 100", "", 1),
                ("Claude, Copilot", "wide", 1),
                [CONTRIBUTORS, NOTE],
            ),
            ("rising-repos-example/no-description", ("0 of last 12", "", 1), None, [CONTRIBUTORS, NOTE]),
            ("octocat/Hello-World", None, None, []),
        ]
        for width in (PHONE, DESKTOP):
            for name, share, agents, notes in rows:
                with self.subTest(width=width, row=name):
                    read = self.opened(width, name)
                    told = {term: (words, kind, lines) for term, words, kind, lines in read["facts"]}
                    self.assertEqual(told.get("AI-signed commits"), share)
                    self.assertEqual(told.get("Signed by"), agents)
                    self.assertEqual(read["notes"], notes)
