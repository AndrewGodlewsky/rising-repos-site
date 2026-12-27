"""`branch` makes a feature's branch ready in one command, and `submit` checks the change, pushes it, and opens its
pull request in another, so that a run spends one message on each in the place of one for each step (#301).

No test reaches GitHub or changes a branch. `sitework.shell.run` is replaced by the stand-in of the revert's tests,
which answers each command from what the test gives it and keeps each command it was given.
"""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_sitework_revert import Shell

from sitework import branch, check, shell

BRANCH = "agent/27-stop-clipping-the-table"
PLAN = "https://github.com/the-owner/the-site/issues/27#issuecomment-1"
COMMENTS = "gh api repos/{owner}/{repo}/issues/27/comments"


def comment(body: str, address: str = "") -> dict:
    """A comment of the owner's account, as GitHub's API gives one."""
    return {"user": {"login": "the-owner"}, "body": body, "html_url": address}


class BranchTest(unittest.TestCase):
    def setUp(self):
        self.answers = {
            "gh repo view": {"owner": {"login": "the-owner"}},
            COMMENTS: [comment(f"Site workflow: picked up\n\nBranch: {BRANCH}\nTaken up: new.")],
            "git fetch origin": "",
            "git worktree list --porcelain": f"worktree {shell.ROOT}\nHEAD {'a' * 40}\ndetached\n",
            f"git ls-remote --heads origin {BRANCH}": "",
            f"git branch --list {BRANCH}": "",
            "git switch": "",
            "git merge": "",
            "git push": "",
        }
        self.shell = Shell(self.answers)
        self.enterContext(mock.patch.object(shell, "run", self.shell))

    def run_command(self, command: str, *arguments: str) -> tuple[int, list[str]]:
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = branch.main(command, list(arguments))
        return code, printed.getvalue().splitlines()

    def changes(self) -> list[str]:
        """The commands that change a branch or a worktree, here or on GitHub, in the order they were run."""
        kinds = ("git switch", "git -C", "git merge ", "git push", "gh pr create")
        return [line for line in self.shell.ran if line.startswith(kinds) and "status" not in line]


class Branch(BranchTest):
    def test_a_new_idea_s_branch_is_made_from_the_newest_main_and_pushed_with_its_upstream(self):
        code, _ = self.run_command("branch", "27")
        self.assertEqual(code, 0)
        self.assertEqual(
            self.changes(),
            [f"git switch --create {BRANCH} origin/main", f"git push --set-upstream origin {BRANCH}"],
        )

    def test_an_issue_taken_up_again_takes_what_github_holds_of_its_branch_and_the_newest_main(self):
        self.answers[f"git ls-remote --heads origin {BRANCH}"] = f"{'b' * 40}\trefs/heads/{BRANCH}"
        code, _ = self.run_command("branch", "27")
        self.assertEqual(code, 0)
        self.assertEqual(
            self.changes(),
            [
                f"git switch {BRANCH}",
                f"git merge --ff-only origin/{BRANCH}",
                "git merge --no-edit origin/main",
                f"git push --set-upstream origin {BRANCH}",
            ],
        )

    def test_a_worktree_that_holds_the_branch_and_no_work_is_moved_off_it_first(self):
        # Git refuses to switch to a branch another worktree holds, and a run that stopped leaves one so (#96).
        other = "C:/work/an-earlier-run"
        self.answers["git worktree list --porcelain"] += (
            f"\nworktree {other}\nHEAD {'c' * 40}\nbranch refs/heads/{BRANCH}\n"
        )
        self.answers[f"git -C {other} status --porcelain"] = ""
        self.answers[f"git -C {other} switch --detach"] = ""
        code, _ = self.run_command("branch", "27")
        self.assertEqual(code, 0)
        self.assertEqual(self.changes()[0], f"git -C {other} switch --detach")

    def test_a_worktree_that_holds_the_branch_and_work_stops_it_and_nothing_is_switched(self):
        # That work is not a run's to throw away, so the run stops for the owner (#96).
        other = "C:/work/an-earlier-run"
        self.answers["git worktree list --porcelain"] += (
            f"\nworktree {other}\nHEAD {'c' * 40}\nbranch refs/heads/{BRANCH}\n"
        )
        self.answers[f"git -C {other} status --porcelain"] = " M sitebuild/page.py"
        code, lines = self.run_command("branch", "27")
        self.assertEqual((code, self.changes()), (1, []))
        self.assertIn("Stop for the owner", lines[-1])


