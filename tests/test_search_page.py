"""The archive search page (`/search/`) and on-demand earlier-boards expansion in opened rows (#242)."""

import json
import re
import unittest
from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

from helpers import BuildTest, read_json, write_json
from playwright.sync_api import expect
from test_llms import FOOT_SEARCH, SEARCH_AS_TEXT, TASK_LINKS
from test_page_weight import typical_rows
from test_repository_link import NAME_PARTS, TURNED, drawn
from test_the_language_and_order_menus import LONG

from sitebuild import SEARCH
from sitebuild.formatting import day_name
from sitework.layout import chrome, published, served


class TheSearchPage(BuildTest):
    def test_search_page_makes_no_api_request_on_load_and_renders_results_safely_on_submit(self):
        """#242, ADR 0010: /search/ sends zero /api/ requests on initial load, fetches /api/discover?format=json only on
        explicit submit, escapes hostile owner-written fields via textContent (P5, P6), paginates, and degrades
        gracefully offline or with scripts off."""
        self.build_pages()
        seen_urls: list[str] = []

        def mock_search(route):
            seen_urls.append(route.request.url)
            if "fail=1" in route.request.url or "q=offline" in route.request.url:
                route.abort()
                return
            page = 2 if "page=2" in route.request.url else 1
            payload = {
                "format": 1,
                "total": 25,
                "page": page,
                "page_size": 20,
                "results": [
                    {
                        "repository": "octocat/Hello-World" if page == 1 else "octocat/Spoon-Knife",
                        "language": "Python",
                        "stars": 12345,
                        "last_board_day": "2026-11-09",
                        "last_rank": 3,
                        "owner_description": "<img src=x onerror=alert(1)> Safe <b>description</b>",
                    }
                ],
            }
            route.fulfill(status=200, content_type="application/json", body=json.dumps(payload))

        with served(self.out) as site, chrome() as browser:
            # Both alternatives are ordinary links and need no script (#508).
            no_js = browser.new_context(java_script_enabled=False, viewport={"width": 1440, "height": 900})
            plain = no_js.new_page()
            plain.goto(f"{site}/{SEARCH.removesuffix('index.html')}", wait_until="load")
            self.assertIn("Search without scripts", plain.locator("main").inner_text())
            self.assertEqual(
                {href for href in plain.locator("a[href]").evaluate_all("a => a.map(x => x.href)") if "/api/" in href},
                {
                    "https://risingrepos.com/api/discover?format=html",
                    "https://risingrepos.com/api/topics?format=html",
                    SEARCH_AS_TEXT,
                    FOOT_SEARCH,
                    *TASK_LINKS,
                },
            )
            no_js.close()

            # With scripts on, initial load sends zero /api/ requests.
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.set_default_timeout(10_000)
            page.route("**/api/**", mock_search)
            page.goto(f"{site}/{SEARCH.removesuffix('index.html')}", wait_until="load")
            self.assertEqual(seen_urls, [])

            # Submitting a search queries /api/discover?q=pdf&format=json and renders safely.
            page.locator("#archive-q").fill("pdf")
            page.locator(".search-go").click()
            page.locator(".search-item").first.wait_for()
            self.assertEqual(len(seen_urls), 1)
            self.assertIn("/api/discover?q=pdf&format=json", seen_urls[0])
            self.assertEqual(page.locator("#archive-results img, #archive-results b").count(), 0)
            self.assertIn("<img src=x onerror=alert(1)>", page.locator(".search-desc").first.inner_text())
            self.assertEqual(
                page.locator(".search-name").first.get_attribute("href"), "https://github.com/octocat/Hello-World"
            )

            # Pagination fetches page 2.
            page.get_by_role("button", name="Next").click()
            page.wait_for_function("() => document.querySelector('.search-name').textContent === 'octocat/Spoon-Knife'")
            self.assertIn("page=2", seen_urls[-1])

            # Offline / failing API degrades cleanly.
            page.locator("#archive-q").fill("offline")
            page.locator(".search-go").click()
            page.wait_for_function(
                "() => document.getElementById('archive-status').textContent.includes('could not be reached')"
            )
            page.close()

    def test_a_task_result_shows_its_best_rank_and_opens_its_history_under_each_days_name(self):
        """The archive uses the repository's identity even when its earlier name has changed (#533)."""
        row = read_json(self.board_file())["rows"][0]
        old = read_json(self.board_file("2026-11-08"))
        self.write_board({**old, "state": "rows", "rows": [{**row, "full_name": "before/pdf"}]})
        self.build_pages()
        item = {
            "repository": row["full_name"],
            "github_id": row["github_id"],
            "best_rank": 1,
            "board_count": 2,
            "language": "Rust",
            "stars": 425,
            "generated_summary": "<b>Read tables</b>",
            "generated_how": "x" * 300,
            "license": "MIT",
            "last_board_day": "2026-11-09",
            "topics": [{"topic": "Git Tools > Git TUIs"}],
            "matched": ["pdf in generated headline"],
            "omitted": ["tables"],
        }
        history = [{"day": "2026-11-08", "rank": 1}, {"day": "2026-11-09", "rank": 1}]
        with served(self.out) as site, chrome() as browser:
            page = browser.new_page(viewport={"width": 360, "height": 780})
            page.set_default_timeout(4000)
            asked = []

            def profile(route):
                asked.append(route.request.url)
                route.fulfill(json={"history": history})

            page.route("**/api/profile/*", profile)
            page.route(
                "**/api/discover*detail=full",
                lambda route: route.fulfill(json={"results": [item], "total": 1, "page_size": 10}),
            )
            page.goto(f"{site}/search/?q=pdf+tables&order=best")
            self.assertEqual(page.locator("#archive-order").input_value(), "best")
            result = page.locator(".search-item")
            self.assertIn("Best rank #1", result.text_content())
            self.assertNotIn("pdf in generated headline", result.inner_text())
            self.assertEqual(asked, [])
            details = result.get_by_role("button", name="Details for " + row["full_name"])
            for width, theme in ((390, "dark"), (1440, "light")):
                page.set_viewport_size({"width": width, "height": 844})
                page.emulate_media(color_scheme=theme, reduced_motion="reduce")
                expect(page.locator("#trail-field")).to_be_hidden()
                head = page.locator(".head").bounding_box()
                title = page.locator("#search").bounding_box()
                self.assertLessEqual(title["y"] - head["y"], 16)
                self.assertLessEqual(head["y"] + head["height"] - title["y"] - title["height"], 6)
                self.assertEqual(
                    result.bounding_box()["width"], page.locator("#archive-search").bounding_box()["width"]
                )
                headings = page.locator(".search-columns span")
                if width == 1440:
                    expect(headings).to_have_text(["Repository", "Language", "Stars", "Best rank"])
                    for col, key in enumerate(("lang", "stars", "best"), 1):
                        header = headings.nth(col).bounding_box()
                        cell = result.locator(".search-" + key).bounding_box()
                        self.assertLessEqual(header["y"] + header["height"], cell["y"])
                        self.assertAlmostEqual(header["x"] + header["width"], cell["x"] + cell["width"], delta=1)
                else:
                    expect(page.locator(".search-columns")).to_be_hidden()
                    expect(result.get_by_text("stars", exact=True)).to_be_visible()
                details.press("Enter")
                expect(details).to_have_attribute("aria-expanded", "true")
                expect(details).to_be_focused()
                self.assertIn("pdf in generated headline", result.inner_text())
                self.assertIn("Missing words: tables", result.inner_text())
                expect(result.get_by_text("What it is", exact=True)).to_be_visible()
                expect(result.get_by_text("<b>Read tables</b>", exact=True)).to_be_visible()
                expect(result.get_by_text("How it works", exact=True)).to_be_visible()
                expect(result.get_by_text("x" * 300, exact=True)).to_be_visible()
                card = result.locator(".search-profile")
                summary, how = card.locator("h3").all()
                first, second = summary.bounding_box(), how.bounding_box()
                if width == 1440:
                    self.assertEqual(first["y"], second["y"])
                    self.assertGreater(second["x"], first["x"] + first["width"])
                else:
                    self.assertEqual(first["x"], second["x"])
                    self.assertGreater(second["y"], first["y"] + first["height"])
                name = row["full_name"]
                expect(card.get_by_role("link", name="GitHub")).to_have_attribute("href", f"https://github.com/{name}")
                expect(card.get_by_role("link", name="Last board")).to_have_attribute(
                    "href", f"/days/{NEWEST}/?open={name}"
                )
                expect(card.get_by_text("MIT", exact=True)).to_be_visible()
                expect(card.get_by_text("9 Nov 2026", exact=True)).to_be_visible()
                expect(card.get_by_role("button", name="Git TUIs")).to_be_visible()
                expect(card.get_by_text("Board history · 2 appearances")).to_be_visible()
                self.assertEqual(asked, [])
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                details.press("Space")
                expect(result.get_by_text("How it works", exact=True)).to_be_hidden()
                result.locator(".search-desc").click()
                expect(result.get_by_text("How it works", exact=True)).to_be_visible()
                result.locator(".search-desc").click()
            self.assertEqual(asked, [])
            details.press("Enter")
            result.get_by_text("Board history · 2 appearances").click()
            self.assertEqual(
                result.locator("details a").last.get_attribute("href"), "/days/2026-11-08/?open=before/pdf"
            )
            self.assertEqual(asked, [f"{site}/api/profile/{row['github_id']}?format=json"])
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            with page.expect_request(
                "**/api/discover?q=pdf+tables&order=stars&format=json&graph=topics&facets=1&scope=rising&detail=full"
            ):
                page.locator("#archive-order").select_option("stars")
            page.go_back()
            self.assertEqual(page.locator("#archive-order").input_value(), "best")

    def test_an_opened_row_with_earlier_boards_fetches_and_renders_them_on_click(self):
        """#242: when an opened row has boards older than the 30-day window, clicking 'Show all earlier boards'
        fetches /api/repo/<owner>/<name>?format=json on demand and lists only the earlier board days."""
        newest = read_json(self.board_file())
        older_template = read_json(self.board_file("2026-11-08"))
        target = newest["rows"][0]
        start = date.fromisoformat("2026-11-09")
        entries = [{"board_day": "2026-11-09", "row_count": len(newest["rows"])}]
        for back in range(1, 35):
            day = (start - timedelta(days=back)).isoformat()
            rows = [{**target, "rank": 1}] if back == 33 else []
            write_json(
                self.board_file(day),
                {
                    **older_template,
                    "board_day": day,
                    "published_at": f"{day}T23:00:00Z",
                    "state": "rows" if rows else "empty",
                    "rows": rows,
                },
            )
            entries.append({"board_day": day, "row_count": len(rows)})
        write_json(self.index, {**read_json(self.index), "board_days": entries})
        self.build_pages()

        asked: list[str] = []
        fail_once = [True]

        def mock_repo(route):
            asked.append(route.request.url)
            if fail_once[0]:
                fail_once[0] = False
                route.abort()
                return
            payload = {
                "format": 1,
                "repository": {
                    "full_name": target["full_name"],
                    "history": [
                        {"board_day": "2026-10-07", "rank": 1},
                        {"board_day": "2026-11-09", "rank": 1},
                    ],
                },
            }
            route.fulfill(status=200, content_type="application/json", body=json.dumps(payload))

        with served(self.out) as site, chrome() as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.clock.set_fixed_time(published(self.out))
            page.route("**/api/repo/**", mock_repo)
            page.goto(site, wait_until="load")
            row = page.locator("table.chart > tbody > tr").first
            row.locator("td.wy summary").click()
            row.locator("td.wy details[data-drawn]").wait_for()
            # Zero /api/ requests on opening the row itself.
            self.assertEqual(asked, [])
            button = row.locator("button.more-before")
            self.assertEqual(button.count(), 1)
            # First click fails -> graceful error note and retry button.
            button.click()
            row.locator(".more-before-err").wait_for()
            self.assertEqual(len(asked), 1)
            # Second click succeeds -> lists only boards older than the 30-day window and removes the button.
            button.click()
            row.locator(".earlier-list li").first.wait_for()
            self.assertEqual(row.locator("button.more-before").count(), 0)
            self.assertEqual(row.locator(".earlier-list a").all_text_contents(), ["2026-10-07"])
            # Each opens that board with the row named by ?open=, as the board day lists it (#462).
            self.assertEqual(
                row.locator(".earlier-list a").first.get_attribute("href"),
                f"/days/2026-10-07/?open={target['full_name']}",
            )
            page.close()


