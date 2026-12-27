"""How it works as one flow diagram of the checks a repository goes through on a board day (#214).

The page explained the ranking in six sections of prose, which gave the checks out of the order RisingRepos makes
them. The owner asked for the flow diagram of the issue in their place: every check of formula 2 in that order, each
with its way off the board, the star bands the newest board's file states, a key, and four made-up repositories whose
paths the reader can light. The title block, which names the formula, and "The type", which links to the fonts'
licence, stay as they were. Since #428 its checks from "Was it counted on the board day?" to "Did it gain a fork?", and
the order of a board, are formula 3's, from RisingRepos's scoring.py and boards.py (AndrewGodlewsky/RisingRepos#339).
Its other three checks, who is followed, the hold, and the exclusion, are RisingRepos's collection's and board's rules,
which change with no new version (AndrewGodlewsky/RisingRepos#434).

`TheDiagram` reads the built markup. The rest open the page in the Chrome the machine already has, through
Playwright, as `tests/test_day_bar.py` does, since where a part sits and what the script lights only a browser can
say. They share one build, served once and opened in one Chrome, as `tests/test_search_in_the_day_bar.py` does, so
that the pull request's job stays inside its time (#213).
"""

import re
import shutil
import unittest
from pathlib import Path

from helpers import BuildTest, Page, read_json, write_json

from sitebuild import HOW_IT_WORKS
from sitework.layout import chrome, served

PHONE, NARROW, DESKTOP = (390, 844), (360, 740), (1440, 900)
"""The screens the issue names: two phones and a desktop."""

SHORT = (1366, 657)
"""The window of #223 on which the sticky examples kept the foot of Breaks out's verdict out of sight."""

DIAGRAM_RULES = Path(__file__).parent.parent / "sitebuild" / "templates" / "css" / "how-it-works.css"
"""The stylesheet whose second part holds the diagram's rules, which How it works alone carries."""

PROSE = (
    "Two days against the twelve before",
    "A floor of 1 star a day",
    "Who makes the board",
    "Before a repository can be scored",
    "Every gain counts",
    "What a row shows",
)
"""The six sections of prose the diagram takes the place of."""

ORDER = [
    ("begin", "One repository, one board day"),
    ("stage", "1 · Collecting"),
    ("check", "Is it followed?"),
    ("answer", "no"),
    ("off", "Never counted"),
    ("answer", "yes"),
    ("stage", "2 · Can it be scored?"),
    ("check", "Was it counted on the board day?"),
    ("answer", "no"),
    ("off", "No score today"),
    ("answer", "yes"),
    ("check", "And on two of the three days before it?"),
    ("answer", "no"),
    ("off", "No score today"),
    ("answer", "yes"),
    ("stage", "3 · Is it rising?"),
    ("step", "Work out its score"),
    ("check", "Has it 20 new stars or more?"),
    ("answer", "no"),
    ("off", "Not rising"),
    ("answer", "yes"),
    ("check", "Did each step bring a fifth of the gain?"),
    ("answer", "no"),
    ("off", "Not rising"),
    ("answer", "yes"),
    ("check", "Is the score 3 or more?"),
    ("answer", "no"),
    ("off", "Not rising"),
    ("answer", "yes"),
    ("check", "Did it gain a fork?"),
    ("answer", "no"),
    ("off", "Not rising"),
    ("answer", "yes"),
    ("stage", "4 · The board"),
    ("check", "Is its star band held today?"),
    ("answer", "yes"),
    ("off", "Left off"),
    ("answer", "no"),
    ("check", "Is it of a kind the site never lists?"),
    ("answer", "yes"),
    ("off", "Excluded"),
    ("answer", "no"),
    ("finish", "On the board"),
]
"""The diagram top to bottom, in the order RisingRepos makes its checks: each stage, each check and step, each way off
the board, and the word on each branch. A check's way off is NO and its way on YES, but for the hold and the exclusion,
whose ways off are YES. The checks from the board day's count to the fork are formula 3's (#428), which needs no
history before a repository's last three counts, sets no loss aside, and checks its new stars, its two steps, its
score, and a fork gained. Who is followed is RisingRepos's collection's, and the hold and then the exclusion are its
board's (AndrewGodlewsky/RisingRepos#417, AndrewGodlewsky/RisingRepos#434)."""

