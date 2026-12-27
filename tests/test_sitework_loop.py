"""`loop` runs the steps of the feedback loop that a script can decide: the second workflow, which weighs the
`workflow feedback` issues the feature workflow's runs file and acts on the ones worth acting on
(docs/superpowers/specs/2026-11-28-feedback-loop-design.md).

No test reaches GitHub. `sitework.shell.run` is replaced by a stand-in that answers each command from what the
test gives it, in the shapes `gh` answers in, and keeps each command it was given with what it was handed to read.
"""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from fnmatch import fnmatchcase
from pathlib import Path
from unittest import mock

from helpers import EXAMPLE
from test_sitework_guard import RepositoryTest

from sitework import confirm, issue, keeper, loop, pickup, rules, shell, ship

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
        self.inputs = []
        """What each command was handed to read, in the order the commands ran, for a command run twice."""

    def __call__(self, *command, cwd=None, check=True, stdin=None, **_):
        line = " ".join(command)
        self.ran.append(line)
        self.words.append(command)
        self.stdin[line] = stdin
        self.inputs.append(stdin)
        starts = [start for start in self.answers if line.startswith(start)]
        if not starts:
            raise AssertionError(f"the test gave no answer for: {line}")
        answer = self.answers[max(starts, key=len)]
        if isinstance(answer, list) and answer and isinstance(answer[0], Turn):
            answer = (answer.pop(0) if len(answer) > 1 else answer[0]).value
        if callable(answer):
            answer = answer(stdin)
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


EVERY_COMMENT = "gh api repos/{owner}/{repo}/issues/comments?since="
LOOPS_OWN = f"gh issue list --label {rules.LOOP_FEEDBACK} --state all"
"""How a start reads the comments on every issue since a day, and the issues runs filed about the loop itself."""


