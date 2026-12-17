"""An owner can choose a README card for any repository that has made a board (#333)."""

from helpers import BuildTest, read_json
from playwright.sync_api import expect

from sitework.layout import chrome, published, served

IMAGE = '<svg xmlns="http://www.w3.org/2000/svg" width="272" height="96"><title>Best rank #142</title></svg>'


class TheReadmeCard(BuildTest):
    def test_the_opened_row_leads_to_all_six_choices_and_the_markdown_links_to_its_board_day(self):
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.set_default_timeout(5000)
            page.clock.set_fixed_time(published(self.out))
            asked = []

            def answer(route):
                asked.append(route.request.url)
                route.fulfill(content_type="image/svg+xml", body=IMAGE)

            page.route("**/api/**", answer)
            page.add_init_script(
                "Object.defineProperty(navigator, 'clipboard', "
                "{value: {writeText: async value => window.copied = value}})"
            )
            name = "octocat/Hello-World"
            page.goto(f"{site}/?open={name}")
            expect(page.locator(".readme-preview img")).to_be_visible()
            self.assertEqual(asked, [f"{site}/api/badge/{name}?style=summit&rank=show"])
            asked.clear()
            page.get_by_role("link", name="Get README card").click()
            expect(page.get_by_label("GitHub repository")).to_have_value(name)
            self.assertEqual(asked, [])
            page.get_by_role("button", name="Preview cards").click()
            for rank in ("show", "hide"):
                if rank == "hide":
                    page.get_by_label("Hide rank").check()
                for style in ("Summit", "Switchback", "Plain"):
                    page.get_by_label(style, exact=True).check()
                    path = f"/api/badge/{name}?style={style.lower()}&rank={rank}"
                    url = "https://risingrepos.com" + path
                    page.get_by_role("button", name="Copy Markdown").click()
                    self.assertIn(site + path, asked)
                    self.assertEqual(
                        page.evaluate("window.copied"),
                        f"[![Ranked on Rising Repos]({url})](https://risingrepos.com/api/go/{name})",
                    )
            page.get_by_role("button", name="Copy Image URL").click()
            self.assertEqual(page.evaluate("window.copied"), url)
            page.get_by_role("button", name="Copy Chooser Link").click()
            self.assertEqual(page.evaluate("window.copied"), f"https://risingrepos.com/readme-card/?repo={name}")
            expect(page.get_by_text("Chooser link copied.")).to_be_visible()
            for width in (390, 1440):
                page.set_viewport_size({"width": width, "height": 844})
                bottom = None
                for label, description in (
                    ("Copy Markdown", "Add a clickable card to your README."),
                    ("Copy Image URL", "Embed just the card image on a website."),
                    ("Copy Chooser Link", "Share all six options in a GitHub issue."),
                ):
                    button = page.get_by_role("button", name=label)
                    box = button.bounding_box()
                    if bottom is not None:
                        self.assertGreater(box["y"], bottom, label)
                    bottom = box["y"] + box["height"]
                    expect(button).to_have_accessible_description(description)
                    hint = page.get_by_text(description, exact=True).bounding_box()
                    if width == 390:
                        self.assertGreaterEqual(hint["y"], bottom)
                        bottom = hint["y"] + hint["height"]
                    else:
                        self.assertGreater(hint["x"], box["x"] + box["width"])
                        self.assertLessEqual(box["y"], hint["y"])
                        self.assertLess(hint["y"], bottom)
                self.assertFalse(page.evaluate("document.documentElement.scrollWidth > innerWidth"))
            page.close()

    def test_an_open_row_previews_and_copies_each_design_with_and_without_its_best_rank(self):
        """No badge loads on a closed board. Only the design on show is copied (#536)."""
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 920}, color_scheme="dark")
            page.set_default_timeout(4000)
            page.clock.set_fixed_time(published(self.out))
            asked = []

            def answer(route):
                asked.append(route.request.url)
                route.fulfill(content_type="image/svg+xml", body=IMAGE)

            page.route("**/api/badge/**", answer)
            page.add_init_script(
                "Object.defineProperty(navigator, 'clipboard', "
                "{value: {writeText: async value => window.copied = value}})"
            )
            page.goto(site)
            self.assertEqual(asked, [])
            row = page.locator("table.chart > tbody > tr").first
            row.locator("summary").press("Enter")
            box = row.locator(".readme-preview")
            expect(box.locator("img")).to_be_visible()
            self.assertTrue(
                box.evaluate(
                    "b => b.getBoundingClientRect().bottom <= b.parentNode.lastChild.getBoundingClientRect().top"
                )
            )
            name = read_json(self.board_file())["rows"][0]["full_name"]
            for rank in ("show", "hide"):
                if rank == "hide":
                    page.set_viewport_size({"width": 320, "height": 800})
                    box.get_by_label("Show rank").uncheck()
                for index, style in enumerate(("summit", "switchback", "plain")):
                    if index:
                        box.get_by_label("Next design").press("Enter")
                    copy = box.get_by_role("button", name="Copy Markdown")
                    expect(copy).to_be_enabled()
                    path = f"/api/badge/{name}?style={style}&rank={rank}"
                    self.assertEqual(asked[-1], site + path)
                    copy.click()
                    self.assertEqual(
                        page.evaluate("window.copied"),
                        f"[![Ranked on Rising Repos](https://risingrepos.com{path})](https://risingrepos.com/api/go/{name})",
                    )
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                if rank == "show":
                    box.get_by_label("Next design").click()
                    expect(box.get_by_text("Summit 1 / 3")).to_be_visible()
            box.get_by_label("Previous design").click()
            expect(box.get_by_text("Switchback 2 / 3")).to_be_visible()
            self.assertIn("rank=hide", asked[-1])

    def test_an_earlier_name_uses_the_latest_name_and_keeps_the_chooser_if_a_preview_or_copy_fails(self):
        """The badge service knows the repository by its newest name, even from an old board (#536)."""
        old = read_json(self.board_file("2026-11-08"))
        row = read_json(self.board_file())["rows"][0]
        self.write_board({**old, "state": "rows", "rows": [{**row, "full_name": "old/name"}]})
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.set_default_timeout(4000)
            page.clock.set_fixed_time(published(self.out))
            page.add_init_script("Object.defineProperty(navigator, 'clipboard', {value: undefined})")
            page.route("**/api/badge/**", lambda route: route.fulfill(content_type="image/svg+xml", body=IMAGE))
            page.goto(f"{site}/days/2026-11-08/?open=old/name")
            box = page.locator(".readme-preview")
            copy = box.get_by_role("button", name="Copy Markdown")
            copy.click()
            name = row["full_name"]
            self.assertIn(f"/api/badge/{name}?style=summit&rank=show", box.locator("textarea").input_value())
            page.route("**/api/badge/**", lambda route: route.fulfill(status=404, body="gone"))
            box.get_by_label("Next design").click()
            expect(copy).to_be_hidden()
            expect(box.locator("textarea")).to_be_hidden()
            expect(box.get_by_text("Preview unavailable")).to_be_visible()
            expect(box.locator(".readme-link")).to_have_attribute("href", f"/readme-card/?repo={name}")
            page.route("**/api/badge/**", lambda route: route.fulfill(content_type="image/svg+xml", body=IMAGE))
            box.get_by_role("button", name="Retry preview").click()
            expect(copy).to_be_visible()

    def test_invalid_names_and_missing_repositories_do_not_offer_a_broken_embed(self):
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            page = browser.new_page()
            page.set_default_timeout(5000)
            asked = []

            def missing(route):
                asked.append(route.request.url)
                route.fulfill(status=404, body="Not found")

            page.route("**/api/**", missing)
            page.goto(f"{site}/readme-card/?repo=../escape")
            repo = page.get_by_label("GitHub repository")
            expect(repo).to_have_value("")
            repo.fill("owner/..")
            page.get_by_role("button", name="Preview cards").click()
            self.assertEqual(asked, [])
            repo.fill("https://github.com/octocat/not-listed")
            page.get_by_role("button", name="Preview cards").click()
            expect(page.get_by_role("status")).to_contain_text("No board")
            self.assertTrue(asked)
            expect(page.get_by_role("button", name="Copy Markdown")).to_be_hidden()
            page.close()