CHECKS = sum(kind == "check" for kind, _ in ORDER)
"""How many checks the diagram holds, each with a way off beside it, taken from `ORDER` so that a check added to the
diagram is counted with no number of its own (AndrewGodlewsky/RisingRepos#435)."""

EXAMPLES = ("Breaks out", "Fast but steady", "One big day", "Just found")
"""The four examples, in the order of their buttons. Which boxes each passes through is not listed: the diagram's own
order gives it, up to where the example stops (AndrewGodlewsky/RisingRepos#435)."""

STEPS = "flow => [...flow.querySelectorAll('[data-step]')].map(element => element.dataset.step)"
"""Each box of the diagram that an example can light, top to bottom: "begin", each check and step, and "finish"."""

SEEN = """flow => {
  const box = element => element.getBoundingClientRect();
  return {
    sideways: document.documentElement.scrollWidth - window.innerWidth,
    examples: box(document.querySelector('.examples')),
    flow: box(flow),
    checks: [...flow.querySelectorAll('.step.check')].map(step => ({
      box: box(step.querySelector('.box')),
      way: box(step.querySelector('.way .off')),
    })),
  };
}"""
"""How far the page reaches past the screen's right edge; where the examples' figures and the diagram sit; and for
each check, where its box and its way off sit."""

LIT = """flow => ({
  lit: [...flow.querySelectorAll('[data-step].lit')].map(element => element.dataset.step),
  links: [...flow.querySelectorAll('[data-to].lit')].map(element => element.dataset.to),
  stops: [...flow.querySelectorAll('[data-step].stop')].map(element => element.dataset.step),
  marked: [...flow.querySelectorAll('.stops')].filter(mark => mark.checkVisibility()).map(mark =>
    mark.closest('[data-step]').dataset.step),
})"""
"""Which boxes are lit, the box each lit link leads to, which is marked as where the chosen example stops, and on
which box's way off the words "Stops here" are shown."""

FIGURES = """trace => {
  const ink = token => {
    const probe = trace.appendChild(document.createElement('span'));
    probe.style.color = `var(${token})`;
    const colour = getComputedStyle(probe).color;
    probe.remove();
    return colour;
  };
  const edges = boxes => boxes.length ? {
    left: Math.min(...boxes.map(box => box.left)), right: Math.max(...boxes.map(box => box.right)),
    top: Math.min(...boxes.map(box => box.top)), bottom: Math.max(...boxes.map(box => box.bottom)),
    lines: new Set(boxes.map(box => Math.round(box.top))).size,
  } : null;
  const card = trace.getBoundingClientRect();
  return {
    card: {left: card.left, right: card.right},
    list: trace.querySelector('dl').getBoundingClientRect().toJSON(),
    ink: ink('--text'),
    second: ink('--text-2'),
    figures: [...trace.querySelectorAll('dd')].map(dd => {
      const words = dd.textContent;
      const cut = words.lastIndexOf(', ');
      const characters = [];
      const walker = document.createTreeWalker(dd, NodeFilter.SHOW_TEXT);
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        for (let at = 0; at < node.length; at++) {
          const range = document.createRange();
          range.setStart(node, at);
          range.setEnd(node, at + 1);
          characters.push({box: range.getBoundingClientRect(), drawn: node.data[at].trim() !== '',
                           colour: getComputedStyle(node.parentElement).color});
        }
      }
      const sum = characters.slice(0, cut < 0 ? undefined : cut).filter(each => each.drawn);
      const rule = cut < 0 ? [] : characters.slice(cut + 2).filter(each => each.drawn);
      return {
        words,
        label: dd.previousElementSibling.getBoundingClientRect().toJSON(),
        figure: dd.getBoundingClientRect().toJSON(),
        overflow: dd.scrollWidth - dd.clientWidth,
        gap: parseFloat(getComputedStyle(dd).columnGap),
        sum: edges(sum.map(each => each.box)),
        rule: edges(rule.map(each => each.box)),
        sumColours: [...new Set(sum.map(each => each.colour))],
        ruleColours: [...new Set(rule.map(each => each.colour))],
      };
    }),
  };
}"""
"""Where each figure of an example's readout sits, read from its characters and not from how its markup is split, so
that the commit before is measured as this one is. A figure's sum is its text before its last ", ", and its rule the
words after it, as the issue splits them: for each, the box its drawn characters cover and on how many lines they lie,
and their colours. With them, where the figure's label and the figure sit, how far the figure's text reaches past its
own box, the gap the figure sets between its parts, the card's edges and its list's box, and the colours the page's
ink and its second ink resolve to."""