def answers(opened=(), closed=(), said=None, pulls=(), taken=()) -> dict:
    """What GitHub and git answer for a start: the open and the closed feedback issues, each one's comments, the
    open pull requests, and the loop branches already on GitHub. No earlier run of the day left another trace."""
    given = {
        "git fetch origin": "",
        "git rev-parse origin/main": MAIN,
        "gh repo view --json owner": OWNER,
        f"gh issue list --label {rules.FEEDBACK} --state open": list(opened),
        f"gh issue list --label {rules.FEEDBACK} --state closed": list(closed),
        "gh pr list --state open": list(pulls),
        "git ls-remote origin refs/heads/loop/": "\n".join(f"{'1' * 40}\trefs/heads/{branch}" for branch in taken),
        "gh pr list --state all": [],
        EVERY_COMMENT: [],
        LOOPS_OWN: [],
    }
    for number, bodies in (said or {}).items():
        given[comments_of(number)] = bodies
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
            "docs/workflow/keeper-charter.md",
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

    def test_a_run_with_nothing_open_and_no_pull_request_ends_and_lets_go_of_the_schedule(self):
        code, _, _, hold = run(["start"], answers())
        self.assertEqual(code, 3)
        hold.ended.assert_called_once()

    def test_a_run_holds_the_schedule_before_it_reads_what_it_weighs(self):
        # A feature run that started while the loop read every issue would work beside it (the review of the
        # first pull request, 28 November 2026).
        given = answers([feedback_issue(233)])
        stand_in = Shell(given)
        read_before = []
        with (
            mock.patch.object(shell, "run", stand_in),
            mock.patch.object(pickup, "at_work", return_value=[]),
            mock.patch.object(pickup, "hold", side_effect=lambda: read_before.extend(stand_in.ran)),
            mock.patch.object(pickup, "ended"),
            mock.patch.object(loop, "today", return_value=TODAY),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(loop.main("loop", ["start"]), 0)
        self.assertEqual(read_before, ["git fetch origin"])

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
            self.assertEqual(loop.run_branch(TODAY, "the-owner"), "loop/2026-11-28-2")

    def test_a_run_never_takes_the_name_of_an_earlier_run_whose_branches_are_gone(self):
        # Under that name `record` finds the earlier run's comments, takes them for its own, and posts none (#478).
        page = {"number": 270, "headRefName": "loop/2026-11-28-2-page", "isCrossRepository": False}
        traces = {
            "a pull request": {"gh pr list --state all": [page]},
            "a comment": {EVERY_COMMENT: [comment("Feedback loop: graded\n\nRun: loop/2026-11-28-2\n\nVerdict: fix")]},
            "a loop feedback issue": {
                LOOPS_OWN: [{"title": "What the feedback loop's run loop/2026-11-28-2 would change about itself"}]
            },
        }
        for trace, given in traces.items():
            with (
                self.subTest(trace=trace),
                mock.patch.object(shell, "run", Shell(answers(taken=["loop/2026-11-28"]) | given)),
            ):
                self.assertEqual(loop.run_branch(TODAY, "the-owner"), "loop/2026-11-28-3")

    def test_every_open_pull_request_of_the_loop_s_is_work_for_the_next_run(self):
        # A fix to a page goes in a pull request of its own, so a run that ended early may leave two.
        pulls = [
            {"number": 270, "headRefName": "loop/2026-11-21", "isCrossRepository": False},
            {"number": 271, "headRefName": "loop/2026-11-21-page", "isCrossRepository": False},
            {"number": 272, "headRefName": "loop/from-a-fork", "isCrossRepository": True},
        ]
        code, printed, _, _ = run(["start"], answers(pulls=pulls))
        self.assertEqual(code, 0)
        self.assertEqual([pull["number"] for pull in json.loads(printed)["pulls"]], [270, 271])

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
        given = {"gh issue create": "https://github.com/the-owner/the-site/issues/280", LOOPS_OWN: []}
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

    def test_an_end_run_again_after_orca_failed_files_no_second_issue(self):
        title = "What the feedback loop's run loop/2026-11-28 would change about itself"
        filed = {"title": title, "url": "https://github.com/the-owner/the-site/issues/280"}
        given = {
            LOOPS_OWN: [filed],
            "orca automations list --json": AUTOMATIONS,
            "orca automations run": {"ok": True},
        }
        with tempfile.TemporaryDirectory() as folder:
            words, file = Path(folder) / "loop.md", Path(folder) / "verdicts.json"
            words.write_text("The grades of effort read too high.\n", encoding="utf-8")
            file.write_text(json.dumps(deferring()), encoding="utf-8")
            code, printed, stand_in, _ = run(
                ["end", "--run", "loop/2026-11-28", "--feedback", str(words), "--verdicts", str(file)], given
            )
        self.assertEqual(code, 0)
        self.assertIn("issues/280", printed)
        self.assertIn("orca automations run the-loop --json", stand_in.ran)

    def test_a_run_that_deferred_an_issue_starts_the_loop_s_automation_again_when_it_ends(self):
        # The next run takes what this one deferred at once, and not a week later (the owner, 28 November 2026).
        given = {
            "orca automations list --json": AUTOMATIONS,
            "orca automations run": {"ok": True},
        }
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "verdicts.json"
            file.write_text(json.dumps(deferring()), encoding="utf-8")
            code, _, stand_in, _ = run(["end", "--verdicts", str(file)], given)
            self.assertEqual(code, 0)
            self.assertIn("orca automations run the-loop --json", stand_in.ran)
            file.write_text(json.dumps(sound()), encoding="utf-8")
            code, _, stand_in, _ = run(["end", "--verdicts", str(file)], given)
        self.assertEqual((code, stand_in.ran), (0, []))

    def test_end_says_so_when_it_finds_no_automation_of_the_loop_s_to_start(self):
        given = {"orca automations list --json": {"result": {"automations": AUTOMATIONS["result"]["automations"][:1]}}}
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "verdicts.json"
            file.write_text(json.dumps(deferring()), encoding="utf-8")
            code, printed, stand_in, _ = run(["end", "--verdicts", str(file)], given)
        self.assertEqual(code, 1)
        self.assertIn(loop.AUTOMATION, printed)
        self.assertNotIn("orca automations run", " ".join(stand_in.ran))


AUTOMATIONS = {
    "result": {
        "automations": [
            {"id": "feature-run", "name": "Site feature run", "enabled": True},
            {"id": "the-loop", "name": "Feedback loop", "enabled": False},
        ]
    }
}
"""What `orca automations list --json` prints: the feature workflow's automation and the loop's."""


GATHERED = {
    "main": MAIN,
    "open": [{"number": number, "seen_again": seen} for number, seen in ((64, 0), (134, 1), (189, 2), (233, 0))],
}
"""What the verdicts are checked against: the head of main a run weighed, and its open issues."""


def grades(value=2, effort=1, recur=3, risk=1) -> dict:
    return {"value": value, "effort": effort, "recur": recur, "risk": risk}


def sound() -> dict:
    """A verdicts file that breaks no rule: a group of two to fix, a question for the owner, and a fault that is
    gone."""
    blank = {"lead": None, "why_grouped": None, "question": None, "choice": None, "needs_owner": False}
    return {
        "main": MAIN,
        "issues": [
            blank
            | {
                "number": 64,
                "still_true": "no",
                "evidence": "#184 raised the limit",
                "grades": None,
                "verdict": "close: already fixed",
                "reason": "Gone.",
            },
            blank
            | {
                "number": 134,
                "still_true": "yes",
                "evidence": "AGENTS.md:120",
                "grades": grades(),
                "verdict": "fix",
                "reason": "Misleads Shape.",
                "lead": 189,
                "why_grouped": "One of the eight places #189 names.",
            },
            blank
            | {
                "number": 189,
                "still_true": "yes",
                "evidence": "README.md:300",
                "grades": grades(3, 2, 3, 1),
                "verdict": "fix",
                "reason": "Stopped a run.",
                "lead": 189,
            },
            blank
            | {
                "number": 233,
                "still_true": "yes",
                "evidence": ".github/workflows/deploy.yml:40",
                "grades": grades(2, 2, 2, 3),
                "verdict": "ask the owner",
                "reason": "The fix is in a workflow.",
                "needs_owner": True,
                "question": "May the deploy wait for the upload?",
                "choice": "Yes, with a retry.",
            },
        ],
    }


def changed(number: int, **fields) -> dict:
    """The sound file with these fields of one issue's verdict changed."""
    verdicts = sound()
    (one,) = [each for each in verdicts["issues"] if each["number"] == number]
    one.update(fields)
    return verdicts


def deferring() -> dict:
    """The sound file with its group of two deferred, #189 with #134."""
    verdicts = sound()
    for one in verdicts["issues"]:
        if one["number"] in (134, 189):
            one["verdict"] = "defer"
    return verdicts


class TheVerdicts(unittest.TestCase):
    """Nothing is posted from what Assess wrote until a script finds it whole and within the rules (the design,
    "Assess")."""

    def faults(self, verdicts: dict) -> list[str]:
        return loop.check_verdicts(verdicts, GATHERED)

    def test_a_sound_file_has_no_fault(self):
        self.assertEqual(self.faults(sound()), [])

    def test_the_verdicts_are_of_the_head_the_run_gathered(self):
        self.assertEqual(len(self.faults(sound() | {"main": "1" * 40})), 1)

    def test_every_open_issue_has_one_verdict(self):
        verdicts = sound()
        verdicts["issues"] = [*verdicts["issues"][1:], verdicts["issues"][1]]
        faults = self.faults(verdicts)
        self.assertEqual(len(faults), 2)
        self.assertTrue(any("#64" in fault for fault in faults))
        self.assertTrue(any("#134" in fault for fault in faults))

    def test_still_true_is_one_of_three_and_shows_its_evidence(self):
        self.assertIn("#189", self.faults(changed(189, still_true="mostly"))[0])
        self.assertIn("#189", self.faults(changed(189, evidence=""))[0])

    def test_each_grade_is_from_1_to_3(self):
        self.assertIn("#189", self.faults(changed(189, grades=grades(value=4)))[0])
        self.assertIn("#189", self.faults(changed(189, grades={"value": 2, "effort": 1, "recur": 3}))[0])
        self.assertIn("#189", self.faults(changed(189, grades=None))[0])

    def test_a_verdict_is_one_of_the_five_with_a_reason(self):
        self.assertIn("#64", self.faults(changed(64, verdict="close: wontfix"))[0])
        self.assertIn("#64", self.faults(changed(64, reason=" "))[0])

    def test_a_fault_no_longer_true_is_closed_as_already_fixed(self):
        self.assertEqual(len(self.faults(changed(64, verdict="close: not worth it"))), 1)

    def test_a_fault_still_true_is_not_closed_as_already_fixed(self):
        # The closing comment would say a live fault was mended (the review of the first pull request).
        still = changed(233, verdict="close: already fixed", needs_owner=False, question=None, choice=None)
        self.assertEqual([fault.split(":")[0] for fault in self.faults(still)], ["#233"])

    def test_an_issue_that_needs_the_owner_is_not_fixed_alone(self):
        self.assertEqual(len(self.faults(changed(189, needs_owner=True))), 1)

    def test_the_owner_is_asked_only_what_needs_the_owner(self):
        self.assertEqual(len(self.faults(changed(233, needs_owner=False))), 1)

    def test_a_question_says_what_the_loop_would_choose(self):
        self.assertEqual(len(self.faults(changed(233, choice=""))), 1)

    def test_a_lead_leads_itself(self):
        # Two issues that name each other as their lead, each saying why, make no group with one place to act from.
        faults = self.faults(changed(189, lead=134, why_grouped="It goes with #134."))
        self.assertEqual([fault.split(":")[0] for fault in faults], ["#134", "#189"])

    def test_a_member_of_a_group_says_why_it_is_grouped(self):
        self.assertEqual(len(self.faults(changed(134, why_grouped=None))), 1)

    def test_a_group_s_members_share_its_verdict(self):
        self.assertTrue(self.faults(changed(134, verdict="defer")))

    def test_an_issue_closed_or_asked_is_in_no_group(self):
        self.assertEqual(len(self.faults(changed(233, lead=189))), 1)

    def test_an_issue_an_earlier_run_deferred_is_not_deferred_again(self):
        # The run after one that deferred it fixes it or closes it, so that what a run leaves never piles up week
        # after week (the owner, 28 November 2026).
        self.assertEqual(self.faults(deferring()), [])
        earlier = {"body": loop.body("graded", "loop/2026-11-28", "Verdict: defer\nLead: #189")}
        gathered = GATHERED | {
            "open": [one | {"comments": [earlier]} if one["number"] == 134 else one for one in GATHERED["open"]]
        }
        faults = loop.check_verdicts(deferring(), gathered)
        self.assertEqual([fault.split(":")[0] for fault in faults], ["#134"])

    def test_the_loop_prints_a_letter_the_console_s_encoding_lacks(self):
        # An issue's words reach what the loop prints, and a console of cp1252 has no arrow (#101).
        with tempfile.TemporaryDirectory() as folder:
            file, gathered = Path(folder) / "verdicts.json", Path(folder) / "gathered.json"
            file.write_text(json.dumps(changed(189, still_true="→")), encoding="utf-8")
            gathered.write_text(json.dumps(GATHERED), encoding="utf-8")
            done = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "sitework",
                    "loop",
                    "verdicts",
                    "--file",
                    str(file),
                    "--gathered",
                    str(gathered),
                ],
                cwd=shell.ROOT,
                capture_output=True,
                env={**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"},
            )
        self.assertEqual(done.returncode, 1, done.stderr.decode("utf-8", "replace"))
        self.assertIn("'→'", done.stdout.decode("utf-8"))

    def test_verdicts_prints_each_fault_and_exits_1(self):
        with tempfile.TemporaryDirectory() as folder:
            file, gathered = Path(folder) / "verdicts.json", Path(folder) / "gathered.json"
            file.write_text(json.dumps(changed(64, verdict="fix")), encoding="utf-8")
            gathered.write_text(json.dumps(GATHERED), encoding="utf-8")
            code, printed, stand_in, _ = run(["verdicts", "--file", str(file), "--gathered", str(gathered)], {})
        self.assertEqual(code, 1)
        self.assertIn("#64", printed)
        self.assertEqual(stand_in.ran, [])

    def test_sound_verdicts_are_counted_for_the_run_by_verdict_and_by_group(self):
        # The run repeats these in public, and an agent's summary had one of them wrong (#269).
        with tempfile.TemporaryDirectory() as folder:
            file, gathered = Path(folder) / "verdicts.json", Path(folder) / "gathered.json"
            file.write_text(json.dumps(sound()), encoding="utf-8")
            gathered.write_text(json.dumps(GATHERED), encoding="utf-8")
            code, printed, _, _ = run(["verdicts", "--file", str(file), "--gathered", str(gathered)], {})
        self.assertEqual(code, 0)
        self.assertEqual(
            printed.splitlines()[1:],
            [
                "fix: 2 (groups: 1)",
                "defer: 0 (groups: 0)",
                "close: already fixed: 1",
                "close: not worth it: 0",
                "ask the owner: 1",
            ],
        )


