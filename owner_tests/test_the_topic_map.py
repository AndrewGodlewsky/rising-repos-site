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


class SurpriseMe(Scenario):
    def test_on_a_phone_the_keyboard_can_ask_for_a_surprise_and_return_to_the_start(self):
        """74. On a phone the keyboard can ask for a surprise and return to the start."""
        page = self.reader(width=PHONE)
        answer = {"results": [{"repository": "example/tool"}], "total": 1, "page_size": 20}
        page.route("**/api/discover*", lambda route: route.fulfill(json=answer))
        self.visit(page, "/search/")
        surprise = page.get_by_role("button", name="Surprise me", exact=True)
        expect(surprise).to_be_visible()
        surprise.press("Enter")
        back = page.get_by_role("button", name="Back", exact=True)
        if back.is_enabled():
            expect(page.get_by_text("Each match has both topics.", exact=False)).to_be_visible()
            back.press("Enter")
        else:
            expect(page.get_by_text("No pair on any board day.", exact=False)).to_be_visible()
        expect(page).to_have_url(f"{self.site.address}/search/")
        expect(surprise).to_be_focused()


class RelatedOnSearch(Scenario):
    def test_on_a_phone_back_from_related_returns_the_keyboard_to_the_result(self):
        """66. On a phone Back from Related returns the keyboard to the result."""
        from owner_tests.scenario import names

        page = self.reader(width=PHONE)
        self.visit(page, "/")
        choices = names(page)
        self.given(choices, "a repository on the newest board")
        name = choices[0]
        result = {"repository": name, "github_id": 1}
        matches = {"results": [result], "total": 1, "page_size": 20}
        page.route("**/api/discover*", lambda route: route.fulfill(json=matches))
        page.route("**/api/related/*", lambda route: route.fulfill(json={**result, "topics": [], "results": []}))
        self.visit(page, "/search/")
        box = page.get_by_role("searchbox")
        box.fill(name)
        box.press("Enter")
        related = page.get_by_role("button", name="Related", exact=True)
        expect(related).to_be_visible()
        related.press("Enter")
        expect(page.get_by_text("no assigned topics", exact=False)).to_be_visible()
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(related).to_be_focused()
        expect(related).to_be_in_viewport()


class FiltersOnSearch(Scenario):
    def test_on_a_phone_a_reader_can_remove_a_best_rank_and_go_back_to_it(self):
        """67. On a phone a reader can remove a best rank and go back to it."""
        page = self.reader(width=PHONE)
        answer = {"results": [], "total": 0, "page_size": 20, "facets": {"best": {"": 0}}}
        page.route("**/api/discover*", lambda route: route.fulfill(json=answer))
        self.visit(page, "/search/?q=tables&best=10")
        rank = page.get_by_role("combobox", name="Best rank", exact=True)
        expect(rank).to_be_visible()
        expect(rank).to_have_value("10")
        rank.select_option("")
        page.get_by_role("button", name="Search", exact=True).press("Enter")
        expect(page).to_have_url(f"{self.site.address}/search/?q=tables")
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(rank).to_have_value("10")


class ExamplesOnSearch(Scenario):
    def test_on_a_phone_a_reader_can_run_an_example_search_and_go_back_to_the_examples(self):
        """77. On a phone a reader can run an example search and go back to the examples."""
        page = self.reader(width=PHONE)
        answer = {"results": [], "total": 0, "page_size": 20}
        page.route("**/api/discover*", lambda route: route.fulfill(json=answer))
        self.visit(page, "/search/")
        example = page.get_by_role("link", name="self-hosted photo albums", exact=True)
        example.click()
        box = page.get_by_role("searchbox")
        expect(box).to_have_value("self-hosted photo album")
        expect(page.get_by_text("No repository in the archive matches that search.", exact=True)).to_be_visible()
        expect(page).to_have_url(f"{self.site.address}/search/?q=self-hosted+photo+album")
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(page).to_have_url(f"{self.site.address}/search/")
        expect(example).to_be_visible()