def setUpModule():
    """One build of the example, served once and opened in one Chrome by every test that opens a page."""
    global SHARED, SITE, BROWSER
    SHARED = BuildTest()
    SHARED.setUp()
    unittest.addModuleCleanup(SHARED.doCleanups)
    SHARED.build_pages()
    SITE = unittest.enterModuleContext(served(SHARED.out))
    BROWSER = unittest.enterModuleContext(chrome())


def path_to(page, stop):
    """The boxes an example lights in the diagram on `page`: every box from the top down to `stop`, the check at whose
    way off it stops, or to "On the board" for None. The flow has no branch that comes back, so its order is the path,
    and a check added to the diagram is on the path of each example that stops below it
    (AndrewGodlewsky/RisingRepos#435)."""
    steps = page.locator(".flow").evaluate(STEPS)
    return steps[: steps.index(stop or "finish") + 1]


def open_page(width_height=DESKTOP, scripts=True):
    """How it works on a screen of `width_height`, with scripts on or off, once its type is in. The caller closes it."""
    width, height = width_height
    context = BROWSER.new_context(viewport={"width": width, "height": height}, java_script_enabled=scripts)
    page = context.new_page()
    page.goto(f"{SITE}/{HOW_IT_WORKS.removesuffix('index.html')}", wait_until="load")
    if scripts:
        page.evaluate("document.fonts.ready.then(() => true)")
    return context, page