def mark(number: int, verdict: str) -> dict:
    return {"number": number, "verdict": verdict, "why": "The owner's reason."}


class TheCalibration(unittest.TestCase):
    """A dry run's verdicts are held to the owner's own, issue by issue, before the loop runs alone (the design,
    "Calibration")."""

    def test_calibrate_names_each_verdict_that_differs_from_the_owner_s(self):
        marks = {"main": MAIN, "marks": [mark(134, "close: already fixed"), mark(233, "ask the owner")]}
        self.assertEqual(
            loop.compare(sound(), marks),
            (1, ["#134: the owner's verdict is close: already fixed, and the dry run's is fix"]),
        )

    def test_a_marked_issue_the_dry_run_left_out_is_a_difference(self):
        marks = {"main": MAIN, "marks": [mark(90, "fix")]}
        self.assertEqual(
            loop.compare(sound(), marks), (0, ["#90: the owner's verdict is fix, and the dry run gave none"])
        )

    def test_calibrate_exits_0_only_when_every_verdict_agrees(self):
        with tempfile.TemporaryDirectory() as folder:
            file, marks = Path(folder) / "verdicts.json", Path(folder) / "marks.json"
            file.write_text(json.dumps(sound()), encoding="utf-8")
            marks.write_text(json.dumps({"main": MAIN, "marks": [mark(189, "fix")]}), encoding="utf-8")
            agreed = run(["calibrate", "--file", str(file), "--marks", str(marks)], {})
            marks.write_text(json.dumps({"main": MAIN, "marks": [mark(189, "defer")]}), encoding="utf-8")
            differed = run(["calibrate", "--file", str(file), "--marks", str(marks)], {})
        self.assertEqual((agreed[0], agreed[1].splitlines()[0]), (0, "1 of 1 agree"))
        self.assertEqual((differed[0], differed[1].splitlines()[0]), (1, "0 of 1 agree"))


RUN = "loop/2026-11-28"
POSTED = "https://github.com/the-owner/the-site/issues/1#issuecomment-1"


def recording(said=None, states=None) -> dict:
    """What GitHub answers while a run records the sound verdicts: each issue's comments, its id, and its state."""
    given = {
        "gh repo view --json owner": OWNER,
        "gh issue comment": POSTED,
        "gh api --method POST": {},
        "gh api --method DELETE": {},
        "gh issue edit": "",
        "gh issue close": "",
    }
    for number in (64, 134, 189, 233):
        given[comments_of(number)] = (said or {}).get(number, [])
        given[f"gh api repos/{{owner}}/{{repo}}/issues/{number} --jq .id"] = f"990{number}"
        given[f"gh api repos/{{owner}}/{{repo}}/issues/{number}/sub_issues"] = []
        given[f"gh issue view {number}"] = {
            "number": number,
            "state": (states or {}).get(number, "OPEN"),
            "labels": [],
        }
    return given


def record(given: dict, verdicts: dict | None = None) -> tuple[int, str, Shell]:
    with tempfile.TemporaryDirectory() as folder:
        file, gathered = Path(folder) / "verdicts.json", Path(folder) / "gathered.json"
        file.write_text(json.dumps(verdicts or sound()), encoding="utf-8")
        gathered.write_text(json.dumps(GATHERED), encoding="utf-8")
        code, printed, stand_in, _ = run(
            ["record", "--file", str(file), "--gathered", str(gathered), "--run", RUN], given
        )
    return code, printed, stand_in


def posted(stand_in: Shell, number: int) -> list[str]:
    """Each comment posted on the issue, in order."""
    return [
        read
        for line, read in zip(stand_in.ran, stand_in.inputs, strict=True)
        if line.startswith(f"gh issue comment {number} ")
    ]


