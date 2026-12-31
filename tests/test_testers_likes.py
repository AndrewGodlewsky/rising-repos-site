"""The hearts of an invited tester on a board (#661 to #663, docs/adr/0014).

The pilot's service is a repository of its own, whose tests hold what it stores and who may read it. These hold the
board's side, in the Chrome the machine already has, against a stand-in for the service that answers as it does.
"""

import re
import shutil
from datetime import datetime
from pathlib import Path

from helpers import BuildTest, read_json
from playwright.sync_api import expect

from sitebuild import BOARD, TESTERS
from sitebuild import build as run_build
from sitework.layout import chrome, published, served

NEWEST = "2026-11-09"


class Pilot:
    """A stand-in for the service: one tester's likes, at a revision that each change replaces."""

    def __init__(self, repositories: list):
        self.ids = {name: github_id for github_id, name in repositories}
        self.liked: set[int] = set()
        self.revision = "the first"
        self.status = 200
        self.loses_answers = False
        self.asked: list[str] = []

    def answer(self, route) -> None:
        request = route.request
        self.asked.append(f"{request.method} {request.url.partition('/pilot')[2]}")
        if self.status != 200:
            return route.fulfill(status=self.status, body="")
        status = 200
        if request.method == "POST":
            save = request.post_data_json
            if self.revision in save["from"]:
                for github_id, wanted in save["choices"]:
                    (self.liked.add if wanted else self.liked.discard)(github_id)
                self.revision = save["to"]
            else:
                status = 409
            if self.loses_answers:
                self.loses_answers = False
                return route.abort()
        told = {"revision": self.revision, "liked": sorted(self.liked)}
        if request.method == "GET":
            told["repositories"] = self.ids
        route.fulfill(status=status, json=told)


