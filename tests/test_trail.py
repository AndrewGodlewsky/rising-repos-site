"""The map beside Search counts repositories across board days and follows one choice at a time (#600)."""

from urllib.parse import parse_qs, urlsplit

from helpers import BuildTest, read_json, write_json
from playwright.sync_api import expect

from sitebuild import FOR_AGENTS, SEARCH
from sitework.layout import chrome, served


class StartingSubjects(BuildTest):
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
        self.assertNotIn(shard["summaries"][0]["what_it_is"], search.html)

    def test_both_agent_guides_explain_connected_topics_and_repeated_topic_choices(self):
        guide = self.build_pages("--no-share-images")[FOR_AGENTS].one("article").text()
        for text in (guide, (self.out / "llms.txt").read_text(encoding="utf-8")):
            self.assertIn("graph=topics", text)
            self.assertIn("Repeat topic=", text)
            self.assertIn("six", text)


class TheTopicMap(BuildTest):
    @classmethod
    def setUpClass(cls):
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        shared.build_pages("--no-share-images")
        cls.site = cls.enterClassContext(served(shared.out))
        cls.browser = cls.enterClassContext(chrome())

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
                    ],
                }
            route.fulfill(json=payload)

        page = self.browser.new_page(
            viewport={"width": width, "height": 850}, color_scheme=scheme, forced_colors=forced, reduced_motion="reduce"
        )
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.route("**/api/discover*", answer)
        page.goto(f"{self.site}/search/")
        return page

    def narrow(self, page):
        page.locator("#archive-q").fill("git")
        page.locator("#archive-lang").select_option("Rust")
        page.locator("#archive-since").select_option("7")
        page.get_by_role("button", name="Git Tools 1", exact=True).press("Enter")
        expect(page.locator(".search-name")).to_have_text("example/Tools")
        page.get_by_role("button", name="Narrow", exact=True).press("Enter")
        page.get_by_role("button", name="Git Hooks 1", exact=True).press("Enter")
        expect(page.locator(".search-name")).to_have_text("example/Hooks")

    def test_narrow_keeps_the_words_and_filters_and_asks_once_per_choice_for_matches_and_counts(self):
        page = self.open()
        self.assertEqual(self.asked, [])
        self.narrow(page)
        common = {"q": ["git"], "lang": ["Rust"], "since": ["7"], "format": ["json"], "graph": ["topics"]}
        self.assertEqual(
            self.asked,
            [{**common, "topic": ["Git Tools"]}, {**common, "topic": ["Git Tools", "Git Tools > Git Hooks"]}],
        )
        expect(page.locator(".trail-centre")).to_contain_text("Git Hooks")
        expect(page.get_by_role("button", name="Coding Tutorials 1", exact=True)).to_be_visible()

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
        expect(page.get_by_text("No connected topics", exact=False)).to_be_visible()

    def test_the_map_sits_beside_or_above_results_with_the_same_counts_and_visible_keyboard_focus(self):
        for width, scheme, forced in ((1440, "light", "none"), (390, "dark", "none"), (390, "dark", "active")):
            with self.subTest(width=width, scheme=scheme, forced=forced):
                page = self.open(width, scheme, forced)
                chart = page.get_by_role("region", name="Topic map")
                results = page.get_by_role("region", name="Results")
                self.assertEqual(chart.count(), 1)
                left, right = chart.bounding_box(), results.bounding_box()
                if width == 1440:
                    self.assertLessEqual(left["x"] + left["width"], right["x"])
                else:
                    self.assertLessEqual(left["y"] + left["height"], right["y"])
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                choice = chart.get_by_role("button", name="Git Tools 1", exact=True)
                page.keyboard.press("Tab")
                choice.focus()
                self.assertEqual(choice.evaluate("e => getComputedStyle(e).outlineWidth"), "2px")
                self.assertEqual(choice.evaluate("e => getComputedStyle(e).transitionDuration"), "0s")
                chart.get_by_role("button", name="List", exact=True).press("Enter")
                expect(choice).to_be_visible()
