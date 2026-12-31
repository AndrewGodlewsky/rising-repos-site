"""The game development preset on Search (#823)."""

import json
from urllib.parse import parse_qs, urlsplit

from helpers import BuildTest, read_json, write_json
from playwright.sync_api import expect

from sitebuild import SEARCH
from sitework.layout import chrome, served


class GameDevelopment(BuildTest):
    def example(self):
        """An engine ranked only on the earlier board. A skill changed its name and ranked twice (#823)."""
        path = self.data / "summaries/months/2026-11/summaries.json"
        data = read_json(path)
        skill, engine, game = data["summaries"]
        skill.update(headline="Agent skills for Unity game development", groups=["ai-coding/coding-agents"])
        engine.update(headline="A tiny runtime", groups=["game-engines/full-engines", "game-engines/game-physics"])
        game.update(headline="A game made with Unity", groups=["open-games/action-and-rpg"])
        write_json(path, data)
        newest = read_json(self.board_file())
        first, second, third, fourth, fifth = newest["rows"]
        second.update(description="Game launcher and player statistics")
        fifth.update(description="A level editor for game development")
        older = read_json(self.board_file("2026-11-08"))
        previous = dict(third, rank=2, full_name="example/previous")
        self.write_board(dict(older, state="rows", rows=[first, previous]))
        self.write_board(dict(newest, rows=[dict(r, rank=i) for i, r in enumerate([second, third, fourth, fifth], 1)]))
        return self.build_pages("--no-share-images")[SEARCH]

    def test_game_development_counts_each_ranked_skill_engine_and_tool_once_and_leaves_out_games_and_launchers(self):
        search = self.example()
        opening = json.loads(
            next(tag.text() for tag in search.all("template") if tag.attrs.get("id") == "opening-rows")
        )
        self.assertEqual(opening["total"], 5)
        self.assertEqual([item["stars"] for item in opening["results"]], [13250, 4207, 3021, 482, 248])
        self.assertEqual(
            opening["children"]["Game Development"],
            [
                ["Game Development > AI Skills for Games", 1],
                ["Game Development > Development Tools", 1],
                ["Game Development > Engines", 1],
            ],
        )
        manifest = read_json(self.out / "catalogue/index.json")
        lines = (self.out / manifest["parts"][0].lstrip("/")).read_text(encoding="utf-8").splitlines()
        topics = {}
        for line in lines[2:]:
            row = dict(zip(lines[1].split("\t"), line.split("\t"), strict=True))
            topics[row["full_name"]] = json.loads(row["topics"])
        self.assertEqual(
            {name: path for name, paths in topics.items() for path in paths if path.startswith("Game Development > ")},
            {
                "octocat/Spoon-Knife": "Game Development > AI Skills for Games",
                "rising-repos-example/markup-in-description": "Game Development > Engines",
                "octocat/Hello-World": "Game Development > Development Tools",
            },
        )
        self.assertIn("Game Engines > Game Physics", topics["rising-repos-example/markup-in-description"])
        self.assertEqual(
            [a.text() for a in search.all("a") if a.attrs["href"].startswith("/search/?topic=")],
            ["Game development 3", "AI skills 1", "Engines 1", "Tools 1"],
        )

    def test_the_game_development_preset_opens_filtered_results_and_its_shared_address_reopens_them(self):
        search = self.example()
        self.assertIn("/search/?topic=game-development", [a.attrs["href"] for a in search.all("a")])
        requests = []

        def answer(route):
            requests.append(parse_qs(urlsplit(route.request.url).query))
            repo = {"repository": "octocat/Spoon-Knife", "language": "Rust", "stars": 12345}
            route.fulfill(json={"page_size": 20, "total": 1, "results": [repo]})

        with served(self.out) as site, chrome() as browser:
            for width, theme in ((390, "dark"), (1440, "light")):
                with self.subTest(width=width):
                    requests.clear()
                    page = browser.new_page(viewport={"width": width, "height": 844}, color_scheme=theme)
                    page.route("**/api/discover*", answer)
                    page.goto(site + "/search/")
                    expect(page.locator("#archive-results .search-item")).to_have_count(5)
                    self.assertEqual(requests, [])
                    page.get_by_role("button", name="Topic Explorer", exact=True).press("Enter")
                    expect(page.locator("#trail-field")).to_be_visible()
                    self.assertLess(
                        page.locator("#trail-field").bounding_box()["y"],
                        page.locator("#archive-results").bounding_box()["y"],
                    )
                    page.locator("#find-topic").press("Enter")
                    page.locator("#topic-words").fill("AI Skills for Games")
                    expect(page.locator("#topic-list button")).to_have_count(1)
                    page.keyboard.press("Escape")
                    expect(page.locator("#topic-dialog")).to_be_hidden()
                    page.locator("#show-results").press("Enter")
                    expect(page.locator("#trail-field")).to_be_hidden()
                    page.locator("#archive-lang").select_option("Rust")
                    link = page.locator('a[href="/search/?topic=game-development"]')
                    expect(link).to_be_visible()
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    link.focus()
                    link.press("Enter")
                    for visit in range(2):
                        if visit:
                            page.reload()
                        expect(page.locator(".search-name")).to_have_text("octocat/Spoon-Knife")
                        self.assertEqual(requests[-1]["topic"], ["Game Development"])
                        self.assertEqual(requests[-1]["scope"], ["rising"])
                        self.assertEqual(requests[-1]["lang"], ["Rust"])
                        self.assertEqual(parse_qs(urlsplit(page.url).query)["topic"], ["game-development"])
                    page.locator("#trail-back").click()
                    expect(link).to_be_focused()
                    expect(page.locator("#archive-lang")).to_have_value("")
                    page.locator("#archive-lang").select_option("Rust")
                    page.get_by_role("link", name="AI skills 1").click()
                    expect(page.locator(".search-name")).to_be_visible()
                    self.assertEqual(requests[-1]["topic"], ["Game Development > AI Skills for Games"])
                    page.locator("#trail-toggle").click()
                    expect(page.locator("#archive-lang")).to_have_value("Rust")
                    page.locator("#filters-toggle").click()
                    expect(page.locator("#trail-field")).to_be_hidden()
                    expect(page.locator("#archive-since")).to_be_visible()
                    page.keyboard.press("Escape")
                    expect(page.locator("#archive-since")).to_be_hidden()
                    page.locator("#search-clear").click()
                    expect(page.locator("#archive-results .search-item")).to_have_count(5)
                    page.close()
