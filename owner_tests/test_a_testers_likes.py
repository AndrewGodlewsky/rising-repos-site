"""The testers' pilot, as everyone else meets it. Sentence 83 of the owner's tests."""

from playwright.sync_api import expect

from owner_tests.scenario import PHONE, Scenario, rows


class ATestersLikes(Scenario):
    def test_a_reader_who_has_not_signed_in_is_shown_no_heart_and_the_pilot_hears_nothing_of_them(self):
        """83. A reader who has not signed in as a tester sees the board without hearts, and the pilot hears nothing
        of their visit."""
        page = self.reader(width=PHONE)
        heard = []
        page.on("request", lambda request: heard.append(request.url) if "/pilot" in request.url else None)
        self.visit(page)
        self.given(rows(page).count(), "the newest board lists no repository")
        page.wait_for_load_state("networkidle")
        expect(page.get_by_role("checkbox", name="Like ")).to_have_count(0)
        self.assertEqual(heard, [])