class TheRecord(unittest.TestCase):
    """The run posts each verdict on its issue, links each group under its lead, asks the owner, and closes what
    needs no change, once a script has found the verdicts sound (the design, "Record and link")."""

    def test_each_issue_gets_its_grades_verdict_and_reason(self):
        code, _, stand_in = record(recording())
        self.assertEqual(code, 0)
        (graded,) = posted(stand_in, 189)
        self.assertTrue(graded.startswith("Feedback loop: graded\n\nRun: loop/2026-11-28\n\n"))
        for line in ("Verdict: fix", "Lead: #189", "Still true: yes, README.md:300", "Value: 3", "Seen so far: 2"):
            self.assertIn(f"\n{line}\n", graded)
        self.assertTrue(graded.rstrip().endswith("Stopped a run."))

    def test_record_posts_nothing_twice_for_one_run(self):
        done = {
            number: [comment(f"Feedback loop: {kind}\n\nRun: loop/2026-11-28\n\nVerdict: x") for kind in kinds]
            for number, kinds in ((64, ("graded", "closed")), (134, ("graded", "grouped")), (189, ("graded",)))
        }
        done[233] = [comment(f"Feedback loop: {kind}\n\nRun: loop/2026-11-28\n\nx") for kind in ("graded", "question")]
        code, _, stand_in = record(recording(said=done, states={64: "CLOSED"}))
        self.assertEqual(code, 0)
        self.assertEqual([line for line in stand_in.ran if line.startswith(("gh issue comment", "gh issue close"))], [])

    def test_record_posts_nothing_when_the_verdicts_are_not_sound(self):
        code, printed, stand_in = record(recording(), changed(189, needs_owner=True))
        self.assertEqual(code, 1)
        self.assertIn("#189", printed)
        self.assertEqual(stand_in.changes(), [])

    def test_a_member_is_made_a_sub_issue_of_its_lead_by_its_id(self):
        _, _, stand_in = record(recording())
        self.assertEqual(
            stand_in.given("gh api --method POST repos/{owner}/{repo}/issues/189/sub_issues", "-F"),
            ["sub_issue_id=990134", "replace_parent=true"],
        )
        (grouped,) = [body for body in posted(stand_in, 134) if body.startswith("Feedback loop: grouped")]
        self.assertIn("Lead: #189", grouped)

    def test_a_question_puts_needs_owner_on_the_issue(self):
        _, _, stand_in = record(recording())
        self.assertEqual(stand_in.given("gh issue edit 233", "--add-label"), [rules.NEEDS_OWNER])
        (question,) = [body for body in posted(stand_in, 233) if body.startswith("Feedback loop: question")]
        self.assertIn("Question: May the deploy wait for the upload?", question)
        self.assertIn("Choice: Yes, with a retry.", question)

    def test_a_question_is_not_asked_again_while_the_issue_waits_for_the_owner(self):
        # A later run gives an unanswered question the same verdict, and posts nothing new on it (the review of the
        # first pull request, 28 November 2026). The label and the question, here in other words, are on the issue
        # and not in the gathered file, as when a record is run again from the file it began from (#303).
        asked = comment(loop.body("question", "loop/2026-11-27", "Question: May it wait?\nChoice: Yes."))
        given = recording(said={233: [asked]})
        given["gh issue view 233"] = {"number": 233, "state": "OPEN", "labels": [{"name": rules.NEEDS_OWNER}]}
        _, _, stand_in = record(given)
        self.assertEqual([body for body in posted(stand_in, 233) if body.startswith("Feedback loop: question")], [])

    def test_a_record_cut_off_after_it_put_needs_owner_on_asks_its_question_when_it_is_run_again(self):
        # The label goes on before the question is posted, so it alone does not say that the owner was asked.
        given = recording()
        given["gh issue view 233"] = {"number": 233, "state": "OPEN", "labels": [{"name": rules.NEEDS_OWNER}]}
        _, _, stand_in = record(given)
        self.assertEqual(len([body for body in posted(stand_in, 233) if body.startswith("Feedback loop: question")]), 1)

    def questions(self, gathered: dict, *asked: str) -> int:
        """How many questions a record posts on #233, which has `needs-owner` and these older questions on it now,
        when the gathered file holds `gathered` of it."""
        older = [comment(loop.body("question", "loop/2026-11-27", f"Question: {one}\nChoice: Yes.")) for one in asked]
        given = recording(said={233: older})
        given["gh issue view 233"] = {"number": 233, "state": "OPEN", "labels": [{"name": rules.NEEDS_OWNER}]}
        held = [one | gathered if one["number"] == 233 else one for one in GATHERED["open"]]
        with mock.patch.dict(GATHERED, {"open": held}):
            _, _, stand_in = record(given)
        return len([body for body in posted(stand_in, 233) if body.startswith("Feedback loop: question")])

    def test_an_earlier_run_s_question_still_waiting_when_a_run_gathers_it_is_not_asked_again_in_other_words(self):
        older = {"body": loop.body("question", "loop/2026-11-27", "Question: May it wait?\nChoice: Yes.")}
        self.assertEqual(self.questions({"labels": [rules.NEEDS_OWNER], "comments": [older]}, "May it wait?"), 0)

    def test_a_question_answered_before_a_run_began_does_not_hide_that_its_own_was_cut_off(self):
        # The older question is in the gathered file and the label is not, so the label is this run's own.
        older = {"body": loop.body("question", "loop/2026-11-27", "Question: May it wait?\nChoice: Yes.")}
        self.assertEqual(self.questions({"labels": [], "comments": [older]}, "May it wait?"), 1)

    def test_a_label_gathered_with_no_question_behind_it_has_the_question_posted(self):
        # The run that put it on was cut off and never taken up again, or the owner put it on by hand.
        self.assertEqual(self.questions({"labels": [rules.NEEDS_OWNER], "comments": []}), 1)

    def test_verdicts_recorded_again_under_another_run_s_name_ask_no_question_twice(self):
        # The run of 28 November 2026 was given a new name after its first record, and asked #64's question twice
        # (#303). The owner may have taken the label off by then, with an answer.
        asked = "Question: May the deploy wait\nfor the upload?\nChoice: Yes, with a retry."
        _, _, stand_in = record(recording(said={233: [comment(loop.body("question", "loop/2026-11-27", asked))]}))
        self.assertEqual([body for body in posted(stand_in, 233) if body.startswith("Feedback loop: question")], [])
        self.assertNotIn("gh issue edit 233", " ".join(stand_in.ran))
        other = "Question: May the deploy be left out?\nChoice: No."
        _, _, stand_in = record(recording(said={233: [comment(loop.body("question", "loop/2026-11-27", other))]}))
        self.assertEqual(len([body for body in posted(stand_in, 233) if "question" in body.splitlines()[0]]), 1)

    def test_an_answered_question_takes_needs_owner_off_the_issue(self):
        # The owner's answer let the loop decide, so the issue waits on them no longer, and a later run may ask it
        # a question of its own.
        answered = [one | {"labels": [rules.NEEDS_OWNER]} if one["number"] == 189 else one for one in GATHERED["open"]]
        given = recording()
        given["gh issue view 189"] = {"number": 189, "state": "OPEN", "labels": [{"name": rules.NEEDS_OWNER}]}
        with mock.patch.dict(GATHERED, {"open": answered}):
            _, _, stand_in = record(given)
        self.assertEqual(stand_in.given("gh issue edit 189", "--remove-label"), [rules.NEEDS_OWNER])

    def test_a_fault_already_fixed_is_closed_as_completed(self):
        _, _, stand_in = record(recording())
        self.assertEqual(stand_in.given("gh issue close 64", "--reason"), ["completed"])

    def test_an_issue_not_worth_it_is_closed_as_not_planned(self):
        verdicts = changed(189, verdict="close: not worth it", lead=None)
        verdicts = {**verdicts, "issues": [one for one in verdicts["issues"] if one["number"] != 134]}
        gathered_without_134 = recording()
        with mock.patch.dict(GATHERED, {"open": [one for one in GATHERED["open"] if one["number"] != 134]}):
            _, _, stand_in = record(gathered_without_134, verdicts)
        self.assertEqual(stand_in.given("gh issue close 189", "--reason"), ["not planned"])

    def test_record_takes_an_issue_out_of_a_group_it_is_no_longer_in(self):
        # A sub-issue an earlier run linked would hold its lead open, and lend the lead's group the owner's leave
        # given for it alone (the review of the second pull request, 28 November 2026).
        given = recording()
        given["gh api repos/{owner}/{repo}/issues/189/sub_issues"] = [{"number": 233, "state": "open"}]
        _, _, stand_in = record(given)
        self.assertEqual(
            stand_in.given("gh api --method DELETE repos/{owner}/{repo}/issues/189/sub_issue", "-F"),
            ["sub_issue_id=990233"],
        )

    def test_record_links_a_member_already_under_its_lead_no_more(self):
        given = recording()
        given["gh api repos/{owner}/{repo}/issues/189/sub_issues"] = [{"number": 134, "state": "open"}]
        _, _, stand_in = record(given)
        self.assertEqual([line for line in stand_in.ran if line.startswith("gh api --method")], [])

    def test_a_plan_is_posted_once_for_one_run(self):
        # A step cut short is run again whole, and a plan posted again after its review would fail the review.
        said = [comment("Feedback loop: plan\n\nRun: loop/2026-11-28\n\nThe plan.")]
        with tempfile.TemporaryDirectory() as folder:
            words = Path(folder) / "plan.md"
            words.write_text("The plan.\n", encoding="utf-8")
            code, _, stand_in, _ = run(
                ["post", "189", "--kind", "plan", "--run", RUN, "--file", str(words)],
                {"gh repo view --json owner": OWNER, comments_of(189): said, "gh issue comment": POSTED},
            )
        self.assertEqual((code, posted(stand_in, 189)), (0, []))

    def test_a_plan_given_again_with_other_words_is_edited_in_place(self):
        # The implementer may find that a test holds what the code does already, which the plan has no row for (#478).
        said = [comment("Feedback loop: plan\n\nRun: loop/2026-11-28\n\nThe plan.")]
        with tempfile.TemporaryDirectory() as folder:
            words = Path(folder) / "plan.md"
            words.write_text("The plan, with a row more.\n", encoding="utf-8")
            code, _, stand_in, _ = run(
                ["post", "189", "--kind", "plan", "--run", RUN, "--file", str(words)],
                {"gh repo view --json owner": OWNER, comments_of(189): said, "gh api --method PATCH": ""},
            )
        self.assertEqual((code, posted(stand_in, 189)), (0, []))
        edit = f"gh api --method PATCH repos/{{owner}}/{{repo}}/issues/comments/{said[0]['id']}"
        self.assertEqual(
            json.loads(stand_in.read(edit))["body"],
            "Feedback loop: plan\n\nRun: loop/2026-11-28\n\nThe plan, with a row more.\n",
        )

    def test_a_question_posted_by_hand_waits_for_the_owner(self):
        # A group whose change meets a path that asks the owner, or whose one mend failed, asks on its lead, and the
        # next run waits for the answer as it does for a question Assess asked.
        with tempfile.TemporaryDirectory() as folder:
            words = Path(folder) / "question.md"
            words.write_text(
                "Question: May the loop change the deploy?\nChoice: Yes, with a retry.\n", encoding="utf-8"
            )
            code, _, stand_in, _ = run(
                ["post", "189", "--kind", "question", "--run", RUN, "--file", str(words)],
                {
                    "gh repo view --json owner": OWNER,
                    comments_of(189): [],
                    "gh issue comment": POSTED,
                    "gh issue edit": "",
                },
            )
        self.assertEqual(code, 0)
        self.assertEqual(stand_in.given("gh issue edit 189", "--add-label"), [rules.NEEDS_OWNER])
        self.assertTrue(posted(stand_in, 189)[0].startswith("Feedback loop: question\n\nRun: loop/2026-11-28\n\n"))

    def test_a_review_without_a_whole_commit_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            words = Path(folder) / "review.md"
            words.write_text("Verdict: pass\nCommit: 1a2b3c4\n\nRead it all.\n", encoding="utf-8")
            code, _, stand_in, _ = run(["post", "189", "--kind", "review", "--run", RUN, "--file", str(words)], {})
        self.assertEqual((code, stand_in.ran), (1, []))

    def test_a_review_names_its_verdict_and_whole_commit(self):
        with tempfile.TemporaryDirectory() as folder:
            words = Path(folder) / "review.md"
            words.write_text(f"Verdict: pass\nCommit: {MAIN}\n\nRead it all.\n", encoding="utf-8")
            code, _, stand_in, _ = run(
                ["post", "189", "--kind", "review", "--run", RUN, "--file", str(words)],
                {
                    "gh issue comment": POSTED,
                    "git ls-remote origin refs/heads/loop/*": f"{'1' * 40}\trefs/heads/loop/2026-11-28\n"
                    f"{MAIN}\trefs/heads/loop/2026-11-28-page",
                },
            )
        self.assertEqual(code, 0)
        self.assertTrue(
            posted(stand_in, 189)[0].startswith(
                "Feedback loop: review\n\nRun: loop/2026-11-28\n\nHead of: loop/2026-11-28-page\nVerdict: pass\n"
            )
        )