class TheDiagram(BuildTest):
    def page(self):
        return self.build_pages()[HOW_IT_WORKS]

    def flow(self, page):
        (flow,) = [element for element in page.all("div") if "flow" in element.classes()]
        return flow

    def test_below_the_title_block_the_page_holds_the_diagram_its_answers_and_the_type_and_none_of_the_old_prose(self):
        """The article answers six questions, including how to compare gains without changing ranks (#315, #619,
        #685), then names the type. None of the sections the diagram replaced comes back (#214)."""
        main = self.page().one("main")
        parts = [child for child in main.children if not isinstance(child, str)]
        self.assertEqual(["head" in part.classes() for part in parts[:3]], [True, False, False])
        self.assertEqual([part.tag for part in parts[3:]], ["footer"], "only the page's foot follows the type")
        diagram, article = parts[1], parts[2]
        self.assertEqual(len([element for element in diagram.all("div") if "flow" in element.classes()]), 1)
        self.assertEqual(article.tag, "article")
        self.assertEqual(
            [heading.text() for heading in article.all("h2")],
            [
                "What is Rising Repos?",
                "How is it different from GitHub's Trending list?",
                "Why is a fast-growing repository not on the board?",
                "What are Climbing steadily and Just launched?",
                "Which repositories gained the most stars on a board day?",
                "How can I follow the boards?",
                "The type",
            ],
        )
        self.assertIn('choose "Most stars gained"', article.text())
        self.assertIn("Just found ranks higher", article.text())
        headings = [heading.text() for heading in main.all() if heading.tag in ("h2", "h3")]
        for title in PROSE:
            with self.subTest(title):
                self.assertNotIn(title, headings)
        self.assertEqual([element for element in main.all() if "days14" in element.classes()], [])

    def test_it_holds_every_check_step_and_way_off_in_the_order_risingrepos_makes_them_each_branch_labelled_yes_or_no(
        self,
    ):
        seen = []
        for element in self.flow(self.page()).all():
            kinds = element.classes()
            if "begin" in kinds:
                seen.append(("begin", element.text()))
            elif "stage-name" in kinds:
                seen.append(("stage", element.text()))
            elif "ask" in kinds:
                step = element.parent.parent
                seen.append(("step" if "work" in step.classes() else "check", element.text()))
            elif "answer" in kinds:
                seen.append(("answer", element.text().lower()))
            elif "off-name" in kinds:
                seen.append(("off", element.text()))
            elif "finish-name" in kinds:
                seen.append(("finish", element.text()))
        self.assertEqual(seen, ORDER)

    def test_each_box_states_formula_3s_rule_with_its_numbers(self):
        """Each number as RisingRepos's scoring.py gives it (AndrewGodlewsky/RisingRepos#339): two recent days or three,
        an earlier high and an own pace that reach 14 days before them, a pace for its size of 1 star a day and one more
        for each 1,000 stars weighed as 7 days, 20 new stars, a fifth of the gain in each step, a score of 3, a fork,
        and the order by recent pace over the stars to the power 0.75 (#428)."""
        text = self.flow(self.page()).text()
        for words in (
            "two days, or three when it has no count on one of the two days before the board day",
            "If a day it was missed had a partial or missing snapshot, the board counts it among the unranked.",
            "new stars stars on the board day above its highest count from 14 days before its recent days to their"
            " start",
            "recent pace new stars ÷ its recent days",
            "own pace stars a day from its first count in those 14 days to the start of its recent days, or 0 if it"
            " gained none",
            "for its size 1 star a day, and 1 more for each 1,000 stars when its recent days begin",
            "usual pace (own pace × the days it covers + for its size × 7) ÷ (those days + 7)",
            "score recent pace ÷ usual pace",
            "with no count in those 14 days, it is held to its size alone",
            "Has it 20 new stars or more?",
            "Each of its two steps gained at least a fifth of what its recent days gained",
            "Is the score 3 or more?",
            "Where its own pace covers all 14 days, steady growth scores well under 3, however fast it is.",
            "At least one over its recent days.",
            "A band is held only when the board day's own snapshot was partial and missed counts in that band.",
            "Ordered by pace for size, highest first: its recent pace ÷ its stars when its recent days begin, to the"
            " power 0.75",
            "Ties go by GitHub id. A board has no set length",
        ):
            with self.subTest(words):
                self.assertIn(words, text)

    def test_it_says_no_archived_repository_is_counted_and_no_repository_of_a_kind_the_site_never_lists_is_on_a_board(
        self,
    ):
        """Two rules that are not the formula's, and that RisingRepos changed without raising its version
        (AndrewGodlewsky/RisingRepos#434): a collection run counts no archived repository, and only those at the star
        floor or above that day (AndrewGodlewsky/RisingRepos#61), and a board leaves off a rising repository of adult or
        sexual content, malware, piracy, or the like (AndrewGodlewsky/RisingRepos#417). So the diagram's first check,
        its last, the foot of "On the board", and the answer on why a repository is not on the board all say so, and
        none says a repository once seen at 200 stars stays followed, or that a board lists every one that rises."""
        page = self.page()
        main = page.one("main")
        flow = self.flow(page).text()
        for words in (
            "every repository with 200 stars or more, the star floor, that is not archived",
            "An archived repository is never on a board.",
            "Rising Repos lists no repository of adult or sexual content, malware, piracy, or the like.",
            "or the site's owner excludes one, and the owner can let one back on.",
            "It keeps its score, and the rows below close up.",
            "it lists each rising repository that no hold or exclusion keeps off",
        ):
            with self.subTest(words):
                self.assertIn(words, flow)
        (answer,) = [p for p in main.all("p") if p.text().startswith("Because it is growing at about its usual pace")]
        for words in (
            "or it has fewer than 200 stars, or is archived",
            "or it is excluded, as a kind the site never lists",
        ):
            with self.subTest(words):
                self.assertIn(words, answer.text())
        for words in ("seen at 200", "every repository that rises"):
            with self.subTest(words):
                self.assertNotIn(words, main.text())

    def test_it_states_no_rule_of_formula_2_that_formula_3_does_not_have(self):
        """No loss set aside, no 15 days of counts, no twelve-day baseline, no floor under it, no least excess by size,
        and no order by score (#428)."""
        text = self.page().one("main").text()
        for words in (
            "bad data",
            "15 days",
            "12 days",
            "twelve",
            "floor of 1",
            "taken as at least 1",
            "far enough above its own trend",
            "Ranked by score",
            "by its score",
        ):
            with self.subTest(words):
                self.assertNotIn(words, text)
        self.assertNotIn("excess", text.lower())

    def test_the_star_bands_it_lists_are_the_newest_boards_own_worded_as_its_filter_words_them(self):
        def listed(page):
            (bands,) = [element for element in self.flow(page).all() if "band-list" in element.classes()]
            return [band.text() for band in bands.all("li")]

        self.assertEqual(listed(self.page()), ["200–1k", "1k–3k", "3k–10k", "10k–30k", "30k+"])
        board = read_json(self.board_file())
        bands = [{"least_stars": 500, "most_stars": 4999}, {"least_stars": 5000, "most_stars": None}]
        write_json(self.board_file(), {**board, "star_bands": bands})
        shutil.rmtree(self.out)  # built above
        built = self.build_data()
        self.assertEqual(built.returncode, 0, built.stderr)
        page = Page((self.out / HOW_IT_WORKS).read_text(encoding="utf-8"))
        self.assertEqual(listed(page), ["500–5k", "5k+"])

    def test_no_class_the_diagram_s_rules_name_is_carried_outside_the_diagram(self):
        rules = DIAGRAM_RULES.read_text(encoding="utf-8").split('{% if template == "how-it-works.html" %}')[1]
        # The selectors alone: each Jinja comment and each body of declarations taken out, and so no figure in them.
        selectors = re.sub(r"\{[^{}]*\}", " ", re.sub(r"\{#.*?#\}", " ", rules, flags=re.S))
        named = set(re.findall(r"\.(-?[A-Za-z_][\w-]*)", selectors))
        page = self.page()
        (diagram,) = [part for part in page.one("main").children if not isinstance(part, str)][1:2]
        inside = {id(diagram), *(id(element) for element in diagram.all())}
        outside = [element for element in page.all() if id(element) not in inside]
        self.assertTrue(named, "no class was read from the diagram's rules")
        self.assertEqual(
            sorted({f"{element.tag}.{kind}" for element in outside for kind in element.classes() if kind in named}),
            [],
        )

    def test_a_key_along_its_foot_names_a_check_a_step_a_way_off_and_the_chosen_path(self):
        flow = self.flow(self.page())
        (key,) = [element for element in flow.all() if "key" in element.classes()]
        self.assertIs(key, [element for element in flow.children if not isinstance(element, str)][-1])
        self.assertEqual(
            [item.text() for item in key.all("li")],
            ["A check", "A step that works something out", "Off the board that day", "The chosen example's path"],
        )


