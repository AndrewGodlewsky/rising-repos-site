"""Each test a change adds is run on the code before the change, where it has to fail: `python -m sitework new-tests`.

Each test commits a change to a git repository of its own, in a temporary folder, whose tests need nothing but
Python. The command runs them there as it runs this repository's: the agents' tests with their folder on the path,
and the owner's tests as modules of theirs.
"""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_sitework_criteria import FORKS, READS, READS_FORKS, SITE
from test_sitework_guard import RepositoryTest, said

from sitework import issue, newtests, shell

PRODUCT = "def double(number):\n    return number * 2\n"
TRIPLE = "\n\ndef triple(number):\n    return number * 3\n"

SUMS = "tests/test_sums.py"
TESTS = """\
import unittest

from helpers import VALUE

import product


class Doubling(unittest.TestCase):
    def test_it_doubles_a_number(self):
        self.assertEqual(product.double(VALUE), 4)
"""
"""One of the agents' tests, which reads the helpers beside it as this repository's tests do."""

READER = "owner_tests/test_reader.py"
OWNERS = """\
import unittest

from owner_tests.site import ADDRESS


class AReader(unittest.TestCase):
    def test_a_reader_finds_the_board(self):
        self.assertEqual(ADDRESS, "/")
"""
"""One of the owner's tests, which reads a module of its own folder."""

TRIPLES = "\n    def test_it_triples(self):\n        self.assertEqual(product.triple(VALUE), 6)\n"
"""A test of what the change adds. Its name begins another test's name, and only the one named may be run."""

TRIPLES_NOUGHT = "\n    def test_it_triples_nought(self):\n        self.assertEqual(product.triple(0), 0)\n"
DOUBLES_NOUGHT = "\n    def test_it_doubles_nought(self):\n        self.assertEqual(product.double(0), 0)\n"
"""A test that the code passed before the change."""


PLAN = """\
## Criteria
1. Given a number, when it is tripled, then it is three times as large.
2. Given nought, when it is doubled, then it is nought, as it was.

## How each is proven
| # | Proof |
| --- | --- |
| 1 | {first}`tests/test_sums.py::Doubling::test_it_triples` |
| 2 | {second}`tests/test_sums.py::Doubling::test_it_doubles_nought` |
"""
"""A plan whose second criterion keeps something as it was. A test names the mark its row begins with."""
MARK = "stays the same: "


