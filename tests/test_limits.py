"""limits.json holds every number that judges the pages and the live site, and the keeper moves them (#261).

Each number has its bound, its tier, its reason, and the rulings that moved it, so that a later keeper reads why a
number is where it is. The checks read their numbers from the file, so that a ruling changes one place (#189).
"""

import re
import unittest

from helpers import ROOT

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

    def test_no_check_writes_a_size_limit_of_its_own_but_reads_it_from_limits_json(self):
        """#189: the page limit was written in eight places, and the owner's answer changed only one."""
        written = set()
        for key in ("page_bytes", "root_gzipped_bytes"):
            value = limits.limit(key)
            written |= {f"{value:_}", str(value)}
        pattern = re.compile(r"\b(" + "|".join(map(re.escape, sorted(written))) + r")\b")
        for folder in ("tests", "owner_tests", "sitework", "evals"):
            for path in sorted((ROOT / folder).rglob("*.py")):
                with self.subTest(path=path.relative_to(ROOT).as_posix()):
                    self.assertIsNone(pattern.search(path.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
