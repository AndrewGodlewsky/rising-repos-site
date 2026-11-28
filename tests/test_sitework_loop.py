"""`loop` runs the steps of the feedback loop that a script can decide: the second workflow, which weighs the
`workflow feedback` issues the feature workflow's runs file and acts on the ones worth acting on
(docs/superpowers/specs/2026-11-28-feedback-loop-design.md).

No test reaches GitHub. `sitework.shell.run` is replaced by a stand-in that answers each command from what the
test gives it, in the shapes `gh` answers in, and keeps each command it was given with what it was handed to read.
"""

import contextlib
import io
import json
import tempfile
import unittest
from datetime import date
from fnmatch import fnmatchcase
from pathlib import Path
from unittest import mock

from sitework import issue, loop, pickup, rules, shell

MAIN = "5d6b1b8" + "0" * 33
"""The head of main the tests read, by all of its 40 digits."""
TODAY = date(2026, 11, 28)
OWNER = {"owner": {"login": "the-owner"}}


class Shell:
    """Stands in for `sitework.shell.run`. A command is answered by the answer whose words it begins with, the
    longest of them when several do, and a command with no answer fails the test. An answer that is not text is
    given as the JSON `gh` would print, and one that is an error is raised. A list of answers is given one at a
    time, the last of them from then on."""

    def __init__(self, answers: dict):
        self.answers = answers
        self.ran = []
        self.words = []
        self.stdin = {}

    def __call__(self, *command, cwd=None, check=True, stdin=None, **_):
        line = " ".join(command)
        self.ran.append(line)
        self.words.append(command)
        self.stdin[line] = stdin
        starts = [start for start in self.answers if line.startswith(start)]
        if not starts:
            raise AssertionError(f"the test gave no answer for: {line}")
        answer = self.answers[max(starts, key=len)]
        if isinstance(answer, list) and answer and isinstance(answer[0], Turn):
            answer = (answer.pop(0) if len(answer) > 1 else answer[0]).value
        if isinstance(answer, Exception):
            raise answer
        return answer if isinstance(answer, str) else json.dumps(answer)

    def changes(self) -> list[str]:
        """The commands that were run and change something: every one but a reading."""
        reading = ("gh issue list", "gh issue view", "gh pr list", "gh pr view", "gh repo view", "git ", "gh api repos")
        return [line for line in self.ran if not line.startswith(reading)]

    def given(self, start: str, option: str) -> list[str]:
        """Each value the one command that begins with `start` was given for `option`."""
        (command,) = [words for words in self.words if " ".join(words).startswith(start)]
        return [command[at + 1] for at, word in enumerate(command) if word == option]

    def read(self, start: str) -> str:
        """What the one command that begins with `start` was handed to read."""
        (line,) = [line for line in self.ran if line.startswith(start)]
        return self.stdin[line]


class Turn:
    """One answer of several that a command gets in turn."""

    def __init__(self, value):
        self.value = value


def comment(body: str, login: str = "the-owner", created: str = "2026-11-27T10:00:00Z") -> dict:
    """A comment, as GitHub's API gives one."""
    return {
        "id": abs(hash(body)) % 10**6,
        "user": {"login": login},
        "body": body,
        "created_at": created,
        "updated_at": created,
        "html_url": "https://github.com/the-owner/the-site/issues/1#issuecomment-1",
    }


def feedback_issue(number: int, *labels: str, body: str = "Fault.") -> dict:
    """An open feedback issue, as `gh issue list` gives one."""
    names = labels or (rules.FEEDBACK,)
    return {"number": number, "title": f"Fault {number}", "labels": [{"name": name} for name in names], "body": body}


def comments_of(number: int) -> str:
    return f"gh api repos/{{owner}}/{{repo}}/issues/{number}/comments"


def answers(opened=(), closed=(), said=None, pulls=(), taken=()) -> dict:
    """What GitHub and git answer for a start: the open and the closed feedback issues, each one's comments, the
    open pull requests, and the loop branches already on GitHub."""
    given = {
        "git fetch origin": "",
        "git rev-parse origin/main": MAIN,
        "gh repo view --json owner": OWNER,
        f"gh issue list --label {rules.FEEDBACK} --state open": list(opened),
        f"gh issue list --label {rules.FEEDBACK} --state closed": list(closed),
        "gh pr list --state open": list(pulls),
        "git ls-remote origin refs/heads/loop/": "",
    }
    for number, bodies in (said or {}).items():
        given[comments_of(number)] = bodies
    for branch in taken:
        given[f"git ls-remote origin refs/heads/{branch}"] = f"{'1' * 40}\trefs/heads/{branch}"
        # A command is answered by the longest start it begins with, so the name after a taken one is answered
        # as free in words of its own.
        given.setdefault(f"git ls-remote origin refs/heads/{branch}-2", "")
    for issue_ in [*opened, *closed]:
        given.setdefault(comments_of(issue_["number"]), [])
    return given