LOOK = (
    "height",
    "paddingTop",
    "paddingRight",
    "paddingBottom",
    "paddingLeft",
    "borderTopWidth",
    "borderRightWidth",
    "borderBottomWidth",
    "borderLeftWidth",
    "borderTopStyle",
    "borderRightStyle",
    "borderBottomStyle",
    "borderLeftStyle",
    "borderTopColor",
    "borderRightColor",
    "borderBottomColor",
    "borderLeftColor",
    "borderTopLeftRadius",
    "borderTopRightRadius",
    "borderBottomRightRadius",
    "borderBottomLeftRadius",
    "backgroundColor",
    "color",
    "fontFamily",
    "fontSize",
    "fontWeight",
)
"""What a menu's look is made of, as the browser computes it: its height, padding, edge, corners, fill, ink, and
type. Not its line height, which Chrome draws a menu at as its own whatever a rule sets."""

LOOK_OF = """([selector, names]) => {
  const look = getComputedStyle(document.querySelector(selector));
  return Object.fromEntries(names.map(name => [name, look[name]]));
}"""
"""The look of the element `selector` finds, by the names in `LOOK`."""

TOKENS = """() => {
  const probe = document.createElement('div');
  probe.style.cssText = 'border: 1px solid var(--line); background: var(--surface); color: var(--text);'
    + ' font-family: var(--sans); outline: 2px solid var(--accent)';
  document.body.append(probe);
  const look = getComputedStyle(probe);
  const tokens = {line: look.borderTopColor, surface: look.backgroundColor, text: look.color,
                  sans: look.fontFamily, accent: look.outlineColor};
  probe.remove();
  return tokens;
}"""
"""The colours and the face that the page's tokens `--line`, `--surface`, `--text`, `--accent`, and `--sans` hold in
the theme the page is drawn in, as the browser computes them."""

