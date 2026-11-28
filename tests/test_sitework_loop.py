"""`loop` runs the steps of the feedback loop that a script can decide: the second workflow, which weighs the
`workflow feedback` issues the feature workflow's runs file and acts on the ones worth acting on
(docs/superpowers/specs/2026-11-28-feedback-loop-design.md).

No test reaches GitHub. `sitework.shell.run` is replaced by a stand-in that answers each command from what the
test gives it, in the shapes `gh` answers in, and keeps each command it was given with what it was handed to read.
"""

import unittest
from fnmatch import fnmatchcase

from sitework import issue, rules


class TheWords(unittest.TestCase):
    """The loop's comments are told apart by a first line of their own, and the paths it may never change are
    guarded from a feature as well."""

    def test_a_loop_comment_is_known_by_its_first_line_and_kind(self):
        self.assertEqual(rules.loop_kind_of("Feedback loop: graded\n\nRun: loop/2026-11-28"), "graded")
        self.assertIsNone(rules.loop_kind_of("Feedback loop: praised\n\nRun: loop/2026-11-28"))
        self.assertIsNone(rules.loop_kind_of("Site workflow: plan\n\nThe plan."))

    def test_a_loop_comment_is_not_the_owner_s_own(self):
        said = [{"body": "Feedback loop: question\n\nRun: loop/2026-11-28"}, {"body": "Yes, raise it."}]
        self.assertEqual(issue.owners_own(said), [{"body": "Yes, raise it."}])

    def test_every_path_the_loop_may_never_change_is_guarded_from_features_too(self):
        # `land` reads never before alone, and a feature's guard reads GUARDED, so each never path is in both.
        never = [pattern for patterns in rules.LOOP_NEVER.values() for pattern in patterns]
        guarded = [pattern for patterns in rules.GUARDED.values() for pattern in patterns]
        for path in (
            "docs/feedback-loop/README.md",
            "evals/feedback-loop/marks.json",
            "sitework/loop.py",
            "tests/test_sitework_loop.py",
            "sitework/rules.py",
            "sitework/guard.py",
            "site-data/boards/index.json",
        ):
            with self.subTest(path=path):
                self.assertTrue(any(fnmatchcase(path, pattern) for pattern in never))
                self.assertTrue(any(fnmatchcase(path, pattern) for pattern in guarded))


if __name__ == "__main__":
    unittest.main()
