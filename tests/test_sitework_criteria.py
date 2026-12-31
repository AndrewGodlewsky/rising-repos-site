"""Every criterion of a feature's plan has a proof that passed: `python -m sitework criteria`.

Each test writes a plan, and has it judged against a git repository of its own, in a temporary folder, whose tests
need nothing but Python. No test reaches GitHub: where a plan is read from an issue, a stand-in answers for
GitHub's CLI.
"""

import contextlib
import io
import json
import unittest
from unittest import mock

from test_sitework_guard import RepositoryTest, said

from sitework import criteria, newtests, shell

SUMS = "tests/test_sums.py"
FOUR = f"{SUMS}::Sums::test_two_and_two_make_four"
FIVE = f"{SUMS}::Sums::test_two_and_two_make_five"
TESTS = """\
import unittest


class Sums(unittest.TestCase):
    def test_two_and_two_make_four(self):
        self.assertEqual(2 + 2, 4)

    def test_two_and_two_make_five(self):
        self.assertEqual(2 + 2, 5)

    @unittest.skip("it is switched off")
    def test_it_is_switched_off(self):
        self.assertEqual(2 + 2, 4)

    def test_it_skips_itself(self):
        self.skipTest("there is nothing to start from")

    @unittest.expectedFailure
    def test_it_is_expected_to_fail(self):
        self.assertEqual(2 + 2, 5)


class Idle(unittest.TestCase):
    def run(self, result=None):
        return result

    def test_it_is_never_run(self):
        self.assertEqual(2 + 2, 5)
"""
"""The agents' tests at HEAD: one that passes, one that fails, and four that do neither. Two are skipped, one fails
as it is expected to, and one is in a class that runs none of its tests. unittest exits with 0 after each of the
four."""

READER = "owner_tests/test_reader.py"
FINDS = f"{READER}::AReader::test_a_reader_finds_the_board"
OWNERS = """\
import unittest


class AReader(unittest.TestCase):
    def test_a_reader_finds_the_board(self):
        self.assertTrue(True)
"""

SITE = {
    "sitebuild/__init__.py": "",
    "sitebuild/__main__.py": """\
import pathlib, sys
if "--no-share-images" in sys.argv:
    sys.exit("a reader's whole site was not asked for")
out = pathlib.Path(sys.argv[1])
out.mkdir()
(out / "index.html").write_text(pathlib.Path(sys.argv[3], "board.txt").read_text())
""",
    "site-data/board.txt": "forks 12",
}
"""A site that is built from one real board day, which has the forks the made-up boards lack. It is built with its
share images or not at all, since the owner's tests read them."""
FORKS = "owner_tests/test_forks.py"
READS_FORKS = f"{FORKS}::Forks::test_a_reader_sees_%s"
READS = """\
import os, unittest, urllib.request


class Forks(unittest.TestCase):
    def of(self, words):
        if "SITE" not in os.environ:
            self.skipTest("the made-up boards carry no forks")
        page = urllib.request.urlopen(os.environ["SITE"] + "/").read().decode()
        if words == "stars":
            self.skipTest("the board day has no stars")
        self.assertIn(words, page)

    def test_a_reader_sees_forks(self):
        self.of("forks 12")

    def test_a_reader_sees_the_rank(self):
        self.of("rank 1")

    def test_a_reader_sees_stars(self):
        self.of("stars")
"""
"""The owner's tests of what only a real board day holds. Each skips itself on the made-up boards, and one on this
board day too."""

OWNER = "the-owner"
"""The account that owns the repository, as the stand-in for GitHub's CLI gives it."""

LOOKED_AT = "looked at: the sum on a screen 360 pixels wide"
PROVEN = {1: f"`{FOUR}`", 2: LOOKED_AT, 3: f"A reader finds it: `{FINDS}`"}
"""A proof for each criterion of the plan below."""


def plan(proofs: dict[int, str]) -> str:
    """A plan with three criteria, in the form docs/workflow/maker.md gives the workflow's comment on an issue,
    and a row for each of `proofs`."""
    rows = "\n".join(f"| {number} | {proof} |" for number, proof in proofs.items())
    return f"""\
Site workflow: plan

## Verdict
Go

## What changes for a reader
A reader sees the sum of two numbers.

## Criteria
1. Given two and two, when the page is built, then their sum is shown.
2. The sum reads well on a narrow screen,
   and on a wide one.
3. A reader finds the board.

## How each is proven
| # | Proof |
| --- | --- |
{rows}

## Out of scope
1. Any other sum.
"""


