"""The testers' pilot, as a reader who has not signed in meets it. Sentence 83 of the owner's tests."""

from playwright.sync_api import expect

from owner_tests.scenario import PHONE, Scenario, heading, rows


class ATestersLikes(Scenario):
    def test_tester_sign_in_says_what_is_kept_first_and_until_then_the_pilot_hears_nothing_of_a_reader(self):
        """83. Tester sign-in, at the foot of a board, leads to a page that says who sees a tester's likes before
        anyone signs in, and until then the board shows no heart and the pilot hears nothing of the reader."""
        page = self.reader(width=PHONE)
        heard = []
        page.on("request", lambda request: heard.append(request.url) if "/pilot" in request.url else None)
        self.visit(page)
        self.given(rows(page).count(), "the newest board lists no repository")
        expect(page.get_by_role("checkbox", name="Like ")).to_have_count(0)
        page.get_by_role("link", name="Tester sign-in").click()
        expect(heading(page)).to_have_text("Tester sign-in")
        expect(page.get_by_text("the site's owner can see which repositories you like")).to_be_visible()
        expect(page.get_by_role("link", name="Continue to sign in")).to_be_visible()
        self.assertEqual(heard, [])
