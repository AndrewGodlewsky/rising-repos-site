"""The map beside Search counts repositories across board days and follows one choice at a time (#600)."""

import itertools
import json
from urllib.parse import parse_qs, urlsplit

from helpers import BuildTest, read_json, window, write_json
from playwright.sync_api import expect

from sitebuild import FOR_AGENTS, SEARCH
from sitework.layout import chrome, served


class StartingSubjects(BuildTest):
    def test_each_window_offers_at_most_twelve_pairs_from_different_subjects_on_the_same_repository(self):
        # Ten repositories have two topics of one subject and one of another. The oldest board with rows, the
        # seventh, is eight calendar days back, and the window of seven has too few pairs without it (#605).
        rows = read_json(self.board_file())["rows"]
        groups = read_json(self.data / "summaries/taxonomy.json")["groups"]
        subjects = {}
        for group in groups:
            subjects.setdefault(group["domain"], []).append(group["id"])
        subjects = list(subjects.values())
        triples = [[*subjects[index][:2], subjects[10 + index][0]] for index in range(10)]
        path = self.data / "summaries/months/2026-11/summaries.json"
        shard = read_json(path)
        shard["summaries"] = [
            {**shard["summaries"][0], "github_id": 100 + index, "groups": triple}
            for index, triple in enumerate(triples)
        ]
        write_json(path, shard)
        older = {
            place: [{**row, "github_id": first + index} for index, row in enumerate(rows)]
            for place, first in ((6, 100), (7, 105))
        }
        empty = read_json(self.board_file("2026-11-08"))
        self.write_window(window("2026-11-09", 8), lambda place, day: older.get(place, rows))
        self.write_board(empty)
        search = self.build_pages("--no-share-images")[SEARCH]
        (pairs,) = [json.loads(b.attrs["data-pairs"]) for b in search.all("button") if "data-pairs" in b.attrs]
        possible = {frozenset((topic, other)) for *same, other in triples for topic in same}
        for since in ("7", "30", "90", ""):
            choices = [frozenset(pair) for pair in pairs[since]]
            self.assertEqual(len(choices), 12)
            self.assertEqual(len(set(choices)), 12)
            self.assertLessEqual(set(choices), possible)

    def test_both_agent_guides_explain_how_to_count_alternative_filters(self):
        guide = self.build_pages("--no-share-images")[FOR_AGENTS].one("article").text()
        for text in (guide, (self.out / "llms.txt").read_text(encoding="utf-8")):
            for choice in ("facets=1", "age=90d", "band=", "license=MIT", "best=10", "appearances=2", "empty key"):
                self.assertIn(choice, text)

    def test_search_lists_at_most_six_subjects_counting_each_repository_once_per_subject(self):
        rows = read_json(self.board_file())["rows"]
        older = read_json(self.board_file("2026-11-08"))
        self.write_board({**older, "state": "rows", "rows": [rows[0]]})
        path = self.data / "summaries/months/2026-11/summaries.json"
        shard = read_json(path)
        groups = [
            ["git-tools/git-tuis", "git-tools/git-hooks", "api-tools/api-clients"],
            ["api-tools/api-clients", "api-tools/contract-testing", "education/ai-tutors"],
            ["ai-agents/agent-evals", "cli-tools/data-cli", "terminals/console-themes"],
            ["music-ai/audio-analysis", "education/ai-tutors"],
        ]
        shard["summaries"] = [
            {**shard["summaries"][0], "github_id": github_id, "groups": topics}
            for github_id, topics in zip(sorted(row["github_id"] for row in rows)[:4], groups, strict=True)
        ]
        write_json(path, shard)
        search = self.build_pages("--no-share-images")[SEARCH]
        self.assertEqual(
            [item.text() for item in search.all("li") if "data-topic" in item.attrs],
            ["API Tools 2", "Education 2", "AI Agents 1", "CLI Tools 1", "Git Tools 1", "Music AI 1"],
        )
        self.assertNotIn("catalogue.tsv", search.html)
        self.assertNotIn("catalogue/index.json", search.html)
        opening = json.loads(
            next(tag.text() for tag in search.all("template") if tag.attrs.get("id") == "opening-rows")
        )
        self.assertEqual(opening["page_size"], 10)
        self.assertEqual(opening["uncategorised"], 1)
        directory = json.loads(next(tag.attrs["data-ids"] for tag in search.all("ul") if "data-ids" in tag.attrs))
        self.assertEqual(len(directory), 7)
        self.assertEqual(directory["terminals"][0], "Terminals")
        self.assertEqual(directory["terminals"][2:], [1, [1]])
        self.assertEqual(directory["api-tools"][2:], [2, [2, 1]])
        spoon = next(row for row in opening["results"] if row["github_id"] == shard["summaries"][0]["github_id"])
        self.assertEqual(spoon["generated_summary"], shard["summaries"][0]["what_it_is"])
        self.assertEqual(spoon["generated_how"], shard["summaries"][0]["how"])

    def test_both_agent_guides_explain_connected_topics_and_repeated_topic_choices(self):
        guide = self.build_pages("--no-share-images")[FOR_AGENTS].one("article").text()
        for text in (guide, (self.out / "llms.txt").read_text(encoding="utf-8")):
            self.assertIn("graph=topics", text)
            self.assertIn("Repeat topic=", text)
            self.assertIn("six", text)

    def test_both_agent_guides_give_the_bounded_read_for_shared_topics_by_github_id(self):
        guide = self.build_pages("--no-share-images")[FOR_AGENTS].one("article").text()
        for text in (guide, (self.out / "llms.txt").read_text(encoding="utf-8")):
            self.assertIn("/api/related/{github_id}", text)
            self.assertIn("up to ten", text)
            self.assertIn("shared_topics", text)


class SurpriseOnSearch(BuildTest):
    @classmethod
    def setUpClass(cls):
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        newest = read_json(shared.board_file())
        # The one pair belongs to Spoon-Knife on the eighth board with rows. Two Git Tools topics
        # on another repository are never a pair, even alongside a separate subject (#605).
        spoon = newest["rows"].pop(2)
        shared.write_board(newest)
        path = shared.data / "summaries/months/2026-11/summaries.json"
        shard = read_json(path)
        shard["summaries"][2]["groups"] = ["git-tools/git-tuis", "git-tools/git-hooks"]
        write_json(path, shard)
        shared.build_pages("--no-share-images")
        cls.none = cls.enterClassContext(served(shared.out))
        shared.write_window(window("2026-11-09", 8), lambda place, day: [spoon] if place == 7 else newest["rows"])
        shared.out = shared.out.with_name("with-pair")
        shared.build_pages("--no-share-images")
        cls.site = cls.enterClassContext(served(shared.out))
        cls.browser = cls.enterClassContext(chrome())

    def open(self, site, query):
        self.asked = []
        self.reply = None

        def answer(route):
            params = parse_qs(urlsplit(route.request.url).query)
            self.asked.append(params)
            if self.reply:
                route.fulfill(**self.reply)
                return
            name = "example/start" if "q" in params else "octocat/Spoon-Knife"
            route.fulfill(json={"results": [{"repository": name}], "page_size": 20, "total": 1})

        page = self.browser.new_page(viewport={"width": 390, "height": 844})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.route("**/api/discover*", answer)
        page.goto(f"{site}/search/{query}")
        if query:
            expect(page.locator(".search-name")).to_have_text("example/start")
        self.asked.clear()
        self.surprise = page.get_by_role("button", name="Surprise me", exact=True)
        self.assertTrue(self.surprise.is_visible())
        return page

    def test_one_pair_keeps_only_the_window_explains_both_topics_and_can_be_shared_and_undone(self):
        page = self.open(self.site, "?q=git&lang=Rust&since=30&best=10&order=stars&topic=api-tools")
        start = page.url
        expect(self.surprise).to_have_accessible_description(
            "Find two topics from different subjects. Keep the board window and reset everything else."
        )
        self.surprise.press("Enter")
        expect(page.locator(".search-name")).to_have_text("octocat/Spoon-Knife")
        address = page.url
        ids = ["education/coding-tutorials", "git-tools/git-tuis"]
        paths = ["Education > Coding Tutorials", "Git Tools > Git TUIs"]
        self.assertEqual(parse_qs(urlsplit(address).query), {"since": ["30"], "topic": ids})
        request = {"since": ["30"], "topic": paths, "graph": ["topics"], "scope": ["rising"]}
        self.assertEqual(self.asked, [{**request, "format": ["json"], "facets": ["1"], "detail": ["full"]}])
        expect(page.locator("#trail-chosen")).to_have_text(" · ".join(paths) + ". Each match has both topics.")
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(page).to_have_url(start)
        expect(page.locator("#archive-best")).to_have_value("10")
        expect(self.surprise).to_be_focused()
        page.goto(address)
        expect(page.locator(".search-name")).to_have_text("octocat/Spoon-Knife")
        expect(page.locator("#trail-chosen")).to_have_text(" · ".join(paths) + ". Each match has both topics.")
        self.assertEqual(self.asked[-1], self.asked[0])

    def test_on_a_phone_the_first_surprise_brings_its_topics_or_the_reason_for_none_into_view(self):
        # The first search adds the filters above the map, and the button may sit at the foot of the screen (#605).
        # With a topic to narrow by, everything above the chosen topics stays as they gain a line with the matches.
        # A page of matches would push down whatever stands below them (#723).
        nodes = [{"topic": "Git Tools > Git Hooks", "count": 1}]
        found = [{"repository": f"example/tool-{i}"} for i in range(20)]
        reply = {"results": found, "page_size": 20, "total": 20, "graph": {"nodes": nodes}}
        for since, shown in (("", "Each match has both topics."), ("7", "No pair in this board window.")):
            with self.subTest(since=since):
                page = self.open(self.site, "")
                self.reply = {"json": reply}
                page.locator("#filters-toggle").click()
                page.locator("#archive-since").select_option(since)
                self.surprise.press("Enter")
                expect(page.get_by_text(shown)).to_be_in_viewport(ratio=1)

    def test_a_window_without_a_pair_offers_any_board_day_without_seeking_a_match_until_asked(self):
        page = self.open(self.site, "?q=git&since=7")
        start = page.url
        self.surprise.click()
        expect(page.get_by_text("No pair in this board window.", exact=True)).to_be_visible()
        expect(page).to_have_url(start)
        expect(page.locator(".search-name")).to_have_text("example/start")
        self.assertEqual(self.asked, [])
        page.get_by_role("button", name="Try any board day").click()
        expect(page.locator(".search-name")).to_have_text("octocat/Spoon-Knife")
        self.assertEqual(len(self.asked), 1)
        self.assertNotIn("since", self.asked[0])
        page.go_back()
        expect(page).to_have_url(start)
        expect(page.locator("#archive-since")).to_have_value("7")

    def test_the_reason_for_no_pair_goes_when_the_window_changes_or_a_search_runs(self):
        page = self.open(self.site, "")
        page.locator("#filters-toggle").click()
        since = page.locator("#archive-since")
        reason = page.get_by_text("No pair in this board window.")
        widen = page.get_by_role("button", name="Try any board day")
        since.select_option("7")
        self.surprise.click()
        expect(reason).to_be_visible()
        since.select_option("30")
        expect(reason).to_have_count(0)
        expect(widen).to_be_hidden()
        since.select_option("7")
        self.surprise.click()
        expect(reason).to_be_visible()
        page.get_by_role("searchbox").fill("git")
        page.get_by_role("searchbox").press("Enter")
        expect(page.locator(".search-name")).to_have_text("example/start")
        expect(reason).to_have_count(0)
        expect(widen).to_be_hidden()

    def test_back_from_any_board_day_returns_the_keyboard_to_surprise_me(self):
        page = self.open(self.site, "?q=git&since=7")
        self.surprise.press("Enter")
        page.get_by_role("button", name="Try any board day").press("Enter")
        expect(page.locator(".search-name")).to_have_text("octocat/Spoon-Knife")
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(page.locator(".search-name")).to_have_text("example/start")
        expect(self.surprise).to_be_focused()

    def test_back_with_no_answer_from_the_service_returns_the_keyboard_to_surprise_me(self):
        # A phone draws the matches first, so the places after them count one fewer control when none come (#723).
        page = self.open(self.site, "?q=git")
        self.surprise.press("Enter")
        expect(page.locator(".search-name")).to_have_text("octocat/Spoon-Knife")
        self.reply = {"status": 503}
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(page.locator("#archive-status")).to_contain_text("could not be reached")
        expect(self.surprise).to_be_focused()

    def test_surprise_me_again_skips_the_pair_already_shown(self):
        page = self.open(self.site, "")
        tutorials = "education/coding-tutorials"
        pairs = [[tutorials, "git-tools/git-tuis"], ["api-tools/api-clients", tutorials]]
        # The random choice always takes the first pair it is offered, so only the skip can bring the second.
        self.surprise.evaluate(
            "(el, pairs) => { el.dataset.pairs = JSON.stringify(pairs); Math.random = () => 0; }", {"": pairs}
        )
        for pair in (*pairs, pairs[0]):
            self.surprise.click()
            page.wait_for_url(lambda url, pair=pair: parse_qs(urlsplit(url).query).get("topic") == pair)

    def test_no_match_or_no_answer_names_the_topics_and_claims_nothing_of_matches(self):
        empty = {"json": {"results": [], "page_size": 20, "total": 0}}
        for reply, status in ((empty, "No repository"), ({"status": 503}, "could not be reached")):
            with self.subTest(status=status):
                page = self.open(self.site, "")
                self.reply = reply
                self.surprise.click()
                expect(page.locator("#archive-status")).to_contain_text(status)
                chosen = page.locator("#trail-chosen")
                expect(chosen).to_have_text("Education > Coding Tutorials · Git Tools > Git TUIs")

    def test_the_chosen_topics_are_announced_in_a_place_already_there_before_the_first_choice(self):
        page = self.open(self.site, "")
        chosen = page.locator("#trail-chosen")
        expect(chosen).to_have_attribute("aria-live", "polite")
        expect(chosen).to_have_text("")
        self.assertIsNone(chosen.evaluate("el => el.closest('[hidden]')"))
        self.assertNotEqual(chosen.evaluate("el => getComputedStyle(el.parentElement).display"), "none")
        expect(page.get_by_role("button", name="Clear topics")).to_be_hidden()

    def test_no_pair_on_any_board_leaves_the_search_in_place_and_says_why(self):
        page = self.open(self.none, "?q=git")
        start = page.url
        self.surprise.press("Enter")
        expect(page.get_by_text("No pair on any board day. Try a search instead.", exact=True)).to_be_visible()
        expect(page.get_by_role("button", name="Try any board day")).to_be_hidden()
        expect(page).to_have_url(start)
        expect(page.locator(".search-name")).to_have_text("example/start")
        expect(page.get_by_role("searchbox")).to_have_value("git")
        self.assertEqual(self.asked, [])