class TheHearts(BuildTest):
    def setUp(self):
        super().setUp()
        self.pages = self.build_pages()
        self.file = read_json(self.out / "days" / NEWEST / "repositories.json")
        self.pilot = Pilot(self.file["repositories"])

    def opened(self, browser, address, *, tester=True, width=1440, mark="1"):
        context = browser.new_context(viewport={"width": width, "height": 900})
        if tester:
            context.add_init_script(
                f"if (!sessionStorage.seen) {{ sessionStorage.seen = 1; localStorage.setItem('pilot', '{mark}'); }}"
            )
        context.clock.set_fixed_time(published(self.out))
        page = context.new_page()
        page.route("**/pilot/**", self.pilot.answer)
        page.goto(address)
        return page

    def hearts(self, page):
        return page.get_by_role("checkbox", name=re.compile("^Like "))

    def test_the_days_file_gives_each_repository_on_the_board_by_its_github_id(self):
        rows = read_json(self.board_file())["rows"]
        self.assertEqual(self.file["board_day"], NEWEST)
        self.assertEqual(self.file["repositories"], [[row["github_id"], row["full_name"]] for row in rows])

    def test_a_visit_that_has_not_signed_in_asks_the_pilot_for_nothing_and_shows_no_heart(self):
        with served(self.out) as address, chrome() as browser:
            page = self.opened(browser, address, tester=False)
            page.mouse.wheel(0, 500)
            page.wait_for_load_state("networkidle")
            expect(self.hearts(page)).to_have_count(0)
            expect(page.locator("#likes")).to_be_hidden()
            self.assertEqual(self.pilot.asked, [])

    def test_a_tester_asks_once_and_a_press_saves_one_like_and_opens_no_row(self):
        with served(self.out) as address, chrome() as browser:
            for width in (390, 1440):
                with self.subTest(width=width):
                    self.pilot.asked.clear()
                    self.pilot.liked.clear()
                    page = self.opened(browser, address, width=width)
                    expect(self.hearts(page)).to_have_count(len(self.file["repositories"]))
                    self.assertEqual(self.pilot.asked, [f"GET /api/likes?day={NEWEST}"])
                    self.hearts(page).nth(1).click()
                    expect(page.get_by_text("1 like.", exact=True)).to_be_visible()
                    self.assertEqual(self.pilot.liked, {self.file["repositories"][1][0]})
                    expect(page.locator("details[open]")).to_have_count(0)
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))

    def test_a_liked_heart_is_filled_red_and_one_that_is_not_liked_is_an_outline(self):
        with served(self.out) as address, chrome() as browser:
            page = self.opened(browser, address)
            self.hearts(page).first.click()
            expect(page.get_by_text("1 like.", exact=True)).to_be_visible()
            for theme in ("light", "dark"):
                page.emulate_media(color_scheme=theme)
                fills = page.locator(".lk svg").evaluate_all("all => all.map(e => getComputedStyle(e).fill)")
                with self.subTest(theme=theme):
                    red, green, blue = (int(part) for part in re.findall(r"\d+", fills[0]))
                    self.assertGreater(red, 200)
                    self.assertLess(max(green, blue), red / 2)
                    self.assertEqual(fills[1], "none")

    def tab(self, page):
        return page.locator(".site").get_by_role("link", name=re.compile("^(Admin|My profile)$"))

    def test_every_page_shows_the_way_to_a_signed_in_persons_own_page_and_no_other_reader_sees_it(self):
        later = int(datetime.fromisoformat(published(self.out)).timestamp()) + 3600
        with served(self.out) as address, chrome() as browser:
            for mark, words, leads in (
                (f"admin:{later}", "Admin", "/pilot/admin"),
                (f"tester:{later}", "My profile", "/pilot/likes"),
                ("1", "My profile", "/pilot/likes"),
            ):
                for path in ("/", "/days/", "/languages/", "/how-it-works/", "/search/", "/testers/"):
                    with self.subTest(mark=mark, path=path):
                        page = self.opened(browser, address + path, mark=mark)
                        expect(self.tab(page)).to_have_text(words)
                        self.assertEqual(self.tab(page).get_attribute("href"), leads)
                        page.context.close()
            for mark in (f"admin:{later - 7200}", "admin:", "0", "owner:9999999999"):
                with self.subTest(mark=mark):
                    page = self.opened(browser, address, mark=mark)
                    page.wait_for_load_state("networkidle")
                    expect(self.tab(page)).to_have_count(0)
                    expect(self.hearts(page)).to_have_count(0)
                    page.context.close()
            self.pilot.asked.clear()
            page = self.opened(browser, address, tester=False)
            page.wait_for_load_state("networkidle")
            expect(self.tab(page)).to_have_count(0)
            self.assertEqual(self.pilot.asked, [])

    def test_the_way_to_a_persons_own_page_goes_when_the_sign_in_ends(self):
        with served(self.out) as address, chrome() as browser:
            page = self.opened(browser, address)
            expect(self.tab(page)).to_have_count(1)
            self.pilot.status = 401
            self.hearts(page).first.click()
            expect(page.get_by_text("You are signed out of the pilot.")).to_be_visible()
            expect(self.tab(page)).to_have_count(0)

    def test_no_page_leads_to_the_page_for_testers(self):
        for path, page in self.pages.items():
            with self.subTest(path):
                self.assertNotIn("/testers/", [link.attrs.get("href") for link in page.all("a")])

    def test_a_save_that_fails_puts_the_heart_back_and_try_again_saves_it(self):
        with served(self.out) as address, chrome() as browser:
            page = self.opened(browser, address)
            heart = self.hearts(page).first
            expect(heart).not_to_be_checked()
            self.pilot.status = 503
            heart.click()
            expect(page.get_by_text("Your last change may not have been saved.")).to_be_visible()
            expect(heart).not_to_be_checked()
            self.pilot.status = 200
            page.get_by_role("button", name="Try again").click()
            expect(page.get_by_text("1 like.", exact=True)).to_be_visible()
            expect(heart).to_be_checked()

    def test_likes_that_cannot_be_read_show_no_heart_and_not_an_empty_one(self):
        self.pilot.status = 503
        with served(self.out) as address, chrome() as browser:
            page = self.opened(browser, address)
            expect(page.get_by_text("Likes are unavailable.")).to_be_visible()
            expect(self.hearts(page)).to_have_count(0)
            expect(page.locator("tbody tr").first).to_be_visible()

    def test_a_press_made_at_an_old_revision_is_saved_beside_the_choice_another_tab_made(self):
        first, second = (github_id for github_id, _ in self.file["repositories"][:2])
        with served(self.out) as address, chrome() as browser:
            page = self.opened(browser, address)
            expect(self.hearts(page).first).to_be_visible()
            self.pilot.liked.add(second)
            self.pilot.revision = "another tab's"
            self.hearts(page).first.click()
            expect(page.get_by_text("2 likes.")).to_be_visible()
            expect(self.hearts(page).nth(1)).to_be_checked()
            self.assertEqual(self.pilot.liked, {first, second})

    def test_a_sign_in_that_ended_takes_the_likes_and_the_mark_away(self):
        for status in (401, 403):
            with self.subTest(status), served(self.out) as address, chrome() as browser:
                self.pilot.status = 200
                page = self.opened(browser, address)
                expect(self.hearts(page).first).to_be_visible()
                self.pilot.status = status
                self.hearts(page).first.click()
                expect(page.get_by_text("You are signed out of the pilot.")).to_be_visible()
                expect(page.get_by_role("link", name="Sign in again")).to_be_visible()
                expect(self.hearts(page)).to_have_count(0)
                self.assertIsNone(page.evaluate("localStorage.getItem('pilot')"))

    def test_a_save_whose_answer_is_lost_shows_what_the_pilot_holds(self):
        self.pilot.loses_answers = True
        with served(self.out) as address, chrome() as browser:
            page = self.opened(browser, address)
            self.hearts(page).first.click()
            expect(page.get_by_text("1 like.", exact=True)).to_be_visible()
            expect(self.hearts(page).first).to_be_checked()
            self.assertEqual(len(self.pilot.liked), 1)

    def test_presses_still_waiting_when_the_tester_leaves_are_sent_after_the_save_on_its_way(self):
        with served(self.out) as address, chrome() as browser:
            page = self.opened(browser, address)
            expect(self.hearts(page).first).to_be_visible()
            held, sent = [], []

            def hold(route):
                sent.append(route.request.post_data_json)
                held.append(route)

            page.route("**/pilot/api/likes", hold)
            for at in range(3):
                self.hearts(page).nth(at).click()
            expect(page.get_by_text("Saving…")).to_be_visible()
            page.evaluate("dispatchEvent(new PageTransitionEvent('pagehide'))")
            page.wait_for_timeout(200)
            self.assertEqual([len(save["choices"]) for save in sent], [1, 3])
            self.assertEqual(sent[1]["from"], [sent[0]["from"][0], sent[0]["to"]])
            for route in held:
                route.abort()

    def test_a_tester_who_comes_back_to_a_tab_whose_sign_in_ended_finds_no_likes_there(self):
        with served(self.out) as address, chrome() as browser:
            page = self.opened(browser, address)
            expect(self.hearts(page).first).to_be_visible()
            self.pilot.status = 401
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            expect(self.hearts(page)).to_have_count(0)
            expect(page.get_by_text("You are signed out of the pilot.")).to_be_visible()

    def test_a_slow_check_on_coming_back_to_the_tab_does_not_undo_a_press_made_since(self):
        with served(self.out) as address, chrome() as browser:
            page = self.opened(browser, address)
            expect(self.hearts(page).first).to_be_visible()
            held = []
            page.route("**/pilot/api/likes?*", lambda route: held.append(route))
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            before = {"revision": self.pilot.revision, "liked": [], "repositories": self.pilot.ids}
            self.hearts(page).first.click()
            expect(page.get_by_text("1 like.", exact=True)).to_be_visible()
            held[0].fulfill(json=before)
            page.wait_for_timeout(300)
            expect(self.hearts(page).first).to_be_checked()

    def test_another_person_who_signs_in_replaces_the_likes_in_an_open_tab(self):
        first, second = (github_id for github_id, _ in self.file["repositories"][:2])
        self.pilot.liked.add(first)
        with served(self.out) as address, chrome() as browser:
            page = self.opened(browser, address)
            expect(self.hearts(page).first).to_be_checked()
            self.pilot.liked = {second}
            other = page.context.new_page()
            other.goto(f"{address}/testers/")
            other.evaluate("localStorage.removeItem('pilot'); localStorage.setItem('pilot', '1')")
            expect(self.hearts(page).first).not_to_be_checked()
            expect(self.hearts(page).nth(1)).to_be_checked()

    def test_signing_out_in_one_tab_clears_the_likes_from_another(self):
        with served(self.out) as address, chrome() as browser:
            page = self.opened(browser, address)
            expect(self.hearts(page).first).to_be_visible()
            other = page.context.new_page()
            other.goto(f"{address}/testers/")
            other.evaluate("localStorage.removeItem('pilot')")
            expect(self.hearts(page)).to_have_count(0)
            expect(page.locator("#likes")).to_be_hidden()

    def test_the_way_to_sign_in_keeps_the_board_to_come_back_to_in_the_tab_and_out_of_the_address(self):
        with served(self.out) as address, chrome() as browser:
            self.pilot.status = 401
            page = self.opened(browser, f"{address}/?q=o&view=cards")
            page.get_by_role("link", name="Sign in again").click()
            expect(page.get_by_role("heading", level=1)).to_have_text("Tester sign-in")
            self.assertEqual(page.evaluate("location.pathname + location.search"), "/testers/")
            self.assertEqual(page.evaluate("sessionStorage.getItem('pilot-return')"), "/?q=o&view=cards")

    def test_with_no_last_day_set_no_page_has_any_part_of_the_pilot(self):
        """GitHub's Copilot is no part of it: the README card builder names its section of GitHub (#776)."""
        shutil.rmtree(self.out)
        run_build(Path(self.out), data=self.data, noindex=False, share_images=False, pilot_ends=None)
        self.assertFalse((self.out / TESTERS).exists())
        for path in self.out.rglob("*.html"):
            with self.subTest(path.name):
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"(?<!co)pilot|data-likes|/testers/")
        self.assertIn("data-likes", self.pages[BOARD].html)