HEAD = "abc1234" + "0" * 33
"""The head of the loop's pull request the tests land."""
MERGED = "fed4321" + "0" * 33
PULL = {
    "number": 270,
    "title": "Mend what the runs taught about the page limit",
    "state": "OPEN",
    "baseRefName": "main",
    "headRefName": "loop/2026-11-28",
    "headRefOid": HEAD,
    "isCrossRepository": False,
    "statusCheckRollup": [
        {"__typename": "CheckRun", "name": "build", "conclusion": "SUCCESS"},
        {"__typename": "CheckRun", "name": "deploy", "conclusion": "SKIPPED"},
    ],
}


OPENED = """\
import os, sys
opened = set()
sys.addaudithook(lambda event, given: event == "open" and isinstance(given[0], str) and opened.add(given[0]))
from sitebuild.__main__ import main
code = main()
top = os.getcwd() + os.sep
for path in map(os.path.abspath, sorted(opened)):
    if path.startswith(top):
        print(path.removeprefix(top))
sys.exit(code)
"""
"""A program that builds the pages as `python -m sitebuild` does, and prints each file of the repository it opened."""


def commits(*bodies: tuple[str, str]) -> str:
    """The commits of a branch as `leads` reads them: each one's name and its message, oldest first."""
    return "".join(f"{name}\0{message}\x01" for name, message in bodies)


def review(verdict: str = "pass", commit: str = HEAD, login: str = "the-owner", of: str = "") -> dict:
    """A review of the loop's, and with `of` one of the commit that branch's head was when it was posted."""
    where = f"Head of: {of}\n" if of else ""
    return comment(
        f"Feedback loop: review\n\nRun: loop/2026-11-28\n\n{where}Verdict: {verdict}\nCommit: {commit}", login
    )


def landing(pull=None, reviews=None, log=None, main_now=MAIN) -> dict:
    """What GitHub and git answer while a run lands its pull request."""
    given = {
        "gh pr view 270 --json number": pull or PULL,
        "gh pr view 270 --json mergeCommit": {"mergeCommit": {"oid": MERGED}},
        "git fetch origin": "",
        "git rev-parse origin/main": MAIN,
        "git merge-base origin/main": MAIN,
        "git log --reverse": log
        if log is not None
        else commits(("1" * 40, "Mend the page limit\n\nRefs #189, #134\n")),
        "gh repo view --json owner": OWNER,
        comments_of(189): reviews if reviews is not None else [review()],
        "git ls-remote origin refs/heads/main": [Turn(f"{main_now}\trefs/heads/main")],
        "gh pr merge": "",
        "git diff --name-only origin/main -- sitework": "",
        "gh pr list --state merged": [LOOP_MERGE],
    }
    return given


LOOP_MERGE = {
    "number": 268,
    "state": "MERGED",
    "headRefName": "loop/2026-11-21",
    "headRefOid": "8" * 40,
    "isCrossRepository": False,
    "mergeCommit": {"oid": MERGED},
    "mergedAt": "2026-11-21T12:00:00Z",
}
"""An earlier run's pull request, merged as MERGED, which a revert may undo."""


def land(given: dict, *arguments: str, followed=None) -> tuple[int, str, Shell, mock.Mock]:
    stand_in = Shell(given)
    printed = io.StringIO()
    report = followed or {"merge": MERGED, "failed": []}
    with (
        mock.patch.object(shell, "run", stand_in),
        mock.patch.object(ship, "guarded", return_value=(True, "main's copy of guard passes")) as guarded,
        mock.patch.object(loop, "allowed_for", return_value=[]),
        mock.patch.object(confirm, "follow", return_value=report),
        mock.patch.object(loop, "sleep"),
        contextlib.redirect_stdout(printed),
    ):
        code = loop.main("loop", ["land", "270", *arguments])
    return code, printed.getvalue(), stand_in, guarded