class TrailPage(BuildTest):
    @classmethod
    def setUpClass(cls):
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        # The example needs the groups that the discovery replies below offer a reader to choose (#601).
        path = shared.data / "summaries/months/2026-11/summaries.json"
        shard = read_json(path)
        shard["summaries"][0]["groups"].append("git-tools/git-hooks")
        shard["summaries"][2]["groups"] = [
            "document-ocr/table-extraction",
            "document-ocr/layout-parsing",
            "file-conversion/csv-and-parquet",
        ]
        write_json(path, shard)
        cls.prepare(shared.data / "summaries")
        shared.build_pages("--no-share-images")
        cls.site = cls.enterClassContext(served(shared.out))
        cls.browser = cls.enterClassContext(chrome())

    @classmethod
    def prepare(cls, summaries):
        """Change the summaries further before the one build that a class shares."""


class SearchSuggestions(TrailPage):
    # Three topics are all the menu offers, and these three hold "table" inside a word (#726).
    PRINTABLE = ["3D Printing > Printable Furniture", "3D Printing > Printable Keys", "3D Printing > Printable Toys"]

    @classmethod
    def prepare(cls, summaries):
        path = summaries / "taxonomy.json"
        taxonomy = read_json(path)
        printed = [group for group in taxonomy["groups"] if group["domain"] == "3d-printing"][:3]
        for group, named in zip(printed, cls.PRINTABLE, strict=True):
            group.update(path=named, name=named.partition(" > ")[2])
        write_json(path, taxonomy)
        path = summaries / "months/2026-11/summaries.json"
        shard = read_json(path)
        shard["summaries"][1]["groups"] = [group["id"] for group in printed]
        write_json(path, shard)

    def open(self, width=1440, query=""):
        page = self.browser.new_page(viewport={"width": width, "height": 820})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        self.asked = []

        def answer(route):
            self.asked.append(parse_qs(urlsplit(route.request.url).query))
            rows = [{"repository": "example/git-tools"}, {"repository": "example/" + "x" * 100}]
            route.fulfill(json={"results": rows, "total": 2, "page_size": 20})

        page.route("**/api/**", answer)
        page.goto(f"{self.site}/search/{query}")
        self.box = page.get_by_role("searchbox")
        self.menu = page.get_by_role("listbox", name="Suggestions")
        if query:
            expect(page.locator(".search-name")).to_have_count(2)
        return page

    def test_named_tasks_run_the_examples_in_one_step_and_back_returns_to_the_start(self):
        page = self.open()
        for task, query in (
            ("self-hosted photo albums", "q=self-hosted+photo+album"),
            ("PDF extraction in Python", "q=pdf+extraction&lang=Python"),
            ("improving Windows performance", "q=improving+Windows+performance"),
        ):
            self.box.click()
            self.assertTrue(self.menu.is_visible())
            self.menu.get_by_role("option", name="Task " + task, exact=True).click()
            expect(page).to_have_url(f"{self.site}/search/?{query}")
            expect(page.locator(".search-name")).to_have_count(2)
            self.assertEqual(len(self.asked), 1)
            self.assertEqual({k: v for k, v in self.asked[0].items() if k in ("q", "lang")}, parse_qs(query))
            self.asked.clear()
            page.go_back()
            expect(page).to_have_url(f"{self.site}/search/")
            expect(self.box).to_have_value("")
            expect(self.menu).to_be_hidden()

        # No board in this example lists Python. The task still names it on a shared visit and on Back (#604).
        shared = f"{self.site}/search/?q=pdf+extraction&lang=Python"
        page.goto(shared)
        language = page.get_by_role("combobox", name="Language", exact=True)
        expect(language).to_have_value("Python")
        expect(page.locator(".search-name")).to_have_count(2)
        self.assertEqual(self.asked[-1].get("lang"), ["Python"])
        page.get_by_role("button", name="Start over").click()
        expect(language).to_have_value("")
        page.go_back()
        expect(page).to_have_url(shared)
        expect(language).to_have_value("Python")
        expect(page.locator(".search-name")).to_have_count(2)
        self.assertEqual(self.asked[-1].get("lang"), ["Python"])

    def test_an_example_link_runs_its_search_here_with_its_own_choices_and_back_returns_to_the_link(self):
        page = self.open()
        choices = {key: page.locator("#archive-" + key) for key in ("q", "lang", "since", "order")}
        page.locator("#filters-toggle").click()
        start = f"{self.site}/search/"
        for example, query in (
            ("self-hosted photo albums", "q=self-hosted+photo+album"),
            ("PDF extraction in Python", "q=pdf+extraction&lang=Python"),
            ("improving Windows performance", "q=improving+Windows+performance"),
        ):
            choices["q"].fill("draft")
            choices["lang"].select_option("Rust")
            choices["since"].select_option("7")
            link = page.get_by_role("link", name=example, exact=True)
            link.press("Enter") if "lang" in query else link.click()
            expect(page).to_have_url(f"{self.site}/search/?{query}")
            expect(page.locator(".search-name")).to_have_count(2)
            wanted = {key: value for key, [value] in parse_qs(query).items()}
            for key, choice in choices.items():
                expect(choice).to_have_value(wanted.get(key, ""))
            [asked] = self.asked
            self.assertEqual({key: value for key, [value] in asked.items() if key in choices}, wanted)
            self.asked.clear()
            page.go_back()
            expect(page).to_have_url(start)
            expect(link).to_be_focused()

    def test_on_a_phone_an_example_link_brings_the_word_that_its_search_is_running_into_view(self):
        page = self.open(width=390)
        # The answer is still to come, when the filters stand above the map and push the status line down (#722).
        page.route("**/api/discover*", lambda route: self.asked.append(route))
        page.get_by_role("link", name="self-hosted photo albums", exact=True).click()
        status = page.locator("#archive-status")
        expect(status).to_have_text("Searching the archive…")
        # The browser may leave a hundredth of a pixel past the edge (#722).
        expect(status).to_be_in_viewport(ratio=0.9)
        self.asked[0].fulfill(json={"results": [], "total": 0, "page_size": 20})
        expect(status).to_contain_text("No repository")
        expect(status).to_be_in_viewport(ratio=0.9)

    def test_an_example_link_pressed_for_a_new_tab_opens_its_plain_address_there_and_searches_nothing_here(self):
        page = self.open()
        link = page.get_by_role("link", name="PDF extraction in Python", exact=True)
        plain = "https://risingrepos.com/api/discover?q=pdf+extraction&lang=Python&format=html"
        # A new tab is outside the routes of the page, so the live service is kept out of the test here (#722).
        page.context.route("https://risingrepos.com/**", lambda route: route.fulfill(body="plain"))
        with page.context.expect_page() as tab:
            link.click(button="middle")
        self.assertEqual(tab.value.url, plain)
        # What each key makes of a click is the browser's own and differs by system, so read only that the page
        # leaves the click to it (#722).
        page.evaluate(
            "() => { window.left = []; addEventListener('click', event => {"
            " left.push(!event.defaultPrevented); event.preventDefault(); }); }"
        )
        for key in ("Control", "Meta", "Shift", "Alt"):
            with self.subTest(key):
                link.click(modifiers=[key])
                self.assertEqual(page.evaluate("left.splice(0)"), [True])
                self.assertEqual(page.url, f"{self.site}/search/")
                self.assertEqual(self.asked, [])

    def test_shared_words_distinguish_text_a_subject_a_topic_and_a_repository_and_run_each_choice(self):
        page = self.open(query="?q=tools")
        for choice, query in (
            ("Text search git", {"q": ["git"]}),
            ("Subject Git Tools", {"topic": ["Git Tools"]}),
            ("Topic Git Tools > Git Hooks", {"topic": ["Git Tools > Git Hooks"]}),
            ("Repository example/git-tools", {"q": ["example/git-tools"], "order": ["name"]}),
        ):
            self.box.fill("git")
            option = self.menu.get_by_role("option", name=choice, exact=True)
            self.assertTrue(option.is_visible(), choice)
            with page.expect_request("**/api/discover*") as sent:
                option.click()
            params = parse_qs(urlsplit(sent.value.url).query)
            self.assertEqual({k: v for k, v in params.items() if k in ("q", "order", "topic")}, query)
            page.go_back()
            expect(page).to_have_url(f"{self.site}/search/?q=tools")
            expect(self.box).to_have_value("tools")
        self.box.fill("spoon")
        expect(self.menu.get_by_role("option", name="Repository octocat/Spoon-Knife")).to_be_visible()

    def test_a_topic_with_a_word_that_begins_with_what_is_typed_comes_before_those_that_hold_it_inside_a_word(self):
        self.open()
        topics = self.menu.get_by_role("option", name="Topic ").locator("span")
        self.box.fill("Table")
        expect(topics).to_have_text([TABLE, *self.PRINTABLE[:2]])
        self.box.fill("rintable")
        expect(topics).to_have_text(self.PRINTABLE)

    def test_typing_hover_arrows_and_escape_keep_the_draft_local_and_enter_can_still_submit_it(self):
        page = self.open()
        # The page saves where the reader is once they have kept still for 300 ms, the box they are in among it (#725).
        # The snapshot waits for that save, which would otherwise fall among the keys on a slow machine.
        self.box.focus()
        for _ in range(100):
            if page.evaluate("history.state?.place?.focus") == "archive-q":
                break
            page.wait_for_timeout(50)
        snapshot = "[history.length, history.state, {...localStorage}, {...sessionStorage}]"
        before = page.evaluate(snapshot)
        self.assertEqual(before[1]["place"]["focus"], "archive-q")
        self.box.press_sequentially("pdf")
        self.assertTrue(self.menu.is_visible())
        self.menu.get_by_role("option", name="Task PDF extraction in Python").hover()
        for key, text in (
            ("ArrowDown", "Text search pdf"),
            ("ArrowDown", "Task PDF extraction in Python"),
            ("ArrowUp", "Text search pdf"),
        ):
            self.box.press(key)
            chosen = self.menu.get_by_role("option", selected=True)
            expect(chosen).to_have_accessible_name(text)
            expect(self.box).to_have_attribute("aria-activedescendant", chosen.get_attribute("id"))
            expect(self.box).to_be_focused()
        self.box.press("Escape")
        expect(self.menu).to_be_hidden()
        expect(self.box).to_have_value("pdf")
        self.assertIsNone(self.box.get_attribute("aria-activedescendant"))
        self.assertEqual(self.asked, [])
        self.assertEqual(page.evaluate(snapshot), before)
        self.box.press("Enter")
        expect(page).to_have_url(f"{self.site}/search/?q=pdf")
        expect(page.locator(".search-name")).to_have_count(2)
        self.assertEqual(len(self.asked), 1)

    def test_a_long_name_and_markup_stay_plain_text_and_fit_the_menu_on_a_phone(self):
        page = self.open(390, "?q=tools")
        for words, label in (("xxx", "Repository example/" + "x" * 100), ("<b>git</b>", "Text search <b>git</b>")):
            self.box.fill(words)
            option = self.menu.get_by_role("option", name=label, exact=True)
            self.assertTrue(option.is_visible(), label)
            self.assertEqual(option.locator("b").count(), 0)
            self.assertTrue(option.evaluate("el => el.scrollWidth <= el.clientWidth"))
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))