class TheCriteria(RepositoryTest):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(shell, "ROOT", self.root))
        self.commit({SUMS: TESTS, READER: OWNERS, "owner_tests/__init__.py": ""})

    def criteria(self, proofs: dict[int, str]) -> tuple[int, list[str]]:
        """What the command says of a plan in a file, with a row for each of `proofs`."""
        (self.root / "plan.md").write_text(plan(proofs), encoding="utf-8", newline="\n")
        return said(criteria.main, "criteria", "--plan", str(self.root / "plan.md"))

    def github_answers(self, *comments: tuple[str, str]) -> list[tuple[str, ...]]:
        """Have a stand-in answer for GitHub's CLI with these comments on the issue, each the account that wrote it
        and its body, the oldest first as GitHub lists them. Gives the list that each command the stand-in was asked
        is added to."""
        asked, run = [], shell.run

        def stand_in(*command: str, **options) -> str:
            if command[0] != "gh":
                return run(*command, **options)
            asked.append(command)
            if command[1:3] == ("repo", "view"):
                return json.dumps({"owner": {"login": OWNER}})
            return json.dumps([{"user": {"login": account}, "body": body} for account, body in comments])

        self.enterContext(mock.patch.object(shell, "run", stand_in))
        return asked

    def test_a_plan_whose_every_criterion_has_a_proof_that_passes_is_proven(self):
        self.assertEqual(
            self.criteria(PROVEN), (0, [f"1: proven by {FOUR}", f"2: {LOOKED_AT}", f"3: proven by {FINDS}"])
        )

    def test_a_criterion_with_no_row_is_not_proven(self):
        code, lines = self.criteria({1: PROVEN[1], 3: PROVEN[3]})
        self.assertEqual((code, lines[1]), (1, "2: not proven: no row of the table says how it is proven"))

    def test_a_test_that_fails_is_not_proven(self):
        code, lines = self.criteria({**PROVEN, 1: f"`{FIVE}`"})
        self.assertEqual(
            (code, lines), (1, [f"1: not proven: {FIVE} fails", f"2: {LOOKED_AT}", f"3: proven by {FINDS}"])
        )

    def test_a_test_that_is_skipped_is_not_proven(self):
        # unittest ends such a run with "OK (skipped=1)" and exits with 0, though the test showed nothing.
        for name in ("test_it_is_switched_off", "test_it_skips_itself"):
            with self.subTest(name=name):
                code, lines = self.criteria({**PROVEN, 1: f"`{SUMS}::Sums::{name}`"})
                self.assertEqual((code, lines[0]), (1, f"1: not proven: {SUMS}::Sums::{name} is skipped"))

    def test_a_test_that_fails_as_it_was_expected_to_is_not_proven(self):
        code, lines = self.criteria({**PROVEN, 1: f"`{SUMS}::Sums::test_it_is_expected_to_fail`"})
        self.assertEqual((code, lines[0]), (1, f"1: not proven: {SUMS}::Sums::test_it_is_expected_to_fail fails"))

    def test_a_test_that_was_never_run_is_not_proven(self):
        code, lines = self.criteria({**PROVEN, 1: f"`{SUMS}::Idle::test_it_is_never_run`"})
        self.assertEqual((code, lines[0]), (1, f"1: not proven: {SUMS}::Idle::test_it_is_never_run fails"))

    def test_every_test_a_row_names_has_to_pass(self):
        self.assertEqual(self.criteria({**PROVEN, 1: f"`{FOUR}` and `{FINDS}`"})[1][0], f"1: proven by {FOUR}, {FINDS}")
        code, lines = self.criteria({**PROVEN, 1: f"`{FOUR}` and `{FIVE}`"})
        self.assertEqual((code, lines[0]), (1, f"1: not proven: {FIVE} fails"))

    def test_a_row_that_proves_nothing_does_not_hide_behind_another_row_of_its_criterion(self):
        # The plan of #495 had two rows for one criterion, and the later took the earlier one's place unsaid. Read as
        # one text, each of these pairs passed on the row that is proven, or on what the two spell together:
        # a "looked at:" with nothing after it took the next row's words for what was looked at (#334).
        unproven = 'its row names no test, and nothing that was looked at, written "looked at:" with the colon at once'
        pairs = ((f"`{FOUR}`", "to be written"), (f"`{FOUR}`", f"`{SUMS}::test_four`"), ("looked at:", "to be written"))
        for first, second in (*pairs, *((second, first) for first, second in pairs)):
            with self.subTest(first=first, second=second):
                rows = plan(PROVEN).replace(f"| 1 | {PROVEN[1]} |", f"| 1 | {first} |\n| 1 | {second} |")
                (self.root / "plan.md").write_text(rows, encoding="utf-8", newline="\n")
                code, lines = said(criteria.main, "criteria", "--plan", str(self.root / "plan.md"))
                self.assertEqual(code, 1)
                self.assertTrue(lines[0].startswith(f"1: not proven: {unproven}"), lines[0])

    def test_a_row_the_table_s_form_does_not_hold_is_named_and_does_not_hide_behind_one_that_is_proven(self):
        # Each was dropped without a word, so the proven row beside it passed the criterion alone (#334).
        alone = (f"| 1 | `{FIVE}`", f"| 1b | `{FIVE}` |", f"1 | `{FIVE}` |", f"| one | `{FIVE}` |")
        several = (f"| 1, 2b | `{FIVE}` |", f"| 1, | `{FIVE}` |", f"| 1 2 | `{FIVE}` |", f"1, 2 | `{FIVE}` |")
        for row in (*alone, *several):
            with self.subTest(row=row):
                rows = plan(PROVEN).replace(f"| 1 | {PROVEN[1]} |", f"| 1 | {PROVEN[1]} |\n{row}")
                (self.root / "plan.md").write_text(rows, encoding="utf-8", newline="\n")
                code, lines = said(criteria.main, "criteria", "--plan", str(self.root / "plan.md"))
                self.assertEqual(code, 1)
                self.assertTrue(lines[0].startswith("not proven: ") and lines[0].endswith(row), lines[0])
                self.assertEqual(lines[1], f"1: proven by {FOUR}")

    def test_a_row_that_names_several_criteria_counts_for_each(self):
        # The maker of #775 wrote one test's row for two criteria, and both were then said to have no row (#799).
        def judged(proof: str) -> tuple[int, list[str]]:
            rows = plan({3: PROVEN[3]}).replace("| --- | --- |\n", f"| --- | --- |\n| 1, 2 | {proof} |\n")
            (self.root / "plan.md").write_text(rows, encoding="utf-8", newline="\n")
            return said(criteria.main, "criteria", "--plan", str(self.root / "plan.md"))

        self.assertEqual(
            judged(f"`{FOUR}`"), (0, [f"1: proven by {FOUR}", f"2: proven by {FOUR}", f"3: proven by {FINDS}"])
        )
        code, lines = judged(f"`{FIVE}`")
        self.assertEqual((code, lines[:2]), (1, [f"{number}: not proven: {FIVE} fails" for number in (1, 2)]))

    def test_a_test_that_proves_two_criteria_is_run_once(self):
        with mock.patch.object(newtests, "outcome", return_value=newtests.PASSED) as outcome:
            code, _ = self.criteria({1: f"`{FOUR}`", 2: f"`{FOUR}`", 3: LOOKED_AT})
        self.assertEqual((code, outcome.mock_calls), (0, [mock.call(FOUR, None)]))

    def test_an_owner_s_test_the_made_up_boards_skip_proves_its_criterion_when_it_passes_on_the_published_boards(self):
        # The plans of #495, #458, and #675 could not cite one, and gave the run by hand in prose (#585, #677).
        self.commit({**SITE, FORKS: READS})
        forks = READS_FORKS % "forks"
        code, lines = self.criteria({**PROVEN, 1: f"`{forks}`"})
        self.assertEqual((code, lines[0]), (0, f"1: proven by {forks} on the published boards"))

    def test_an_owner_s_test_that_fails_on_the_published_boards_or_is_skipped_there_too_proves_nothing(self):
        self.commit({**SITE, FORKS: READS})
        for sees, how in (("the_rank", "fails on the published boards"), ("stars", "is skipped, on the published")):
            with self.subTest(sees=sees):
                test = READS_FORKS % sees
                code, lines = self.criteria({**PROVEN, 1: f"`{test}`"})
                self.assertEqual(code, 1)
                self.assertTrue(lines[0].startswith(f"1: not proven: {test} {how}"), lines[0])

    def test_what_was_looked_at_may_begin_its_row_with_a_capital(self):
        with mock.patch.object(newtests, "outcome", return_value=newtests.PASSED):
            code, lines = self.criteria({**PROVEN, 2: "Looked at: the sum, on a telephone"})
        self.assertEqual((code, lines[1]), (0, "2: Looked at: the sum, on a telephone"))

    def test_a_test_that_is_not_at_head_is_not_proven_and_is_not_run(self):
        # The second of these is in the working folder, where it would pass, and no commit holds it.
        missing, uncommitted = (
            f"{SUMS}::Sums::test_it_is_not_there",
            "tests/test_later.py::Sums::test_two_and_two_make_four",
        )
        (self.root / "tests" / "test_later.py").write_text(TESTS, encoding="utf-8", newline="\n")
        with mock.patch.object(newtests, "command", side_effect=AssertionError("a test was run")):
            code, lines = self.criteria({1: f"`{missing}`", 2: f"`{uncommitted}`", 3: f"`{READER}::Gone::test_it`"})
        self.assertEqual(
            (code, lines),
            (
                1,
                [
                    f"1: not proven: {missing} is not at HEAD",
                    f"2: not proven: {uncommitted} is not at HEAD",
                    f"3: not proven: {READER}::Gone::test_it is not at HEAD",
                ],
            ),
        )

    def test_a_plan_that_names_a_test_under_the_wrong_class_is_told_the_class_it_is_in(self):
        # The plan of #270 named a test under a class of its file that does not hold it, and the words said only
        # that the test was not at HEAD, so the maker looked for a missing test (#334).
        misplaced = f"{SUMS}::Idle::test_two_and_two_make_four"
        code, lines = self.criteria({**PROVEN, 1: f"`{misplaced}`"})
        self.assertEqual((code, lines[0]), (1, f"1: not proven: {misplaced} is not at HEAD; the file has it as {FOUR}"))

    def test_a_row_that_names_no_test_and_nothing_that_was_looked_at_is_not_proven(self):
        # The row of #35 put words between "looked at" and its colon, and the refusal did not say the form it reads.
        unproven = 'its row names no test, and nothing that was looked at, written "looked at:" with the colon at once'
        code, lines = self.criteria({1: "The tests pass.", 2: "looked at:", 3: f"`{SUMS}`"})
        self.assertEqual((code, lines), (1, [f"{number}: not proven: {unproven}" for number in (1, 2, 3)]))
        code, lines = self.criteria({**PROVEN, 2: "looked at, at Confirm: the sum on a screen 360 pixels wide"})
        self.assertEqual((code, lines[1]), (1, f"2: not proven: {unproven}"))

    def test_a_plan_with_no_criteria_is_not_proven(self):
        unlisted = "Site workflow: plan\n\n## How each is proven\n| 1 | looked at: it |\n\n## Out of scope\n1. A sum.\n"
        (self.root / "plan.md").write_text(unlisted, encoding="utf-8", newline="\n")
        self.assertEqual(
            said(criteria.main, "criteria", "--plan", str(self.root / "plan.md")),
            (1, ['the plan has no numbered criterion under "## Criteria"']),
        )

    def test_the_plan_of_an_issue_is_the_newest_plan_the_owners_account_posted(self):
        asked = self.github_answers(
            (OWNER, plan({1: f"`{FIVE}`"})),
            (OWNER, plan(PROVEN)),
            (OWNER, "The owner's own words.\n\n## Criteria\n\n1. Another thing.\n"),
            (OWNER, "Site workflow: review\n\n## Criteria\n\n1. Read by the reviewer.\n"),
        )
        code, lines = said(criteria.main, "criteria", "--issue", "12")
        self.assertEqual((code, lines), (0, [f"1: proven by {FOUR}", f"2: {LOOKED_AT}", f"3: proven by {FINDS}"]))
        self.assertEqual(
            asked,
            [
                ("gh", "repo", "view", "--json", "owner"),
                ("gh", "api", "repos/{owner}/{repo}/issues/12/comments?per_page=100", "--paginate"),
            ],
        )

    def test_a_plan_that_another_account_posted_counts_for_nothing(self):
        # The repository is public, so anyone can comment on an issue, and a plan whose every proof is something
        # looked at would pass a change that proves nothing.
        self.github_answers(
            (OWNER, plan({**PROVEN, 1: f"`{FIVE}`"})),
            ("a-stranger", plan({1: LOOKED_AT, 2: LOOKED_AT, 3: LOOKED_AT})),
        )
        code, lines = said(criteria.main, "criteria", "--issue", "12")
        self.assertEqual((code, lines[0]), (1, f"1: not proven: {FIVE} fails"))

    def test_an_issue_with_no_plan_is_not_proven(self):
        self.github_answers((OWNER, "Site workflow: picked up"), (OWNER, "Go on."), ("a-stranger", plan(PROVEN)))
        self.assertEqual(
            said(criteria.main, "criteria", "--issue", "12"),
            (1, ['issue 12 has no comment that begins "Site workflow: plan"']),
        )

    def test_it_takes_a_plan_or_an_issue_and_not_both_and_not_neither(self):
        for arguments in ([], ["--plan", "plan.md", "--issue", "12"]):
            with self.subTest(arguments=arguments), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as stopped:
                    criteria.main("criteria", arguments)
                self.assertEqual(stopped.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