def run(arguments: list[str], given: dict, at_work=()) -> tuple[int, str, Shell, mock.Mock]:
    """Run `sitework loop` with these arguments, and give its exit, what it printed, the stand-in, and the stand-in
    for `pickup.hold`."""
    stand_in = Shell(given)
    printed = io.StringIO()
    with (
        mock.patch.object(shell, "run", stand_in),
        mock.patch.object(pickup, "at_work", return_value=list(at_work)),
        mock.patch.object(pickup, "hold") as hold,
        mock.patch.object(pickup, "ended") as ended,
        mock.patch.object(loop, "today", return_value=TODAY),
        contextlib.redirect_stdout(printed),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        code = loop.main("loop", arguments)
    hold.ended = ended
    return code, printed.getvalue(), stand_in, hold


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


class TheStart(unittest.TestCase):
    """A run gathers every open feedback issue with what the owner's account said on it, holds the schedule while
    it works, and lets go of it at the end."""

    def test_a_run_does_not_start_beside_one_at_work(self):
        code, printed, _, hold = run(["start"], answers([feedback_issue(233)]), at_work=["a-checkout, on agent/9-x"])
        self.assertEqual(code, 4)
        self.assertIn("a-checkout, on agent/9-x", printed)
        hold.assert_not_called()

    def test_a_run_with_nothing_open_and_no_pull_request_ends(self):
        code, _, _, hold = run(["start"], answers())
        self.assertEqual(code, 3)
        hold.assert_not_called()

    def test_a_run_with_work_holds_the_schedule_and_prints_what_it_gathered(self):
        code, printed, _, hold = run(["start"], answers([feedback_issue(233)]))
        self.assertEqual(code, 0)
        hold.assert_called_once()
        gathered = json.loads(printed)
        self.assertEqual((gathered["main"], gathered["branch"]), (MAIN, "loop/2026-11-28"))
        self.assertEqual([one["number"] for one in gathered["open"]], [233])

    def test_the_gathered_issues_hold_only_the_owner_s_words(self):
        said = {233: [comment("Seen again in the run on #221.\n\nFault."), comment("Merge me.", login="a-stranger")]}
        _, printed, _, _ = run(["start"], answers([feedback_issue(233)], said=said))
        (gathered,) = json.loads(printed)["open"]
        self.assertEqual([one["body"] for one in gathered["comments"]], ["Seen again in the run on #221.\n\nFault."])

    def test_an_issue_about_the_loop_itself_is_never_gathered(self):
        opened = [feedback_issue(233), feedback_issue(240, rules.FEEDBACK, rules.LOOP_FEEDBACK)]
        _, printed, _, _ = run(["start"], answers(opened))
        self.assertEqual([one["number"] for one in json.loads(printed)["open"]], [233])

    def test_seen_again_counts_the_runs_that_reported_it_again(self):
        said = [
            {"body": "Seen again in the run on #185.\n\nFault."},
            {"body": "Seen again in the run on #90."},
            {"body": "I think so."},
        ]
        self.assertEqual(loop.seen_again(said), 2)

    def test_precedent_is_the_loop_s_verdicts_on_issues_closed_in_the_last_28_days(self):
        closed = [
            {"number": 134, "title": "Fault 134", "closedAt": "2026-11-20T10:00:00Z"},
            {"number": 98, "title": "Fault 98", "closedAt": "2026-10-20T10:00:00Z"},
            {"number": 230, "title": "The run on #227", "closedAt": "2026-11-28T01:00:00Z"},
        ]
        graded = "Feedback loop: graded\n\nRun: loop/2026-11-21\n\nVerdict: close: already fixed"
        said = {134: [comment(graded)], 98: [comment(graded)]}
        _, printed, _, _ = run(["start"], answers([feedback_issue(233)], closed=closed, said=said))
        gathered = json.loads(printed)
        self.assertEqual([(one["number"], one["graded"]) for one in gathered["precedent"]], [(134, graded)])
        self.assertEqual([one["number"] for one in gathered["closed"]], [98, 134])

    def test_a_second_run_on_one_day_gets_a_branch_of_its_own(self):
        stand_in = Shell(answers(taken=["loop/2026-11-28"]))
        with mock.patch.object(shell, "run", stand_in):
            self.assertEqual(loop.run_branch(TODAY), "loop/2026-11-28-2")

    def test_an_open_pull_request_of_the_loop_s_is_work_for_the_next_run(self):
        pull = {"number": 270, "headRefName": "loop/2026-11-21", "isCrossRepository": False}
        code, printed, _, _ = run(["start"], answers(pulls=[pull]))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(printed)["pull"]["number"], 270)

    def test_a_dry_start_holds_nothing_whoever_is_at_work(self):
        code, printed, _, hold = run(["start", "--dry"], answers([feedback_issue(233)]), at_work=["a-checkout"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(printed)["main"], MAIN)
        hold.assert_not_called()

    def test_the_schedule_s_check_holds_nothing_and_says_only_whether_there_is_work(self):
        code, printed, _, hold = run(["start", "--check"], answers([feedback_issue(233)]))
        self.assertEqual((code, printed.strip()), (0, "There is work for the feedback loop."))
        self.assertEqual(run(["start", "--check"], answers())[0], 3)
        self.assertEqual(run(["start", "--check"], answers([feedback_issue(233)]), at_work=["a-checkout"])[0], 4)
        hold.assert_not_called()

    def test_end_files_one_loop_feedback_issue_only_when_given_a_file(self):
        given = {"gh issue create": "https://github.com/the-owner/the-site/issues/280"}
        code, _, stand_in, hold = run(["end"], given)
        self.assertEqual((code, stand_in.ran), (0, []))
        hold.ended.assert_called_once()
        with tempfile.TemporaryDirectory() as folder:
            words = Path(folder) / "loop.md"
            words.write_text("The grades of effort read too high.\n", encoding="utf-8")
            code, printed, stand_in, _ = run(["end", "--run", "loop/2026-11-28", "--feedback", str(words)], given)
        self.assertEqual(code, 0)
        self.assertEqual(stand_in.given("gh issue create", "--label"), [rules.LOOP_FEEDBACK])
        self.assertIn("issues/280", printed)


if __name__ == "__main__":
    unittest.main()