class CountedFilters(TrailPage):
    def test_rewording_a_language_and_licence_keeps_the_shared_choices_request_and_counts(self):
        page = self.browser.new_page()
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        search = f"{self.site}/search/?q=tables&lang=Rust&license=MIT"
        html = page.request.get(search).text()
        html = html.replace(">Rust</option>", ">Rust language</option>")
        html = html.replace(">MIT</option>", ">MIT licence</option>")
        page.route("**/search/**", lambda route: route.fulfill(body=html, content_type="text/html; charset=utf-8"))
        answer = {
            "total": 1,
            "page_size": 20,
            "results": [{"repository": "example/tool"}],
            "facets": {"lang": {"": 1, "Rust": 1}, "license": {"": 1, "MIT": 1}},
        }
        page.route("**/api/discover*", lambda route: route.fulfill(json=answer))
        with page.expect_request("**/api/discover*") as sent:
            page.goto(search)
        query = parse_qs(urlsplit(sent.value.url).query)
        self.assertEqual((query.get("lang"), query.get("license")), (["Rust"], ["MIT"]))
        expect(page.locator("#archive-lang option:checked")).to_have_text("Rust language (1)")
        expect(page.locator("#archive-license option:checked")).to_have_text("MIT licence (1)")
        with page.expect_request("**/api/discover*"):
            page.locator(".search-go").click()
        self.assertEqual(page.url, search)

    def test_late_or_missing_counts_keep_the_trail_in_place_and_leave_no_stale_numbers(self):
        for width in (390, 768, 1440):
            with self.subTest(width=width):
                pending = []
                page = self.browser.new_page(viewport={"width": width, "height": 844})
                self.addCleanup(page.close)
                page.set_default_timeout(10_000)
                page.route("**/api/discover*", lambda route, *, held=pending: held.append(route))
                page.goto(f"{self.site}/search/?q=tables&license=MIT")
                expect(page.locator("#archive-status")).to_contain_text("Searching")
                page.evaluate("document.fonts.ready")
                page.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
                # Below the form a phone has the results, and holds the map back until they are there (#723).
                below = "#matches" if width < 768 else "#topic-map"
                parts = page.locator(f"#archive-q, #archive-lang, #archive-since, .search-go, .trail-nav, {below}")
                positions = "els => els.map(el => { const r = el.getBoundingClientRect(); return [r.x, r.y, r.width] })"
                before = parts.evaluate_all(positions)
                groups = dict.fromkeys(("lang", "since", "band", "age", "best", "appearances"), {"": 1234})
                groups["license"] = {"": 2345, "MIT": 1234}
                answer = {"page_size": 20, "total": 1234, "results": [{"repository": "example/tool"}]}
                pending.pop().fulfill(json={**answer, "facets": groups})
                licence = page.locator("#archive-license option:checked")
                expect(licence).to_have_text("MIT (1,234)")
                self.assertEqual(parts.evaluate_all(positions), before)
                expect(page.locator("#trail-back")).to_be_in_viewport()
                page.locator("#archive-q").fill("other")
                with page.expect_request("**/api/discover*"):
                    page.locator("#archive-q").press("Enter")
                expect(page.locator("#archive-status")).to_contain_text("Searching")
                expect(licence).to_have_text("MIT")
                pending.pop().fulfill(json=answer)
                expect(page.locator("#archive-status")).to_contain_text("1,234 repositories")
                expect(licence).to_have_text("MIT")
                self.assertEqual(parts.evaluate_all(positions), before)
                page.close()

    def open(self, query="?q=git", *, legacy=False, width=1440):
        self.asked = []

        def answer(route):
            params = parse_qs(urlsplit(route.request.url).query)
            self.asked.append(params)
            empty = params.get("age") == ["unknown"]
            facets = {
                "lang": {"": 36, "Rust": 21},
                "since": {"": 52, "7": 21},
                "license": {"": 40, "MIT": 21, "unknown": 3, "NOASSERTION": 2},
                "best": {"": 41, "10": 21},
                "appearances": {"": 31, "2": 21},
            }
            if not legacy:
                facets.update({"band": {"": 51, "30k+": 21}, "age": {"": 28, "90d": 21, "older": 7}})
            if empty:
                facets = {k: counts if k == "age" else {"": 0} for k, counts in facets.items()}
            number = int(params.get("page", ["1"])[0])
            route.fulfill(
                json={
                    "results": [] if empty else [{"repository": "example/tool", "github_id": 17}],
                    "page_size": 20,
                    "page": number,
                    "total": 0 if empty else 21,
                    "graph": {"nodes": [] if empty else [{"topic": "Git Tools > Git Hooks", "count": 18}]},
                    "facets": facets,
                }
            )

        page = self.browser.new_page(viewport={"width": width, "height": 800})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.route("**/api/**", answer)
        page.goto(f"{self.site}/search/{query}")
        expect(page.locator("#archive-status")).not_to_contain_text("Searching")
        return page

    def test_one_request_counts_every_choice_across_pages_with_the_map_and_results(self):
        # A board window could hide the extra repositories by itself. Check before any filter is chosen (#603).
        page = self.open("?q=git&topic=git-tools&scope=all")
        self.assertEqual(self.asked[0].get("facets"), ["1"])
        self.assertEqual(self.asked[0].get("scope"), ["rising"])
        page.locator("#filters-toggle").click()
        filters = {"lang": "Rust", "since": "7", "band": "30k+", "license": "MIT", "age": "90d", "best": "10"}
        filters["appearances"] = "2"
        for key, value in filters.items():
            page.locator("#archive-" + key).select_option(value)
        page.locator(".search-go").click()
        expect(page.locator("#archive-status")).to_contain_text("page 1 of 2")
        page.get_by_role("button", name="Next", exact=True).click()
        expect(page.locator("#archive-status")).to_contain_text("page 2 of 2")
        self.assertEqual(len(self.asked), 3)
        query = dict(
            filters,
            q="git",
            topic="Git Tools",
            format="json",
            graph="topics",
            facets="1",
            scope="rising",
            detail="full",
        )
        self.assertEqual(self.asked[1], {key: [value] for key, value in query.items()})
        self.assertEqual(self.asked[2], {**self.asked[1], "page": ["2"]})
        page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
        expect(page.get_by_role("button", name="Git Hooks 18")).to_be_visible()
        for key, cleared in zip(filters, [36, 52, 51, 40, 28, 41, 31], strict=True):
            menu = page.locator("#archive-" + key)
            expect(menu.locator("option:checked")).to_contain_text("(21)")
            expect(menu.locator("option").first).to_contain_text(f"({cleared})")
        expect(page.locator('#archive-license option[value="NOASSERTION"]')).to_have_text("Other (not identified) (2)")
        expect(page.locator('#archive-license option[value="unknown"]')).to_have_text("Not given (3)")

    def test_a_shared_empty_search_can_drop_one_filter_start_over_and_retrace_both_steps(self):
        page = self.open("?q=git&band=30k%2B&age=unknown&license=MIT&best=13&appearances=-1")
        self.assertEqual(self.asked[0].get("age"), ["unknown"])
        self.assertNotIn("best", self.asked[0])
        self.assertNotIn("appearances", self.asked[0])
        expect(page.locator("#archive-status")).to_contain_text("No repository")
        expect(page.locator("#archive-age option:checked")).to_have_text("Unknown (0)")
        expect(page.locator("#archive-age option").first).to_contain_text("(28)")
        page.locator("#archive-age").select_option("")
        page.locator(".search-go").click()
        expect(page.locator(".search-name")).to_have_text("example/tool")
        self.assertEqual(self.asked[1], {k: v for k, v in self.asked[0].items() if k != "age"})
        page.locator("#trail-reset").click()
        expect(page.locator("#archive-guide")).to_be_visible()
        expect(page.locator("#archive-band")).to_have_value("")
        page.locator("#trail-back").click()
        expect(page.locator("#archive-band")).to_have_value("30k+")
        expect(page.locator("#archive-license option:checked")).to_have_text("MIT (21)")
        page.locator("#trail-back").click()
        expect(page.locator("#archive-age option:checked")).to_have_text("Unknown (0)")
        expect(page.locator("#archive-status")).to_contain_text("No repository")

    def test_an_older_catalogue_gives_only_the_choices_it_can_count(self):
        page = self.open(legacy=True)
        page.locator("#filters-toggle").click()
        self.assertIn("Rust (21)", page.locator("#archive-lang option").all_text_contents())
        expect(page.locator("#archive-license")).to_be_visible()
        expect(page.locator("#archive-age")).to_be_hidden()
        expect(page.locator("#archive-band")).to_be_hidden()
        expect(page.locator(".search-name")).to_have_text("example/tool")

    def test_on_a_phone_the_menus_fit_and_explain_the_board_days_and_missing_figures(self):
        page = self.open(width=360)
        page.locator("#filters-toggle").click()
        self.assertEqual(page.locator("#archive-search select:visible").count(), 8)
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        notes = page.locator("#archive-search").inner_text()
        for phrase in ("last board day", "UTC", "0 to 90 days", "Unknown", "with entries", "whole history"):
            self.assertIn(phrase, notes)
        menu = page.locator("#archive-age")
        menu.focus()
        menu.press("Tab")
        expect(page.locator("#archive-best")).to_be_focused()
        self.assertEqual(page.locator("#archive-best").evaluate("el => getComputedStyle(el).outlineWidth"), "2px")


