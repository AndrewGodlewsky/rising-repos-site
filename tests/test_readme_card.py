"""An owner can choose a README card for any repository that has made a board (#333)."""

import re
from urllib.parse import quote

from helpers import BuildTest, read_json
from playwright.sync_api import expect

from sitework.layout import chrome, published, served

TITLE = "Best rank #142 on Rising Repos, 5 Sep 2026"
"""A card's title as the service writes it, which the line above the chooser's cards says."""

IMAGE = f'<svg xmlns="http://www.w3.org/2000/svg" width="272" height="96"><title>{TITLE}</title></svg>'
DARK_IMAGE = IMAGE.replace("<title>", '<rect width="272" height="96" fill="#0d1b2a"/><title>')
"""What the tests answer `&theme=dark` with: a card a test can tell from the light one, with the same title."""

LIVE = "https://risingrepos.com"


def snippet(name: str, style: str, rank: str) -> str:
    """The Markdown an owner copies, in the form GitHub documents for an image that follows its reader's theme: the
    dark card for a dark theme, the light card as the image every other reader sees, and one link round both (#502)."""
    light = f"{LIVE}/api/badge/{name}?style={style}&rank={rank}"
    return (
        f'<a href="{LIVE}/api/go/{name}"><picture>'
        f'<source media="(prefers-color-scheme: dark)" srcset="{light}&theme=dark">'
        f'<img alt="Ranked on Rising Repos" src="{light}"></picture></a>'
    )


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
            expect(page.get_by_role("button", name="Copy Markdown")).to_be_visible()
            self.assertEqual(len(asked), 3)
            for rank in ("show", "hide"):
                if rank == "hide":
                    page.get_by_label("Hide rank").check()
                for style in ("Summit", "Switchback", "Plain"):
                    page.get_by_label(style, exact=True).check()
                    path = f"/api/badge/{name}?style={style.lower()}&rank={rank}"
                    url = "https://risingrepos.com" + path
                    page.get_by_role("button", name="Copy Markdown").click()
                    self.assertIn(site + path, asked)
                    self.assertEqual(page.evaluate("window.copied"), snippet(name, style.lower(), rank))
            page.get_by_role("button", name="Copy Image URL").click()
            self.assertEqual(page.evaluate("window.copied"), url)
            page.get_by_role("button", name="Copy Chooser Link").click()
            self.assertEqual(
                page.evaluate("window.copied"),
                f"https://risingrepos.com/readme-card/?repo={name}&style=plain&rank=hide",
            )
            expect(page.get_by_text("Chooser link copied.")).to_be_visible()
            for width in (390, 1440):
                page.set_viewport_size({"width": width, "height": 844})
                bottom = None
                for label, description in (
                    ("Copy Markdown", "Add a clickable card to your README."),
                    ("Copy Image URL", "Embed just the card image on a website."),
                    ("Copy Chooser Link", "Share a link that opens with these cards drawn."),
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
                    self.assertEqual(page.evaluate("window.copied"), snippet(name, style, rank))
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
            expect(box.locator(".readme-link")).to_have_attribute("href", f"/readme-card/?repo={name}&style=switchback")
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


NAME = "octocat/Hello-World"
"""A repository the example's newest board lists, so that the service the tests stand in for has its cards."""

UNLISTED = "octocat/not-listed"
"""A repository's name that no board lists, which the service answers with 404."""

SELECTED = """() => {
  const field = document.activeElement;
  return field.value.slice(field.selectionStart, field.selectionEnd);
}"""
"""What is selected in the field the keyboard is in, which the browser's own Copy would take."""


def drawn(address: str) -> str:
    """The card the service draws for `address`: the dark one for the exact words `theme=dark` (#502)."""
    return DARK_IMAGE if "theme=dark" in address.partition("?")[2].split("&") else IMAGE


def addresses(rank: str, theme: str) -> list[str]:
    """The address of each design's card, as the service reads it."""
    ending = "&theme=dark" if theme == "dark" else ""
    return [f"/api/badge/{NAME}?style={style}&rank={rank}{ending}" for style in ("summit", "switchback", "plain")]


FIRST_LINE = "Any repository that has appeared on a board can show its rank."


class ChooserTest(BuildTest):
    """The built chooser, open in a browser, with the tests standing in for the service that draws the cards."""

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

    def open(self, address: str, width: int = 1440, scheme: str = "light", hold: bool = False):
        """The page at `address`, on a screen `width` pixels wide in the theme `scheme`, with each request for a
        card answered, 404 for `UNLISTED`, and noted, with what the page throws or writes to the console as an
        error, and with a clipboard that keeps what is copied. With `hold`, each request waits in `page.held` for
        the test to answer it."""
        page = self.browser.new_page(viewport={"width": width, "height": 900}, color_scheme=scheme)
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        page.asked = []
        page.held = []
        page.errors = []
        page.on("pageerror", lambda error: page.errors.append(str(error)))
        page.on(
            "console",
            lambda message: (
                page.errors.append(message.text)
                if message.type == "error" and not message.text.startswith("Failed to load resource")
                else None
            ),
        )

        def answer(route):
            page.asked.append(route.request.url.removeprefix(self.site))
            if hold:
                page.held.append(route)
            elif UNLISTED in route.request.url:
                route.fulfill(status=404, body="Not found")
            else:
                route.fulfill(content_type="image/svg+xml", body=drawn(route.request.url))

        page.route("**/api/**", answer)
        page.add_init_script(
            "Object.defineProperty(navigator, 'clipboard', {value: {writeText: async value => window.copied = value}})"
        )
        page.goto(self.site + address)
        return page


class ArrivingByALink(ChooserTest):
    """A link to the chooser that names a repository, from an opened row or shared in an issue, opens with its cards
    drawn, and one that names none requests nothing, as the owner had it on #500."""

    def assertDrawn(self, page, rank: str, theme: str = "light", style: str = "summit"):
        """The three cards are drawn and the Markdown is the design `style`'s, each with `rank`, from one request each,
        for its card of `theme`."""
        choices = page.locator("#choices")
        expect(choices).to_be_visible()
        for img in choices.locator("img").all():
            expect(img).to_have_attribute("src", re.compile(r"^data:image/svg\+xml"))
        self.assertEqual(page.asked, addresses(rank, theme))
        self.assertEqual(
            page.get_by_label("Paste this Markdown into your README").input_value(),
            snippet(NAME, style, rank),
        )

    def test_a_link_naming_a_listed_repository_opens_with_its_three_cards_and_markdown_drawn(self):
        for width in (390, 1440):
            for scheme in ("light", "dark"):
                with self.subTest(width=width, scheme=scheme):
                    page = self.open(f"/readme-card/?repo={NAME}", width, scheme)
                    self.assertDrawn(page, "show", scheme)
                    expect(page.get_by_label("Show best rank")).to_be_checked()
                    expect(page.locator("#card-status")).to_have_text(f"Cards for {NAME}. {TITLE}")
                    self.assertTrue(page.locator("#choices img").first.evaluate("i => i.checkVisibility()"))

    def test_a_link_with_rank_hide_opens_with_hide_rank_chosen_and_each_card_drawn_without_it(self):
        page = self.open(f"/readme-card/?repo={NAME}&rank=hide")
        self.assertDrawn(page, "hide")
        expect(page.get_by_label("Hide rank")).to_be_checked()

    def test_coming_back_to_the_chooser_the_rank_chosen_the_cards_and_the_markdown_agree(self):
        """A browser that comes back restores a form's choices after the page has asked for its cards (#736)."""
        for address, pressed in (
            (f"/readme-card/?repo={NAME}", "Hide rank"),
            (f"/readme-card/?repo={NAME}&rank=hide", "Show best rank"),
        ):
            with self.subTest(address=address, pressed=pressed):
                page = self.open(address)
                expect(page.locator("#card-status")).to_contain_text(TITLE)
                page.get_by_label(pressed).check()
                expect(page.locator("#card-status")).to_contain_text(TITLE)
                page.goto(f"{self.site}/404.html")
                page.asked.clear()
                page.go_back()
                expect(page.locator("#card-status")).to_contain_text(TITLE)
                self.assertDrawn(page, page.locator("[name=rank]:checked").get_attribute("value"))

    def test_the_chooser_link_copied_carries_hide_rank_only_when_it_is_chosen(self):
        page = self.open(f"/readme-card/?repo={NAME}&rank=hide")
        self.assertDrawn(page, "hide")
        copy = page.get_by_role("button", name="Copy Chooser Link")
        copy.click()
        expect(page.get_by_text("Chooser link copied.")).to_be_visible()
        self.assertEqual(page.evaluate("window.copied"), f"{LIVE}/readme-card/?repo={NAME}&style=summit&rank=hide")
        page.get_by_label("Show best rank").check()
        expect(page.locator("#choices")).to_be_visible()
        copy.click()
        self.assertEqual(page.evaluate("window.copied"), f"{LIVE}/readme-card/?repo={NAME}&style=summit")

    def test_the_chooser_link_copied_opens_with_the_design_and_the_rank_chosen_and_their_markdown(self):
        """A maintainer who shares a design, as #773 has it, shares that one."""
        for style in ("Summit", "Switchback", "Plain"):
            for choice, rank in (("Show best rank", "show"), ("Hide rank", "hide")):
                with self.subTest(style=style, rank=rank):
                    page = self.open(f"/readme-card/?repo={NAME}")
                    page.get_by_label(choice).check()
                    page.get_by_label(style, exact=True).check()
                    page.get_by_role("button", name="Copy Chooser Link").click()
                    expect(page.get_by_text("Chooser link copied.")).to_be_visible()
                    opened = self.open(page.evaluate("window.copied").removeprefix(LIVE))
                    self.assertDrawn(opened, rank, style=style.lower())
                    expect(opened.get_by_label(style, exact=True)).to_be_checked()
                    expect(opened.get_by_label(choice)).to_be_checked()

    def test_a_link_whose_style_is_no_design_opens_with_summit_chosen(self):
        """The address only chooses among the designs the page holds (P22, #773)."""
        for style in ("", "Plain", "gold", "toString", '"><b>plain'):
            with self.subTest(style=style):
                page = self.open(f"/readme-card/?repo={NAME}&style={quote(style)}")
                self.assertDrawn(page, "show")
                expect(page.get_by_label("Summit", exact=True)).to_be_checked()

    def test_coming_back_from_a_page_left_before_a_new_ranks_cards_came_the_rank_and_the_cards_agree(self):
        """The address still has the earlier rank then, and the browser would restore the new one (#736, #774)."""
        page = self.open(f"/readme-card/?repo={NAME}")
        expect(page.locator("#card-status")).to_contain_text(TITLE)
        waiting = []
        page.route(re.compile("rank=hide"), lambda route: waiting.append(route))
        page.get_by_label("Hide rank").check()
        expect(page.locator("#card-status")).to_contain_text("Loading")
        page.goto(f"{self.site}/404.html")
        for route in waiting:
            route.abort()
        page.unroute(re.compile("rank=hide"))
        page.asked.clear()
        page.go_back()
        expect(page.locator("#card-status")).to_contain_text(TITLE)
        self.assertDrawn(page, page.locator("[name=rank]:checked").get_attribute("value"))

    def test_coming_back_to_the_chooser_the_design_chosen_and_the_markdown_agree(self):
        """A browser that comes back can restore a design other than the address's (#736, #773)."""
        page = self.open(f"/readme-card/?repo={NAME}&style=plain")
        expect(page.locator("#card-status")).to_contain_text(TITLE)
        page.get_by_label("Switchback").check()
        page.goto(f"{self.site}/404.html")
        page.asked.clear()
        page.go_back()
        expect(page.locator("#card-status")).to_contain_text(TITLE)
        self.assertDrawn(page, "show", style=page.locator("[name=design]:checked").get_attribute("value"))

    def refuse(self, page):
        """Have the clipboard refuse what it is given from here on, as a browser does without the reader's leave."""
        page.evaluate("() => { navigator.clipboard.writeText = async () => { throw new Error('refused') } }")

    def test_a_copy_refused_in_an_opened_row_after_one_that_worked_selects_the_markdown_and_says_to_copy_it(self):
        page = self.open(f"/?open={NAME}")
        box = page.locator(".readme-preview")
        copy = box.get_by_role("button", name="Copy Markdown")
        copy.click()
        expect(box.locator(".readme-status")).to_have_text("Markdown copied.")
        self.refuse(page)
        copy.click()
        expect(box.locator(".readme-status")).to_have_text("Copy the selected Markdown below.")
        field = box.get_by_label("README Markdown")
        expect(field).to_be_visible()
        expect(field).to_be_focused()
        self.assertEqual(page.evaluate(SELECTED), page.evaluate("window.copied"))

    def test_a_copy_refused_on_the_card_builder_after_one_that_worked_selects_its_text_and_says_to_copy_it(self):
        page = self.open(f"/readme-card/?repo={NAME}")
        self.assertDrawn(page, "show")
        for button, said, label in (
            ("Copy Markdown", "Markdown copied.", "Paste this Markdown into your README"),
            ("Copy Image URL", "Image URL copied.", "Link to copy"),
            ("Copy Chooser Link", "Chooser link copied.", "Link to copy"),
        ):
            with self.subTest(button=button):
                page.evaluate("() => { navigator.clipboard.writeText = async value => { window.copied = value } }")
                copy = page.get_by_role("button", name=button)
                copy.click()
                expect(page.locator("#copy-status")).to_have_text(said)
                self.refuse(page)
                copy.click()
                expect(page.locator("#copy-status")).to_have_text(
                    "Copy the selected text using your browser's Copy command."
                )
                field = page.get_by_label(label)
                expect(field).to_be_visible()
                expect(field).to_be_focused()
                self.assertEqual(page.evaluate(SELECTED), page.evaluate("window.copied"))

    def test_a_copy_that_works_moves_nothing_on_the_page(self):
        """The room for the words is kept before they come, as #718 asks, at each width that lays them out anew."""
        places = """() => [...document.querySelectorAll('main *')].filter(e => !e.closest('[role=status], [aria-live]'))
          .map(e => e.getBoundingClientRect()).map(r => [r.x + scrollX, r.y + scrollY, r.width, r.height])"""
        for address, buttons in (
            (f"/?open={NAME}", ("Copy Markdown",)),
            (f"/readme-card/?repo={NAME}", ("Copy Markdown", "Copy Image URL", "Copy Chooser Link")),
        ):
            for width in (320, 390, 768, 1440):
                page = self.open(address, width)
                for name in buttons:
                    with self.subTest(address=address, width=width, button=name):
                        # Each button is tried from the page as it arrives, before any words have come.
                        page.reload()
                        copy = page.get_by_role("button", name=name)
                        copy.scroll_into_view_if_needed()
                        expect(page.locator(".readme-preview img, #choices img").first).to_be_visible()
                        before = page.evaluate(places)
                        copy.click()
                        expect(
                            page.get_by_text(re.compile(r"^(Markdown|Image URL|Chooser link) copied\.$"))
                        ).to_be_visible()
                        self.assertEqual(page.evaluate(places), before)

    def test_on_a_wide_card_builder_the_words_stand_on_the_pressed_buttons_own_line(self):
        for width in (768, 1440):
            page = self.open(f"/readme-card/?repo={NAME}", width)
            for name in ("Copy Chooser Link", "Copy Markdown", "Copy Image URL"):
                with self.subTest(width=width, button=name):
                    copy = page.get_by_role("button", name=name)
                    copy.click()
                    words = page.get_by_text(name.removeprefix("Copy ").capitalize().replace("url", "URL") + " copied.")
                    expect(words).to_be_visible()
                    button, said = copy.bounding_box(), words.bounding_box()
                    self.assertGreater(said["x"], button["x"] + button["width"])
                    self.assertGreaterEqual(said["y"], button["y"])
                    self.assertLessEqual(said["y"] + said["height"], button["y"] + button["height"])

    def test_an_opened_rows_full_chooser_link_keeps_hide_rank_and_opens_with_the_cards_drawn(self):
        page = self.open(f"/?open={NAME}")
        box = page.locator(".readme-preview")
        card = box.locator("img")
        expect(card).to_be_visible()
        link = box.get_by_role("link", name="Full chooser")
        expect(link).to_have_attribute("href", f"/readme-card/?repo={NAME}&style=summit")
        # Each change of the box hides the preview's card and asks for the new one, and the request reaches the
        # route only some time after the click returns. The card is drawn again only from the answer to the newest
        # request, which the route notes before it answers, so a drawn card means every request so far is noted.
        # Clearing the notes before then let the preview's late request be counted with the chooser's (#628).
        box.get_by_label("Show rank").uncheck()
        expect(link).to_have_attribute("href", f"/readme-card/?repo={NAME}&style=summit&rank=hide")
        expect(card).to_be_visible()
        box.get_by_label("Show rank").check()
        expect(link).to_have_attribute("href", f"/readme-card/?repo={NAME}&style=summit")
        expect(card).to_be_visible()
        box.get_by_label("Show rank").uncheck()
        expect(card).to_be_visible()
        self.assertEqual(page.asked[-1], f"/api/badge/{NAME}?style=summit&rank=hide")
        page.asked.clear()
        link.click()
        expect(page.get_by_label("GitHub repository")).to_have_value(NAME)
        self.assertDrawn(page, "hide")
        expect(page.get_by_label("Hide rank")).to_be_checked()

    def test_an_opened_rows_full_chooser_link_opens_with_the_design_the_row_shows(self):
        page = self.open(f"/?open={NAME}")
        box = page.locator(".readme-preview")
        card = box.locator("img")
        for style in ("Switchback", "Plain"):
            with self.subTest(style=style):
                expect(card).to_be_visible()
                box.get_by_label("Next design").click()
                expect(box.get_by_text(re.compile(f"^{style} "))).to_be_visible()
                opened = self.open(box.get_by_role("link", name="Full chooser").get_attribute("href"))
                self.assertDrawn(opened, "show", style=style.lower())
                expect(opened.get_by_label(style, exact=True)).to_be_checked()

    def test_a_link_naming_a_repository_no_board_lists_says_so_on_arrival(self):
        page = self.open(f"/readme-card/?repo={UNLISTED}")
        expect(page.locator("#card-status")).to_have_text(
            "No board lists that repository. Check its current GitHub name."
        )
        self.assertEqual(len(page.asked), 3)
        expect(page.locator("#choices")).to_be_hidden()
        expect(page.get_by_role("button", name="Copy Markdown")).to_be_hidden()

    def test_a_link_naming_a_repository_no_board_lists_offers_no_markdown_before_its_reply_comes(self):
        """The panel keeps the cards' room while the replies are on their way, and offers nothing in it (#500)."""
        page = self.open(f"/readme-card/?repo={UNLISTED}", hold=True)
        status = page.locator("#card-status")
        expect(status).to_have_text(f"Loading cards for {UNLISTED}…")
        expect(page.locator("#choices")).to_be_visible()
        page.locator("input[name=design][value=plain]").click(force=True)
        for kind in ("markdown", "image", "chooser"):
            page.locator(f"[data-copy={kind}]").click(force=True)
        self.assertEqual(page.get_by_label("Paste this Markdown into your README").input_value(), "")
        self.assertIsNone(page.evaluate("window.copied"))
        for route in page.held:
            route.fulfill(status=404, body="Not found")
        expect(status).to_have_text("No board lists that repository. Check its current GitHub name.")
        expect(page.locator("#choices")).to_be_hidden()
        self.assertIsNone(page.evaluate("window.copied"))

    def test_a_link_whose_repo_is_not_a_name_requests_nothing_and_asks_for_one(self):
        for value in ("../escape", "owner/..", "https://example.com/owner/name"):
            with self.subTest(value=value):
                page = self.open(f"/readme-card/?repo={value}")
                expect(page.locator("#card-status")).to_have_text(
                    "Enter owner/repository or the repository's full https://github.com/ address."
                )
                expect(page.get_by_label("GitHub repository")).to_have_value("")
                self.assertEqual(page.asked, [])

    def test_a_visit_naming_no_repository_requests_nothing_and_keeps_its_first_line(self):
        for address in ("/readme-card/", "/readme-card/?repo=", "/readme-card/?rank=hide"):
            with self.subTest(address=address):
                page = self.open(address)
                expect(page.get_by_label("GitHub repository")).to_have_value("")
                page.wait_for_load_state("networkidle")
                expect(page.locator("#card-status")).to_have_text(FIRST_LINE)
                expect(page.locator("#choices")).to_be_hidden()
                self.assertEqual(page.asked, [])

    def test_typing_a_name_takes_the_cards_away_until_preview_cards_is_pressed(self):
        page = self.open(f"/readme-card/?repo={NAME}")
        repo = page.get_by_label("GitHub repository")
        expect(repo).to_have_value(NAME)
        page.get_by_role("button", name="Preview cards").click()
        expect(page.locator("#choices")).to_be_visible()
        page.wait_for_load_state("networkidle")
        page.asked.clear()
        repo.press("End")
        repo.press_sequentially("x")
        expect(page.locator("#choices")).to_be_hidden()
        expect(page.locator("#card-status")).to_have_text(FIRST_LINE)
        page.wait_for_load_state("networkidle")
        self.assertEqual(page.asked, [])
        page.get_by_role("button", name="Preview cards").click()
        expect(page.locator("#choices")).to_be_visible()
        self.assertEqual(len(page.asked), 3)
        self.assertTrue(all(f"/api/badge/{NAME}x?" in asked for asked in page.asked))

    def test_no_arrival_at_the_chooser_throws_or_writes_an_error_to_the_console(self):
        for address in (
            f"/readme-card/?repo={NAME}",
            f"/readme-card/?repo={NAME}&rank=hide",
            f"/readme-card/?repo={UNLISTED}",
            "/readme-card/?repo=../escape",
            "/readme-card/",
        ):
            with self.subTest(address=address):
                page = self.open(address)
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(200)
                self.assertEqual(page.errors, [])


class NamingARepository(ChooserTest):
    """A repository is known by the address a reader copied, from the browser's bar, from GitHub's Clone button, or
    from one of the repository's own pages (#776)."""

    FORMS = (
        f"github.com/{NAME}",
        f"www.github.com/{NAME}",
        f"http://github.com/{NAME}",
        f"https://www.github.com/{NAME}/",
        f"https://GitHub.com/{NAME}?tab=readme-ov-file#usage",
        f"https://github.com/{NAME}/tree/main",
        f"github.com/{NAME}/blob/main/docs/a%20page.md?plain=1#L3",
        f"https://github.com/{NAME}/issues?q=is%3Aopen",
        f"https://github.com/{NAME}/pulls#start",
        f"https://github.com/{NAME}/insights",
        f"https://github.com/{NAME}/custom-properties",
        f"https://github.com/{NAME}/pkgs/container/hello-world",
        f"https://github.com/{NAME}/contribute",
        f"https://github.com/{NAME}.git",
        f"{NAME}.git",
    )

    def test_each_form_of_a_repositorys_github_address_draws_its_cards_and_gives_the_markdown_for_its_name(self):
        page = self.open("/readme-card/")
        for form in self.FORMS:
            with self.subTest(form=form):
                page.get_by_label("GitHub repository").fill(f" {form} ")
                page.get_by_role("button", name="Preview cards").click()
                expect(page.locator("#card-status")).to_have_text(f"Cards for {NAME}. {TITLE}")
                expect(page.locator("#choices")).to_be_visible()
                self.assertEqual(page.locator("#snippet").input_value(), snippet(NAME, "summit", "show"))

    def test_a_link_whose_repo_is_a_github_address_opens_with_the_name_in_the_field_and_its_cards_drawn(self):
        for form in (f"github.com/{NAME}/tree/main", f"https://github.com/{NAME}.git"):
            with self.subTest(form=form):
                page = self.open(f"/readme-card/?repo={form}")
                expect(page.locator("#card-status")).to_have_text(f"Cards for {NAME}. {TITLE}")
                expect(page.get_by_label("GitHub repository")).to_have_value(NAME)

    def assertAskedAgain(self, *values: str):
        """The page asks for a name again for each of `values`, and requests nothing."""
        page = self.open("/readme-card/")
        for value in values:
            with self.subTest(value=value):
                page.get_by_label("GitHub repository").fill(value)
                page.get_by_role("button", name="Preview cards").click()
                expect(page.locator("#card-status")).to_have_text(
                    "Enter owner/repository or the repository's full https://github.com/ address."
                )
                expect(page.locator("#choices")).to_be_hidden()
        self.assertEqual(page.asked, [])

    def test_an_address_that_is_no_repositorys_on_github_is_asked_for_again_and_requests_nothing(self):
        self.assertAskedAgain(
            f"https://github.com.example.org/{NAME}",
            f"https://notgithub.com/{NAME}",
            f"https://gist.github.com/{NAME}",
            f"https://github.com@example.org/{NAME}",
            f"https://example.org/github.com/{NAME}",
            f"https://example.org/?to=https://github.com/{NAME}",
            f"ftp://github.com/{NAME}",
            "https://github.com/octocat",
            f"https://github.com/{NAME}/no-such-page",
            "https://github.com/orgs/community/discussions",
            "https://github.com/orgs/octo-org/projects/1",
            "https://github.com/orgs/octo-org/packages",
            "https://github.com/users/octocat/projects/1",
            "https://github.com/organizations/octo-org/settings/profile",
            "https://github.com/enterprises/octo-corp/settings",
            "https://github.com/octocat/Hello World/issues",
            f"{NAME}/issues",
        )

    def test_a_page_in_a_section_of_githubs_own_is_not_read_as_a_repository_in_an_address_or_bare(self):
        """No account can have the name of such a section, so nothing under one is a repository (#776)."""
        self.assertAskedAgain(
            "github.com/topics/python",
            "https://github.com/trending/python?since=daily",
            "https://github.com/Sponsors/octocat",
            "https://github.com/git-guides/git-commit",
            "https://github.com/partners/technology-partners",
            "topics/python",
            "settings/profile",
        )


class TheAddressInTheBar(ChooserTest):
    """The address names the cards on show, so that a reload, a bookmark, or a copy of it gives them again (#774)."""

    OTHER = "dkaraush/tinyasr"

    def bar(self, page) -> str:
        return page.evaluate("location.pathname + location.search + location.hash")

    def ask(self, page, name: str):
        """Put `name` in the field and press Preview cards."""
        page.get_by_label("GitHub repository").fill(name)
        page.get_by_role("button", name="Preview cards").click()

    def assertShown(self, page, name: str):
        expect(page.locator("#card-status")).to_have_text(f"Cards for {name}. {TITLE}")

    def test_a_preview_puts_its_repository_in_the_address_and_adds_no_step_to_the_history(self):
        for arrived in ("/readme-card/", f"/readme-card/?repo={NAME}"):
            with self.subTest(arrived=arrived):
                page = self.open(arrived)
                steps = page.evaluate("history.length")
                self.ask(page, f"https://github.com/{self.OTHER}/tree/main")
                self.assertShown(page, self.OTHER)
                self.assertEqual(self.bar(page), f"/readme-card/?repo={self.OTHER}&style=summit")
                self.assertEqual(page.evaluate("history.length"), steps)

    def test_a_change_of_design_or_rank_is_in_the_address_and_a_reload_gives_the_same_markdown(self):
        page = self.open(f"/readme-card/?repo={NAME}")
        self.assertShown(page, NAME)
        steps = page.evaluate("history.length")
        for pressed, style, rank, ending in (
            ("Switchback", "switchback", "show", ""),
            ("Hide rank", "switchback", "hide", "&rank=hide"),
            ("Plain", "plain", "hide", "&rank=hide"),
            ("Show best rank", "plain", "show", ""),
        ):
            with self.subTest(pressed=pressed):
                page.get_by_label(pressed, exact=True).check()
                self.assertShown(page, NAME)
                self.assertEqual(self.bar(page), f"/readme-card/?repo={NAME}&style={style}{ending}")
                self.assertEqual(page.evaluate("history.length"), steps)
                page.reload()
                self.assertShown(page, NAME)
                expect(page.get_by_label("GitHub repository")).to_have_value(NAME)
                expect(page.get_by_label(pressed, exact=True)).to_be_checked()
                self.assertEqual(page.locator("#snippet").input_value(), snippet(NAME, style, rank))

    def test_typing_takes_the_earlier_repository_out_of_the_address_and_a_reload_does_not_bring_it_back(self):
        page = self.open(f"/readme-card/?repo={NAME}&style=plain&rank=hide")
        self.assertShown(page, NAME)
        steps = page.evaluate("history.length")
        page.get_by_label("GitHub repository").press_sequentially("-two")
        self.assertEqual(self.bar(page), "/readme-card/")
        self.assertEqual(page.evaluate("history.length"), steps)
        page.reload()
        expect(page.locator("#card-status")).to_have_text(FIRST_LINE)
        expect(page.get_by_label("GitHub repository")).to_have_value("")

    def test_a_preview_that_fails_or_is_overtaken_never_puts_its_repository_in_the_address(self):
        """A reply that comes once another preview was asked for names neither repository (#774)."""
        page = self.open(f"/readme-card/?repo={NAME}")
        self.assertShown(page, NAME)
        status = page.locator("#card-status")
        overtaken, failing = [], []
        page.route(f"**/api/badge/{NAME}?*", lambda route: overtaken.append(route))
        page.route(f"**/api/badge/{UNLISTED}?*", lambda route: failing.append(route))
        self.ask(page, NAME)
        expect(status).to_have_text(f"Loading cards for {NAME}\u2026")
        self.assertEqual(self.bar(page), "/readme-card/")
        self.ask(page, UNLISTED)
        expect(status).to_have_text(f"Loading cards for {UNLISTED}\u2026")
        for route in overtaken:
            route.fulfill(content_type="image/svg+xml", body=IMAGE)
        # Time for the overtaken cards to be drawn, were they to be.
        page.wait_for_timeout(200)
        self.assertEqual([len(overtaken), len(failing)], [3, 3])
        self.assertEqual(self.bar(page), "/readme-card/")
        for route in failing:
            route.fulfill(status=404, body="Not found")
        expect(status).to_contain_text("No board lists that repository.")
        self.assertEqual(self.bar(page), "/readme-card/")

    def test_an_address_with_two_slashes_before_the_page_opens_with_its_cards_and_is_put_right(self):
        """The live site serves the page there, and a browser reads a path that begins with two as another site's."""
        page = self.open(f"//readme-card/?repo={NAME}")
        self.assertShown(page, NAME)
        expect(page.locator("#choices")).to_be_visible()
        self.assertEqual(page.locator("#snippet").input_value(), snippet(NAME, "summit", "show"))
        self.assertEqual(self.bar(page), f"/readme-card/?repo={NAME}&style=summit")

    def test_going_back_over_a_link_within_the_page_leaves_the_address_naming_the_cards_on_show(self):
        page = self.open(f"/readme-card/?repo={NAME}")
        self.assertShown(page, NAME)
        page.get_by_role("link", name="Back to the top").click()
        self.assertEqual(self.bar(page), f"/readme-card/?repo={NAME}&style=summit#top")
        self.ask(page, self.OTHER)
        self.assertShown(page, self.OTHER)
        self.assertEqual(self.bar(page), f"/readme-card/?repo={self.OTHER}&style=summit#top")
        page.go_back()
        self.assertShown(page, self.OTHER)
        self.assertEqual(self.bar(page), f"/readme-card/?repo={self.OTHER}&style=summit")


class PreviewingATheme(ChooserTest):
    """The chooser shows how the cards look in each of GitHub's themes (#502)."""

    GROUNDS = {"light": "rgb(255, 255, 255)", "dark": "rgb(13, 17, 23)"}
    """GitHub's own page colour in each theme, as Chrome computed it on github.com on 26 December 2026."""

    def shown(self, page) -> set[tuple[str, str]]:
        """Each preview's card, as `light` or `dark`, with the colour it lies on."""
        return {
            ("dark" if "0d1b2a" in source else "light", ground)
            for source, ground in page.locator(".drawing").evaluate_all(
                "all => all.map(d => [d.firstElementChild.src, getComputedStyle(d).backgroundColor])"
            )
        }

    def places(self, page) -> list[dict]:
        """Where the choice of theme and the Markdown stand."""
        return [page.locator(part).bounding_box() for part in (".preview-on", ".embed")]

    def waiting(self, page, count: int) -> list:
        """The `count` requests that wait for an answer, once each has reached the route."""
        for _ in range(200):
            if len(page.held) == count:
                break
            page.wait_for_timeout(50)
        self.assertEqual(len(page.held), count)
        return list(page.held)

    def answer(self, page, routes: list):
        """Answer the requests `routes`, each with its card."""
        for route in routes:
            route.fulfill(content_type="image/svg+xml", body=drawn(route.request.url))
            page.held.remove(route)

    def test_the_first_cards_are_drawn_for_the_theme_the_site_is_in_and_no_others_are_asked_for(self):
        """The choice kept on the site comes before the browser's own theme (#775)."""
        for width in (390, 1440):
            for scheme, kept, theme in (
                ("dark", None, "dark"),
                ("light", "dark", "dark"),
                ("dark", "light", "light"),
                ("light", None, "light"),
            ):
                with self.subTest(width=width, scheme=scheme, kept=kept):
                    page = self.open("/404.html", width, scheme)
                    if kept:
                        page.evaluate("kept => localStorage.setItem('theme', kept)", kept)
                    page.goto(f"{self.site}/readme-card/?repo={NAME}")
                    expect(page.locator("#card-status")).to_contain_text("Best rank #142")
                    expect(page.get_by_label(f"{theme.title()} theme")).to_be_checked()
                    self.assertEqual(self.shown(page), {(theme, self.GROUNDS[theme])})
                    self.assertEqual(page.asked, addresses("show", theme))

    def test_a_dark_readers_room_for_the_cards_is_dark_before_they_come(self):
        """A light panel would flash while the dark cards are on their way (#775)."""
        page = self.open(f"/readme-card/?repo={NAME}", scheme="dark", hold=True)
        held = self.waiting(page, 3)
        expect(page.locator("#choices")).to_be_visible()
        grounds = page.locator(".drawing").evaluate_all("all => all.map(d => getComputedStyle(d).backgroundColor)")
        self.assertEqual(set(grounds), {self.GROUNDS["dark"]})
        self.answer(page, held)

    def test_the_first_preview_takes_the_sites_theme_as_it_then_is_and_a_choice_of_theme_stays(self):
        """The site's own switch counts until there are cards, and the reader's choice of preview after that (#775)."""
        page = self.open("/readme-card/")
        status = page.locator("#card-status")
        switch = page.get_by_role("button", name="Dark theme")
        switch.click()
        page.get_by_label("GitHub repository").fill(NAME)
        preview = page.get_by_role("button", name="Preview cards")
        preview.click()
        expect(status).to_contain_text("Best rank #142")
        self.assertEqual(page.asked, addresses("show", "dark"))
        page.get_by_label("Light theme").check()
        expect(status).to_contain_text("Best rank #142")

        def another():
            page.get_by_label("GitHub repository").fill("octocat/Spoon-Knife")
            preview.click()

        for change in (page.get_by_label("Hide rank").check, another, switch.click, preview.click):
            change()
            expect(status).to_contain_text("Best rank #142")
            expect(page.get_by_label("Light theme")).to_be_checked()
            self.assertEqual(self.shown(page), {("light", self.GROUNDS["light"])})

    def test_a_preview_after_a_first_one_that_failed_takes_the_theme_the_site_was_switched_to(self):
        """No cards have been shown yet, so the site's own switch still counts (#804)."""
        page = self.open(f"/readme-card/?repo={UNLISTED}")
        status = page.locator("#card-status")
        expect(status).to_contain_text("No board lists that repository.")
        self.assertEqual({"theme=dark" in address for address in page.asked}, {False})
        page.get_by_role("button", name="Dark theme").click()
        page.asked.clear()
        page.get_by_label("GitHub repository").fill(NAME)
        page.get_by_role("button", name="Preview cards").click()
        expect(status).to_contain_text("Best rank #142")
        self.assertEqual(page.asked, addresses("show", "dark"))
        self.assertEqual(self.shown(page), {("dark", self.GROUNDS["dark"])})

    def test_choosing_dark_theme_draws_each_dark_card_on_githubs_dark_page_and_light_brings_the_light_back(self):
        page = self.open(f"/readme-card/?repo={NAME}")
        status = page.locator("#card-status")
        choice = page.get_by_role("group", name="Preview on GitHub's")
        expect(status).to_contain_text("Best rank #142")
        expect(choice.get_by_label("Light theme")).to_be_checked()
        self.assertEqual(self.shown(page), {("light", self.GROUNDS["light"])})
        for pressed, rank, theme in (
            ("Dark theme", "show", "dark"),
            ("Hide rank", "hide", "dark"),
            ("Light theme", "hide", "light"),
        ):
            with self.subTest(pressed=pressed):
                page.asked.clear()
                page.get_by_label(pressed).check()
                expect(status).to_contain_text("Best rank #142")
                self.assertEqual(page.asked, addresses(rank, theme))
                self.assertEqual(self.shown(page), {(theme, self.GROUNDS[theme])})

    def test_copy_image_url_gives_the_light_card_and_the_markdown_stays_the_same_while_dark_is_previewed(self):
        page = self.open(f"/readme-card/?repo={NAME}")
        page.get_by_label("Dark theme").check()
        expect(page.locator("#choices")).to_have_attribute("data-theme", "dark")
        page.get_by_label("Plain", exact=True).check()
        page.get_by_role("button", name="Copy Image URL").click()
        expect(page.get_by_text("Image URL copied.")).to_be_visible()
        self.assertEqual(page.evaluate("window.copied"), f"{LIVE}/api/badge/{NAME}?style=plain&rank=show")
        page.get_by_role("button", name="Copy Markdown").click()
        expect(page.get_by_text("Markdown copied.")).to_be_visible()
        self.assertEqual(page.evaluate("window.copied"), snippet(NAME, "plain", "show"))

    def test_a_change_of_theme_keeps_the_focus_and_the_cards_until_the_new_ones_are_ready(self):
        page = self.open(f"/readme-card/?repo={NAME}", width=390, hold=True)
        status = page.locator("#card-status")
        self.answer(page, self.waiting(page, 3))
        expect(status).to_contain_text("Best rank #142")
        dark = page.get_by_label("Dark theme")
        page.get_by_label("Light theme").focus()
        before = self.places(page)
        page.keyboard.press("ArrowRight")
        expect(status).to_have_text(f"Loading cards for {NAME}\u2026")
        # Two frames, so that a focus the page dropped is gone from the control.
        page.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        expect(dark).to_be_focused()
        self.assertEqual(self.shown(page), {("light", self.GROUNDS["light"])})
        self.assertEqual(self.places(page), before)
        self.answer(page, self.waiting(page, 3))
        expect(status).to_contain_text("Best rank #142")
        expect(dark).to_be_focused()
        self.assertEqual(self.shown(page), {("dark", self.GROUNDS["dark"])})
        self.assertEqual(self.places(page), before)

    def test_a_late_reply_for_a_theme_no_longer_chosen_is_never_drawn(self):
        page = self.open(f"/readme-card/?repo={NAME}", hold=True)
        status = page.locator("#card-status")
        self.answer(page, self.waiting(page, 3))
        expect(status).to_contain_text("Best rank #142")
        page.get_by_label("Dark theme").check()
        late = self.waiting(page, 3)
        page.get_by_label("Light theme").check()
        self.answer(page, self.waiting(page, 6)[3:])
        expect(status).to_contain_text("Best rank #142")
        self.answer(page, late)
        # Time for the late cards to be drawn, were they to be.
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(200)
        expect(page.get_by_label("Light theme")).to_be_checked()
        self.assertEqual(self.shown(page), {("light", self.GROUNDS["light"])})

    def test_a_theme_that_cannot_be_loaded_leaves_the_cards_the_focus_and_the_choice_they_are_drawn_for(self):
        page = self.open(f"/readme-card/?repo={NAME}", width=390)
        status = page.locator("#card-status")
        expect(status).to_contain_text("Best rank #142")
        page.route(re.compile("theme=dark"), lambda route: route.fulfill(status=503, body="Busy"))
        dark = page.get_by_label("Dark theme")
        page.get_by_label("Light theme").focus()
        page.keyboard.press("ArrowRight")
        expect(status).to_have_text("The dark cards could not be loaded. Try again.")
        expect(dark).to_be_focused()
        expect(page.get_by_label("Light theme")).to_be_checked()
        self.assertEqual(self.shown(page), {("light", self.GROUNDS["light"])})
        self.assertEqual(page.locator("#snippet").input_value(), snippet(NAME, "summit", "show"))
        page.unroute(re.compile("theme=dark"))
        page.keyboard.press("Space")
        expect(status).to_contain_text("Best rank #142")
        self.assertEqual(self.shown(page), {("dark", self.GROUNDS["dark"])})

    def test_coming_back_to_the_page_shows_as_chosen_the_theme_its_cards_are_drawn_for(self):
        """A browser that comes back restores a form's choices after the page has drawn its cards."""
        page = self.open(f"/readme-card/?repo={NAME}")
        page.get_by_label("Dark theme").check()
        expect(page.locator("#choices")).to_have_attribute("data-theme", "dark")
        page.goto(f"{self.site}/404.html")
        page.go_back()
        expect(page.locator("#card-status")).to_contain_text("Best rank #142")
        chosen = page.locator("[name=theme]:checked").get_attribute("value")
        self.assertEqual(self.shown(page), {(chosen, self.GROUNDS[chosen])})

    def test_with_scripts_off_the_page_gives_the_same_markdown_to_edit_by_hand(self):
        page = self.browser.new_page(java_script_enabled=False)
        self.addCleanup(page.close)
        page.set_default_timeout(10_000)
        page.goto(f"{self.site}/readme-card/")
        expect(page.locator(".manual code")).to_have_text(snippet("owner/repository", "summit", "show"))
