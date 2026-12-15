"""An owner can choose a README card for any repository that has made a board (#333)."""

from helpers import BuildTest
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
            page.get_by_role("button", name="Copy image URL").click()
            self.assertEqual(page.evaluate("window.copied"), url)
            page.get_by_role("button", name="Copy chooser link").click()
            self.assertEqual(page.evaluate("window.copied"), f"https://risingrepos.com/readme-card/?repo={name}")
            expect(page.get_by_text("Chooser link copied.")).to_be_visible()
            expect(
                page.get_by_text(
                    "Use Copy Markdown for a clickable README card, Copy image URL for the image alone, "
                    "or Copy chooser link to share all six options in a GitHub issue."
                )
            ).to_be_visible()
            self.assertFalse(page.evaluate("document.documentElement.scrollWidth > innerWidth"))
            page.close()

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