class TheTopicMap(TrailPage):
    @classmethod
    def prepare(cls, summaries):
        # The fourth Document OCR topic appears only when the reader asks for more (#840).
        path = summaries / "months/2026-11/summaries.json"
        shard = read_json(path)
        shard["summaries"][1]["groups"].extend(["document-ocr/math-ocr", "document-ocr/scan-cleanup"])
        write_json(path, shard)

    def open(self, width=1440, scheme="light", forced="none"):
        self.asked = []
        self.pending = []

        def answer(route):
            params = parse_qs(urlsplit(route.request.url).query)
            self.asked.append(params)
            if params.get("q") == ["slow"]:
                self.pending.append(route)
                return
            topics = params.get("topic", [])
            payload = {
                "total": 1,
                "page_size": 20,
                "results": [{"repository": "example/" + (topics[-1].split()[-1] if topics else "text")}],
            }
            if params.get("q") != ["plain"]:
                payload["graph"] = {
                    "kind": "topics",
                    "nodes": [
                        {"topic": "Git Tools > Git Hooks", "count": 1},
                        {"topic": "Education > Coding Tutorials", "count": 1},
                        {"topic": TABLE, "count": 3},
                        {"topic": CSV, "count": 1},
                        {"topic": LAYOUT, "count": 2},
                        {"topic": "Git Tools > Git TUIs", "count": 1},
                        {"topic": "API Tools > API Clients", "count": 1},
                    ],
                    "edges": [[2, 3, 1], [2, 4, 1], [2, 5, 1], [2, 6, 1]],
                }
            route.fulfill(json=payload)

        page = self.browser.new_page(
            viewport={"width": width, "height": 850}, color_scheme=scheme, forced_colors=forced, reduced_motion="reduce"
        )
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.route("**/api/discover*", answer)
        page.goto(f"{self.site}/search/")
        page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
        return page

    def narrow(self, page):
        page.locator("#archive-q").fill("git")
        page.locator("#archive-lang").select_option("Rust")
        page.locator("#filters-toggle").click()
        page.locator("#archive-since").select_option("7")
        page.locator("#trail-toggle").click()
        page.get_by_role("button", name="Git Tools 1", exact=True).press("Enter")
        expect(page.locator(".search-name")).to_have_text("example/Tools")
        page.get_by_role("button", name="Narrow", exact=True).press("Enter")
        page.get_by_role("button", name="Git Hooks 1", exact=True).press("Enter")
        expect(page.locator(".search-name")).to_have_text("example/Hooks")

    def test_narrow_keeps_the_words_and_filters_and_asks_once_per_choice_for_matches_and_counts(self):
        page = self.open()
        self.assertEqual(self.asked, [])
        self.narrow(page)
        common = {
            "q": ["git"],
            "lang": ["Rust"],
            "since": ["7"],
            "format": ["json"],
            "graph": ["topics"],
            "facets": ["1"],
            "scope": ["rising"],
            "detail": ["full"],
        }
        self.assertEqual(
            self.asked,
            [{**common, "topic": ["Git Tools"]}, {**common, "topic": ["Git Tools", "Git Tools > Git Hooks"]}],
        )
        expect(page.locator(".trail-centre")).to_contain_text("Git Hooks")
        expect(page.get_by_role("button", name="Coding Tutorials 1", exact=True)).to_be_visible()

    def test_the_list_gives_each_topic_with_its_subject_and_the_map_its_own_name_each_with_the_same_count(self):
        """A button is read by its topic in both, so only what is drawn tells the two apart (#606)."""
        page = self.open()
        page.get_by_role("button", name="Git Tools 1", exact=True).press("Enter")
        choice = page.get_by_role("button", name="Coding Tutorials 1", exact=True)
        expect(page.locator("#show-results")).to_have_text("Show 1 result")
        branches = page.locator("#archive-topics")
        expect(branches.locator("button")).to_have_count(7)
        documents = branches.locator(".trail-group").filter(has=page.get_by_role("heading", name="Document OCR"))
        expect(documents.locator(".trail-label")).to_have_text(
            ["Table Extraction", "Layout Parsing"], use_inner_text=True
        )
        expect(branches.get_by_role("button", name="API Clients 1")).to_be_visible()
        for layout, words in (
            ("Map", "Coding Tutorials"),
            ("List", "Education > Coding Tutorials"),
            ("Map", "Coding Tutorials"),
        ):
            page.get_by_role("button", name=layout, exact=True).press("Enter")
            expect(choice.locator(".trail-label")).to_have_text(words, use_inner_text=True)
            expect(choice.locator(".num")).to_have_text("1", use_inner_text=True)
            expect(branches.locator("button:visible")).to_have_count(7)
        branches.get_by_role("button", name="CSV & Parquet 1").press("Enter")
        expect(page.locator("#trail-chosen")).to_contain_text(CSV)
        expect(page.locator("#archive-status")).not_to_contain_text("Searching")
        self.assertEqual(self.asked[-1]["topic"], ["Git Tools", CSV])

    def test_recentring_from_the_list_keeps_language_and_window_and_back_restores_the_narrower_search(self):
        page = self.open()
        self.narrow(page)
        page.get_by_role("button", name="List", exact=True).press("Enter")
        page.get_by_role("button", name="Re-centre", exact=True).press("Enter")
        page.get_by_role("button", name="Coding Tutorials 1", exact=True).press("Enter")
        expect(page.locator(".search-name")).to_have_text("example/Tutorials")
        self.assertEqual(len(self.asked), 3)
        self.assertEqual(self.asked[-1]["topic"], ["Education > Coding Tutorials"])
        self.assertNotIn("q", self.asked[-1])
        self.assertEqual((self.asked[-1]["lang"], self.asked[-1]["since"]), (["Rust"], ["7"]))
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(page.locator(".search-name")).to_have_text("example/Hooks")
        self.assertEqual(self.asked[-1], self.asked[1])
        expect(page.locator("#archive-q")).to_have_value("git")

    def test_a_late_map_cannot_replace_a_newer_text_search_without_a_graph(self):
        page = self.open()
        box = page.get_by_role("searchbox")
        box.fill("slow")
        with page.expect_request("**/api/discover?*"):
            box.press("Enter")
        box.fill("plain")
        box.press("Enter")
        expect(page.locator(".search-name")).to_have_text("example/text")
        self.assertEqual(self.asked[0].get("graph"), ["topics"])
        with page.expect_request_finished(lambda request: "q=slow" in request.url):
            self.pending[0].fulfill(
                json={
                    "total": 1,
                    "page_size": 20,
                    "results": [{"repository": "example/late"}],
                    "graph": {"kind": "topics", "nodes": [{"topic": "Old > Old topic", "count": 1}]},
                }
            )
        expect(page.locator(".search-name")).to_have_text("example/text")
        expect(page.get_by_text("Old topic")).to_have_count(0)
        expect(page.get_by_text("The topics of this search could not be counted.")).to_be_visible()

    def test_the_map_sits_beside_or_above_results_with_the_same_counts_and_visible_keyboard_focus(self):
        for width, scheme, forced in ((1440, "light", "none"), (390, "dark", "none"), (390, "dark", "active")):
            with self.subTest(width=width, scheme=scheme, forced=forced):
                page = self.open(width, scheme, forced)
                chart = page.get_by_role("region", name="Topic map")
                results = page.get_by_role("region", name="Results")
                self.assertEqual(chart.count(), 1)
                left, right = chart.bounding_box(), results.bounding_box()
                self.assertLessEqual(left["y"] + left["height"], right["y"])
                self.assertEqual(left["width"], right["width"])
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                toggle = page.locator("#trail-toggle")
                toggle.press("Space")
                expect(chart.locator("#trail-field")).to_be_hidden()
                self.assertEqual(
                    results.bounding_box()["width"], page.locator("#archive-search").bounding_box()["width"]
                )
                toggle.press("Enter")
                expect(chart.locator("#directory-size")).to_have_text("5 subjects · 9 topics")
                extra = chart.get_by_role("button", name="Table Extraction 1", exact=True)
                expect(extra).to_have_count(0)
                more = chart.locator(".trail-more")
                more.press("Enter")
                expect(extra).to_be_visible()
                more.press("Enter")
                expect(extra).to_have_count(0)
                chart.get_by_role("button", name="Browse all subjects").press("Enter")
                directory = page.get_by_role("dialog")
                expect(directory.locator("summary")).to_have_count(5)
                branch = directory.locator("summary").filter(has_text="Document OCR")
                branch.press("Enter")
                expect(directory.locator("details[open] button")).to_have_count(5)
                self.assertTrue(directory.evaluate("el => el.scrollWidth <= el.clientWidth"))
                branch.press("Enter")
                expect(directory.locator("button").filter(has_text="Table Extraction")).to_be_hidden()
                words = directory.locator("#topic-words")
                words.fill("no such topic")
                expect(directory.get_by_text("No matching subjects or topics.")).to_be_visible()
                words.fill("extraction")
                expect(directory.locator("#topic-list button")).to_have_text("Table Extraction 1")
                page.keyboard.press("Escape")
                expect(directory).to_be_hidden()
                self.assertEqual(self.asked, [])
                choice = chart.get_by_role("button", name="Git Tools 1", exact=True)
                page.keyboard.press("Tab")
                choice.focus()
                self.assertEqual(choice.evaluate("e => getComputedStyle(e).outlineWidth"), "2px")
                self.assertEqual(choice.evaluate("e => getComputedStyle(e).transitionDuration"), "0s")
                chart.get_by_role("button", name="Map", exact=True).press("Enter")
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                # The two horizontal strokes meet at the spine. Its ends stop at the first and last centres (#838).
                lines = chart.locator("#archive-topics").evaluate("""ul => {
                  const first = ul.firstElementChild, last = ul.lastElementChild;
                  const root = ul.parentElement.querySelector(".trail-centre").getBoundingClientRect();
                  const box = ul.getBoundingClientRect(), row = first.getBoundingClientRect();
                  const line = getComputedStyle(ul, "::before");
                  return {
                    drawn: line.content !== "none",
                    start: box.left - root.right,
                    joint: box.left + parseFloat(line.width) - row.left,
                    end: row.left + parseFloat(getComputedStyle(first, "::before").width)
                         - first.firstElementChild.getBoundingClientRect().left,
                    top: parseFloat(getComputedStyle(first, "::after").top) - row.height / 2,
                    bottom: parseFloat(getComputedStyle(last, "::after").bottom)
                            - last.getBoundingClientRect().height / 2
                  };
                }""")
                self.assertEqual(lines.pop("drawn"), width >= 768)
                if width >= 768:
                    for distance in lines.values():
                        self.assertAlmostEqual(distance, 0, delta=1)
                chart.get_by_role("button", name="List", exact=True).press("Enter")
                expect(choice).to_be_visible()
                chart.get_by_role("button", name="Git Hooks 1", exact=True).press("Enter")
                expect(page.locator(".search-name")).to_have_text("example/Hooks")
                self.assertEqual(self.asked[-1]["topic"], ["Git Tools > Git Hooks"])
                chart.locator("#find-topic").press("Enter")
                directory.locator("#topic-words").fill("uncategorised")
                directory.locator("#topic-list button").press("Enter")
                expect(page.locator(".search-name")).to_have_text("example/Uncategorised")
                self.assertEqual(self.asked[-1]["topic"], ["Uncategorised"])
                self.assertEqual(parse_qs(urlsplit(page.url).query)["topic"], ["uncategorised"])
                page.reload()
                expect(page.locator(".search-name")).to_have_text("example/Uncategorised")
                chart.locator("#find-topic").press("Enter")
                directory.locator("#topic-words").fill("extraction")
                directory.locator("#topic-list button").press("Enter")
                expect(page.locator(".search-name")).to_have_text("example/Extraction")
                self.assertEqual(self.asked[-1]["topic"], [TABLE])


class TheOrderOfTheDirectory(TrailPage):
    @classmethod
    def prepare(cls, summaries):
        # The subject and the topic that two repositories share come late from A to Z (#844).
        path = summaries / "months/2026-11/summaries.json"
        shard = read_json(path)
        shard["summaries"][1]["groups"] = [
            "document-ocr/math-ocr",
            "document-ocr/table-extraction",
            "git-tools/git-tuis",
        ]
        write_json(path, shard)

    def test_most_repositories_puts_the_largest_first_and_keeps_the_open_subjects(self):
        for width in (1440, 390):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": 850})
                self.addCleanup(page.close)
                page.set_default_timeout(10_000)
                page.goto(f"{self.site}/search/")
                page.locator("#trail-toggle").click()
                page.get_by_role("button", name="Browse all subjects").click()
                directory = page.get_by_role("dialog")
                names = directory.locator("summary")
                counts = directory.locator("summary .num, #topic-list > button .num")
                alphabetical = names.all_text_contents()
                self.assertEqual(alphabetical, sorted(alphabetical, key=str.lower))
                given = [int(count) for count in counts.all_text_contents()]
                self.assertNotEqual(given, sorted(given, reverse=True))
                names.filter(has_text="Document OCR").click()
                most = directory.get_by_role("button", name="Most repositories")
                most.press("Enter")
                expect(most).to_have_attribute("aria-pressed", "true")
                expect(most).to_be_focused()
                given = [int(count) for count in counts.all_text_contents()]
                self.assertEqual(given, sorted(given, reverse=True))
                expect(directory.locator("details[open] summary")).to_contain_text("Document OCR")
                topics = [int(count) for count in directory.locator("details[open] button .num").all_text_contents()]
                self.assertEqual(topics[1:], sorted(topics[1:], reverse=True))
                expect(directory.locator("details[open] button").nth(1)).to_have_text("Table Extraction 2")
                directory.get_by_role("button", name="A to Z").click()
                self.assertEqual(names.all_text_contents(), alphabetical)
                directory.locator("#topic-words").fill("git")
                expect(names).to_have_count(1)
                most.click()
                expect(names).to_have_count(1)


class TheWholeMap(BuildTest):
    def setUp(self):
        super().setUp()
        # Twenty subjects. Seven have two repositories each, so the seventh comes late from A to Z, yet it is the
        # largest of those that the opening map leaves out (#848).
        first = {}
        for group in read_json(self.data / "summaries/taxonomy.json")["groups"]:
            first.setdefault(group["domain"], group["id"])
        terminals = first.pop("terminals")
        singles = list(first.values())[:19]
        slots = [*singles[:6], terminals, *singles[:6], terminals, *singles[6:]]
        path = self.data / "summaries/months/2026-11/summaries.json"
        shard = read_json(path)
        shard["summaries"] = [
            {**shard["summaries"][0], "github_id": 100 + index, "groups": slots[index::9]} for index in range(9)
        ]
        write_json(path, shard)
        rows = read_json(self.board_file())["rows"]
        older = {
            place: [{**row, "github_id": start + index} for index, row in enumerate(rows)]
            for place, start in ((6, 100), (7, 105))
        }
        self.write_window(window("2026-11-09", 8), lambda place, day: older.get(place, rows))
        self.build_pages("--no-share-images")
        self.site = self.enterContext(served(self.out))
        self.browser = self.enterContext(chrome())

    def test_show_more_subjects_reveals_the_next_ten_largest_until_all_are_on_the_map(self):
        for width in (1440, 390):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": 850})
                self.addCleanup(page.close)
                page.set_default_timeout(10_000)
                page.route("**/api/discover*", lambda route: route.fulfill(json={"total": 0, "results": []}))
                page.goto(f"{self.site}/search/")
                page.locator("#trail-toggle").click()
                rows = page.locator("#archive-topics > li")
                more = page.get_by_role("button", name="Show more subjects")
                fewer = page.get_by_role("button", name="Show fewer subjects")
                expect(rows).to_have_count(7)
                expect(more).to_have_text("Show more subjects (14 left)")
                expect(fewer).to_be_hidden()
                more.press("Enter")
                expect(rows).to_have_count(17)
                expect(rows.nth(6).locator("button").first).to_have_attribute("aria-label", "Terminals 2")
                expect(rows.nth(6).locator("button").first).to_be_focused()
                expect(rows.last).to_contain_text("Uncategorised")
                page.reload()
                expect(rows).to_have_count(17)
                rows.nth(6).locator("button").first.click()
                expect(page).to_have_url(f"{self.site}/search/?topic=terminals")
                expect(more).to_be_hidden()
                expect(fewer).to_be_hidden()
                page.go_back()
                expect(rows).to_have_count(17)
                more.click()
                expect(rows).to_have_count(21)
                names = rows.evaluate_all("all => all.map(row => row.querySelector('button').ariaLabel)")
                self.assertEqual(len(set(names)), 21)
                expect(more).to_be_hidden()
                fewer.press("Enter")
                expect(rows).to_have_count(7)
                expect(more).to_be_focused()