class TheDiagramOnScreen(unittest.TestCase):
    def measure(self, width_height):
        context, page = open_page(width_height)
        try:
            return page.locator(".flow").evaluate(SEEN)
        finally:
            context.close()

    def test_on_a_phone_each_way_off_is_under_its_check_the_figures_above_and_nothing_reaches_past_the_screen(self):
        for screen in (PHONE, NARROW):
            with self.subTest(screen=screen):
                seen = self.measure(screen)
                self.assertLessEqual(seen["sideways"], 0, "the page scrolls sideways")
                self.assertLessEqual(seen["examples"]["bottom"], seen["flow"]["top"] + 1, "the figures are not above")
                self.assertEqual(len(seen["checks"]), CHECKS)
                for check in seen["checks"]:
                    self.assertGreaterEqual(check["way"]["top"], check["box"]["bottom"] - 1, "a way off is not under")
                    self.assertLessEqual(check["way"]["right"], screen[0], "a way off reaches past the screen")

    def test_on_a_desktop_each_way_off_is_to_the_right_of_its_check_and_the_figures_beside_it(self):
        seen = self.measure(DESKTOP)
        self.assertLessEqual(seen["sideways"], 0, "the page scrolls sideways")
        self.assertGreaterEqual(seen["examples"]["left"], seen["flow"]["right"] - 1, "the figures are not beside it")
        self.assertLess(seen["examples"]["top"], seen["flow"]["bottom"], "the figures are not beside it")
        self.assertEqual(len(seen["checks"]), CHECKS)
        for check in seen["checks"]:
            self.assertGreaterEqual(check["way"]["left"], check["box"]["right"] - 1, "a way off is not to the right")
            self.assertLess(check["way"]["top"], check["box"]["bottom"], "a way off is not beside its check")
            self.assertGreater(check["way"]["bottom"], check["box"]["top"], "a way off is not beside its check")

    def test_with_scripts_off_the_whole_diagram_and_breaks_out_show_and_no_example_button_does(self):
        context, page = open_page(DESKTOP, scripts=False)
        try:
            flow = page.locator(".flow")
            for kind in ("stage-name", "ask", "off-name", "answer"):
                for element in flow.locator(f".{kind}").all():
                    with self.subTest(kind, words=element.inner_text()):
                        self.assertTrue(element.is_visible())
            self.assertEqual(
                sorted(flow.locator("[data-step].lit").evaluate_all("all => all.map(e => e.dataset.step)")),
                sorted(path_to(page, None)),
            )
            shown = page.locator(".trace").filter(visible=True)
            self.assertEqual(shown.count(), 1)
            self.assertIn("4,200 stars", shown.inner_text())
            self.assertEqual(page.get_by_role("button").filter(visible=True).count(), 0)
        finally:
            context.close()

    def test_with_scripts_off_the_sentence_on_the_examples_is_not_shown(self):
        context, page = open_page(DESKTOP, scripts=False)
        try:
            sentence = page.get_by_text("Each assumes a count on every day it was followed, and a complete snapshot.")
            self.assertEqual(sentence.count(), 1)
            self.assertFalse(sentence.is_visible())
        finally:
            context.close()

    def test_at_1366_by_657_breaks_out_s_verdict_can_be_read_whole(self):
        context, page = open_page(SHORT)
        try:
            seen = page.locator(".examples").evaluate(
                """examples => {
                  window.scrollTo(0, examples.parentElement.getBoundingClientRect().top + window.scrollY);
                  const verdict = document.querySelector('.trace[data-example="breakout"] .verdict');
                  const box = verdict.getBoundingClientRect();
                  return {top: box.top, bottom: box.bottom, window: window.innerHeight};
                }"""
            )
            self.assertGreaterEqual(seen["top"], 0, "the verdict's head is above the window")
            self.assertLessEqual(seen["bottom"], seen["window"], "the verdict's foot is below the window")
        finally:
            context.close()