class TheLanding(unittest.TestCase):
    """A run's pull request merges only when its job passed, a review passed its head on each lead, it holds
    main's head, and main's copy of the loop's guard finds nothing it may not change alone; then the deploy is
    followed with the owner's tests on the live site (the design, "Land")."""

    def merged(self, stand_in: Shell) -> list[str]:
        return [line for line in stand_in.ran if line.startswith("gh pr merge")]

    def test_land_merges_a_reviewed_loop_branch_whose_job_passed(self):
        code, _, stand_in, _ = land(landing())
        self.assertEqual(code, 0)
        self.assertEqual(stand_in.given("gh pr merge", "--match-head-commit"), [HEAD])
        self.assertEqual(stand_in.given("gh pr merge", "--body"), ["Refs #189"])

    def test_land_holds_the_change_to_main_s_copy_of_the_loop_s_guard(self):
        _, _, _, guarded = land(landing())
        guarded.assert_called_once_with(MAIN, HEAD, [], loop=True)

    def test_a_failed_job_lets_nothing_merge(self):
        failed = PULL | {"statusCheckRollup": [{"__typename": "CheckRun", "name": "build", "conclusion": "FAILURE"}]}
        code, _, stand_in, _ = land(landing(pull=failed))
        self.assertEqual((code, self.merged(stand_in)), (1, []))

    def test_a_branch_behind_main_lets_nothing_merge(self):
        code, _, stand_in, _ = land(landing() | {"git merge-base origin/main": "6" * 40})
        self.assertEqual((code, self.merged(stand_in)), (1, []))

    def test_a_branch_whose_commits_name_no_issue_lets_nothing_merge(self):
        code, _, stand_in, _ = land(landing(log=commits(("1" * 40, "Mend the page limit\n"))))
        self.assertEqual((code, self.merged(stand_in)), (1, []))

    def test_a_review_by_another_account_lets_nothing_merge(self):
        code, _, stand_in, _ = land(landing(reviews=[review(login="a-stranger")]))
        self.assertEqual((code, self.merged(stand_in)), (1, []))

    def test_a_review_of_an_older_commit_lets_nothing_merge(self):
        with mock.patch.object(ship, "patch_id", side_effect=lambda commit: f"the change of {commit}"):
            code, _, stand_in, _ = land(landing(reviews=[review(commit="9" * 40)]))
        self.assertEqual((code, self.merged(stand_in)), (1, []))

    def test_a_review_of_the_run_s_other_branch_is_not_read_for_this_pull_request(self):
        # A group with a commit on both branches has a review of each on its one lead, and #329's page branch had to
        # be reviewed last each time (#476).
        ours, page = {"of": "loop/2026-11-28"}, {"of": "loop/2026-11-28-page", "commit": "9" * 40}
        cases = {
            "the newest is of the page branch": ([review(**ours), review("changes needed", **page)], 0),
            "changes were asked of this one since it passed": (
                [review(**ours), review("changes needed", **ours), review(**page)],
                1,
            ),
            "changes were asked of a branch no one named": ([review(**ours), review("changes needed")], 1),
            "only the page branch was reviewed": ([review(**page)], 1),
        }
        for case, (reviews, code) in cases.items():
            with (
                self.subTest(case=case),
                mock.patch.object(ship, "patch_id", side_effect=lambda commit: f"the change of {commit}"),
            ):
                self.assertEqual(land(landing(reviews=reviews))[0], code)

    def test_a_merge_command_that_failed_is_judged_by_what_github_says_of_the_pull_request(self):
        # gh exits 2 for a command that was cancelled, as `land` does for a merge whose follow failed (#476).
        refused = {"gh pr merge": shell.Failed("gh pr merge: exit 2", 2)}
        for state, code in (("MERGED", 0), ("OPEN", 1)):
            with self.subTest(state=state):
                given = landing() | refused | {"gh pr view 270 --json state": {"state": state}}
                self.assertEqual(land(given)[0], code)
        for unread in (shell.Failed("gh pr view: exit 4", 4), OSError("gh is gone"), "no JSON"):
            with self.subTest(unread=unread), self.assertRaises(shell.Failed):
                land(landing() | refused | {"gh pr view 270 --json state": unread})

    def test_a_command_that_fails_after_the_merge_never_reads_as_nothing_merged(self):
        for unread in (shell.Failed("gh pr view: exit 1"), OSError("gh is gone"), "no JSON"):
            with self.subTest(unread=unread):
                code, printed, _, _ = land(landing() | {"gh pr view 270 --json mergeCommit": unread})
                self.assertEqual(code, 2)
                self.assertIn("It is merged", printed)

    def test_land_merges_nothing_when_main_moved(self):
        code, printed, stand_in, _ = land(landing(main_now="2" * 40))
        self.assertEqual((code, self.merged(stand_in)), (1, []))
        self.assertIn("main moved", printed)

    def test_land_refuses_a_branch_that_is_not_the_loop_s(self):
        code, _, stand_in, _ = land(landing(pull=PULL | {"headRefName": "agent/9-a-feature"}))
        self.assertEqual((code, self.merged(stand_in)), (1, []))

    def test_a_group_reverted_on_the_branch_needs_no_review(self):
        log = commits(
            ("1" * 40, "Mend the page limit\n\nRefs #189, #134\n"),
            ("3" * 40, "Give the line room on the left\n\nRefs #232\n"),
            ("4" * 40, f'Revert "Give the line room on the left"\n\nThis reverts commit {"3" * 40}.\n'),
        )
        code, _, stand_in, _ = land(landing(log=log))
        self.assertEqual(code, 0)
        self.assertEqual(stand_in.given("gh pr merge", "--body"), ["Refs #189"])

    def test_a_revert_lands_only_when_it_is_exactly_the_merge_undone(self):
        undone = {(MERGED, f"{MERGED}^1"): "the merge undone", (MAIN, HEAD): "the merge undone"}
        with mock.patch.object(loop, "diff_id", side_effect=lambda *ends: undone[ends]):
            code, _, stand_in, _ = land(landing(log=""), "--revert", MERGED)
        self.assertEqual(code, 0)
        self.assertEqual(stand_in.given("gh pr merge", "--body"), [f"Reverts {MERGED}"])
        undone[(MAIN, HEAD)] = "the merge undone, and a line more"
        with mock.patch.object(loop, "diff_id", side_effect=lambda *ends: undone[ends]):
            code, _, stand_in, _ = land(landing(log=""), "--revert", MERGED)
        self.assertEqual((code, self.merged(stand_in)), (1, []))

    def test_land_run_from_scripts_that_are_not_main_s_merges_nothing(self):
        # Run from the branch, land would be judged by the branch's own copy of the checks, which the change could
        # have loosened (the review of the second pull request, 28 November 2026).
        code, _, stand_in, _ = land(landing() | {"git diff --name-only origin/main -- sitework": "sitework/ship.py"})
        self.assertEqual((code, self.merged(stand_in)), (1, []))

    def test_a_revert_of_a_merge_not_the_loop_s_merges_nothing(self):
        # A revert needs no review and meets no guard, so it may undo only a merge of the loop's own.
        feature = LOOP_MERGE | {"headRefName": "agent/150-share-a-board"}
        with mock.patch.object(loop, "diff_id", return_value="the merge undone"):
            code, _, stand_in, _ = land(landing(log="") | {"gh pr list --state merged": [feature]}, "--revert", MERGED)
        self.assertEqual((code, self.merged(stand_in)), (1, []))

    def test_follow_exits_2_when_the_live_site_or_the_eval_failed(self):
        # A merge whose follow measured nothing is followed again, after land has ended.
        with mock.patch.object(confirm, "follow", return_value={"merge": MERGED, "failed": ["eval"]}):
            failed = run(["follow", MERGED], {})
        with mock.patch.object(confirm, "follow", return_value={"merge": MERGED, "failed": []}):
            passed = run(["follow", MERGED], {})
        self.assertEqual((failed[0], passed[0]), (2, 0))

    def test_only_a_merge_known_to_change_no_page_keeps_how_the_live_check_ended_before(self):
        # #470 changed nothing the build reads, and its follow took every try of the owner's tests twice (#476).
        report = {"merge": MERGED, "live": {"result": "failed"}, "failed": ["live"]}
        printed = f"holds: #270 is open\n{json.dumps(report, indent=2)}\nA line of the progress.\n"
        cases = {
            "sitework/pickup.py": report,
            "sitebuild/__init__.py": None,
            "limits.json": None,
            "a-new-folder/notes.md": None,
        }
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "landed.txt"
            file.write_text(printed, encoding="utf-8")
            for path, kept in cases.items():
                changed = f"M\0docs/workflow/README.md\0M\0{path}\0"
                given = {"git fetch origin": "", f"git diff --name-status --no-renames -z {MERGED}^1 {MERGED}": changed}
                with self.subTest(path=path), mock.patch.object(confirm, "follow", return_value=report) as follow:
                    self.assertEqual(run(["follow", MERGED, "--earlier", str(file)], given)[0], 2)
                    follow.assert_called_once_with(MERGED, kept)

    def test_the_build_opens_nothing_that_is_said_to_alter_no_page(self):
        # The loop leaves a live check out on the word of this list, so the list is held to a build.
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / "data"
            shutil.copytree(EXAMPLE, data)
            done = subprocess.run(
                [sys.executable, "-c", OPENED, str(Path(folder) / "dist"), "--data", str(data)],
                cwd=shell.ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env={**os.environ, "PYTHONUTF8": "1"},
            )
        self.assertEqual(done.returncode, 0, done.stderr)
        opened = {Path(line).as_posix() for line in done.stdout.splitlines()}
        self.assertIn("sitebuild/templates/board.html", opened)
        named = [path for path in opened if any(fnmatchcase(path, pattern) for pattern in loop.NOT_BUILT)]
        self.assertEqual(named, [])

    def test_a_merge_whose_live_check_failed_exits_2(self):
        code, printed, _, _ = land(landing(), followed={"merge": MERGED, "failed": ["live"]})
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(printed[printed.index("{") :])["failed"], ["live"])

    def test_leads_are_the_first_issue_of_each_refs_line(self):
        log = commits(
            ("1" * 40, "One\n\nRefs #189, #134\n"), ("2" * 40, "Two\n\nRefs #232\n"), ("5" * 40, "Refs #189\n")
        )
        with mock.patch.object(shell, "run", Shell({"git log --reverse": log})):
            self.assertEqual(loop.leads(MAIN, HEAD), [189, 232])