class SearchOnAPhone(TrailPage):
    """Below 768 px the matches come before the map, for the eye and for the keyboard, and nothing moves (#723)."""

    # Where the page's first frame has the parts of Search, and where the finished page has them, from the top of both.
    PLACES = """() => {
      const top = selector => document.querySelector(selector).getBoundingClientRect().top;
      const from = top(".trail-split");
      return [".trail-map", ".trail-results", "#matches", ".foot"].map(name => Math.round(top(name) - from));
    }"""

    def open(self, query="", width=390, height=844, hold=False, script=None):
        self.held = []
        self.hold = hold
        self.down = False
        self.count = 4

        def answer(route):
            if self.hold:
                self.held.append(route)
            else:
                self.reply(route)

        page = self.browser.new_page(viewport={"width": width, "height": height})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.route("**/api/discover*", answer)
        if script:
            page.add_init_script(script)
        page.goto(f"{self.site}/search/{query}")
        return page

    def reply(self, route):
        params = parse_qs(urlsplit(route.request.url).query)
        words = params.get("q", [""])[0]
        if self.down or words == "down":
            route.fulfill(status=503)
            return
        found = [] if words == "nothing" else [{"repository": f"example/tool-{i}"} for i in range(20)]
        nodes = [
            {"topic": path, "count": self.count} for path in (TABLE, LAYOUT, CSV) if path not in params.get("topic", [])
        ]
        answer = {"graph": {"nodes": nodes if found else []}, "facets": {"lang": {"": 3 * len(found)}}}
        route.fulfill(json={"total": 3 * len(found), "page_size": 20, "results": found, **answer})

    def drawn(self, page):
        """The two parts from the top of the page down, as they are drawn."""
        names = ("Topic map", "Results")
        return sorted(names, key=lambda name: page.get_by_role("region", name=name, exact=True).bounding_box()["y"])

    def turn(self, page, width, height):
        """Change the screen's size, and wait for the frame in which the page answers it."""
        page.set_viewport_size({"width": width, "height": height})
        page.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")

    def pressed(self, page, name):
        expect(page.get_by_role("button", name=name, exact=True)).to_have_attribute("aria-pressed", "true")

    def test_a_search_draws_its_results_above_the_topic_map_whatever_the_answer(self):
        status = "#archive-status"
        for width in (390, 760):
            for query, words in (
                ("?q=tables", "60 repositories matched"),
                ("?topic=document-ocr/table-extraction", "60 repositories matched"),
                ("?q=nothing", "No repository"),
                ("?q=down", "could not be reached"),
            ):
                with self.subTest(width=width, query=query):
                    page = self.open(query, width=width, hold=True)
                    expect(page.locator(status)).to_contain_text("Searching")
                    expect(page.locator(".trail-results")).to_be_visible()
                    split = page.locator(".trail-split").first.bounding_box()
                    self.assertEqual(page.locator(".trail-results").bounding_box()["y"], split["y"])
                    self.reply(self.held[0])
                    expect(page.locator(status)).to_contain_text(words)
                    self.assertEqual(self.drawn(page), ["Results", "Topic map"])

    def test_the_keyboard_meets_the_two_parts_in_the_order_drawn_and_keeps_its_place_when_the_screen_turns(self):
        page = self.open("?q=tables")
        expect(page.locator(".search-name")).to_have_count(20)
        page.locator(".search-go").press("Tab")
        expect(page.locator("#trail-toggle")).to_be_focused()
        page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
        choice = page.get_by_role("button", name="Table Extraction 4")
        choice.focus()
        self.turn(page, 1440, 900)
        expect(choice).to_be_focused()
        page.locator(".search-go").press("Tab")
        expect(page.get_by_role("button", name="Topic Explorer", exact=True)).to_be_focused()
        self.turn(page, 390, 844)
        page.get_by_role("button", name="Start over").press("Enter")
        self.assertEqual(self.drawn(page), ["Topic map", "Results"])
        page.locator(".search-go").press("Tab")
        expect(page.locator("#trail-toggle")).to_be_focused()

    def test_from_768_px_a_search_keeps_the_topic_map_first_and_drawn_as_a_map(self):
        for width in (768, 1440):
            with self.subTest(width=width):
                page = self.open("?q=tables", width=width)
                expect(page.locator(".search-name")).to_have_count(20)
                page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
                self.pressed(page, "Map")
                first, then = (
                    page.get_by_role("region", name=name).bounding_box() for name in ("Topic map", "Results")
                )
                self.assertLess((first["y"], first["x"]), (then["y"], then["x"]))
                page.locator(".search-go").press("Tab")
                expect(page.locator("#trail-toggle")).to_be_focused()
                expect(page.locator("#trail-toggle")).to_have_attribute("aria-expanded", "true")

    def test_the_topics_start_as_a_list_on_a_blank_visit_and_at_a_shared_address(self):
        for query, name, path in (
            ("", "Git Tools 1", "Git Tools"),
            ("?q=tables", "Table Extraction 4", TABLE),
        ):
            with self.subTest(query=query):
                page = self.open(query)
                page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
                choice = page.get_by_role("button", name=name, exact=True)
                expect(choice.locator(".trail-label")).to_have_text(path, use_inner_text=True)
                self.pressed(page, "List")
                rows = page.locator("#archive-topics li").evaluate_all(
                    "items => items.map(e => e.getBoundingClientRect()).map(r => [r.left, r.top, r.bottom])"
                )
                self.assertGreater(len(rows), 1)
                for (left, _, bottom), (below, top, _) in itertools.pairwise(rows):
                    self.assertEqual(left, below)
                    self.assertLessEqual(bottom, top)

    def test_a_reader_who_chose_the_map_keeps_it_until_start_over_and_gets_it_back_with_back(self):
        page = self.open()
        page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
        page.get_by_role("button", name="Map", exact=True).click()
        page.get_by_role("searchbox").fill("tables")
        page.get_by_role("searchbox").press("Enter")
        expect(page.locator(".search-name")).to_have_count(20)
        self.pressed(page, "Map")
        page.reload()
        expect(page.locator(".search-name")).to_have_count(20)
        self.pressed(page, "Map")
        page.get_by_role("button", name="Start over").click()
        self.pressed(page, "List")
        page.reload()
        self.pressed(page, "List")
        page.locator("#trail-back").click()
        expect(page.locator(".search-name")).to_have_count(20)
        self.pressed(page, "Map")

    def test_a_chosen_topic_leads_to_its_results_and_is_named_above_the_first_match(self):
        page = self.open()
        page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
        page.get_by_role("button", name="Git Tools 1", exact=True).press("Enter")
        first = page.locator(".search-name").first
        for name, words in (("", "Git Tools"), ("Table Extraction 4", f"Git Tools · {TABLE}")):
            with self.subTest(words=words):
                if name:
                    page.locator("#trail-toggle").press("Enter")
                    page.get_by_role("button", name=name, exact=True).press("Enter")
                page.locator("#show-results").press("Enter")
                chosen = page.get_by_text(words, exact=True).and_(page.locator("#trail-chosen"))
                expect(first).to_be_in_viewport()
                expect(chosen).to_be_in_viewport()
                expect(page.get_by_role("heading", name="Results", exact=True)).to_be_focused()
                expect(page.get_by_role("heading", name="Results", exact=True)).to_be_in_viewport()
                clear = page.get_by_role("button", name="Clear topics")
                self.assertLess(clear.bounding_box()["y"], first.bounding_box()["y"])

    def test_a_typed_search_leaves_the_keyboard_in_the_search_box(self):
        for width in (390, 1440):
            with self.subTest(width=width):
                page = self.open(width=width)
                box = page.get_by_role("searchbox")
                box.fill("tables")
                box.press("Enter")
                expect(page.locator(".search-name")).to_have_count(20)
                expect(box).to_be_focused()

    def test_back_returns_the_keyboard_to_clear_topics_when_the_service_no_longer_answers(self):
        page = self.open("?q=tables&topic=document-ocr/table-extraction")
        clear = page.get_by_role("button", name="Clear topics")
        clear.press("Enter")
        expect(page.locator(".search-name")).to_have_count(20)
        expect(clear).to_be_hidden()
        self.down = True
        page.locator("#trail-back").press("Enter")
        expect(page.locator("#archive-status")).to_contain_text("could not be reached")
        expect(clear).to_be_focused()

    def test_back_returns_the_keyboard_to_the_language_menu_when_its_counts_are_gone(self):
        page = self.open("?q=tables")
        menu = page.get_by_role("combobox", name="Language")
        expect(menu.locator("option").first).to_have_text("All languages (60)")
        menu.focus()
        page.locator("#trail-reset").press("Enter")
        self.down = True
        page.locator("#trail-back").press("Enter")
        expect(page.locator("#archive-status")).to_contain_text("could not be reached")
        expect(menu.locator("option").first).to_have_text("All languages")
        expect(menu).to_be_focused()

    def test_back_returns_the_keyboard_to_the_topic_chosen_before_the_screen_turned(self):
        # The archive may have grown meanwhile, so the topic comes back with another count.
        for width, turned in ((390, 844), (1440, 390)):
            with self.subTest(width=width, turned=turned):
                page = self.open("?q=tables&topic=document-ocr/table-extraction", width=width)
                page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
                choice = page.get_by_role("button", name="Layout Parsing 4", exact=True)
                choice.press("Enter")
                expect(choice).to_have_count(0)
                self.turn(page, turned, 844)
                self.count = 5
                page.locator("#trail-back").press("Enter")
                choice = page.get_by_role("button", name="Layout Parsing 5", exact=True)
                expect(choice).to_be_focused()
                expect(choice).to_be_in_viewport()

    def test_back_on_a_turned_screen_brings_the_control_out_from_under_the_trail(self):
        page = self.open("?q=tables", width=744, height=1133)
        name = page.get_by_role("link", name="example/tool-5", exact=True)
        trail = page.get_by_role("navigation", name="Search trail")
        expect(name).to_be_visible()
        # A small tablet: from this place down the page the name is in sight, and on the turned screen under the trail.
        self.turn(page, 1133, 744)
        place = page.evaluate("scrollY") + name.bounding_box()["y"] - 80
        self.turn(page, 744, 1133)
        page.evaluate("place => scrollTo(0, place)", place)
        name.evaluate("name => name.focus({preventScroll: true})")
        page.evaluate("document.querySelector('#archive-order').value = 'stars'")
        page.evaluate("document.querySelector('#archive-search').requestSubmit()")
        expect(page).to_have_url(f"{self.site}/search/?q=tables&order=stars")
        self.turn(page, 1133, 744)
        page.go_back()
        expect(name).to_be_focused()
        above = trail.bounding_box()
        self.assertGreaterEqual(name.bounding_box()["y"], above["y"] + above["height"])

    def test_forward_to_a_place_the_reader_had_scrolled_to_stays_there_with_the_keyboard_left_above_it(self):
        page = self.open("?q=tables")
        box = page.get_by_role("searchbox")
        box.fill("other tables")
        box.press("Enter")
        status = page.locator("#archive-status")
        expect(status).to_contain_text("matched")
        expect(page.locator("#trail-back")).to_be_enabled()
        position = page.evaluate("() => {scrollTo(0, 2000);return scrollY}")
        self.assertGreater(position, 0)
        page.go_back()
        expect(box).to_have_value("tables")
        expect(status).to_contain_text("matched")
        page.go_forward()
        expect(box).to_have_value("other tables")
        expect(status).to_contain_text("matched")
        expect(box).to_be_focused()
        self.assertEqual(page.evaluate("scrollY"), position)

    def test_back_to_a_topic_that_is_gone_puts_the_keyboard_at_the_results_and_their_status(self):
        page = self.open("?q=tables")
        page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
        page.get_by_role("button", name="Table Extraction 4", exact=True).press("Enter")
        expect(page.locator("#trail-chosen")).to_have_text(TABLE)
        self.down = True
        page.locator("#trail-back").press("Enter")
        expect(page.locator("#archive-status")).to_contain_text("could not be reached")
        expect(page.get_by_role("heading", name="Results", exact=True)).to_be_focused()

    def test_the_link_to_the_topic_map_waits_until_the_map_is_drawn(self):
        page = self.open("?q=tables", hold=True)
        link = page.get_by_role("link", name="Topic map", exact=True)
        expect(page.locator("#archive-status")).to_contain_text("Searching")
        expect(link).to_have_count(0)
        self.reply(self.held[0])
        link.press("Enter")
        expect(page.get_by_role("heading", name="Topic map", exact=True)).to_be_focused()
        expect(page.get_by_role("heading", name="Topic map", exact=True)).to_be_in_viewport()

    def test_nothing_drawn_moves_when_the_answer_to_a_shared_search_comes(self):
        # What the browser saw move, less what was not on the screen before, such as the foot of a page that closes up,
        # and less the words in the middle of the map, which are others once the answer is in.
        watch = """window.moved = [];
          new PerformanceObserver(list => moved.push(...list.getEntries().flatMap(entry => entry.sources)
              .filter(({previousRect: old, currentRect: now}) => old.height && (old.x !== now.x || old.y !== now.y))
              .filter(({node}) => !node?.parentElement?.closest(".trail-centre"))
              .map(({node}) => node?.id || node?.className || String(node?.nodeName))))
            .observe({type: "layout-shift", buffered: true});"""
        settled = "new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(done))))"
        # A tall screen has the results and what follows them in sight, where a move can be seen. A wide one draws the
        # map from the start, and an answer with no topics closed it up (#727).
        for query, width in itertools.product(("?q=tables", "?q=nothing", "?q=down"), (390, 768, 1440)):
            with self.subTest(query=query, width=width):
                page = self.open(query, width=width, height=1600, hold=True, script=watch)
                expect(page.locator("#archive-status")).to_contain_text("Searching")
                page.evaluate(f"document.fonts.ready.then(() => {settled})")
                page.evaluate("moved.length = 0")
                self.reply(self.held[0])
                expect(page.locator("#archive-status")).not_to_contain_text("Searching")
                page.evaluate(settled)
                self.assertEqual(page.evaluate("moved"), [])

    def test_the_first_frame_has_both_parts_where_the_finished_page_has_them(self):
        # The page's script waits for the end of the document. Without that event the page stays as first drawn.
        unfinished = "addEventListener('DOMContentLoaded', event => event.stopImmediatePropagation(), true)"
        # A space alone opens the first page of the archive (#828).
        for query in ("?q=+", ""):
            first, finished = self.open(query, script=unfinished), self.open(query)
            self.assertEqual(first.locator("#archive-topics button").count(), 0)
            self.assertEqual(first.evaluate(self.PLACES)[:3], finished.evaluate(self.PLACES)[:3])
        finished.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
        finished.get_by_role("button", name="Map", exact=True).click()
        mapped = finished.evaluate(self.PLACES)
        finished.add_init_script(unfinished)
        finished.reload()
        self.assertEqual(finished.locator("#archive-topics button").count(), 0)
        self.assertEqual(finished.evaluate(self.PLACES)[0], mapped[0])
        expect(finished.locator("#trail-field")).to_be_visible()
        search = self.open("?q=tables", script=unfinished)
        self.assertIn("repositories", search.locator(".search-status").inner_text())
        self.assertEqual(search.evaluate(self.PLACES)[1], 0)
        expect(search.locator(".trail-map").first).to_be_hidden()


TABLE = "Document OCR > Table Extraction"
LAYOUT = "Document OCR > Layout Parsing"
CSV = "File Conversion > CSV & Parquet"