class PastTheLastPageOfSearch(Scenario):
    def test_on_a_phone_a_link_past_the_last_page_of_a_search_says_so_and_leads_to_the_last_page(self):
        """78. On a phone a link past the last page of a search says so and leads to the last page."""
        page = self.reader(width=PHONE)

        def answer(route):
            last = "page=3&" in route.request.url
            results = [{"repository": "example/last"}] if last else []
            route.fulfill(json={"results": results, "total": 41, "page": 3 if last else 99, "page_size": 20})

        page.route("**/api/discover*", answer)
        self.visit(page, "/search/?q=tables&page=99")
        expect(page.get_by_text("Page 99 is past the end of these 41 matches (3 pages).", exact=True)).to_be_visible()
        page.get_by_role("button", name="Go to last page (3)", exact=True).press("Enter")
        expect(page.get_by_text("example/last", exact=True)).to_be_visible()
        expect(page).to_have_url(f"{self.site.address}/search/?q=tables&page=3")


class SuggestionsOnSearch(Scenario):
    def test_on_a_phone_the_keyboard_can_choose_a_task_and_go_back_to_the_previous_search(self):
        """68. On a phone the keyboard can choose a task and go back to the previous search."""
        page = self.reader(width=PHONE)
        answer = {"results": [], "total": 0, "page_size": 20}
        page.route("**/api/discover*", lambda route: route.fulfill(json=answer))
        self.visit(page, "/search/?q=tables")
        box = page.get_by_role("searchbox")
        box.fill("photo")
        box.press("ArrowDown")
        box.press("ArrowDown")
        expect(page.get_by_role("option", name="Task self-hosted photo albums", selected=True)).to_be_visible()
        box.press("Enter")
        expect(box).to_have_value("self-hosted photo album")
        page.get_by_role("button", name="Back", exact=True).press("Enter")
        expect(box).to_have_value("tables")


class ASharedRelatedView(Scenario):
    def test_on_a_phone_the_address_of_related_shows_another_reader_the_same_repositories(self):
        """81. On a phone the address of Related shows another reader the same repositories."""
        from owner_tests.scenario import names

        page = self.reader(width=PHONE)
        self.visit(page, "/")
        choices = names(page)
        self.given(choices[1:], "two repositories on the newest board")
        source, neighbour = ({"repository": name, "github_id": place} for place, name in enumerate(choices[:2], 1))
        matches = {"results": [source], "total": 1, "page_size": 20}
        related = {**source, "topics": ["A > B"], "results": [{"shared_topics": ["A > B"], "profile": neighbour}]}
        other = self.reader(width=PHONE)
        for reader in (page, other):
            reader.route("**/api/discover*", lambda route: route.fulfill(json=matches))
            reader.route("**/api/related/1", lambda route: route.fulfill(json=related))
        self.visit(page, "/search/")
        box = page.get_by_role("searchbox")
        box.fill(choices[0])
        box.press("Enter")
        page.get_by_role("button", name="Related", exact=True).press("Enter")
        expect(page.get_by_role("link", name=choices[1], exact=True)).to_be_visible()
        self.visit(other, page.url.removeprefix(self.site.address))
        for name in choices[:2]:
            expect(other.get_by_role("link", name=name, exact=True)).to_be_visible()


class ResultsOnSearch(Scenario):
    def test_on_a_phone_a_search_shows_its_results_before_the_topic_map(self):
        """79. On a phone a search shows its results before the topic map."""
        page = self.reader(width=PHONE)
        answer = {"results": [{"repository": "example/tool"}], "total": 1, "page_size": 20}
        page.route("**/api/discover*", lambda route: route.fulfill(json=answer))
        self.visit(page, "/search/")
        box = page.get_by_role("searchbox")
        box.fill("tables")
        box.press("Enter")
        match = page.get_by_role("link", name="example/tool", exact=True)
        expect(match).to_be_visible()
        topics = page.get_by_role("heading", name="Topic map", exact=True)
        expect(topics).to_be_visible()
        self.assertLess(match.bounding_box()["y"], topics.bounding_box()["y"])
        match.focus()
        page.keyboard.press("Tab")
        expect(page.get_by_role("link", name="Results", exact=True)).to_be_focused()
