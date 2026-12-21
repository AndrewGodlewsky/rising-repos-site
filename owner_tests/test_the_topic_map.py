"""A reader can move between the two parts of Search without tabbing through each topic (#600)."""

from playwright.sync_api import expect

from owner_tests.scenario import PHONE, Scenario


class TheTopicMap(Scenario):
    def test_on_a_phone_the_keyboard_can_go_from_the_topic_map_to_the_results_and_back(self):
        """64. On a phone the keyboard can go from the topic map to the results and back."""
        page = self.reader(width=PHONE)
        self.visit(page, "/search/")
        for target in ("Results", "Topic map"):
            page.get_by_role("link", name=target, exact=True).press("Enter")
            heading = page.get_by_role("heading", name=target, exact=True)
            expect(heading).to_be_focused()
            expect(heading).to_be_in_viewport()


class TheSearchTrail(Scenario):
    def test_on_a_phone_a_reader_can_start_over_and_go_back_to_the_previous_search(self):
        """65. On a phone a reader can start over and go back to the previous search."""
        page = self.reader(width=PHONE)
        self.visit(page, "/search/")
        box = page.get_by_role("searchbox")
        box.fill("tables")
        box.press("Enter")
        page.get_by_role("button", name="Start over").press("Enter")
        expect(box).to_have_value("")
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(box).to_have_value("tables")