class TheSearchTrail(TrailPage):
    """A reader can return to a step and take another route, or share just that search (#601)."""

    def open(self, query="?q=tables", width=1440, total=60):
        self.asked = []
        self.total = total

        def answer(route):
            params = parse_qs(urlsplit(route.request.url).query)
            self.asked.append(params)
            number = int(params.get("page", ["1"])[0])
            topics = params.get("topic", [])
            empty = topics == [TABLE, LAYOUT]
            # Past the last page the service lists nothing and still counts every match (#724).
            past = (number - 1) * 20 >= self.total
            results = [{"repository": f"example/page-{number}-{i}"} for i in range(20)]
            results[0].update(github_id=1, board_count=1)
            nodes = [LAYOUT, CSV] if TABLE in topics else [TABLE]
            route.fulfill(
                json={
                    "total": 0 if empty else self.total,
                    "page": number,
                    "page_size": 20,
                    "results": [] if empty or past else results,
                    "graph": {"nodes": [] if empty else [{"topic": path, "count": 4} for path in nodes]},
                }
            )

        page = self.browser.new_page(viewport={"width": width, "height": 850})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.route("**/api/discover*", answer)
        past = {"history": [{"day": "2026-11-09", "rank": 1}]}
        page.route("**/api/profile/*", lambda route: route.fulfill(json=past))
        page.goto(f"{self.site}/search/{query}")
        return page

    def test_browser_back_from_the_top_restores_the_list_position_without_a_new_search(self):
        page = self.open()
        expect(page.locator(".search-name")).to_have_count(20)
        page.get_by_role("link", name="Back to the top").focus()
        page.evaluate("scrollTo(0, document.documentElement.scrollHeight)")
        before = page.evaluate("scrollY")
        self.assertGreater(before, 0)
        page.keyboard.press("Enter")
        page.wait_for_function("location.hash === '#top' && scrollY < 10")
        page.go_back()
        # Let the browser finish the history traversal, including its own scroll restoration on the old page (#601).
        after = page.evaluate(
            "new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done(scrollY))))"
        )
        self.assertAlmostEqual(after, before, delta=2)
        self.assertEqual(len(self.asked), 1)

    def test_the_centre_forward_and_named_steps_let_a_reader_try_another_route_from_table_extraction(self):
        page = self.open()
        page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
        page.get_by_role("button", name="Table Extraction 4").press("Enter")
        page.get_by_role("button", name="Layout Parsing 4").press("Enter")
        expect(page.locator("#archive-status")).to_contain_text("No repository")
        self.assertEqual(page.locator("#trail-back").inner_text(), "Back to Table Extraction")
        page.locator(".trail-centre").press("Enter")
        expect(page.locator("#trail-chosen")).to_have_text(TABLE)
        page.get_by_role("button", name="Forward", exact=True).press("Enter")
        expect(page.locator("#archive-status")).to_contain_text("No repository")
        page.locator("#trail-back").press("Enter")
        page.get_by_role("button", name="CSV & Parquet 4").press("Enter")
        expect(page.locator(".trail-centre")).to_contain_text("CSV & Parquet")
        self.assertEqual(self.asked[-1]["topic"], [TABLE, CSV])
        self.assertEqual(
            parse_qs(urlsplit(page.url).query),
            {"q": ["tables"], "topic": ["document-ocr/table-extraction", "file-conversion/csv-and-parquet"]},
        )
        expect(page.get_by_role("button", name="Forward", exact=True)).to_be_disabled()
        page.get_by_role("navigation", name="Search trail").get_by_role("button", name="tables", exact=True).click()
        expect(page.locator(".trail-centre")).to_contain_text("Search")
        self.assertEqual(page.url, f"{self.site}/search/?q=tables")

    def test_undoing_start_over_restores_the_search_map_layout_page_list_position_and_keyboard_focus(self):
        page = self.open("?q=tables&lang=Rust&since=7&order=stars")
        page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
        page.get_by_role("button", name="Table Extraction 4").click()
        page.get_by_role("button", name="List", exact=True).click()
        page.get_by_role("button", name="Next", exact=True).click()
        link = page.get_by_role("link", name="example/page-2-12", exact=True)
        expect(link).to_be_visible()
        # This earlier result has an extra link until the results are drawn again. It must not shift focus (#601).
        history = page.locator(".search-history")
        history.locator("summary").click()
        expect(history.get_by_role("link")).to_be_visible()
        history.locator("summary").click()
        link.focus()
        link.evaluate("e => e.scrollIntoView({block:'center'})")
        before = page.evaluate("scrollY")
        self.assertGreater(before, 0)
        # Playwright's locator click scrolls even a visible button out of the page's scroll padding (#601).
        reset = page.get_by_role("button", name="Start over")
        self.assertEqual(reset.count(), 1)
        expect(reset).to_be_in_viewport()
        box = reset.bounding_box()
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        expect(page.locator("#archive-guide")).to_be_visible()
        self.assertEqual(page.url, f"{self.site}/search/")
        page.go_back()
        expect(link).to_be_focused()
        self.assertAlmostEqual(page.evaluate("scrollY"), before, delta=2)
        expect(page.get_by_role("button", name="List", exact=True)).to_have_attribute("aria-pressed", "true")
        expect(page.locator(".trail-centre")).to_contain_text("Table Extraction")
        for key, value in (("q", "tables"), ("lang", "Rust"), ("since", "7"), ("order", "stars")):
            expect(page.locator("#archive-" + key)).to_have_value(value)
        self.assertEqual(self.asked[-1]["page"], ["2"])
        page.go_forward()
        expect(page.locator("#archive-guide")).to_be_visible()

    def test_a_shared_search_accepts_only_known_topics_and_can_broaden_an_empty_result_after_refresh(self):
        page = self.open(
            "?q=tables&topic=document-ocr/table-extraction&topic=unknown&topic=%3Cb%3E"
            "&topic=document-ocr/table-extraction&topic=document-ocr/layout-parsing"
        )
        expect(page.locator("#archive-status")).not_to_contain_text("Searching")
        self.assertEqual(self.asked[-1].get("topic"), [TABLE, LAYOUT])
        page.reload()
        expect(page.locator("#archive-status")).to_contain_text("No repository")
        expect(page.locator("#trail-back")).to_be_disabled()
        page.get_by_role("button", name="Clear topics").click()
        expect(page.locator(".search-name").first).to_have_text("example/page-1-0")
        self.assertEqual(page.url, f"{self.site}/search/?q=tables")
        page.reload()
        page.locator("#trail-back").click()
        expect(page.locator("#archive-status")).to_contain_text("No repository")
        expect(page.get_by_role("button", name="Forward", exact=True)).to_be_enabled()

    def test_a_page_past_the_end_says_how_many_matches_and_pages_there_are_and_offers_the_first_and_the_last(self):
        for total, said, offered in (
            (43, "these 43 matches (3 pages).", ["Go to page 1", "Go to last page (3)"]),
            (1200, "these 1,200 matches (60 pages).", ["Go to page 1", "Go to last page (60)"]),
            (1, "this 1 match (1 page).", ["Go to page 1"]),
        ):
            with self.subTest(total=total):
                page = self.open("?q=tables&page=99", total=total)
                expect(page.locator("#archive-status")).to_have_text("Page 99 is past the end of " + said)
                pager = page.get_by_role("navigation", name="Search result pages")
                expect(pager.get_by_role("button")).to_have_text(offered)
                expect(page.locator(".trail-centre .num")).to_have_text(f"{total:,}")

    def test_from_past_the_end_each_button_keeps_the_search_and_back_and_forward_retrace_the_step(self):
        page = self.open("?q=tables&lang=Rust&page=99", total=43)
        beyond = page.url
        status = page.locator("#archive-status")
        for name, number, address in (
            ("Go to last page (3)", 3, "?q=tables&lang=Rust&page=3"),
            ("Go to page 1", 1, "?q=tables&lang=Rust"),
        ):
            with self.subTest(name):
                button = page.get_by_role("button", name=name, exact=True)
                button.press("Enter")
                expect(page.locator(".search-name").first).to_have_text(f"example/page-{number}-0")
                self.assertEqual(page.url, f"{self.site}/search/{address}")
                # Previous or Next is disabled there, so the keyboard is on the count, as after either (#425).
                expect(status).to_have_text(f"43 repositories matched (page {number} of 3).")
                expect(status).to_be_focused()
                page.go_back()
                expect(page).to_have_url(beyond)
                expect(status).to_contain_text("Page 99 is past the end")
                expect(button).to_be_focused()
                page.go_forward()
                expect(status).to_contain_text(f"(page {number} of 3)")
                page.go_back()
                expect(button).to_be_focused()

    def test_next_onto_a_page_the_matches_no_longer_fill_puts_the_keyboard_on_the_words_that_say_so(self):
        page = self.open("?q=tables&page=2", total=43)
        following = page.get_by_role("button", name="Next", exact=True)
        expect(following).to_be_enabled()
        self.total = 40
        following.press("Enter")
        status = page.locator("#archive-status")
        expect(status).to_have_text("Page 3 is past the end of these 40 matches (2 pages).")
        expect(status).to_be_focused()

    def answered(self, query, status=200, **reply):
        """The page of a shared search that the service answers in these words, or with this status."""
        page = self.open("")
        reply = {"page_size": 20, "results": [], **reply}
        page.route("**/api/discover*", lambda route: route.fulfill(status=status, json=reply))
        page.goto(f"{self.site}/search/{query}")
        return page

    def test_an_answer_that_lists_nothing_says_that_no_repository_matches_only_when_none_does(self):
        # A page can be empty within the matches, or come without their number (#724, #727).
        nothing = "The search service listed nothing on page 3."
        for reply, said in (({"total": 43}, nothing), ({}, nothing), ({"total": 0}, "No repository in the archive")):
            with self.subTest(reply=reply):
                page = self.answered("?q=tables&page=3", page=3, **reply)
                expect(page.locator("#archive-status")).to_contain_text(said)

    def test_a_page_past_the_end_says_so_when_the_star_band_in_its_address_was_not_counted(self):
        page = self.answered("?q=tables&band=30k%2B&page=99", total=43, page=99, facets={"lang": {"": 43}})
        expect(page.locator("#archive-status")).to_have_text("Page 99 is past the end of these 43 matches (3 pages).")

    def test_the_map_says_that_no_topic_connects_only_when_the_service_counted_the_topics(self):
        unknown = "The topics of this search could not be counted."
        for status, reply, said in (
            (200, {"total": 0, "graph": {"nodes": []}}, "No connected topics for this search."),
            (200, {"total": 0}, unknown),
            (503, {}, unknown),
            (400, {}, unknown),
        ):
            with self.subTest(status=status, reply=reply):
                page = self.answered("?q=tables", status, **reply)
                page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
                expect(page.get_by_role("region", name="Topic map").get_by_text(said)).to_be_visible()

    def test_a_search_the_service_refuses_says_what_to_change_and_one_it_fails_to_answer_does_not(self):
        # Each emoji is one character to the service and two to the script.
        long, fits = "%F0%9F%93%B7" * 101, "%F0%9F%93%B7" * 100
        for query, status, said in (
            (f"?q={long}", 400, "takes up to 100 characters, and this one has 101. Shorten it and search again."),
            (f"?q={long}", 503, "could not be reached right now"),
            (f"?q={fits}", 400, "does not take this search. Try fewer words, topics or filters."),
            (f"?q={fits}", 414, "does not take this search. Try fewer words, topics or filters."),
            ("?q=tables&page=10000000", 400, "Page 10000000 is further than any search goes."),
            ("?q=tables&page=10000000", 404, "could not be reached right now"),
            ("?q=tables", 429, "Too many requests came from your connection at once. Wait ten seconds, then search"),
        ):
            with self.subTest(query=query[-24:], status=status):
                page = self.answered(query, status)
                expect(page.locator("#archive-status")).to_contain_text(said)

    def test_from_a_page_the_service_refuses_a_reader_can_go_to_page_1_of_the_same_search(self):
        page = self.answered("?q=tables&page=10000000", 400)
        # The page asks after its load, so without this wait the reply below can answer its first request.
        first = page.get_by_role("button", name="Go to page 1", exact=True)
        expect(first).to_be_visible()
        page.unroute("**/api/discover*")
        page.route(
            "**/api/discover*", lambda route: route.fulfill(json={"results": [{"repository": "a/b"}], "page_size": 20})
        )
        first.press("Enter")
        expect(page.locator(".search-name")).to_have_text("a/b")
        self.assertEqual(page.url, f"{self.site}/search/?q=tables")

    def test_the_trail_stays_in_reach_on_a_phone_and_only_a_submitted_search_adds_a_step(self):
        page = self.open("", width=390)
        length = page.evaluate("history.length")
        page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
        page.get_by_role("button", name="Git Tools 1", exact=True).hover()
        box = page.get_by_role("searchbox")
        box.press_sequentially("tables")
        self.assertEqual(page.evaluate("history.length"), length)
        box.press("Enter")
        page.locator(".search-name").last.scroll_into_view_if_needed()
        self.assertEqual(page.evaluate("history.length"), length + 1)
        trail = page.get_by_role("navigation", name="Search trail")
        self.assertEqual(trail.count(), 1)
        for name in ("Back", "Forward", "Start over"):
            expect(trail.get_by_role("button", name=name, exact=True)).to_be_in_viewport()
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))