class TheFigures(unittest.TestCase):
    """The figures of each example, which sat in a column about 130 px wide beside their labels, so that most of them
    broke across lines on a desktop and on a phone, many in the middle of a sum (#382). Each label now has a line of
    its own, its sum the card's width under it, and the words after a sum's comma, the rule it is held to, stand at
    that line's right end."""

    @classmethod
    def setUpClass(cls):
        """Every example's figures, measured on the desktop and the phone the issue names, once for the class."""
        cls.seen = {}
        for screen in (DESKTOP, PHONE):
            context, page = open_page(screen)
            try:
                page.set_default_timeout(10_000)
                for name in EXAMPLES:
                    page.get_by_role("button", name=name, exact=True).click()
                    cls.seen[screen, name] = page.locator(".trace").filter(visible=True).evaluate(FIGURES)
            finally:
                context.close()

    def each_figure(self):
        """Each figure of each example on each screen: where it was seen, for a subtest, what was measured of its
        readout, and what was measured of it."""
        figures = []
        for (screen, name), seen in self.seen.items():
            self.assertTrue(seen["figures"], f"{name} shows no figures")
            for figure in seen["figures"]:
                figures.append(({"screen": screen, "example": name, "figure": figure["words"]}, seen, figure))
        return figures

    def test_on_a_desktop_and_a_phone_no_sum_in_an_examples_figures_breaks_across_lines_or_reaches_past_its_card(self):
        for where, seen, figure in self.each_figure():
            with self.subTest(**where):
                self.assertEqual(figure["sum"]["lines"], 1, "the sum breaks across lines")
                self.assertLessEqual(figure["overflow"], 0, "the figure reaches past its own box")
                self.assertLessEqual(figure["figure"]["right"], seen["card"]["right"], "the figure is past its card")

    def test_each_figures_label_has_a_line_of_its_own_and_its_sum_starts_under_it_across_the_cards_width(self):
        for where, seen, figure in self.each_figure():
            with self.subTest(**where):
                label, box, whole = figure["label"], figure["figure"], seen["list"]
                self.assertGreaterEqual(box["top"], label["bottom"] - 1, "the figure is not under its label")
                self.assertAlmostEqual(figure["sum"]["left"], label["left"], delta=1, msg="the sum is not under it")
                self.assertAlmostEqual(box["left"], whole["left"], delta=1, msg="the figure is not the card's width")
                self.assertAlmostEqual(box["right"], whole["right"], delta=1, msg="the figure is not the card's width")

    def test_the_words_after_a_sums_comma_stand_at_the_right_end_of_its_line_in_the_second_ink(self):
        """The rule a sum is held to, "3 or more", "needs 20", "not held", or "its size alone", stands at the right
        end of the sum's line, or of the line under it where the two do not fit side by side, apart from the sum and
        in `--text-2`, while the sum stays in the ink."""
        rules = 0
        for where, seen, figure in self.each_figure():
            with self.subTest(**where):
                sum_, rule, box = figure["sum"], figure["rule"], figure["figure"]
                self.assertEqual(figure["sumColours"], [seen["ink"]], "the sum is not in the ink")
                if rule is None:
                    continue
                rules += 1
                self.assertAlmostEqual(rule["right"], box["right"], delta=1, msg="the rule is not at the line's end")
                self.assertEqual(figure["ruleColours"], [seen["second"]], "the rule is not in the second ink")
                self.assertEqual(rule["lines"], 1, "the rule breaks across lines")
                # The sum and the rule share a line when both fit with the 12 px the figure sets between its parts.
                self.assertEqual(figure["gap"], 12, "the gap between the sum and the rule is not 12 px")
                widths = (sum_["right"] - sum_["left"]) + figure["gap"] + (rule["right"] - rule["left"])
                if widths <= box["width"]:
                    self.assertAlmostEqual(rule["top"], sum_["top"], delta=1, msg="the rule is not on the sum's line")
                    self.assertGreater(rule["left"], sum_["right"], "the rule is not apart from the sum")
                else:
                    self.assertGreaterEqual(rule["top"], sum_["bottom"] - 1, "the rule is not under the sum")
        self.assertGreater(rules, 0, "no figure has a rule after a comma")