BOXES_OF = """(selectors) => Object.fromEntries(selectors.map(selector => {
  const drawn = document.querySelector(selector).getBoundingClientRect();
  return [selector, {left: drawn.left, right: drawn.right, top: drawn.top, bottom: drawn.bottom, width: drawn.width}];
}))"""
"""The box each selector's element is drawn in."""

RING = """() => {
  const look = getComputedStyle(document.activeElement);
  return {id: document.activeElement.id, visible: document.activeElement.matches(':focus-visible'),
          style: look.outlineStyle, width: look.outlineWidth, color: look.outlineColor, offset: look.outlineOffset};
}"""
"""Which element the keyboard is on, whether it shows its ring, and the ring's outline."""

SEARCH_FORM = ("#archive-search", "#archive-q", "#archive-lang", "#archive-since", ".search-go")
"""The Search page's form, its search box, its two menus, and its button."""


class TheSearchPagesMenus(BuildTest):
    """The language and board window keep the look of the board menus in the new toolbar (#828)."""

    @classmethod
    def setUpClass(cls):
        """One build of the example, served once and opened in one Chrome by every test. Its newest board gives its
        first row the long language, so that the Search page's language menu is as wide as a published one has been
        and a board's root has a filter to compare with."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        newest = read_json(shared.board_file())
        shared.write_board({**newest, "rows": [{**newest["rows"][0], "language": LONG}, *newest["rows"][1:]]})
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def open(self, address: str, width: int, height: int, scheme: str = "light"):
        """The page at `address` on a screen `width` by `height` pixels, in the theme `scheme`, once its type is in."""
        page = self.browser.new_page(viewport={"width": width, "height": height}, color_scheme=scheme)
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        page.goto(f"{self.site}/{address}", wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        return page

    def search_page(self, width: int, height: int, scheme: str = "light"):
        page = self.open(SEARCH.removesuffix("index.html"), width, height, scheme)
        page.locator("#filters-toggle").click()
        return page

    def reach(self, page, selector: str) -> dict:
        """Bring the keyboard to the element `selector` finds, by a Tab from the control before it, and give its
        ring."""
        page.focus(selector)
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Tab")
        return page.evaluate(RING)

    def test_both_menus_are_38_px_tall_with_a_board_menus_edge_corner_fill_ink_type_and_padding(self):
        for width, height in ((1440, 900), (1024, 768), (768, 1024), (430, 932), (390, 844), (360, 780)):
            for scheme in ("light", "dark"):
                with self.subTest(width=width, scheme=scheme):
                    board = self.open("", width, height, scheme).evaluate(LOOK_OF, ["#language", list(LOOK)])
                    page = self.search_page(width, height, scheme)
                    self.assertControlsFit(page)
                    for menu in ("#archive-lang", "#archive-since"):
                        look = page.evaluate(LOOK_OF, [menu, list(LOOK)])
                        self.assertEqual(look["height"], "38px", menu)
                        self.assertEqual(look, board, menu)

    def test_a_menus_edge_fades_under_the_pointer_as_the_search_boxs_beside_it_does(self):
        page = self.search_page(1440, 900)
        box = page.evaluate(LOOK_OF, ["#archive-q", ["transitionProperty", "transitionDuration"]])
        fades = dict(zip(box["transitionProperty"].split(", "), box["transitionDuration"].split(", "), strict=True))
        self.assertIn("border-color", fades)
        for menu in ("#archive-lang", "#archive-since"):
            look = page.evaluate(LOOK_OF, [menu, ["transitionProperty", "transitionDuration"]])
            menu_fades = dict(
                zip(look["transitionProperty"].split(", "), look["transitionDuration"].split(", "), strict=True)
            )
            self.assertEqual(menu_fades.get("border-color"), fades["border-color"], menu)

    def assertControlsFit(self, page):
        self.assertIn(LONG, page.locator("#archive-lang option").all_text_contents())
        drawn = page.evaluate(BOXES_OF, list(SEARCH_FORM))
        form, words, language, since, go = (drawn[selector] for selector in SEARCH_FORM)
        self.assertLessEqual(words["right"], go["left"])
        self.assertLess(go["top"], words["bottom"])
        self.assertGreaterEqual(language["top"], words["bottom"])
        self.assertGreaterEqual(since["top"], language["bottom"])
        for field in (words, go, language, since):
            self.assertGreaterEqual(field["left"], form["left"])
            self.assertLessEqual(field["right"], form["right"])

    def test_a_menu_the_keyboard_reaches_shows_a_2_px_accent_ring_2_px_off_its_edge(self):
        for scheme in ("light", "dark"):
            page = self.search_page(1440, 900, scheme)
            accent = page.evaluate(TOKENS)["accent"]
            for menu in ("#archive-lang", "#archive-since"):
                with self.subTest(scheme=scheme, menu=menu):
                    ring = self.reach(page, menu)
                    self.assertEqual(ring["id"], menu.removeprefix("#"))
                    self.assertTrue(ring["visible"], ring)
                    self.assertEqual(
                        (ring["style"], ring["width"], ring["color"], ring["offset"]), ("solid", "2px", accent, "2px")
                    )

    def test_a_boards_menus_keep_their_look_when_drawn_and_when_the_keyboard_reaches_them(self):
        for width, height in ((1440, 900), (1024, 768), (768, 1024), (430, 932), (390, 844), (360, 780)):
            for scheme in ("light", "dark"):
                page = self.open("", width, height, scheme)
                tokens = page.evaluate(TOKENS)
                expected = {
                    "height": "38px",
                    **dict.fromkeys(("paddingTop", "paddingBottom"), "0px"),
                    "paddingRight": "8px",
                    "paddingLeft": "10px",
                    **{f"border{side}Width": "1px" for side in ("Top", "Right", "Bottom", "Left")},
                    **{f"border{side}Style": "solid" for side in ("Top", "Right", "Bottom", "Left")},
                    **{f"border{side}Color": tokens["line"] for side in ("Top", "Right", "Bottom", "Left")},
                    **{
                        f"border{corner}Radius": "10px"
                        for corner in ("TopLeft", "TopRight", "BottomRight", "BottomLeft")
                    },
                    "backgroundColor": tokens["surface"],
                    "color": tokens["text"],
                    "fontFamily": tokens["sans"],
                    "fontSize": "13px",
                    "fontWeight": "400",
                }
                for menu in ("#language", "#sort"):
                    with self.subTest(width=width, scheme=scheme, menu=menu):
                        self.assertEqual(page.evaluate(LOOK_OF, [menu, list(LOOK)]), expected)
                        self.assertTrue(self.reach(page, menu)["visible"])
                        self.assertEqual(page.evaluate(LOOK_OF, [menu, list(LOOK)]), expected)


WHAT_IT_FINDS = "by name or task. Narrow your search by language or recent board days."
"""The description still explains how the menus narrow a search after the introduction went (#306, #824)."""


class ASearchWithNoWords(BuildTest):
    """Without words, browse the first page or filter across all board days (#828)."""

    @classmethod
    def setUpClass(cls):
        """One build of the example, served once and opened in one Chrome by every test (#213). The example's board
        lists a Rust repository, so the language menu offers Rust."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def open(self, query: str = ""):
        """The Search page with `query` as its address's query, with every request to `/api/discover` noted in
        `self.asked` and answered with one repository of a match that runs to two pages."""
        # A reply to a previous page can arrive after the next page has opened (#836).
        asked: list[str] = []
        self.asked = asked

        def answer(route):
            asked.append(route.request.url)
            payload = {
                "format": 1,
                "total": 25,
                "page": 1,
                "page_size": 20,
                "results": [{"repository": "octocat/Hello-World", "language": "Rust", "stars": 12345}],
            }
            route.fulfill(status=200, content_type="application/json", body=json.dumps(payload))

        page = self.browser.new_page(viewport={"width": 1440, "height": 900})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        page.route("**/api/discover*", answer)
        page.goto(f"{self.site}/{SEARCH.removesuffix('index.html')}{query}", wait_until="load")
        return page

    def checkFiltersAlone(self):
        for key, value in (("lang", "Rust"), ("since", "7")):
            with self.subTest(key=key):
                page = self.open()
                if key == "since":
                    page.locator("#filters-toggle").click()
                page.locator("#archive-" + key).select_option(value)
                page.locator(".search-go").click()
                expect(page.locator("#archive-status")).to_contain_text("25 repositories")
                self.assertEqual(len(self.asked), 1)
                self.assertEqual(parse_qs(urlparse(self.asked[0]).query)[key], [value])
                page.get_by_role("searchbox").fill("agent")
                with page.expect_response("**/api/discover*"):
                    page.get_by_role("searchbox").press("Enter")
                expect(page).to_have_url(re.compile("q=agent"))
                page.get_by_role("searchbox").fill("")
                with page.expect_response("**/api/discover*"):
                    page.get_by_role("searchbox").press("Enter")
                self.assertEqual(len(self.asked), 3)
                self.assertEqual(parse_qs(urlparse(page.url).query), {key: [value]})
        page = self.open("?lang=rust")
        expect(page.locator("#archive-lang")).to_have_value("Rust")
        expect(page.locator("#archive-status")).to_contain_text("25 repositories")

    def test_the_answer_to_a_search_whose_words_were_cleared_before_it_landed_lists_nothing(self):
        """A search with no words, pressed while the answer to a search with words is still on its way, throws that
        answer away when it lands and keeps the first page of the archive (#337, #828)."""
        page = self.open()
        held = []

        def hold(route):
            held.append(route)

        page.route("**/api/discover*", hold)
        page.locator("#archive-q").fill("agent")
        with page.expect_request("**/api/discover*"):
            page.locator(".search-go").click()
        page.wait_for_function(
            "said => document.getElementById('archive-status')?.textContent === said", arg="Searching the archive…"
        )
        self.assertEqual(len(held), 1)
        page.locator("#archive-q").fill("")
        page.locator(".search-go").click()
        # Release the same valid two-page answer as the other tests in this class (#337).
        with page.expect_event("requestfinished", predicate=lambda request: "/api/discover?" in request.url):
            held[0].fallback()
        page.wait_for_timeout(250)
        self.assertGreater(page.locator("#archive-results li").count(), 0)
        self.assertTrue(page.locator("#archive-pager").is_hidden())
        self.assertEqual(
            page.locator("#archive-status").inner_text(), f"{page.locator('.search-item').count()} repositories"
        )

    def test_the_lede_description_and_first_status_say_words_run_a_search_and_the_menus_narrow_it(self):
        page = self.open()
        self.checkFiltersAlone()
        expect(page.locator("#archive-filters")).to_be_hidden()
        self.assertEqual(page.locator(".head h1").inner_text(), "Search the archive")
        described = "Search every GitHub repository that has appeared on a Rising Repos daily board " + WHAT_IT_FINDS
        for head in ('meta[name="description"]', 'meta[property="og:description"]'):
            with self.subTest(head):
                self.assertEqual(page.locator(head).get_attribute("content"), described)
        self.assertEqual(
            page.locator("#archive-status").inner_text(), f"{page.locator('.search-item').count()} repositories"
        )

    def test_words_with_a_language_still_send_one_request_and_list_its_results(self):
        page = self.open()
        page.locator("#archive-q").fill("agent")
        page.locator("#archive-lang").select_option("Rust")
        page.locator(".search-go").click()
        page.locator(".search-item").first.wait_for()
        self.assertEqual(len(self.asked), 1)
        self.assertIn("/api/discover?q=agent&lang=Rust&format=json", self.asked[0])
        self.assertEqual(page.locator(".search-name").all_text_contents(), ["octocat/Hello-World"])


NEWEST = "2026-11-09"
"""The example's newest board day, which every result below was last on."""

EARLIER = "2026-11-08"
"""The board day before it, which lists the same repositories."""

FOLLOWED = re.compile(rf"/days/({NEWEST}|{EARLIER})/(\?.*)?$")
"""The address of either board day's own page, with or without a query."""

WHERE_IT_LANDED = """() => {
  const rows = [...document.querySelectorAll("table.chart > tbody > tr")];
  const opened = rows.filter(row => row.querySelector("td.wy details[open]"));
  const box = opened.length ? opened[0].getBoundingClientRect() : null;
  return {opened: opened.map(row => rows.indexOf(row)), shown: rows.filter(row => !row.hidden).length,
          inView: !!box && box.bottom > 0 && box.top < innerHeight, scrollY: scrollY,
          cards: document.documentElement.getAttribute("data-layout") === "cards"};
}"""
"""Which rows of a board are open, by their place on it, how many are shown, whether the first one open is in view,
how far the page is scrolled, and whether the board is laid out as the cards."""


class TheBoardDayLinkOfAResult(BuildTest):
    """A search result's board day reads as the site's short date, and its link opens the repository's row on that
    board day, as a shared `?open=` address does (#308)."""

    @classmethod
    def setUpClass(cls):
        """One build, served once and opened in one Chrome by every test (#213). The newest board has 40 rows, so
        that its 30th is below the first screen of a desktop and of a phone. The board before it lists the same 40,
        the 30th by the name it had then (#599)."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        cls.rows = typical_rows(40)
        shared.write_board({**read_json(shared.board_file()), "rows": cls.rows})
        before = [*cls.rows[:29], {**cls.rows[29], "full_name": "before/renamed"}, *cls.rows[30:]]
        shared.write_board({**read_json(shared.board_file(EARLIER)), "state": "rows", "rows": before})
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def results(self, *repositories: dict, width: int = 1440, height: int = 900, cards: bool = False):
        """The Search page on a screen `width` by `height` pixels, once it lists `repositories`, the query service's
        answer to a search. With `cards`, the reader chose the cards on a board before, which the browser keeps."""
        context = self.browser.new_context(viewport={"width": width, "height": height})
        self.addCleanup(context.close)
        if cards:
            context.add_init_script("localStorage.setItem('layout', 'cards')")
        page = context.new_page()
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        answer = {"format": 1, "total": len(repositories), "page": 1, "page_size": 20, "results": [*repositories]}
        page.route(
            "**/api/discover*",
            lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(answer)),
        )
        page.goto(f"{self.site}/{SEARCH.removesuffix('index.html')}?q=word", wait_until="load")
        page.locator(".search-item").first.wait_for()
        return page

    def result(self, name: str, day: str = NEWEST) -> dict:
        """A repository as the query service answers a search with it, last on the board day `day` at rank 30."""
        return {"repository": name, "language": "Rust", "stars": 1234, "last_board_day": day, "last_rank": 30}

    def best(self, row: dict, day: str | None = EARLIER) -> dict:
        """The repository of `row` as the query service answers with it, at its best rank, 7, first on `day`."""
        found = self.result(row["full_name"])
        return {**found, "github_id": row["github_id"], "best_rank": 7, "first_best_day": day}

    def follow(self, page, link: str = ".search-seen a") -> dict:
        """Follow the first result's board-day link, or the one `link` selects, and say where the board day's page
        landed once it loaded and no row waits for its board day's `history.json`, which a row the address opens is
        drawn from first, and under `errors` what the board day's script threw. The script's last step on load opens
        the row the address names, so an error there shows nothing on the page."""
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.locator(link).first.click()
        page.wait_for_url(FOLLOWED, wait_until="load")
        page.wait_for_function("() => !document.querySelector('td.wy details[aria-busy]')")
        return {**page.evaluate(WHERE_IT_LANDED), "errors": errors}

    def test_a_results_board_day_link_leads_to_that_day_with_the_repositorys_row_named_by_open(self):
        name = self.rows[29]["full_name"]
        page = self.results(self.result(name))
        self.assertEqual(page.locator(".search-seen a").get_attribute("href"), f"/days/{NEWEST}/?open={name}")

    def test_following_a_results_board_day_link_opens_its_row_in_view_on_a_desktop_and_a_phone_as_list_and_cards(self):
        for width, height in ((1440, 900), (1024, 768), (768, 1024), (430, 932), (390, 844), (360, 780)):
            for cards in (False, True):
                with self.subTest(width=width, cards=cards):
                    page = self.results(
                        self.result(self.rows[29]["full_name"]), width=width, height=height, cards=cards
                    )
                    landed = self.follow(page)
                    self.assertEqual(landed["cards"], cards)
                    self.assertEqual(landed["opened"], [29])
                    self.assertTrue(landed["inView"])

    def test_a_results_board_day_reads_as_the_sites_short_date_inside_a_time_that_holds_the_iso_date(self):
        page = self.results(self.result(self.rows[29]["full_name"]))
        self.assertEqual(page.locator(".search-seen").inner_text(), "Last on 9 Nov 2026, rank 30")
        when = page.locator(".search-seen a > time")
        self.assertEqual(when.inner_text(), "9 Nov 2026")
        self.assertEqual(when.inner_text(), day_name(NEWEST))
        self.assertEqual(when.get_attribute("datetime"), "2026-11-09")

    def test_a_result_whose_name_is_not_owner_and_name_links_to_its_board_days_plain_address(self):
        page = self.results(self.result("<b>owner</b>/name?open=x"))
        self.assertEqual(page.locator(".search-seen a").get_attribute("href"), f"/days/{NEWEST}/")

    def test_a_result_whose_board_day_names_no_month_shows_no_board_day_link(self):
        page = self.results(self.result(self.rows[29]["full_name"], day="2026-13-09"))
        self.assertEqual(page.locator(".search-seen").count(), 0)

    def test_a_result_whose_board_day_is_no_day_of_its_month_shows_no_board_day_link(self):
        for day in ("2026-11-99", "2026-02-30"):
            with self.subTest(day=day):
                page = self.results(self.result(self.rows[29]["full_name"], day=day))
                self.assertEqual(page.locator(".search-seen").count(), 0)

    def test_following_a_link_to_a_board_that_does_not_list_the_repository_opens_no_row_and_stays_at_its_top(self):
        landed = self.follow(self.results(self.result("renamed-owner/renamed-repository")))
        self.assertEqual(landed["opened"], [])
        self.assertEqual(landed["shown"], 40)
        self.assertEqual(landed["scrollY"], 0)
        self.assertEqual(landed["errors"], [])

    def test_a_best_rank_links_to_the_first_day_at_it_with_the_repositorys_row_named_by_open(self):
        page = self.results(self.best(self.rows[4]))
        link = page.locator(".search-meta strong a")
        self.assertEqual(link.get_attribute("href"), f"/days/{EARLIER}/?open={self.rows[4]['full_name']}")

    def test_following_the_best_rank_of_a_repository_renamed_since_opens_its_row_under_its_name_then(self):
        landed = self.follow(self.results(self.best(self.rows[29])), ".search-meta strong a")
        self.assertEqual(landed["opened"], [29])
        self.assertTrue(landed["inView"])

    def test_a_result_whose_id_is_no_number_is_listed_with_its_best_rank_linked(self):
        page = self.results({**self.best(self.rows[4]), "github_id": "constructor"})
        link = page.locator(".search-meta strong a")
        self.assertEqual(link.get_attribute("href"), f"/days/{EARLIER}/?open={self.rows[4]['full_name']}")

    def test_a_screen_reader_hears_a_best_rank_with_its_board_day(self):
        page = self.results(self.best(self.rows[4]))
        self.assertEqual(page.get_by_role("link", name="#7 on 8 Nov 2026", exact=True).count(), 1)

    def test_a_best_rank_with_no_board_day_to_link_is_plain_text(self):
        for day in (None, "2026-13-08", "2026-11-99", "2026-11-08/../../search", ["2026-11-08"]):
            with self.subTest(day=day):
                rank = self.results(self.best(self.rows[4], day)).locator(".search-meta strong")
                self.assertEqual(rank.text_content(), "Best rank #7")
                self.assertEqual(rank.locator("a").count(), 0)
        never = {**self.best(self.rows[4], None), "best_rank": None}
        self.assertEqual(self.results(never).locator(".search-meta strong").count(), 0)


NAME_MARK = """(name) => {
  const after = getComputedStyle(name, '::after');
  const box = (part) => { const drawn = part.getBoundingClientRect(); return {right: drawn.right}; };
  const last = name.lastElementChild || name;
  return {tag: name.tagName, content: after.content, display: after.display, transform: after.transform,
          colour: after.color, linkColour: getComputedStyle(name).color, link: box(name),
          name: [...last.getClientRects()].map(line => ({right: line.right})), result: box(name.closest('li'))};
}"""
"""Run on a result's name: what the stylesheet draws after it and how, the name's own colour, the right edge of the
name's box, of each line of its last part, and of its result."""


class TheNameOfAResult(BuildTest):
    """A search result's name is drawn as a board's row draws a repository's name: the owner muted, the name
    underlined in the quiet line, and the turned arrow after it that says it opens on GitHub (#383)."""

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

    def results(self, *names: str, width: int = 1440, height: int = 900):
        """The Search page on a screen `width` by `height` pixels, once it lists a repository of each of `names`, the
        query service's answer to a search, with its type in place. GitHub answers with a stand-in."""
        context = self.browser.new_context(viewport={"width": width, "height": height})
        self.addCleanup(context.close)
        context.route(
            "https://github.com/**",
            lambda route: route.fulfill(content_type="text/html", body="<title>GitHub stand-in</title>"),
        )
        page = context.new_page()
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        repositories = [
            {"repository": name, "language": "Go", "stars": 1234, "last_board_day": NEWEST, "last_rank": 3}
            for name in names
        ]
        answer = {"format": 1, "total": len(names), "page": 1, "page_size": 20, "results": repositories}
        page.route(
            "**/api/discover*",
            lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(answer)),
        )
        page.goto(f"{self.site}/{SEARCH.removesuffix('index.html')}?q=agent", wait_until="load")
        page.locator(".search-item").first.wait_for()
        page.evaluate("document.fonts.ready.then(() => true)")
        return page

    def test_a_results_owner_is_in_the_muted_ink_and_its_name_is_underlined_in_the_strong_line_as_a_boards_are(self):
        page = self.results("zzet/gortex")
        parts = page.locator(".search-name").first.evaluate(NAME_PARTS)
        self.assertEqual([part["text"] for part in parts], ["zzet/", "gortex"])
        owner, name = parts
        self.assertEqual(owner["colour"], owner["muted"])
        # An underline is drawn by the box that sets it, under all its text, and is not inherited, so the owner's
        # own value cannot show a line the link draws under it. The link draws none, as a board's row's does not.
        self.assertEqual(
            page.locator(".search-name").first.evaluate("(a) => getComputedStyle(a).textDecorationLine"), "none"
        )
        self.assertEqual(owner["underline"], "none")
        self.assertEqual(name["underline"], "underline")
        self.assertEqual(name["underlineColour"], name["line"])

    def test_under_the_pointer_a_results_name_is_underlined_in_the_links_own_colour(self):
        """With reduced motion the underline's colour does not transition, so it is read at once."""
        page = self.results("zzet/gortex")
        page.emulate_media(reduced_motion="reduce")
        link = page.locator(".search-name").first
        link.hover()
        owner, name = link.evaluate(NAME_PARTS)
        hovered = link.evaluate("(link) => getComputedStyle(link).color")
        self.assertEqual(name["underline"], "underline")
        self.assertEqual(name["underlineColour"], hovered)
        self.assertNotEqual(name["underlineColour"], name["line"])

    def test_a_results_name_is_followed_by_the_turned_arrow_in_the_links_colour_on_a_desktop_and_a_phone(self):
        long = "a-long-owner-name-for-a-phone/" + "a-repository-name-long-enough-to-wrap-on-a-phone" * 2
        for width, height in ((1440, 900), (1024, 768), (768, 1024), (430, 932), (390, 844), (360, 780)):
            with self.subTest(width=width):
                page = self.results("zzet/gortex", long, width=width, height=height)
                marks = page.locator(".search-name").evaluate_all(f"names => names.map({NAME_MARK})")
                for full_name, mark in zip(("zzet/gortex", long), marks, strict=True):
                    self.assertEqual(mark["tag"], "A", full_name)
                    self.assertEqual(drawn(mark["content"]), "\N{UPWARDS ARROW}", full_name)
                    self.assertEqual(mark["display"], "inline-block", full_name)
                    self.assertEqual(mark["transform"], TURNED, full_name)
                    self.assertEqual(mark["colour"], mark["linkColour"], full_name)
                    # The link is a box of its own in the result's head, as wide as its text and the mark after it,
                    # so a name on one line ends short of the box's right edge by the mark. A name too long for one
                    # line wraps inside its result, and neither it nor its mark reaches past the result's edge.
                    if full_name == "zzet/gortex":
                        self.assertGreater(mark["link"]["right"] - mark["name"][-1]["right"], 6, full_name)
                    self.assertLessEqual(mark["link"]["right"], mark["result"]["right"], full_name)

    def test_a_results_link_text_and_accessible_name_are_owner_slash_name_and_it_opens_github_in_a_new_tab(self):
        page = self.results("zzet/gortex")
        link = page.locator("#archive-results").get_by_role("link", name="zzet/gortex", exact=True)
        self.assertEqual(link.count(), 1)
        self.assertEqual(link.inner_text(), "zzet/gortex")
        self.assertEqual(link.get_attribute("title"), "Opens on GitHub")
        self.assertEqual(link.get_attribute("referrerpolicy"), "strict-origin")
        search = page.url
        with page.context.expect_page() as opening:
            link.click()
        tab = opening.value
        tab.wait_for_load_state()
        self.assertEqual(tab.url, "https://github.com/zzet/gortex")
        self.assertEqual(page.url, search)

    def test_a_result_whose_name_is_not_owner_and_name_is_plain_text_with_no_link_and_no_mark(self):
        odd = "<b>owner</b>/name?open=x"
        page = self.results(odd)
        name = page.locator(".search-name").first
        self.assertEqual(name.evaluate("(name) => name.tagName"), "SPAN")
        self.assertEqual(name.inner_text(), odd)
        self.assertEqual(name.evaluate("(name) => getComputedStyle(name, '::after').content"), "none")
        self.assertEqual(page.locator('#archive-results a[href^="https://github.com/"]').count(), 0)


PAGES = 19
"""How many pages the query service's answer to every search below runs to, as a search for "rust" did (#425)."""

COUNT = "379 repositories matched (page {} of 19)."
"""What the status line says of the page shown, for the answer below."""


class TheBackButtonOnSearch(BuildTest):
    """Each search and each press of Previous or Next is a step the browser's Back returns to, with the form and the
    results set to match, and after Previous or Next the keyboard stays on the button pressed, or on the status line
    when that button is disabled (#425)."""

    @classmethod
    def setUpClass(cls):
        """One build of the example, served once and opened in one Chrome by every test (#213)."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def open(self, query: str = "?q=rust", scheme: str = "light", number: int = 1):
        """The Search page with `query` as its address's query, reached from the newest board, once it lists page
        `number` of a search for "rust" when the query holds one, with every request to `/api/discover` noted in
        `self.asked` and answered with one repository named for the search's words and page, of a match of 379 that
        runs to 19 pages."""
        self.asked: list[str] = []

        def answer(route):
            self.asked.append(route.request.url)
            asked = parse_qs(urlparse(route.request.url).query)
            number = int(asked.get("page", ["1"])[0])
            payload = {
                "format": 1,
                "total": 379,
                "page": number,
                "page_size": 20,
                "results": [{"repository": f"octo/{asked['q'][0]}-{number}", "language": "Rust", "stars": 1}],
            }
            route.fulfill(status=200, content_type="application/json", body=json.dumps(payload))

        page = self.browser.new_page(viewport={"width": 1440, "height": 900}, color_scheme=scheme)
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        page.route("**/api/discover*", answer)
        page.goto(f"{self.site}/", wait_until="load")
        page.goto(f"{self.site}/{SEARCH.removesuffix('index.html')}{query}", wait_until="load")
        if query:
            self.listed(page, "rust", number)
        return page

    def listed(self, page, words: str, number: int):
        """Wait until the page lists the answer to a search of `words` on page `number`, and its status line says
        so."""
        page.wait_for_function(
            "([name, said]) => document.querySelector('.search-name')?.textContent === name"
            " && document.getElementById('archive-status')?.textContent === said",
            arg=[f"octo/{words}-{number}", COUNT.format(number)],
        )

    def search(self, page, words: str):
        page.locator("#archive-q").fill(words)
        page.locator(".search-go").click()
        self.listed(page, words, 1)

    def press(self, page, button: str, words: str, number: int):
        """Press the pager's `button` with the keyboard, and wait for the page it leads to, `number`."""
        page.get_by_role("button", name=button).focus()
        page.keyboard.press("Enter")
        self.listed(page, words, number)

    def address(self, page) -> str:
        return page.url.removeprefix(f"{self.site}/{SEARCH.removesuffix('index.html')}")

    def test_after_next_twice_one_back_lists_page_2_and_the_address_ends_in_page_2(self):
        page = self.open()
        self.press(page, "Next", "rust", 2)
        self.press(page, "Next", "rust", 3)
        page.go_back()
        self.listed(page, "rust", 2)
        self.assertEqual(self.address(page), "?q=rust&page=2")

    def test_a_second_back_lists_page_1_and_the_address_is_the_search_with_no_page(self):
        page = self.open()
        self.press(page, "Next", "rust", 2)
        self.press(page, "Next", "rust", 3)
        page.go_back()
        self.listed(page, "rust", 2)
        page.go_back()
        self.listed(page, "rust", 1)
        self.assertEqual(self.address(page), "?q=rust")

    def test_a_third_back_leaves_search_for_the_board_the_reader_came_from(self):
        page = self.open()
        self.press(page, "Next", "rust", 2)
        self.press(page, "Next", "rust", 3)
        page.go_back()
        self.listed(page, "rust", 2)
        page.go_back()
        self.listed(page, "rust", 1)
        page.go_back(wait_until="load")
        self.assertEqual(page.url, f"{self.site}/")

    def test_back_after_a_second_search_lists_the_first_searchs_results_and_its_words(self):
        page = self.open()
        self.search(page, "go")
        page.go_back()
        self.listed(page, "rust", 1)
        self.assertEqual(page.locator("#archive-q").input_value(), "rust")
        self.assertEqual(self.address(page), "?q=rust")

    def test_back_after_a_second_search_sets_both_menus_to_the_first_searchs_language_and_window(self):
        page = self.open("?q=rust&lang=Rust&since=7")
        self.assertEqual(
            (page.locator("#archive-lang").input_value(), page.locator("#archive-since").input_value()), ("Rust", "7")
        )
        page.locator("#archive-lang").select_option("")
        page.locator("#archive-since").select_option("")
        self.search(page, "go")
        page.go_back()
        self.listed(page, "rust", 1)
        self.assertEqual(
            (page.locator("#archive-lang").input_value(), page.locator("#archive-since").input_value()), ("Rust", "7")
        )

    def test_back_to_a_search_that_named_no_language_or_window_sets_both_menus_to_all_and_asks_with_neither(self):
        page = self.open()
        page.locator("#filters-toggle").click()
        page.locator("#archive-lang").select_option("Rust")
        page.locator("#archive-since").select_option("7")
        self.search(page, "go")
        page.go_back()
        self.listed(page, "rust", 1)
        self.assertEqual(
            (page.locator("#archive-lang").input_value(), page.locator("#archive-since").input_value()), ("", "")
        )
        self.assertIn("/api/discover?q=rust&format=json", self.asked[-1])

    def test_back_after_the_first_search_shows_the_empty_search_page_as_it_loaded(self):
        page = self.open("")
        original = page.locator("#archive-status").inner_text()
        self.search(page, "rust")
        asked = len(self.asked)
        page.go_back()
        page.wait_for_function("said => document.getElementById('archive-status')?.textContent === said", arg=original)
        page.wait_for_timeout(250)
        self.assertEqual(self.address(page), "")
        self.assertEqual(page.locator("#archive-q").input_value(), "")
        self.assertGreater(page.locator("#archive-results li").count(), 0)
        self.assertTrue(page.locator("#archive-pager").is_hidden())
        self.assertEqual(len(self.asked), asked)

    def test_back_to_the_top_and_back_from_it_send_no_search_and_keep_the_words_typed_in_the_box(self):
        page = self.open()
        page.get_by_role("button", name="Next").click()
        self.listed(page, "rust", 2)
        asked = len(self.asked)
        page.locator("#archive-q").fill("typed")
        page.get_by_role("link", name="Back to the top").click()
        page.wait_for_url(re.compile(r"#top$"))
        page.go_back()
        page.wait_for_timeout(250)
        self.assertEqual(len(self.asked), asked)
        self.assertEqual(page.locator("#archive-q").input_value(), "typed")
        self.assertEqual(page.locator("#archive-status").inner_text(), COUNT.format(2))

    def test_after_next_with_the_keyboard_the_keyboard_is_on_next(self):
        page = self.open()
        self.press(page, "Next", "rust", 2)
        self.assertEqual(page.evaluate("document.activeElement.textContent"), "Next")

    def test_after_previous_with_the_keyboard_the_keyboard_is_on_previous(self):
        page = self.open("?q=rust&page=3", number=3)
        self.press(page, "Previous", "rust", 2)
        self.assertEqual(page.evaluate("document.activeElement.textContent"), "Previous")

    def test_next_to_the_last_page_puts_the_keyboard_on_the_status_line_and_its_count(self):
        page = self.open(f"?q=rust&page={PAGES - 1}", number=PAGES - 1)
        self.press(page, "Next", "rust", PAGES)
        self.assertTrue(page.get_by_role("button", name="Next").is_disabled())
        self.assertEqual(page.evaluate("document.activeElement.id"), "archive-status")
        self.assertEqual(page.evaluate("document.activeElement.textContent"), COUNT.format(PAGES))

    def test_the_status_line_the_keyboard_is_put_on_shows_a_2_px_accent_ring_2_px_off_its_edge(self):
        for scheme in ("light", "dark"):
            with self.subTest(scheme=scheme):
                page = self.open(f"?q=rust&page={PAGES - 1}", scheme, PAGES - 1)
                self.press(page, "Next", "rust", PAGES)
                ring = page.evaluate(RING)
                self.assertEqual(ring["id"], "archive-status")
                self.assertTrue(ring["visible"], ring)
                accent = page.evaluate(TOKENS)["accent"]
                self.assertEqual(
                    (ring["style"], ring["width"], ring["color"], ring["offset"]), ("solid", "2px", accent, "2px")
                )

    def test_after_next_the_polite_status_line_says_the_count_of_the_page_shown(self):
        page = self.open()
        page.get_by_role("button", name="Next").click()
        self.listed(page, "rust", 2)
        self.assertEqual(page.locator("#archive-status").get_attribute("aria-live"), "polite")
        self.assertEqual(page.locator("#archive-status").inner_text(), COUNT.format(2))


if __name__ == "__main__":
    unittest.main()