class RelatedRepositories(TrailPage):
    """Related takes one result as its starting point, even if the catalogue has since renamed it (#602)."""

    def open(self, width=1440, address="?q=tables&lang=Rust&since=7&order=stars&page=2"):
        self.asked = []
        self.pending = []
        self.searches = []
        self.answer = {
            "github_id": 42,
            "repository": "new/name",
            "topics": [TABLE, LAYOUT],
            "results": [
                {
                    "shared_topics": [TABLE],
                    "profile": {
                        "repository": "example/z",
                        "github_id": 73,
                        "last_board_day": "2026-11-09",
                        "last_rank": 31,
                        "board_count": 2,
                    },
                },
                {"shared_topics": [LAYOUT], "profile": {"repository": "example/a", "github_id": 81, "last_rank": 1}},
            ],
        }

        def discover(route):
            self.searches.append(route.request.url)
            items = [{"repository": f"example/r{i}", "github_id": i + 1, "board_count": 2} for i in range(20)]
            items[12].update(repository="old/name", github_id=42)
            if "q=" not in route.request.url:
                # A topic by itself finds fewer, so that the controls of the search left behind differ in number (#725).
                del items[1:]
            route.fulfill(json={"page": 2, "page_size": 20, "total": 60, "results": items})

        def related(route):
            self.asked.append(route.request.url)
            if route.request.url.endswith("/81"):
                route.fulfill(json={"github_id": 81, "repository": "example/a", "topics": [LAYOUT], "results": []})
            elif self.answer is None:
                self.pending.append(route)
            elif isinstance(self.answer, int):
                route.fulfill(status=self.answer, json={"error": "No answer"})
            else:
                route.fulfill(json=self.answer)

        page = self.browser.new_page(viewport={"width": width, "height": 850})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.route("**/api/discover*", discover)
        page.route("**/api/related/**", related)
        past = {"history": [{"day": "2026-11-08", "rank": 23}, {"day": "2026-11-09", "rank": 31}]}
        page.route("**/api/profile/*", lambda route: route.fulfill(json=past))
        page.goto(f"{self.site}/search/{address}")
        self.panel = page.get_by_role("region", name="Related repositories")
        if "related=" not in address:
            expect(page.locator(".search-name")).to_have_count(20)
            self.button = page.get_by_role("button", name="Related", exact=True).nth(12)
            self.assertEqual(page.get_by_role("button", name="Related", exact=True).count(), 20)
        return page

    def test_one_request_by_id_finds_neighbours_across_a_rename_and_keeps_ties_in_service_order(self):
        page = self.open()
        self.assertEqual(self.asked, [])
        source = {"repository": "new/name", "github_id": 42}
        self.answer["results"].insert(0, {"shared_topics": [TABLE], "profile": source})
        self.button.press("Enter")
        expect(self.panel.locator(".search-item .search-name")).to_have_text(["example/z", "example/a"])
        self.assertEqual(self.asked, [f"{self.site}/api/related/42"])
        expect(self.panel).to_contain_text("new/name")
        expect(self.panel).to_contain_text("most shared topics first")
        expect(self.panel).to_contain_text("board rank")
        for item, topic in zip(self.panel.get_by_role("listitem").all(), (TABLE, LAYOUT), strict=True):
            shared = item.get_by_role("group", name="Shared topics").get_by_role("button")
            expect(shared).to_have_text([topic.split(" > ")[1]])
            expect(shared).to_have_accessible_description(topic)
        expect(page.get_by_role("combobox", name="Order")).to_be_hidden()

    def test_related_results_link_to_github_the_last_board_day_and_the_full_board_history(self):
        self.open()
        self.button.press("Enter")
        first = self.panel.get_by_role("listitem").first
        expect(first.get_by_role("link", name="example/z")).to_have_attribute("href", "https://github.com/example/z")
        expect(first.get_by_role("link", name="9 Nov 2026")).to_have_attribute(
            "href", "/days/2026-11-09/?open=example/z"
        )
        first.get_by_text("2 board days").press("Enter")
        expect(first.get_by_role("link", name="8 Nov 2026 · #23")).to_have_attribute(
            "href", "/days/2026-11-08/?open=example/z"
        )

    def test_no_assigned_topics_no_neighbours_and_an_unavailable_service_have_different_explanations(self):
        page = self.open()
        self.answer["results"] = []
        for topics, message in (([], "no assigned topics"), ([TABLE], "No other repository"), (None, "unavailable")):
            if topics is None:
                self.answer = 503
            else:
                self.answer["topics"] = topics
            self.button.press("Enter")
            expect(self.panel).to_contain_text(message)
            expect(self.panel.get_by_role("listitem")).to_have_count(0)
            page.go_back()
            expect(self.button).to_be_focused()

    def test_back_restores_the_list_open_history_focus_and_position_without_repeating_the_search(self):
        page = self.open()
        original = page.url
        past = page.locator(".search-history").first
        past.locator("summary").click()
        expect(past.get_by_role("link")).to_have_count(2)
        self.button.focus()
        self.button.evaluate("button => button.scrollIntoView({block: 'center'})")
        before = page.evaluate("scrollY")
        self.assertGreater(before, 0)
        self.button.press("Enter")
        expect(self.panel).to_contain_text("new/name")
        expect(page.get_by_role("navigation", name="Search trail")).to_contain_text("Related")
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(self.button).to_be_focused()
        expect(past.get_by_role("link").first).to_be_visible()
        self.assertAlmostEqual(page.evaluate("scrollY"), before, delta=2)
        self.assertEqual(page.url, original)
        self.assertEqual(len(self.searches), 1)
        page.go_forward()
        expect(self.panel).to_contain_text("new/name")

    def test_a_late_related_reply_cannot_change_the_related_view_opened_after_it(self):
        page = self.open()
        answer, self.answer = self.answer, None
        with page.expect_request("**/api/related/*"):
            self.button.press("Enter")
        page.go_back()
        expect(self.button).to_be_focused()
        self.answer = {"github_id": 1, "repository": "example/r0", "topics": [LAYOUT], "results": []}
        page.get_by_role("button", name="Related", exact=True).first.press("Enter")
        expect(self.panel).to_contain_text("No other repository")
        before = self.panel.inner_text()
        with page.expect_request_finished(lambda request: request.url.endswith("/42")):
            self.pending[0].fulfill(json=answer)
        page.evaluate("new Promise(done => setTimeout(done, 50))")
        self.assertEqual(self.panel.inner_text(), before)

    def test_after_back_to_the_top_trail_back_from_related_restores_the_button_and_position_on_a_phone(self):
        page = self.open(width=390)
        past = page.locator(".search-history").first
        past.locator("summary").click()
        expect(past.get_by_role("link")).to_have_count(2)
        page.get_by_role("link", name="Back to the top").click()
        page.wait_for_function("location.hash === '#top' && scrollY < 10")
        self.button.focus()
        self.button.evaluate("button => button.scrollIntoView({block: 'center'})")
        before = page.evaluate("scrollY")
        self.assertGreater(before, 0)
        self.button.press("Enter")
        expect(self.panel).to_contain_text("new/name")
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(self.button).to_be_focused()
        expect(past.get_by_role("link").first).to_be_visible()
        self.assertAlmostEqual(page.evaluate("scrollY"), before, delta=2)
        self.assertEqual(len(self.searches), 1)
        self.assertEqual(self.asked, [f"{self.site}/api/related/42"])

    def test_back_from_related_restores_the_unsent_words_and_filters_as_the_reader_left_them(self):
        page = self.open()
        original = page.url
        box = page.get_by_role("searchbox")
        lang = page.locator("#archive-lang")
        since = page.locator("#archive-since")
        box.fill("  draft tables  ")
        lang.select_option("")
        since.select_option("90")
        self.button.press("Enter")
        expect(self.panel).to_contain_text("new/name")
        box.fill("cameras")
        lang.select_option("Rust")
        since.select_option("30")
        page.go_back()
        expect(self.button).to_be_focused()
        self.assertEqual((box.input_value(), lang.input_value(), since.input_value()), ("  draft tables  ", "", "90"))
        self.assertEqual(page.url, original)
        self.assertEqual(len(self.searches), 1)

    def test_back_from_a_second_related_step_keeps_the_first_neighbours_open_board_history(self):
        page = self.open()
        self.button.press("Enter")
        past = self.panel.locator(".search-history")
        past.locator("summary").press("Enter")
        expect(past.get_by_role("link")).to_have_count(2)
        child = self.panel.get_by_role("button", name="Related", exact=True).nth(1)
        child.press("Enter")
        expect(self.panel).to_contain_text("No other repository")
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(child).to_be_focused()
        expect(past.get_by_role("link").first).to_be_visible()
        self.assertEqual(self.asked, [f"{self.site}/api/related/{key}" for key in (42, 81)])

    def test_the_address_of_related_names_the_repository_alone_and_opens_the_same_view_in_a_new_tab(self):
        page = self.open()
        self.button.press("Enter")
        expect(self.panel.locator(".search-item .search-name")).to_have_text(["example/z", "example/a"])
        self.assertEqual(page.url, f"{self.site}/search/?related=42")
        page = self.open(address="?related=42")
        expect(self.panel.locator(".search-item .search-name")).to_have_text(["example/z", "example/a"])
        self.assertEqual((self.asked, self.searches), ([f"{self.site}/api/related/42"], []))
        expect(page.get_by_role("region", name="Topic map")).to_be_hidden()
        trail = page.get_by_role("navigation", name="Search trail")
        expect(trail.get_by_role("listitem")).to_have_text(["Related to new/name"])
        expect(trail.get_by_role("button", name="Back", exact=True)).to_be_disabled()
        child = self.panel.get_by_role("button", name="Related", exact=True).nth(1)
        child.press("Enter")
        expect(self.panel).to_contain_text("No other repository")
        self.assertEqual(page.url, f"{self.site}/search/?related=81")
        page.go_back()
        expect(child).to_be_focused()
        self.assertEqual(page.url, f"{self.site}/search/?related=42")

    def test_related_in_an_address_comes_before_a_search_beside_it_which_waits_in_the_form(self):
        page = self.open(address="?q=tables&topic=document-ocr/table-extraction&lang=Rust&page=2&related=42")
        expect(self.panel).to_contain_text("new/name")
        self.assertEqual(self.searches, [])
        box = page.get_by_role("searchbox")
        self.assertEqual((box.input_value(), page.locator("#archive-lang").input_value()), ("tables", "Rust"))
        with page.expect_request("**/api/discover*"):
            box.press("Enter")
        expect(page.locator(".search-results:visible .search-name")).to_have_count(20)
        query = {"q": ["tables"], "lang": ["Rust"], "topic": ["document-ocr/table-extraction"]}
        self.assertEqual(parse_qs(urlsplit(page.url).query), query)

    def test_an_address_that_gives_related_no_whole_number_opens_the_search_beside_it(self):
        for value in ("0", "-42", "4.2", "4e1", "new/name", "%3Cb%3E", "", "9007199254740993"):
            with self.subTest(value=value):
                page = self.open(address=f"?q=tables&related={value}")
                expect(page.locator(".search-name")).to_have_count(20)
                expect(self.panel).to_be_hidden()
                self.assertEqual((self.asked, len(self.searches)), ([], 1))
                page.close()

    def test_a_shared_address_tells_a_number_the_archive_lacks_from_a_service_that_gives_no_answer(self):
        page = self.open(address="?related=7")
        for answer, message in (
            (404, "no repository with the number"),
            (503, "unavailable right now"),
            (42, "new/name"),
        ):
            if answer != 42:
                self.answer = answer
            else:
                self.answer = {"github_id": 7, "repository": "new/name", "topics": [], "results": []}
            page.reload()
            expect(self.panel).to_contain_text(message)
            expect(self.panel.get_by_role("listitem")).to_have_count(0)
        self.assertEqual(self.searches, [])

    def test_a_shared_topic_opens_that_topic_alone_with_the_filters_and_back_returns_the_keyboard_to_it(self):
        page = self.open(address="?q=tables&topic=file-conversion/csv-and-parquet&lang=Rust")
        self.button.press("Enter")
        tag = self.panel.get_by_role("listitem").nth(1).get_by_role("button", name="Layout Parsing")
        with page.expect_request("**/api/discover*"):
            tag.press("Enter")
        expect(self.panel).to_be_hidden()
        expect(page.get_by_role("heading", name="Topic map")).to_be_focused()
        query = {"lang": ["Rust"], "topic": ["document-ocr/layout-parsing"]}
        self.assertEqual(parse_qs(urlsplit(page.url).query), query)
        self.assertEqual(parse_qs(urlsplit(self.searches[-1]).query)["topic"], [LAYOUT])
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(tag).to_be_focused()

    def test_the_source_links_to_github_and_opens_its_own_topics_also_after_back_from_a_neighbour(self):
        page = self.open()
        self.button.press("Enter")
        link = self.panel.get_by_role("link", name="new/name")
        topics = self.panel.get_by_role("group", name="Topics", exact=True).get_by_role("button")
        for step in ("first", "after Back"):
            with self.subTest(step=step):
                expect(link).to_have_attribute("href", "https://github.com/new/name")
                expect(topics).to_have_text(["Table Extraction", "Layout Parsing"])
            if step == "first":
                self.panel.get_by_role("button", name="Related", exact=True).nth(1).press("Enter")
                expect(self.panel).to_contain_text("No other repository")
                page.get_by_role("button", name="Back", exact=True).press("Enter")
        topics.first.press("Enter")
        expect(self.panel).to_be_hidden()
        self.assertEqual(parse_qs(urlsplit(page.url).query)["topic"], ["document-ocr/table-extraction"])
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(topics.first).to_be_focused()

    def test_forward_to_related_and_a_refresh_there_keep_the_words_and_filters_of_the_search(self):
        page = self.open()
        for _ in range(2):
            self.button.press("Enter")
            expect(self.panel).to_contain_text("new/name")
            page.go_back()
            expect(self.button).to_be_focused()
        page.get_by_role("searchbox").fill("cameras")
        page.locator("#archive-lang").select_option("")
        for step in (page.go_forward, page.reload):
            step()
            expect(self.panel).to_contain_text("new/name")
            self.assertEqual(page.get_by_role("searchbox").input_value(), "tables")
            self.assertEqual(page.locator("#archive-lang").input_value(), "Rust")

    def test_a_filter_changed_on_related_names_the_next_step(self):
        page = self.open()
        self.button.press("Enter")
        expect(self.panel).to_contain_text("new/name")
        page.locator("#archive-since").select_option("90")
        page.get_by_role("searchbox").press("Enter")
        current = page.locator("#trail-steps [aria-current]")
        expect(current).to_have_text("Last 90 board days")

    def test_back_from_the_top_of_related_asks_for_nothing(self):
        page = self.open()
        self.button.press("Enter")
        expect(self.panel).to_contain_text("new/name")
        page.get_by_role("link", name="Back to the top").click()
        page.wait_for_function("location.hash === '#top'")
        page.go_back()
        page.wait_for_function("location.hash === ''")
        expect(self.panel.get_by_role("listitem")).to_have_count(2)
        self.assertEqual((len(self.asked), len(self.searches)), (1, 1))

    def test_a_shared_related_address_shows_no_topic_map_before_related(self):
        page = self.browser.new_page()
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.route("**/api/**", lambda route: None)
        # The parts are looked at once the parser has both and before the page's script reaches them (#725). The script
        # waits for the same event, and of two listeners the one added first is called first.
        page.add_init_script(
            "document.addEventListener('DOMContentLoaded', () => { window.first = ['related', 'topic-map']"
            ".map(id => document.getElementById(id).getClientRects().length) })"
        )
        for address, shown in (("?related=42", [1, 0]), ("?q=tables", [0, 1])):
            with self.subTest(address=address):
                page.goto(f"{self.site}/search/{address}")
                self.assertEqual(page.evaluate("first"), shown)

    def test_the_answer_to_a_shared_related_address_moves_nothing_already_drawn(self):
        watch = (
            "window.moved = []; new PerformanceObserver(list => moved.push("
            "...list.getEntries().filter(e => e.startTime > window.answered).map(e => e.value)))"
            ".observe({type: 'layout-shift', buffered: true})"
        )
        for width, height in ((390, 844), (1440, 900)):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": height})
                self.addCleanup(page.close)
                page.set_default_timeout(10_000)
                page.add_init_script(watch)
                held = []
                page.route("**/api/related/42", lambda route, *, held=held: held.append(route))
                with page.expect_request("**/api/related/42"):
                    page.goto(f"{self.site}/search/?related=42")
                drawn = (
                    "new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(done))))"
                )
                page.evaluate(drawn)
                page.evaluate("window.answered = performance.now()")
                near = [{"shared_topics": [TABLE], "profile": {"repository": f"example/n{i}"}} for i in range(10)]
                held[0].fulfill(
                    json={"github_id": 42, "repository": "new/name", "topics": [TABLE, LAYOUT, CSV], "results": near}
                )
                expect(page.locator(".search-item")).to_have_count(10)
                page.evaluate(drawn)
                self.assertEqual(page.evaluate("moved"), [])

    def test_a_short_answer_to_related_brings_the_foot_up_to_the_end_of_the_screen_and_moves_nothing_on_it(self):
        watch = """window.moved = []; new PerformanceObserver(list => moved.push(...list.getEntries()
            .flatMap(entry => entry.sources).map(({node}) => node?.id || node?.className || String(node?.nodeName))))
            .observe({type: "layout-shift", buffered: true})"""
        drawn = "new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(done))))"
        # On a phone an opened address has Related below the first screen, and the foot comes right after it.
        for width, height, pressed in ((390, 844, False), (390, 844, True), (1440, 900, False), (1440, 900, True)):
            with self.subTest(width=width, pressed=pressed):
                page = self.browser.new_page(viewport={"width": width, "height": height})
                self.addCleanup(page.close)
                page.set_default_timeout(10_000)
                page.add_init_script(watch)
                held = []
                page.route("**/api/related/42", lambda route, *, held=held: held.append(route))
                found = {"results": [{"repository": "new/name", "github_id": 42}], "total": 1, "page_size": 20}
                page.route("**/api/discover*", lambda route, *, found=found: route.fulfill(json=found))
                with page.expect_request("**/api/related/42"):
                    page.goto(f"{self.site}/search/{'?q=tables' if pressed else '?related=42'}")
                    if pressed:
                        page.get_by_role("button", name="Related", exact=True).press("Enter")
                page.evaluate(drawn)
                page.evaluate("moved.length = 0")
                held[0].fulfill(json={"github_id": 42, "repository": "new/name", "topics": [TABLE], "results": []})
                topics = page.get_by_role("group", name="Topics")
                expect(topics).to_be_visible()
                page.evaluate(drawn)
                self.assertEqual(page.evaluate("moved"), [])
                foot, last = page.locator(".foot").bounding_box()["y"], topics.bounding_box()
                self.assertGreaterEqual(foot, height)
                self.assertLess(foot, max(height, last["y"] + last["height"]) + 90)

    def test_a_shared_related_address_shows_the_filters_that_a_topic_there_would_keep(self):
        page = self.open(width=390, address="?related=42")
        expect(self.panel).to_contain_text("new/name")
        expect(page.get_by_role("combobox", name="Best rank")).to_be_visible()

    def test_a_shared_related_address_opens_at_the_top_and_leaves_the_keyboard_alone(self):
        page = self.open(width=390, address="?related=42")
        expect(self.panel.get_by_role("listitem")).to_have_count(2)
        self.assertEqual(page.evaluate("[scrollY, document.activeElement.tagName]"), [0, "BODY"])

    def test_a_refresh_returns_to_the_place_down_the_page_and_the_control_the_reader_was_on(self):
        near = [{"repository": f"example/n{i}", "github_id": 72 + i} for i in range(10)]
        for address in ("?q=tables", "?related=42"):
            with self.subTest(address=address):
                page = self.open(address=address)
                self.answer["results"] = [{"shared_topics": [TABLE], "profile": profile} for profile in near]
                page.reload()
                control = page.get_by_role("button", name="Related", exact=True).nth(9)
                control.focus()
                page.evaluate("scrollTo(0, 700)")
                for _ in range(60):
                    if page.evaluate("history.state?.place?.y") == 700:
                        break
                    page.wait_for_timeout(50)
                page.reload()
                expect(control).to_be_focused()
                self.assertEqual(page.evaluate("scrollY"), 700)

    def test_a_refresh_after_only_scrolling_returns_to_the_place_and_leaves_the_keyboard_alone(self):
        for address, width in itertools.product(("?q=tables", "?related=42"), (390, 1440)):
            with self.subTest(address=address, width=width):
                page = self.open(address=address, width=width)
                self.answer["results"] *= 5
                page.reload()
                results = page.get_by_role("button", name="Related", exact=True)
                expect(results.nth(9)).to_be_visible()
                page.evaluate("scrollTo(0, 700)")
                for _ in range(60):
                    if page.evaluate("history.state?.place?.y") == 700:
                        break
                    page.wait_for_timeout(50)
                page.reload()
                expect(results.nth(9)).to_be_visible()
                self.assertEqual(page.evaluate("[scrollY, document.activeElement.tagName]"), [700, "BODY"])

    def test_the_place_that_back_to_related_returned_to_is_kept_through_a_refresh_and_a_second_one(self):
        page = self.open()
        near = [{"repository": f"example/n{i}", "github_id": 72 + i} for i in range(10)]
        self.answer["results"] = [{"shared_topics": [TABLE], "profile": profile} for profile in near]
        self.button.press("Enter")
        last = self.panel.get_by_role("button", name="Related", exact=True).nth(9)
        last.focus()
        page.evaluate("scrollTo(0, 700)")
        last.press("Enter")
        expect(self.panel).to_contain_text("No other repository")
        page.go_back()
        for refresh in range(3):
            with self.subTest(refresh=refresh):
                if refresh:
                    page.reload()
                expect(last).to_be_focused()
                self.assertEqual(page.evaluate("scrollY"), 700)

    def test_after_back_to_related_and_a_refresh_forward_names_the_step_it_leads_to(self):
        page = self.open()
        self.button.press("Enter")
        self.panel.get_by_role("button", name="Related", exact=True).nth(1).press("Enter")
        expect(self.panel).to_contain_text("No other repository")
        page.go_back()
        self.panel.get_by_role("listitem").first.get_by_role("button", name="Table Extraction").press("Enter")
        expect(self.panel).to_be_hidden()
        page.go_back()
        expect(self.panel).to_contain_text("new/name")
        page.reload()
        expect(self.panel).to_contain_text("new/name")
        forward = page.get_by_role("button", name="Forward", exact=True)
        expect(forward).to_have_attribute("title", "Forward to Table Extraction")
        forward.press("Enter")
        expect(page.locator("#trail-steps [aria-current]")).to_have_text("Table Extraction")

    def test_after_back_from_related_and_a_refresh_forward_still_leads_to_related(self):
        page = self.open()
        self.button.press("Enter")
        expect(self.panel).to_contain_text("new/name")
        page.go_back()
        expect(self.button).to_be_focused()
        page.reload()
        forward = page.get_by_role("button", name="Forward", exact=True)
        expect(forward).to_have_attribute("title", "Forward to Related to old/name")
        forward.press("Enter")
        expect(self.panel).to_contain_text("new/name")