class Submit(BranchTest):
    def setUp(self):
        super().setUp()
        self.answers["git branch --show-current"] = BRANCH
        self.answers["git rev-list --count HEAD..origin/main"] = "0"
        self.answers["gh pr list --state open"] = []
        self.answers[COMMENTS] = [comment("Site workflow: plan\n\n## Verdict\n\nGo", PLAN)]
        self.answers["gh pr create"] = "https://github.com/the-owner/the-site/pull/41"
        self.checked = self.enterContext(mock.patch.object(check, "main", return_value=0))

    def test_it_checks_pushes_and_opens_the_pull_request_with_refs_and_the_plan_s_address(self):
        code, lines = self.run_command("submit", "27", "--title", "Stop clipping the table on phones")
        self.assertEqual((code, lines[-1]), (0, "41"))
        self.checked.assert_called_once_with("check", ["--issue", "27"])
        title = "--title Stop clipping the table on phones"
        self.assertEqual(
            self.changes(),
            [
                f"git push --set-upstream origin {BRANCH}",
                f"gh pr create --base main --head {BRANCH} {title} --body Refs #27\n\nThe plan: {PLAN}\n",
            ],
        )

    def test_a_check_that_fails_stops_it_before_anything_is_pushed(self):
        self.checked.return_value = 1
        code, _ = self.run_command("submit", "27", "--title", "Stop clipping the table on phones")
        self.assertEqual((code, self.changes()), (1, []))

    def test_run_again_with_its_pull_request_open_it_pushes_and_opens_no_other(self):
        self.answers["gh pr list --state open"] = [
            {"number": 41, "headRefName": BRANCH, "isCrossRepository": False, "state": "OPEN"}
        ]
        code, lines = self.run_command("submit", "27")
        self.assertEqual((code, lines[-1]), (0, "41"))
        self.assertEqual(self.changes(), [f"git push --set-upstream origin {BRANCH}"])

    def test_a_branch_main_has_passed_is_not_checked_and_not_pushed(self):
        # The run on #501 waited five minutes for a check of a branch it had to merge main into again (#567).
        self.answers["git rev-list --count HEAD..origin/main"] = "3"
        code, lines = self.run_command("submit", "27", "--title", "Stop clipping the table on phones")
        self.assertEqual((code, self.changes()), (1, []))
        self.checked.assert_not_called()
        self.assertIn("main has 3 commits this branch does not hold", lines[-1])

    def main_moves_during_the_check(self, merge: str | shell.Failed) -> None:
        """Main gains a commit while the check runs, and `merge` is how git answers a merge of it into the branch."""

        def moved(*arguments) -> int:
            self.answers["git rev-list --count HEAD..origin/main"] = "1"
            self.answers["git merge-tree --write-tree"] = merge
            return 0

        self.checked.side_effect = moved

    def test_a_branch_main_passed_while_the_check_ran_is_pushed_when_the_two_merge_and_told_to_hold_main_first(self):
        # On #721 the check passed four times, and main had moved by its end each time, so nothing was pushed.
        self.main_moves_during_the_check("d" * 40)
        code, lines = self.run_command("submit", "27", "--title", "Stop clipping the table on phones")
        self.assertEqual((code, lines[-1]), (0, "41"))
        self.assertEqual(self.changes()[0], f"git push --set-upstream origin {BRANCH}")
        self.assertIn("main has 1 commit this branch does not hold", lines[0])
        self.assertIn("Merge origin/main before `sitework ship`", lines[0])

    def test_a_branch_in_conflict_with_what_main_gained_while_the_check_ran_is_not_pushed(self):
        # GitHub starts no job for a pull request in conflict, so the push would be of a head nothing can judge.
        self.main_moves_during_the_check(shell.Failed(f"git merge-tree: exit 1\n{'d' * 40}\nREADME.md"))
        code, lines = self.run_command("submit", "27", "--title", "Stop clipping the table on phones")
        self.assertEqual((code, self.changes()), (1, []))
        self.assertIn("failed after the check", lines[0])
        self.assertEqual(lines[-1], "README.md")

    def test_run_again_with_a_file_for_the_body_it_writes_the_open_pull_request_s_body_again(self):
        # The pull request of #602 gave the first build's figures after the mend had changed them (#567).
        # The newer of the two is of another branch that cites the issue, as a mend the owner directs is.
        self.answers["gh pr list --state open"] = [
            {"number": 41, "headRefName": BRANCH, "isCrossRepository": False, "state": "OPEN"},
            {"number": 43, "headRefName": "agent/27-a-mend", "isCrossRepository": False, "state": "OPEN"},
        ]
        self.answers["gh pr edit"] = ""
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder / "body.md").write_text("Search grew by 1,168 bytes.\n", encoding="utf-8")
        code, lines = self.run_command("submit", "27", "--body-file", str(folder / "body.md"))
        self.assertEqual((code, lines[-1]), (0, "41"))
        self.assertIn(
            f"gh pr edit 41 --body Refs #27\n\nThe plan: {PLAN}\n\nSearch grew by 1,168 bytes.\n", self.shell.ran
        )

    def test_a_checkout_on_a_branch_that_is_not_the_issue_s_is_neither_checked_nor_pushed(self):
        self.answers["git branch --show-current"] = "main"
        code, _ = self.run_command("submit", "27", "--title", "Stop clipping the table on phones")
        self.assertEqual((code, self.changes()), (1, []))
        self.checked.assert_not_called()

    def test_more_for_the_body_follows_refs_and_the_plan(self):
        # A view reached by a query is pictured by hand, and its pictures are linked from the body (#229).
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder / "body.md").write_text("The cards: ![cards](https://example.invalid/cards.png)\n", encoding="utf-8")
        self.run_command("submit", "27", "--title", "Show the cards", "--body-file", str(folder / "body.md"))
        self.assertTrue(
            self.changes()[-1].endswith(
                "The plan: " + PLAN + "\n\nThe cards: ![cards](https://example.invalid/cards.png)\n"
            )
        )


if __name__ == "__main__":
    unittest.main()