SHA = "0123456789abcdef0123456789abcdef01234567"
MERGE = "fedcba9876543210fedcba9876543210fedcba98"

GRANTED = [
    comment(
        "Site workflow: keeper request\n\n## What it changes\n\nThe brief names the board.\n\n"
        f"## Why it is worth it\n\nTwo keepers measured a smaller board.\n\nCommit: {SHA}"
    ),
    comment("Site workflow: keeper\n\nKeeper: grant\n\nWhy: the brief is truer to the charter."),
]
"""The talk on #189 when the keeper granted a change to its own files at `SHA`."""


class TheAllowance(unittest.TestCase):
    """The owner answers a question with an `Allowed:` line, as for a feature, and that opens the paths it names
    for the group's change (the review of the first pull request, 28 November 2026)."""

    def test_the_owner_s_allowed_line_on_a_member_opens_its_paths_for_the_group(self):
        given = {
            "gh repo view --json owner": OWNER,
            comments_of(189): [comment("Feedback loop: question\n\nRun: x\n\nAllowed: tests/test_page_weight.py")],
            "gh api repos/{owner}/{repo}/issues/189/sub_issues": [{"number": 134, "state": "open"}],
            comments_of(134): [
                comment("Yes, go ahead.\n\nAllowed: .github/workflows/deploy.yml"),
                comment("Allowed: evals/**", login="a-stranger"),
            ],
        }
        with mock.patch.object(shell, "run", Shell(given)):
            self.assertEqual(loop.allowed_for(189), [".github/workflows/deploy.yml"])

    def test_a_closed_member_s_allowed_line_opens_nothing_for_the_group(self):
        # A member closed by an earlier run was given its leave for that run's change.
        given = {
            "gh repo view --json owner": OWNER,
            comments_of(189): [],
            "gh api repos/{owner}/{repo}/issues/189/sub_issues": [{"number": 134, "state": "closed"}],
            comments_of(134): [comment("Allowed: .github/workflows/deploy.yml")],
        }
        with mock.patch.object(shell, "run", Shell(given)):
            self.assertEqual(loop.allowed_for(189), [])

    def on_branch(self, differs: str, moved: str = "") -> list[str]:
        """What `allowed_on` lets through on a branch whose lead #189 holds the keeper's grant, when the keeper's own
        files at the head differ from the commit it read by `differs`, and main's have moved by `moved` since the
        commit the keeper's diff began from."""
        given = {
            "gh repo view --json owner": OWNER,
            "git merge-base origin/main HEAD": "base\n",
            f"git merge-base {SHA} origin/main": "start",
            comments_of(189): GRANTED,
            f"git diff --name-only {SHA} HEAD --": differs,
            "git diff --name-only start origin/main --": moved,
        }
        with (
            mock.patch.object(shell, "run", Shell(given)),
            mock.patch.object(loop, "leads", return_value=[189]),
            mock.patch.object(loop, "allowed_for", return_value=[]),
        ):
            return loop.allowed_on("HEAD")

    def test_the_keeper_s_grant_on_a_lead_opens_its_own_files_while_they_are_as_it_read_them(self):
        self.assertEqual(self.on_branch(""), sorted(rules.KEEPER_OWN))

    def test_the_keeper_s_grant_opens_nothing_once_its_files_differ_from_the_commit_it_read(self):
        self.assertEqual(self.on_branch("sitework/keeper.py\n"), [])

    def test_the_keeper_s_grant_opens_nothing_once_main_changed_its_files_after_the_diff_it_read(self):
        # A branch that merged main and kept its own side of the keeper's files would still hold them as the keeper
        # read them, and so undo main's change unread (the review of #265, 29 November 2026).
        self.assertEqual(self.on_branch("", moved="sitework/keeper.py\n"), [])


DOCUMENT = "docs/workflow/README.md"
"""One of the workflow's documents, which the loop leaves no longer, taken together, than main's."""


class ThePlace(RepositoryTest):
    """An implementer asks whether a change is on the right branch before it is committed, and the loop's check asks
    again of what was (#478)."""

    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(shell, "ROOT", self.root))
        github = self.enterContext(tempfile.TemporaryDirectory())
        shell.git("init", "--quiet", "--bare", github)
        shell.git("remote", "add", "origin", github)
        self.on_main({"sitebuild/page.html": "a page\n", "sitework/pickup.py": "a script\n"})

    def place(self, *arguments: str) -> tuple[int, str]:
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = loop.main("loop", ["place", "189", *arguments])
        return code, printed.getvalue()

    def test_a_change_to_a_page_goes_on_the_run_s_page_branch_and_not_on_its_own(self):
        for branch, code in ((RUN, 1), (f"{RUN}-page", 0)):
            with self.subTest(branch=branch):
                shell.git("switch", "--quiet", "--create", branch, "origin/main")
                (self.root / "sitebuild" / "page.html").write_text("another page\n", encoding="utf-8")
                shell.git("add", "--all")
                self.assertEqual(self.place("--staged")[0], code)
                shell.git("commit", "--quiet", "--message", "Change a page")
                self.assertEqual(self.place()[0], code)

    def test_a_change_not_yet_staged_is_not_said_to_be_on_the_right_branch(self):
        shell.git("switch", "--quiet", "--create", RUN)
        (self.root / "sitebuild" / "page.html").write_text("another page\n", encoding="utf-8")
        self.assertEqual(self.place("--staged")[0], 1)

    def both_branches(self, run: str, page: str) -> tuple[int, str]:
        """What is said of `page` as the workflow's document on the run's page branch, once `run` is committed as it
        on the run's own."""
        for branch, text in ((RUN, run), (f"{RUN}-page", page)):
            shell.git("switch", "--quiet", "--force-create", branch, "origin/main")
            (self.root / DOCUMENT).write_text(text, encoding="utf-8", newline="\n")
            shell.git("add", "--all")
            if branch == RUN:
                shell.git("commit", "--quiet", "--message", "Change the document")
        return self.place("--staged")

    def test_a_line_both_branches_cut_makes_room_in_the_workflow_s_documents_once(self):
        # #326 and #455 cut the same sentence, and the page branch was over once the run's had landed (#476).
        lines = [f"line {number}\n" for number in range(20)]
        self.on_main({DOCUMENT: "".join(lines)})
        run = "".join(["a rule of the run's\n", *lines[:10], *lines[11:]])
        cut_the_same = "".join([*lines[:10], *lines[11:], "a rule of the page's\n"])
        cut_another = "".join([*lines[:15], *lines[16:], "a rule of the page's\n"])
        with mock.patch.object(loop, "allowed_on", return_value=[]):
            code, printed = self.both_branches(run, cut_the_same)
            self.assertEqual((code, printed.split(":")[0]), (1, rules.LOOP_SHORTER))
            self.assertEqual(self.both_branches(run, cut_another)[0], 0)
        with mock.patch.object(loop, "allowed_on", return_value=[rules.LOOP_SHORTER]):
            self.assertEqual(self.both_branches(run, cut_the_same)[0], 0)

    def test_the_run_s_other_branch_is_read_from_github_when_it_is_only_there(self):
        lines = [f"line {number}\n" for number in range(20)]
        self.on_main({DOCUMENT: "".join(lines)})
        shell.git("switch", "--quiet", "--create", RUN)
        self.commit({DOCUMENT: "".join(["a rule of the run's\n", *lines[:10], *lines[11:]])})
        shell.git("push", "--quiet", "origin", RUN)
        shell.git("switch", "--quiet", "--create", f"{RUN}-page", "origin/main")
        shell.git("branch", "--quiet", "-D", RUN)
        self.commit({DOCUMENT: "".join([*lines[:10], *lines[11:], "a rule of the page's\n"])})
        with mock.patch.object(loop, "allowed_on", return_value=[]):
            self.assertEqual(self.place()[0], 1)

    def test_two_that_reword_one_line_of_a_document_are_named_whether_branches_or_main(self):
        lines = [f"line {number}\n" for number in range(20)]
        self.on_main({DOCUMENT: "".join(lines)})

        def reworded(at: int, words: str) -> str:
            return "".join([*lines[:at], f"{words}\n", *lines[at + 1 :]])

        code, printed = self.both_branches(reworded(3, "the run's"), reworded(3, "the page's"))
        self.assertEqual((code, printed.strip()), (1, f"{DOCUMENT}: {RUN} and {RUN}-page change the same lines"))
        # Main then rewords what the run's branch does, which the page branch has no part in.
        both = self.both_branches(reworded(3, "the run's"), reworded(15, "the page's"))
        self.assertEqual(both[0], 0)
        shell.git("stash", "--quiet")
        shell.git("switch", "--quiet", "--detach", "origin/main")
        self.on_main({DOCUMENT: reworded(3, "main's")})
        shell.git("switch", "--quiet", f"{RUN}-page")
        shell.git("stash", "pop", "--quiet", "--index")
        code, printed = self.place("--staged")
        self.assertEqual((code, printed.strip()), (1, f"{DOCUMENT}: {RUN} and main change the same lines"))


