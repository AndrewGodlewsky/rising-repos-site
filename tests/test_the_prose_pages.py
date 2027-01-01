"""The pages of running text, For agents, How it works, and the page for testers, whose prose shares one rule (#771).

For agents gives addresses that hold no space. The longest had nowhere to break on a phone 320 px wide, so it ran past
the right edge and the page slid sideways. These open the pages in the Chrome the machine already has, since where a
line ends only a browser can say.
"""

from helpers import BuildTest

from sitebuild import ABOUT_PAGE, FOR_AGENTS, HOW_IT_WORKS, TESTERS
from sitework.layout import chrome, served

QUERY = "/api/discover?topic=Education&format=json&graph=topics"
"""The address the issue saw cut off."""

LINES = """() => {
  const article = document.querySelector('article.prose');
  const lines = [], split = [];
  const walk = document.createTreeWalker(article, NodeFilter.SHOW_TEXT);
  for (let node = walk.nextNode(); node; node = walk.nextNode()) {
    const range = document.createRange();
    range.selectNodeContents(node);
    for (const line of range.getClientRects()) lines.push(line.right);
    for (const word of node.data.matchAll(/(?<!\\S)[A-Za-z]+(?!\\S)/g)) {
      range.setStart(node, word.index);
      range.setEnd(node, word.index + word[0].length);
      if (range.getClientRects().length > 1) split.push(word[0]);
    }
  }
  return {
    text: article.textContent, words: article.textContent.match(/(?<!\\S)[A-Za-z]+(?!\\S)/g).length, split,
    furthest: Math.max(...lines), wide: document.documentElement.scrollWidth,
    screen: document.documentElement.clientWidth,
  };
}"""
"""The prose's text; how many plain words it holds, and those drawn over more than one line; how far right its lines
reach; and how wide the page and its screen are."""


class TheProsePages(BuildTest):
    @classmethod
    def setUpClass(cls):
        """One build, served once and opened in one Chrome by every test."""
        shared = cls()
        BuildTest.setUp(shared)
        cls.addClassCleanup(shared.doCleanups)
        shared.build_pages()
        cls.site = cls.enterClassContext(served(shared.out))
        cls.browser = cls.enterClassContext(chrome())

    def setUp(self):
        """Every test reads the one build that `setUpClass` made."""

    def seen(self, path, width):
        page = self.browser.new_page(viewport={"width": width, "height": 700})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.goto(f"{self.site}/{path.removesuffix('index.html')}", wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        return page.evaluate(LINES)

    def test_on_a_screen_320_px_wide_for_agents_and_every_line_of_it_end_inside_the_screen(self):
        """The Chrome of the tests draws its scrollbar over the page. 305 px is what a scrollbar 15 px wide leaves."""
        for width in (320, 305):
            with self.subTest(width=width):
                seen = self.seen(FOR_AGENTS, width)
                self.assertIn(QUERY, seen["text"])
                self.assertLessEqual(seen["wide"], seen["screen"])
                self.assertLessEqual(seen["furthest"], seen["screen"])

    def test_the_button_on_for_agents_copies_the_prompt_or_selects_it_where_the_browser_refuses(self):
        """#826: a reader pastes the prompt into their own assistant."""
        prompt = "Read https://risingrepos.com/llms.txt, then use its API to find repositories for: [what you need]."
        prompt += " For the best matches, open their profiles and tell me what each does and how it works."
        for refused, said in ((False, "Prompt copied."), (True, "Copy the selected text")):
            with self.subTest(refused=refused):
                page = self.browser.new_page()
                self.addCleanup(page.close)
                page.set_default_timeout(10_000)
                page.add_init_script(
                    "Object.defineProperty(navigator, 'clipboard', { value: { writeText: async (text) => {"
                    f" if ({str(refused).lower()}) throw new Error(); window.copied = text; }} }} }});"
                )
                page.goto(f"{self.site}/for-agents/", wait_until="load")
                page.get_by_role("button", name="Copy prompt").click()
                page.get_by_text(said).wait_for()
                got = "getSelection().toString()" if refused else "window.copied"
                self.assertEqual(page.evaluate(got).strip(), prompt)

    def test_for_agents_fills_the_width_of_a_computers_screen_and_is_one_column_on_a_phone(self):
        """The owner found its text pressed against the left of a computer's screen, 680 px of 1,320 (#826)."""
        for width, columns in ((390, 1), (1440, 2)):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": 900})
                self.addCleanup(page.close)
                page.goto(f"{self.site}/for-agents/", wait_until="load")
                heads = page.locator("article h2").evaluate_all("all => all.map(h => h.getBoundingClientRect().left)")
                self.assertEqual(len(set(heads)), columns)
                room, reach = page.evaluate(
                    "() => { const right = (e) => e.getBoundingClientRect().right;"
                    " return [right(document.querySelector('footer.foot')),"
                    " Math.max(...[...document.querySelectorAll('article p, article li')].map(right))]; }"
                )
                self.assertAlmostEqual(reach, room, delta=1)

    def test_no_word_that_fits_on_a_line_is_split_over_two(self):
        for path in (FOR_AGENTS, HOW_IT_WORKS, ABOUT_PAGE, TESTERS):
            for width in (390, 1440):
                with self.subTest(path, width=width):
                    seen = self.seen(path, width)
                    self.assertGreater(seen["words"], 100)
                    self.assertEqual(seen["split"], [])

    def test_each_paragraph_stands_apart_from_the_one_above_it(self):
        """About was first drawn with none of the prose's rules, its paragraphs run together and its lines as wide as a
        computer's screen (#846)."""
        for path in (HOW_IT_WORKS, ABOUT_PAGE, TESTERS):
            with self.subTest(path):
                page = self.browser.new_page(viewport={"width": 1440, "height": 900})
                self.addCleanup(page.close)
                page.goto(f"{self.site}/{path.removesuffix('index.html')}", wait_until="load")
                gaps = page.locator("article.prose p + p").evaluate_all(
                    "all => all.map(p => p.getBoundingClientRect().top"
                    " - p.previousElementSibling.getBoundingClientRect().bottom)"
                )
                self.assertGreater(len(gaps), 0)
                self.assertGreater(min(gaps), 0)

    def test_a_reader_gets_from_the_foot_of_the_root_to_who_runs_the_site_how_to_write_to_them_and_what_it_keeps(self):
        """No page said any of the three (#846)."""
        page = self.browser.new_page(viewport={"width": 390, "height": 700})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.goto(self.site, wait_until="load")
        page.get_by_role("link", name="About and privacy").click()
        page.get_by_role("heading", name="About Rising Repos", level=1).wait_for()
        for heading, held in (
            ("Who runs it", 'a[href="https://github.com/AndrewGodlewsky"]'),
            ("How to get in touch", 'a[href$="/rising-repos-site/issues/new"]'),
            ("What the site keeps about your visit", "text=IP address"),
        ):
            with self.subTest(heading):
                page.get_by_role("heading", name=heading, level=2).wait_for()
                self.assertGreater(page.locator("article.prose").locator(held).count(), 0)