class TheExamples(unittest.TestCase):
    def setUp(self):
        self.context, self.page = open_page(DESKTOP)
        self.addCleanup(self.context.close)

    def choose(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def assert_chosen(self, name, figures, stop):
        """Only `name` is pressed, its path is lit, `stop` is marked as where it stops (None for "On the board"),
        and of the four readouts only its own shows, with `figures` in its text. The text is read as a screen
        reader is given it, since a sum and the rule after its comma stand apart, and the comma between them is
        for a screen reader alone (#382)."""
        buttons = self.page.locator(".examples").get_by_role("button")
        self.assertEqual(
            {button.inner_text(): button.get_attribute("aria-pressed") for button in buttons.all()},
            {each: "true" if each == name else "false" for each in EXAMPLES},
        )
        seen = self.page.locator(".flow").evaluate(LIT)
        path = path_to(self.page, stop)
        self.assertEqual(sorted(seen["lit"]), sorted(path))
        self.assertEqual(sorted(seen["links"]), sorted(path[1:]), "a link is lit off the path, or one on it is not")
        self.assertEqual(seen["stops"], [] if stop is None else [stop])
        self.assertEqual(seen["marked"], [] if stop is None else [stop])
        shown = self.page.locator(".trace").filter(visible=True)
        self.assertEqual(shown.count(), 1)
        text = " ".join(shown.text_content().split())
        for words in figures:
            with self.subTest(name, words=words):
                self.assertIn(words, text)

    def test_when_the_page_opens_breaks_out_is_chosen_its_path_lit_to_on_the_board_and_its_figures_shown(self):
        """Its figures by formula 3's rules: 3,680 stars when its last two days began, a pace of 1 + 3.68 for its size
        weighed as 7 days against its own 30 a day over 14, its 520 new stars over 2 days against that, and its pace
        for size, 260 over 3,680 to the power 0.75, which is 472.48 (#428)."""
        self.assert_chosen(
            "Breaks out",
            [
                "4,200 stars",
                "30 a day for 14 days, then 240 and 280, and 4 forks",
                "1 + 3,680 ÷ 1,000 = 4.68",
                "(30 × 14 + 4.68 × 7) ÷ 21 = 21.56",
                "520 ÷ 2 ÷ 21.56 = 12.06, 3 or more",
                "3k–10k, not held",
                "On the board",
                "260 ÷ 3,680 to the power 0.75 = 0.55",
            ],
            None,
        )

    def test_fast_but_steady_lights_its_path_to_the_score_of_3_and_stops_there_not_rising(self):
        """(400 × 14 + 52.1 × 7) ÷ 21 is 284.03, and 450 over it is 1.58 (#428)."""
        self.choose("Fast but steady")
        self.assert_chosen(
            "Fast but steady",
            [
                "52,000 stars",
                "400 a day for 14 days, then 450 on each of its last two",
                "1 + 51,100 ÷ 1,000 = 52.1",
                "(400 × 14 + 52.1 × 7) ÷ 21 = 284.03",
                "900 ÷ 2 ÷ 284.03 = 1.58, under 3",
                "Not rising",
            ],
            "three",
        )

    def test_one_big_day_lights_its_path_to_the_two_steps_and_stops_there_not_rising(self):
        """Its first step brought 4 of its 600, under the fifth, 120, that each step needs (#428)."""
        self.choose("One big day")
        self.assert_chosen(
            "One big day",
            ["1,800 stars", "4 + 596 = 600, needs 20", "4 and 596, 4 is under a fifth of 600", "Not rising"],
            "steps",
        )

    def test_a_screen_reader_hears_a_sums_comma_at_once_after_its_figure_and_the_comma_is_not_drawn(self):
        """The browser tests' own reading of the page put a space before the comma, "600 , needs 20", while the
        markup's text, which `assert_chosen` reads, held "600, needs 20" (#392). Every sum with a rule is read."""
        heard = {}
        for name in EXAMPLES:
            self.choose(name)
            rows = self.page.locator(".trace").filter(visible=True).locator("dd:has(.trace-rule)")
            for row in rows.all():
                comma = row.locator(".trace-comma")
                self.assertEqual(comma.evaluate("comma => comma.getBoundingClientRect().width"), 0, row.inner_text())
                heard.setdefault(name, []).append(row.aria_snapshot().removeprefix("- definition: ").strip('"'))
        self.assertEqual(
            heard,
            {
                "Breaks out": ["520 ÷ 2 ÷ 21.56 = 12.06, 3 or more", "3k–10k, not held"],
                "Fast but steady": ["900 ÷ 2 ÷ 284.03 = 1.58, under 3"],
                "One big day": ["4 + 596 = 600, needs 20", "4 and 596, 4 is under a fifth of 600"],
                "Just found": [
                    "1 + 300 ÷ 1,000 = 1.3, its size alone",
                    "120 ÷ 2 ÷ 1.3 = 46.15, 3 or more",
                    "200–1k, not held",
                ],
            },
        )

    def test_just_found_is_held_to_the_pace_for_its_size_alone_and_goes_on_to_the_board(self):
        """First counted two days before the board day, it has no own pace, so its usual pace is 1 + 300 ÷ 1,000; its
        score 60 over 1.3 is 46.15, and its pace for size 60 over 300 to the power 0.75, 72.08, is 0.83 (#428)."""
        self.choose("Just found")
        self.assert_chosen(
            "Just found",
            [
                "First counted two days before the board day, at 300 stars",
                "It gained 50, then 70, and 3 forks",
                "1 + 300 ÷ 1,000 = 1.3, its size alone",
                "120 ÷ 2 ÷ 1.3 = 46.15, 3 or more",
                "200–1k, not held",
                "On the board",
                "60 ÷ 300 to the power 0.75 = 0.83",
            ],
            None,
        )

    def test_choosing_breaks_out_again_puts_the_page_back_as_it_opened(self):
        opened = self.page.locator(".flow").evaluate(LIT)
        self.choose("One big day")
        self.choose("Breaks out")
        self.assertEqual(self.page.locator(".flow").evaluate(LIT), opened)
        self.assertEqual(opened["marked"], [])
        self.assertEqual(self.page.locator(".trace").filter(visible=True).count(), 1)
        self.assertIn("4,200 stars", self.page.locator(".trace").filter(visible=True).inner_text())


if __name__ == "__main__":
    unittest.main()