GRAPHS = "Graph & Network > Knowledge Graphs"
RAG = "RAG Systems > Knowledge Graphs"
LONG = "Frontend Frameworks > Islands, Hydration, Streaming & Server Rendering"


class TopicsOnAResult(TrailPage):
    """A result leads on to the topics its repository is in (#725)."""

    @classmethod
    def prepare(cls, summaries):
        path = summaries / "taxonomy.json"
        taxonomy = read_json(path)
        long = next(group for group in taxonomy["groups"] if group["id"] == "frontend-frameworks/islands-and-hydration")
        long.update(path=LONG, name=LONG.partition(" > ")[2])
        write_json(path, taxonomy)
        path = summaries / "months/2026-11/summaries.json"
        shard = read_json(path)
        shard["summaries"][1]["groups"] = [
            "graph-and-network/knowledge-graphs",
            "rag-systems/knowledge-graphs",
            long["id"],
        ]
        write_json(path, shard)

    def open(self, topics, query="?q=tables&lang=Rust", **options):
        self.asked = []
        given = [{"topic": topic, "url": "https://example.com/"} for topic in topics]

        def answer(route):
            self.asked.append(parse_qs(urlsplit(route.request.url).query))
            results = [{"repository": "example/one"}, {"repository": "example/two", "topics": given}]
            graph = {"nodes": [{"topic": GRAPHS, "count": 1}]}
            route.fulfill(json={"total": 2, "page_size": 20, "results": results, "graph": graph})

        page = self.browser.new_page(**{"viewport": {"width": 1440, "height": 850}, **options})
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.route("**/api/discover*", answer)
        page.goto(f"{self.site}/search/{query}")
        expect(page.locator(".search-name")).to_have_count(2)
        self.tags = page.get_by_role("listitem").get_by_role("group", name="Topics")
        return page

    def test_a_result_gives_at_most_three_topics_by_name_with_the_path_and_two_of_one_name_by_path(self):
        for topics, words in (
            ([TABLE, LAYOUT, CSV, GRAPHS], ["Table Extraction", "Layout Parsing", "CSV & Parquet"]),
            ([GRAPHS, RAG, TABLE], [GRAPHS, RAG, "Table Extraction"]),
        ):
            with self.subTest(topics=topics):
                self.open(topics)
                self.assertEqual(self.tags.count(), 1)
                expect(self.tags.get_by_role("button")).to_have_text(words)
                for button, topic in zip(self.tags.get_by_role("button").all(), topics, strict=False):
                    expect(button).to_have_attribute("title", topic)

    def test_a_results_topic_narrows_or_recentres_as_the_map_does_and_back_returns_the_keyboard_to_it(self):
        for mode, words, topics in (("Narrow", ["tables"], [CSV, TABLE]), ("Re-centre", None, [TABLE])):
            with self.subTest(mode=mode):
                page = self.open([TABLE], "?q=tables&lang=Rust&topic=file-conversion/csv-and-parquet")
                before = page.url
                steps = page.evaluate("history.length")
                page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
                page.get_by_role("button", name=mode, exact=True).press("Enter")
                tag = self.tags.get_by_role("button", name="Table Extraction")
                tag.press("Enter")
                expect(page.locator("#trail-chosen")).to_contain_text(TABLE)
                expect(page.locator(".search-name")).to_have_count(2)
                self.assertEqual(len(self.asked), 2)
                last = self.asked[-1]
                self.assertEqual((last.get("q"), last["topic"], last["lang"]), (words, topics, ["Rust"]))
                self.assertIn("topic=document-ocr%2Ftable-extraction", page.url)
                self.assertEqual(page.evaluate("history.length"), steps + 1)
                page.get_by_role("button", name="Back", exact=True).press("Enter")
                expect(tag).to_be_focused()
                self.assertEqual(page.url, before)

    def test_a_topic_the_search_has_or_the_page_does_not_know_is_words_and_no_button(self):
        self.open([TABLE, "Old > <b>Gone</b>", CSV], "?topic=document-ocr/table-extraction")
        expect(self.tags).to_have_text("Table Extraction<b>Gone</b>CSV & Parquet")
        expect(self.tags.get_by_role("button")).to_have_text(["CSV & Parquet"])

    def test_two_topics_that_are_words_side_by_side_are_parted_by_a_dot(self):
        self.open([TABLE, LAYOUT, CSV], "?topic=document-ocr/table-extraction&topic=document-ocr/layout-parsing")
        marks = self.tags.locator(":scope > *").evaluate_all(
            "all => all.map(e => getComputedStyle(e, '::before').content)"
        )
        self.assertEqual(marks, ["none", '"·"', "none"])

    def test_long_topics_wrap_on_a_phone_in_buttons_32_px_tall_or_more_with_a_visible_ring(self):
        for width, scheme, forced in ((320, "light", "none"), (390, "dark", "none"), (320, "dark", "active")):
            with self.subTest(width=width, scheme=scheme, forced=forced):
                view = {"width": width, "height": 844}
                page = self.open([LONG, GRAPHS, RAG], viewport=view, color_scheme=scheme, forced_colors=forced)
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                buttons = self.tags.get_by_role("button")
                expect(buttons).to_have_count(3)
                for button in buttons.all():
                    page.keyboard.press("Tab")
                    button.focus()
                    box, ring, inside = button.evaluate(
                        "e => [e.getBoundingClientRect().toJSON(), getComputedStyle(e).outlineWidth,"
                        " e.scrollWidth <= e.clientWidth]"
                    )
                    self.assertGreaterEqual(box["height"], 32)
                    self.assertLessEqual(box["right"], width - 16)
                    self.assertEqual((ring, inside), ("2px", True))