class AChangeOfDataAlone(RepositoryTest):
    """Main takes a board day while a reviewed branch waits to land, and the branch is brought up to it (#476)."""

    def test_a_review_holds_after_main_s_new_data_and_not_after_a_change_of_the_branch_s_own_to_the_data(self):
        self.enterContext(mock.patch.object(shell, "ROOT", self.root))
        self.on_main({"sitework/pickup.py": "a script\n", "site-data/index.json": "one day\n"})
        shell.git("switch", "--quiet", "--create", RUN)
        read = self.commit({"sitework/pickup.py": "a better script\n"})
        shell.git("switch", "--quiet", "--detach", "origin/main")
        self.on_main({"site-data/index.json": "one day\ntwo days\n"})
        shell.git("switch", "--quiet", RUN)
        shell.git("merge", "--quiet", "--no-edit", "origin/main")
        said = [review(commit=read, of=RUN)]
        self.assertTrue(ship.reviewed(said, shell.git("rev-parse", "HEAD"), of=loop.reviews_of(RUN))[0])
        more = self.commit({"site-data/index.json": "one day\ntwo days\nthree days\n"})
        self.assertFalse(ship.reviewed(said, more, of=loop.reviews_of(RUN))[0])


MERGED_AT = "2026-11-28T15:04:05Z"


def closing(pull=None, state="OPEN", labels=(rules.FEEDBACK,), members=(), said=()) -> dict:
    """What GitHub answers while the run closes #189 after #270 merged."""
    return {
        "gh repo view --json owner": OWNER,
        "gh pr view 270": pull or {"number": 270, "state": "MERGED", "mergedAt": MERGED_AT},
        "gh issue view 189": {"number": 189, "state": state, "labels": [{"name": name} for name in labels]},
        "gh api repos/{owner}/{repo}/issues/189/sub_issues": list(members),
        comments_of(189): list(said),
        "gh issue comment": POSTED,
        "gh issue close": "",
    }


def close(given: dict) -> tuple[int, str, Shell]:
    with tempfile.TemporaryDirectory() as folder:
        words = Path(folder) / "closed.md"
        words.write_text("The brief now names the step, and its test holds it.\n", encoding="utf-8")
        code, printed, stand_in, _ = run(["close", "189", "--pull", "270", "--run", RUN, "--file", str(words)], given)
    return code, printed, stand_in


def ruling(filed=(), changed: str = "docs/workflow/keeper.md\n") -> dict:
    """What GitHub and git answer while the run closes #189, whose change the keeper granted, after #270 merged."""
    given = closing(
        pull={"number": 270, "state": "MERGED", "mergedAt": MERGED_AT, "mergeCommit": {"oid": MERGE}}, said=GRANTED
    )
    given.update(
        {
            f"gh issue list --label {rules.KEEPER_RULING}": list(filed),
            "git fetch origin main": "",
            f"git diff --name-only {MERGE}^1 {MERGE} --": changed,
            "gh issue create": "https://github.com/the-owner/the-site/issues/400\n",
        }
    )
    return given


class TheClose(unittest.TestCase):
    """Each issue the run changed is closed once the change is on main, with a note of what changed, and a lead
    only after every member of its group (the design, "Close")."""

    def test_close_tells_the_owner_of_a_change_the_keeper_granted_in_a_keeper_ruling(self):
        code, _, stand_in = close(ruling())
        self.assertEqual(code, 0)
        self.assertEqual(stand_in.given("gh issue create", "--title"), ["Keeper ruling on #189"])
        self.assertEqual(stand_in.given("gh issue create", "--label"), [rules.KEEPER_RULING])
        body = stand_in.read("gh issue create")
        for part in ("- `docs/workflow/keeper.md`", f"commit {SHA}", "> Why: the brief is", keeper.REVOKE_CHANGE):
            with self.subTest(part=part):
                self.assertIn(part, body)

    def test_a_close_run_again_does_not_file_the_change_s_ruling_twice(self):
        filed = [{"title": "Keeper ruling on #189", "url": "https://github.com/the-owner/the-site/issues/400"}]
        code, printed, stand_in = close(ruling(filed=filed))
        self.assertEqual(code, 0)
        self.assertNotIn("gh issue create", " ".join(stand_in.ran))
        self.assertIn("the keeper ruling was filed before: https://github.com/the-owner/the-site/issues/400", printed)

    def test_no_ruling_is_filed_when_the_merge_changed_none_of_the_keeper_s_files(self):
        code, _, stand_in = close(ruling(changed=""))
        self.assertEqual(code, 0)
        self.assertNotIn("gh issue create", " ".join(stand_in.ran))

    def test_a_granted_change_is_not_closed_before_github_names_the_merge_commit_its_ruling_reads(self):
        code, _, stand_in = close(closing(said=GRANTED))
        self.assertEqual((code, stand_in.changes()), (1, []))

    def test_close_says_which_pull_request_changed_it_and_when(self):
        code, _, stand_in = close(closing())
        self.assertEqual(code, 0)
        (said,) = posted(stand_in, 189)
        self.assertTrue(
            said.startswith(
                "Feedback loop: closed\n\nRun: loop/2026-11-28\n\nChanged in #270, which merged on 28 November 2026."
            )
        )
        self.assertEqual(stand_in.given("gh issue close 189", "--reason"), ["completed"])

    def test_close_refuses_a_lead_while_a_member_is_open(self):
        code, _, stand_in = close(closing(members=[{"number": 134, "state": "open"}]))
        self.assertEqual((code, stand_in.changes()), (1, []))

    def test_close_refuses_before_the_pull_request_merged(self):
        code, _, stand_in = close(closing(pull={"number": 270, "state": "OPEN", "mergedAt": None}))
        self.assertEqual((code, stand_in.changes()), (1, []))

    def test_close_refuses_an_issue_already_closed(self):
        # The owner may have closed it with words of their own, which a note of the loop's would contradict.
        code, _, stand_in = close(closing(state="CLOSED"))
        self.assertEqual((code, stand_in.changes()), (1, []))

    def test_close_refuses_an_issue_that_is_not_workflow_feedback(self):
        # A wrong number closes no idea of the site's, or any other issue the loop does not weigh.
        code, _, stand_in = close(closing(labels=(rules.IDEA, rules.APPROVED)))
        self.assertEqual((code, stand_in.changes()), (1, []))

    def test_close_taken_up_again_posts_its_note_once(self):
        # A run cut off between the note and the close takes the close up again, and posts nothing twice (the
        # plan's Review Focus).
        said = [comment("Feedback loop: closed\n\nRun: loop/2026-11-28\n\nChanged in #270.")]
        code, _, stand_in = close(closing(said=said))
        self.assertEqual((code, posted(stand_in, 189)), (0, []))
        self.assertEqual(stand_in.given("gh issue close 189", "--reason"), ["completed"])


if __name__ == "__main__":
    unittest.main()