class TheNewTests(RepositoryTest):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(shell, "ROOT", self.root))
        agents = {SUMS: TESTS, "tests/helpers.py": "VALUE = 2\n"}
        owners = {READER: OWNERS, "owner_tests/__init__.py": "", "owner_tests/site.py": 'ADDRESS = "/"\n'}
        self.on_main({"product.py": PRODUCT, **agents, **owners})

    def new_tests(self, *arguments: str) -> tuple[int, list[str]]:
        return said(newtests.main, "new-tests", *arguments)

    def checkouts(self) -> int:
        """How many checkouts the repository has: its own folder, and each worktree made from it."""
        return shell.git("worktree", "list", "--porcelain").count("worktree ")

    def with_plan(self, first: str = "", second: str = "") -> tuple[int, list[str]]:
        """Run the command on a change that adds a test of something new and a test the code passed before, with
        a plan in which each test's row begins with the mark it is given."""
        self.commit({"product.py": PRODUCT + TRIPLE, SUMS: TESTS + TRIPLES + DOUBLES_NOUGHT})
        plan = Path(self.enterContext(tempfile.TemporaryDirectory())) / "plan.md"
        plan.write_text(PLAN.format(first=first, second=second), encoding="utf-8")
        return self.new_tests("--plan", str(plan))

    def test_a_test_the_plan_marks_as_holding_what_stays_the_same_may_pass_on_the_code_before(self):
        # On #27 the criterion that the table is as it was from 768 px up could be given no test (#52).
        self.assertEqual(
            self.with_plan(second=MARK),
            (
                0,
                [
                    f"fails before: {SUMS}::Doubling::test_it_triples",
                    f"passes before, as the plan says of what stays the same: {SUMS}::Doubling::test_it_doubles_nought",
                ],
            ),
        )

    def test_a_test_the_plan_names_without_the_mark_is_still_held_to_failing_on_the_code_before(self):
        code, lines = self.with_plan()
        self.assertEqual(code, 1)
        self.assertIn(f"passes before, so it proves nothing: {SUMS}::Doubling::test_it_doubles_nought", lines)

    def test_a_test_the_plan_marks_that_fails_on_the_code_before_does_not_hold_what_stayed_the_same(self):
        code, lines = self.with_plan(first=MARK, second=MARK)
        self.assertEqual(code, 1)
        self.assertIn(
            f"fails before, though the plan says it holds what stays the same: {SUMS}::Doubling::test_it_triples",
            lines,
        )

    def test_a_new_test_that_no_row_of_the_plan_names_is_told_and_fails_the_check(self):
        # A test outside the plan reached the review of #477, which nothing had compared with the plan (#482).
        self.commit({"product.py": PRODUCT + TRIPLE, SUMS: TESTS + TRIPLES + TRIPLES_NOUGHT})
        plan = Path(self.enterContext(tempfile.TemporaryDirectory())) / "plan.md"
        plan.write_text(PLAN.format(first="", second=MARK), encoding="utf-8")
        code, lines = self.new_tests("--plan", str(plan))
        self.assertEqual(code, 1)
        outside = [line for line in lines if line.startswith("in no row of the plan")]
        self.assertEqual(
            outside,
            [f"in no row of the plan, which has to say what it proves: {SUMS}::Doubling::test_it_triples_nought"],
        )

    def test_a_new_owner_s_test_the_made_up_boards_skip_is_run_on_the_published_boards_as_the_code_before_builds_them(
        self,
    ):
        # Skipped, it would be said to fail before whatever it holds, which proves nothing of it (#585).
        built = SITE["sitebuild/__main__.py"]
        self.on_main(SITE)
        self.commit({"sitebuild/__main__.py": built.replace(".read_text()", '.read_text() + " rank 1"'), FORKS: READS})
        passes = f"passes before, so it proves nothing: {READS_FORKS % 'forks'}"
        others = [
            f"fails before: {READS_FORKS % 'the_rank'}",
            f"is skipped before, on the published boards too, so it proves nothing: {READS_FORKS % 'stars'}",
        ]
        self.assertEqual(self.new_tests(), (1, [passes, *others]))
        # The one that is skipped fails the command by itself.
        self.commit({FORKS: READS.replace("def test_a_reader_sees_forks", "def reader_sees_forks")})
        self.assertEqual(self.new_tests(), (1, others))

    def on_the_loops_branch(self, taken_out: str) -> tuple[int, list[str]]:
        """Run the command for the group of #232 on a branch that holds the group of #189, whose plan marks a test the
        code passed before, and whose commit's body holds `taken_out`."""
        self.commit({"product.py": PRODUCT + TRIPLE, SUMS: TESTS + TRIPLES + DOUBLES_NOUGHT})
        shell.git("commit", "--quiet", "--amend", "--message", f"Hold nought\n\n{taken_out}\n\nRefs #189, #134")
        plans = {189: PLAN.format(first="", second=MARK), 232: "Another group's plan."}
        said_on = {
            number: [{"body": f"Feedback loop: plan\n\nRun: loop/2026-11-28\n\n{plan}"}]
            for number, plan in plans.items()
        }
        with (
            mock.patch.object(issue, "owner", return_value="the-owner"),
            mock.patch.object(issue, "comments", side_effect=lambda number, owner: said_on[number]),
        ):
            return self.new_tests("--loop", "232")

    def test_the_plan_of_each_group_on_the_loop_s_branch_says_which_tests_hold_what_stays_the_same(self):
        # A finding a review left standing is mended with a test of code that is right already, and the check of
        # every later group read that test too, and refused it (#478).
        code, lines = self.on_the_loops_branch(
            f"Taken out for `{SUMS}::Doubling::test_it_doubles_nought`: the product, and it gave 2 and not 0."
        )
        self.assertEqual(code, 0, lines)

    def test_a_test_of_the_loop_s_that_passes_before_is_refused_until_a_commit_says_how_it_failed(self):
        # Such a test is never seen to fail by a script, so the loop's commit has to say what showed that it can.
        code, lines = self.on_the_loops_branch("It holds nought.")
        self.assertEqual(code, 1)
        self.assertIn(
            "passes before, and no commit says how it failed with its condition taken out: "
            f"{SUMS}::Doubling::test_it_doubles_nought",
            lines,
        )

    def test_a_change_that_adds_no_test_says_so_and_passes(self):
        self.commit({"product.py": PRODUCT + TRIPLE, SUMS: TESTS.replace("VALUE), 4", "VALUE), 4.0")})
        self.assertEqual(self.new_tests(), (0, ["the change adds no test"]))

    def test_a_new_test_that_fails_on_the_code_before_passes(self):
        self.commit({"product.py": PRODUCT + TRIPLE, SUMS: TESTS + TRIPLES})
        self.assertEqual(self.new_tests(), (0, [f"fails before: {SUMS}::Doubling::test_it_triples"]))

    def test_a_new_test_that_passes_on_the_code_before_proves_nothing_whatever_the_others_do(self):
        self.commit({"product.py": PRODUCT + TRIPLE, SUMS: TESTS + TRIPLES + DOUBLES_NOUGHT + TRIPLES_NOUGHT})
        self.assertEqual(
            self.new_tests(),
            (
                1,
                [
                    f"fails before: {SUMS}::Doubling::test_it_triples",
                    f"passes before, so it proves nothing: {SUMS}::Doubling::test_it_doubles_nought",
                    f"fails before: {SUMS}::Doubling::test_it_triples_nought",
                ],
            ),
        )

    def test_a_new_test_that_is_skipped_on_the_code_before_did_not_pass_there(self):
        # A skipped test did not pass, so it is not said to pass before. It proves nothing after the change either,
        # and `criteria` is what says so, of a test that a criterion names.
        skipped = '\n    @unittest.skip("the code is not there yet")\n    def test_it_triples(self):\n        pass\n'
        self.commit({"product.py": PRODUCT + TRIPLE, SUMS: TESTS + skipped})
        self.assertEqual(self.new_tests(), (0, [f"fails before: {SUMS}::Doubling::test_it_triples"]))

    def test_a_test_under_a_new_class_is_new_though_its_name_is_not(self):
        again = "\n\nclass DoublingAgain(unittest.TestCase):\n    def test_it_doubles_a_number(self):\n        pass\n"
        self.commit({SUMS: TESTS + again})
        self.assertEqual(
            self.new_tests(),
            (1, [f"passes before, so it proves nothing: {SUMS}::DoublingAgain::test_it_doubles_a_number"]),
        )

    def test_a_new_test_runs_beside_the_helpers_as_the_change_has_them(self):
        # The test reads a name the change added to the helpers, and would fail for want of it and of nothing else.
        more = TESTS.replace("VALUE", "OTHER").replace("4)", "6)").replace("Doubling", "DoublingAnother")
        self.commit({"tests/helpers.py": "VALUE = 2\nOTHER = 3\n", "tests/test_more.py": more})
        self.assertEqual(
            self.new_tests(),
            (1, ["passes before, so it proves nothing: tests/test_more.py::DoublingAnother::test_it_doubles_a_number"]),
        )

    def test_one_of_the_owners_tests_is_run_as_a_module_of_its_folder(self):
        added = (
            '\n    def test_a_reader_finds_it_at_the_root(self):\n        self.assertTrue(ADDRESS.startswith("/"))\n'
        )
        self.commit({READER: OWNERS + added})
        self.assertEqual(
            self.new_tests(),
            (1, [f"passes before, so it proves nothing: {READER}::AReader::test_a_reader_finds_it_at_the_root"]),
        )

    def test_a_test_that_prints_a_character_outside_ascii_is_judged_as_any_other(self):
        # On Windows a Python that writes to no terminal has no way to write an arrow unless it is told to write
        # UTF-8, as `shell.run` tells it. Otherwise the test would end in that error, and be taken to fail.
        prints = "\n    def test_it_prints_an_arrow(self):\n        print(chr(183), chr(8594))\n"
        self.commit({SUMS: TESTS + prints})
        self.assertEqual(
            self.new_tests(), (1, [f"passes before, so it proves nothing: {SUMS}::Doubling::test_it_prints_an_arrow"])
        )

    def test_it_reads_the_change_between_the_two_commits_it_is_given(self):
        first = self.commit({"product.py": PRODUCT + TRIPLE, SUMS: TESTS + TRIPLES})
        second = self.commit({SUMS: TESTS + TRIPLES + TRIPLES_NOUGHT})
        self.assertEqual(
            self.new_tests("--base", first, "--head", second),
            (1, [f"passes before, so it proves nothing: {SUMS}::Doubling::test_it_triples_nought"]),
        )

    def test_the_checkout_of_the_code_before_is_removed_and_the_working_folder_is_left_as_it_was(self):
        feature = self.commit({"product.py": PRODUCT + TRIPLE, SUMS: TESTS + TRIPLES})
        self.new_tests()
        self.assertEqual(self.checkouts(), 1)
        self.assertEqual(shell.git("status", "--porcelain"), "")
        self.assertEqual(shell.git("rev-parse", "HEAD"), feature)

    def test_the_checkout_of_the_code_before_is_removed_after_an_error_too(self):
        self.commit({"product.py": PRODUCT + TRIPLE, SUMS: TESTS + TRIPLES})
        seen = []

        def breaks(test: str) -> list[str]:
            seen.append(self.checkouts())
            raise RuntimeError("the run of a test broke")

        with mock.patch.object(newtests, "command", breaks), self.assertRaises(RuntimeError):
            self.new_tests()
        self.assertEqual((seen, self.checkouts()), ([2], 1))

    def test_the_command_that_runs_a_test_can_be_replaced(self):
        self.commit({"product.py": PRODUCT + TRIPLE, SUMS: TESTS + TRIPLES})
        with mock.patch.object(newtests, "command", lambda test: [sys.executable, "-c", "raise SystemExit(0)"]):
            self.assertEqual(
                self.new_tests(), (1, [f"passes before, so it proves nothing: {SUMS}::Doubling::test_it_triples"])
            )


if __name__ == "__main__":
    unittest.main()
