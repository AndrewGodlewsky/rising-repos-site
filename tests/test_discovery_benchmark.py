"""A passing visit must have a route and the right evidence (#530)."""

import unittest

from docs import benchmark


class DiscoveryBenchmark(unittest.TestCase):
    def test_a_known_address_in_plain_text_cannot_replace_a_missing_link(self):
        with self.assertRaisesRegex(ValueError, "link"):
            benchmark.follow(lambda path: "See /search/", "/search/")

    def test_a_correct_rust_name_and_rank_with_yesterdays_stars_fails(self):
        rows = [{"rank": 3, "full_name": "owner/tool", "stars": 2010, "language": "Rust"}]
        pages = {
            "/": '<a href="/for-agents/">Guide</a>',
            "/for-agents/": '<a href="/latest.md">Latest</a>',
            "/latest.md": "Published 2026-12-16T07:00:00Z.\n3. owner/tool | Rust | gained +10 | stars 2,000 | pace",
        }
        board = {"board_day": "2026-12-16", "published_at": "2026-12-16T07:00:00Z", "rows": rows}
        with self.assertRaisesRegex(ValueError, "owner/tool"):
            benchmark.check_rust(pages.__getitem__, board)

    def test_a_photo_library_listed_after_the_recipe_app_fails_the_compound_word_search(self):
        """#618: `selfhosted photo` once listed a recipe app above the photo libraries."""
        link = '<a href="https://risingrepos.com/api/profile/{}?format=html">{}</a>'
        results = link.format(1, "norish-recipes/norish") + link.format(2, "immich-app/immich")
        with self.assertRaisesRegex(ValueError, "listed before"):
            benchmark.check_ahead(results, "immich-app/immich", "norish-recipes/norish")

    def test_a_later_appearance_at_the_best_rank_does_not_count_as_the_first(self):
        profile = '<p>Best rank #7 · first reached on <a href="https://risingrepos.com/days/2026-10-14/">2026-10-14</a>'
        with self.assertRaisesRegex(ValueError, "2026-10-01"):
            benchmark.check_best(profile, 7, "2026-10-01")
