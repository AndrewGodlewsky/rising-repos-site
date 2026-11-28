"""limits.json holds every number that judges the pages and the live site, and the keeper moves them (#261).

Each number has its bound, its tier, its reason, and the rulings that moved it, so that a later keeper reads why a
number is where it is. The checks read their numbers from the file, so that a ruling changes one place (#189).
"""

import unittest

from evals.site import measure
from sitework import limits


class TheLimits(unittest.TestCase):
    def test_every_number_has_a_limit_a_bound_a_tier_and_a_reason(self):
        for key, entry in limits.read().items():
            with self.subTest(key):
                self.assertIn(type(entry["limit"]), (int, float))
                self.assertIn(entry["bound"], limits.BOUNDS)
                self.assertIn(entry["tier"], limits.TIERS)
                self.assertTrue(entry["reason"].strip())

    def test_a_numbers_newest_ruling_ends_at_the_number_it_holds(self):
        for key, entry in limits.read().items():
            with self.subTest(key):
                for ruling in entry["rulings"]:
                    self.assertEqual(set(ruling), {"date", "issue", "from", "to", "by", "why"})
                    self.assertIn(ruling["by"], ("keeper", "owner"))
                if entry["rulings"]:
                    self.assertEqual(entry["rulings"][-1]["to"], entry["limit"])

    def test_the_eval_holds_each_number_on_both_profiles_by_the_bound_the_file_gives_it(self):
        found = limits.read()
        for profile in ("phone", "desktop"):
            with self.subTest(profile):
                keys = {key.split(".")[2] for key in found if key.startswith(f"eval.{profile}.")}
                self.assertEqual(keys, set(measure.MEASURES))
                for name, how in measure.MEASURES.items():
                    bound = found[f"eval.{profile}.{name}"]["bound"]
                    self.assertEqual(bound, "at least" if how.higher_is_better else "at most", name)

    def test_a_new_number_is_looser_only_when_it_lets_through_more_than_its_bound(self):
        most, least = {"limit": 100, "bound": "at most"}, {"limit": 90, "bound": "at least"}
        self.assertEqual([limits.looser(most, n) for n in (99, 100, 101)], [False, False, True])
        self.assertEqual([limits.looser(least, n) for n in (89, 90, 91)], [True, False, False])


if __name__ == "__main__":
    unittest.main()
