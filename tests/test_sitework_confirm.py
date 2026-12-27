"""`confirm` sees that a merged feature was uploaded, passes the owner's tests on the live site, and passed the
site eval that followed its deploy.

No test reaches GitHub, waits, or opens the site. `sitework.shell.run` is replaced by a stand-in that answers
each command from what the test gives it, in the shapes `gh` answers in, and keeps each command it was given.
The sleep between two looks is replaced by one that only counts.
"""

import contextlib
import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

from evals.site.measure import DEPLOYED_SITE
from sitework import confirm, shell

MERGE = "a" * 40
NEWER = "b" * 40
NEWEST = "d" * 40
REVERT = "e" * 40
DEPLOYS = "gh run list --workflow Build and deploy --branch main --event push"
EVALS = "gh run list --workflow Site eval --event workflow_run"
OWNERS_TESTS = f"{sys.executable} -m unittest discover -s owner_tests -t ."
DOWNLOAD = "gh run download"
LIMITS = "gh api -H Accept: application/vnd.github.raw repos/{owner}/{repo}/contents/limits.json"
HEAD = "git ls-remote origin refs/heads/main"
"""The line that asks GitHub itself for the head of main, which the checkout's own `origin/main` may be behind."""
BEFORE = {
    "git fetch origin main": "",
    "git worktree add --detach": "",
    f"{sys.executable} -m sitebuild": "",
    "git worktree remove --force": "",
    "git checkout": "",
    "git show": "",
}
"""The answers to the commands that build the commit before the merge, in a worktree of its own (#355), and to the
reading of the owner's tests a commit has, which here is none."""
ONE_TEST = f"{sys.executable} -c"
"""How the command that runs one test alone begins."""


def failing(*tests: str) -> shell.Failed:
    """The owner's tests' runner, failing each of `tests` with an AssertionError that names it, as it prints them."""
    printed = []
    for test in tests:
        printed += ["=" * 70, f"FAIL: {test} (owner_tests.test_it.Sentence.{test})", "-" * 70]
        printed += ["Traceback (most recent call last):", '  File "test_it.py", line 9, in test', "    self.fail()"]
        printed += [f"AssertionError: {test} found nothing", ""]
    printed += ["-" * 70, "Ran 37 tests in 31.512s", "", f"FAILED (failures={len(tests)})"]
    return shell.Failed("\n".join(printed))


def failed_run(printed: str) -> shell.Failed:
    """One of the owner's tests run alone, failing as `printed` has it."""
    return shell.Failed(printed.replace("Ran 37 tests", "Ran 1 test"))


def head(commit: str) -> str:
    """The head of main, as `git ls-remote` gives it."""
    return f"{commit}\trefs/heads/main"


class InTurn:
    """Answers given one at each asking, and the last of them from then on."""

    def __init__(self, *answers):
        self.answers = list(answers)

    def next(self):
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]


class Shell:
    """Stands in for `sitework.shell.run`. A command is answered by the answer whose words it begins with, the
    longest of them when several do, and a command with no answer fails the test. An answer that is not text is
    given as the JSON `gh` would print, and one that is an error is raised. An answer that can be called is
    called with the command, for a command that writes a file, and what it gives is the answer."""

    def __init__(self, answers: dict):
        self.answers = answers
        self.ran = []
        self.env = {}

    def __call__(self, *command, cwd=None, check=True, stdin=None, env=None, both=False):
        line = " ".join(command)
        self.ran.append(line)
        self.env[line] = env
        starts = [start for start in self.answers if line.startswith(start)]
        if not starts:
            raise AssertionError(f"the test gave no answer for: {line}")
        answer = self.answers[max(starts, key=len)]
        if isinstance(answer, InTurn):
            answer = answer.next()
        if callable(answer):
            answer = answer(command)
        if isinstance(answer, Exception):
            raise answer
        return answer if isinstance(answer, str) else json.dumps(answer)

    def count(self, start: str) -> int:
        return len([line for line in self.ran if line.startswith(start)])


def run(number: int, commit: str = MERGE, conclusion: str = "success", made: str = "12:00:00", done: str = "12:02:00"):
    """A run of a workflow, as `gh run list` gives one. One with no conclusion is still running."""
    return {
        "conclusion": conclusion,
        "createdAt": f"2026-11-22T{made}Z",
        "databaseId": number,
        "headSha": commit,
        "status": "completed" if conclusion else "in_progress",
        "updatedAt": f"2026-11-22T{done}Z",
        "url": f"https://github.com/the-owner/the-site/actions/runs/{number}",
    }


def pull(number: int, branch: str, merge: str, merged: str) -> dict:
    """A pull request that merged, as `gh pr list` gives one."""
    return {
        "number": number,
        "state": "MERGED",
        "headRefName": branch,
        "headRefOid": f"{number:040x}",
        "isCrossRepository": False,
        "mergeCommit": {"oid": merge},
        "mergedAt": f"2026-11-22T{merged}Z",
    }


def uploads(results: dict):
    """An answer to `gh run download` that writes `results` as the eval's results.json into the folder the
    command names, as the download of the eval's artifact does."""

    def download(command: tuple[str, ...]) -> str:
        folder = Path(command[command.index("--dir") + 1])
        (folder / "results.json").write_text(json.dumps(results), encoding="utf-8")
        return ""

    return download


def jobs(upload: str | None) -> dict:
    """A deploy run's jobs, as `gh run view` gives them. With no `upload`, the deploy job ran no step."""
    steps = [
        {"conclusion": "success", "name": "Upload only the newest push", "number": 4, "status": "completed"},
        {"conclusion": upload, "name": "Upload to Cloudflare Pages", "number": 5, "status": "completed"},
    ]
    build = [{"conclusion": "success", "name": "Build the pages", "number": 6, "status": "completed"}]
    return {
        "jobs": [
            {"conclusion": "success", "name": "build", "status": "completed", "steps": build},
            {"conclusion": "success", "name": "deploy", "status": "completed", "steps": steps if upload else []},
        ]
    }


class ConfirmTest(unittest.TestCase):
    """A test with the stand-in in place, and issue #27 merged, uploaded, and measured, so that each test changes
    the one answer it is about. The eval's run kept no artifact, so its numbers are read by the tests that give
    one."""

    def setUp(self):
        self.answers = {
            "gh pr list --state merged": [pull(40, "agent/27-stop-clipping", MERGE, "11:59:58")],
            f"{DEPLOYS} --commit {MERGE}": [run(500)],
            "gh run view 500": jobs("success"),
            f"{EVALS} --commit {MERGE}": [run(600, made="12:02:03", done="12:04:30")],
            OWNERS_TESTS: "",
            DOWNLOAD: shell.Failed("no artifact found"),
            DEPLOYS: [],
            **BEFORE,
        }
        self.shell = Shell(self.answers)
        self.enterContext(mock.patch.object(shell, "run", self.shell))
        self.slept = []
        self.enterContext(mock.patch.object(confirm, "sleep", self.slept.append))
        self.enterContext(mock.patch.dict(os.environ))
        os.environ.pop("SITE", None)

    def run_command(self, *arguments: str) -> tuple[int, dict | None, str]:
        """Run `confirm`, and give its exit code, the JSON object it printed last, and its progress."""
        printed, progress = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(progress):
            code = confirm.main("confirm", list(arguments))
        text = printed.getvalue()
        return code, json.loads(text) if text.lstrip().startswith("{") else None, text + progress.getvalue()


class TheMergeFollowedAgain(ConfirmTest):
    """The feedback loop follows a merge that changed no page a second time, for the eval or for what the first follow
    could not read, with what that one found (#476)."""

    def again(self, earlier: dict) -> dict:
        with contextlib.redirect_stderr(io.StringIO()):
            return confirm.follow(MERGE, earlier)

    def test_the_owner_s_tests_tried_to_their_end_on_this_deploy_are_not_tried_again_and_a_failure_stands(self):
        self.answers[OWNERS_TESTS] = failing("test_the_board_opens")
        with contextlib.redirect_stderr(io.StringIO()):
            earlier = confirm.follow(MERGE)
        tried = self.shell.count(OWNERS_TESTS)
        report = self.again(earlier)
        self.assertEqual(self.shell.count(OWNERS_TESTS), tried)
        self.assertEqual((report["live"], report["failed"]), (earlier["live"], ["live"]))

    def test_the_owner_s_tests_are_tried_again_when_the_deploy_is_another_or_they_did_not_end(self):
        deploy = {"run": 500, "commit": MERGE, "result": "success"}
        cases = {
            "another deploy": {"deploy": deploy | {"run": 499}, "live": {"result": "failed"}},
            "not run": {"deploy": deploy, "live": {"result": "not run"}},
        }
        for case, earlier in cases.items():
            with self.subTest(case=case):
                self.assertEqual(self.again(earlier)["live"]["result"], "passed")


class TheRuns(ConfirmTest):
    def test_the_newest_deploy_is_looked_for_among_the_pushes_to_main_alone(self):
        self.answers[DEPLOYS] = [run(501)]
        self.assertEqual(confirm.deploy_run()["databaseId"], 501)
        (asked,) = self.shell.ran
        self.assertTrue(asked.startswith(f"{DEPLOYS} --limit 1 "), asked)

    def test_the_eval_that_followed_a_deploy_is_the_first_made_for_its_commit_once_the_deploy_had_finished(self):
        self.answers[f"{EVALS} --commit {MERGE}"] = [
            run(603, made="12:09:00", done="12:11:00"),
            run(602, made="12:02:03", done="12:04:30"),
            run(601, made="12:01:10", done="12:01:40"),
        ]
        self.assertEqual(confirm.eval_after(run(500))["databaseId"], 602)

    def test_no_eval_followed_a_deploy_when_each_one_for_its_commit_was_made_before_it_finished(self):
        self.answers[f"{EVALS} --commit {MERGE}"] = [run(601, made="12:01:10", done="12:01:40")]
        self.assertIsNone(confirm.eval_after(run(500)))

    def test_a_deploy_run_not_listed_by_its_commit_is_found_among_the_newest_by_its_head_sha(self):
        self.answers[f"{DEPLOYS} --commit {MERGE}"] = []
        self.answers[DEPLOYS] = [run(502, NEWER), run(501, MERGE)]
        self.assertEqual(confirm.deploy_run(MERGE), run(501, MERGE))


class Confirm(ConfirmTest):
    def test_a_feature_that_was_uploaded_passes_the_owners_tests_and_passed_the_eval_exits_0(self):
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 0)
        self.assertEqual(
            report,
            {
                "issue": 27,
                "merge": MERGE,
                "deploy": {"run": 500, "commit": MERGE, "result": "success"},
                "live": {"result": "passed", "tries": 1},
                "eval": {"run": 600, "result": "success"},
                "failed": [],
            },
        )
        self.assertEqual(self.slept, [])

    def test_it_looks_every_20_seconds_until_the_deploy_has_finished(self):
        self.answers[f"{DEPLOYS} --commit {MERGE}"] = InTurn([], [run(500, conclusion="")], [run(500)])
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 0)
        self.assertEqual(self.slept, [20, 20])
        self.assertEqual(report["deploy"]["result"], "success")

    def test_a_deploy_that_has_not_finished_after_20_minutes_fails_and_nothing_else_is_tried(self):
        self.answers[f"{DEPLOYS} --commit {MERGE}"] = [run(500, conclusion="")]
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 1)
        self.assertEqual(sum(self.slept), 20 * 60)
        self.assertEqual(set(self.slept), {20})
        self.assertEqual(report["deploy"]["result"], "not finished")
        self.assertEqual((report["live"]["result"], report["eval"]["result"]), ("not run", "not run"))
        self.assertEqual(report["failed"], ["deploy", "live", "eval"])
        self.assertEqual(self.shell.count(OWNERS_TESTS), 0)

    def test_a_deploy_that_failed_exits_1_and_the_owners_tests_are_not_run(self):
        self.answers[f"{DEPLOYS} --commit {MERGE}"] = [run(500, conclusion="failure")]
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 1)
        self.assertEqual(report["deploy"], {"run": 500, "commit": MERGE, "result": "failure"})
        self.assertIn("deploy", report["failed"])
        self.assertEqual(self.shell.count(OWNERS_TESTS), 0)

    def test_when_the_upload_was_left_to_a_newer_push_the_run_for_that_push_is_followed(self):
        self.answers["gh run view 500"] = jobs("skipped")
        self.answers[HEAD] = head(NEWER)
        self.answers[f"{DEPLOYS} --commit {NEWER}"] = InTurn([run(510, NEWER, "")], [run(510, NEWER, done="12:05:00")])
        self.answers["gh run view 510"] = jobs("success")
        self.answers[f"{EVALS} --commit {NEWER}"] = [run(610, NEWER, made="12:05:02", done="12:07:30")]
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 0)
        self.assertEqual(report["merge"], MERGE)
        self.assertEqual(report["deploy"], {"run": 510, "commit": NEWER, "result": "success"})
        self.assertEqual(report["eval"], {"run": 610, "result": "success"})

    def test_the_newer_push_that_is_followed_is_the_head_of_main_as_github_has_it(self):
        # Every push to main starts a run, so the head always has one to follow. The checkout's own copy of
        # main is as old as its last fetch, and is asked nothing: a head read from it could be the merge itself,
        # and the deploy would then be said not to have uploaded.
        self.answers["gh run view 500"] = jobs("skipped")
        self.answers[HEAD] = head(NEWER)
        self.answers[f"{DEPLOYS} --commit {NEWER}"] = [run(510, NEWER, done="12:05:00")]
        self.answers["gh run view 510"] = jobs("success")
        self.answers[f"{EVALS} --commit {NEWER}"] = [run(610, NEWER, made="12:05:02", done="12:07:30")]
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 0)
        self.assertEqual(report["deploy"]["commit"], NEWER)
        self.assertEqual([line for line in self.shell.ran if line.startswith("git")], [HEAD])

    def test_a_newer_push_that_left_its_upload_to_one_newer_still_is_followed_in_its_turn(self):
        self.answers["gh run view 500"] = jobs("skipped")
        self.answers[HEAD] = InTurn(head(NEWER), head(NEWEST))
        self.answers[f"{DEPLOYS} --commit {NEWER}"] = [run(510, NEWER, done="12:05:00")]
        self.answers["gh run view 510"] = jobs("skipped")
        self.answers[f"{DEPLOYS} --commit {NEWEST}"] = [run(511, NEWEST, done="12:08:00")]
        self.answers["gh run view 511"] = jobs("success")
        self.answers[f"{EVALS} --commit {NEWEST}"] = [run(611, NEWEST, made="12:08:02", done="12:10:30")]
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 0)
        self.assertEqual(report["deploy"], {"run": 511, "commit": NEWEST, "result": "success"})
        self.assertEqual(report["eval"], {"run": 611, "result": "success"})

    def test_a_run_for_the_newest_push_whose_upload_did_not_run_fails_the_deploy(self):
        self.answers["gh run view 500"] = jobs(None)
        self.answers[HEAD] = head(MERGE)
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 1)
        self.assertEqual(report["deploy"], {"run": 500, "commit": MERGE, "result": "not uploaded"})

    def test_the_owners_tests_are_run_against_the_live_address_that_the_eval_owns(self):
        self.run_command("27")
        self.assertEqual(self.shell.env[OWNERS_TESTS], {"SITE": DEPLOYED_SITE})

    def test_the_live_address_is_handed_to_the_owners_tests_alone_and_does_not_outlive_them(self):
        self.run_command("27")
        others = {line: env for line, env in self.shell.env.items() if line != OWNERS_TESTS}
        self.assertEqual(set(others.values()), {None})
        self.assertNotIn("SITE", os.environ)

    def test_owners_tests_that_fail_while_a_cache_serves_the_old_page_are_tried_again_each_minute(self):
        # The second answer is the run on the commit before the merge, which the old page passes.
        stale = shell.Failed("FAIL: test_the_table_wraps\nAssertionError")
        self.answers[OWNERS_TESTS] = InTurn(stale, "", stale, "")
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 0)
        self.assertEqual(report["live"], {"result": "passed", "tries": 3})
        self.assertEqual(self.slept, [60, 60])

    def test_a_failure_only_the_change_has_still_tries_again_for_ten_minutes_and_still_fails(self):
        # The second answer is the run on the commit before the merge, which passes, so the failure is the change's.
        self.answers[OWNERS_TESTS] = InTurn(failing("test_the_table_wraps"), "", failing("test_the_table_wraps"))
        code, report, printed = self.run_command("27")
        self.assertEqual(code, 1)
        self.assertEqual(self.slept, [60] * 10)
        self.assertEqual(self.shell.count(OWNERS_TESTS), 12)
        self.assertEqual(report["live"], {"result": "failed", "tries": 11, "tests": 37})
        self.assertEqual(report["failed"], ["live"])
        self.assertIn("FAIL: test_the_table_wraps", printed)

    def test_the_same_tests_naming_different_rows_stop_after_three_failures_without_blame(self):
        rows = [shell.Failed(str(failing("test_row")).replace("nothing", name)) for name in ("one", "two", "three")]
        self.answers[OWNERS_TESTS] = InTurn(rows[0], "", rows[1], rows[2])
        code, report, printed = self.run_command("27")
        self.assertEqual(code, 1)
        self.assertEqual(report["live"], {"result": "failed", "tries": 3, "tests": 37})
        self.assertEqual(self.slept, [60, 60])
        self.assertIn("The same tests failed 3 times", printed)
        self.assertIn("test_row found three", printed)

    def test_changing_subtest_rows_count_towards_the_same_test_but_do_not_prove_it_failed_before(self):
        def row(name):
            return shell.Failed(str(failing("test_row")).replace("test_row)\n", f"test_row) (repo='{name}')\n"))

        self.answers[OWNERS_TESTS] = InTurn(row("one"), row("old"), row("two"), row("three"))
        code, report, printed = self.run_command("27")
        self.assertEqual(code, 1)
        self.assertEqual(report["live"], {"result": "failed", "tries": 3, "tests": 37})
        self.assertIn("(repo='three')", printed)

    def test_tries_whose_errors_differ_only_after_the_first_line_are_not_yet_a_fault_that_stays(self):
        # What a page held can differ from one try to the next while a cache still gives the old one (#550).
        first = str(failing("test_row")).replace("found nothing", "count '5'\nActual value: 1")
        tries = [shell.Failed(first.replace("value: 1", f"value: {held}")) for held in (1, 2, 3)]
        self.answers[OWNERS_TESTS] = InTurn(tries[0], "", *tries[1:], "")
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 0)
        self.assertEqual(report["live"], {"result": "passed", "tries": 4})

    def test_a_different_test_or_an_error_breaks_the_run_of_repeated_failures(self):
        first = failing("test_row")
        second = shell.Failed(str(first).replace("nothing", "a different row"))
        for interruption in (
            failing("test_other"),
            shell.Failed("connection lost"),
            shell.Failed(str(first).replace("FAIL:", "ERROR:")),
        ):
            self.answers[OWNERS_TESTS] = InTurn(first, "", second, interruption, first, second, "")
            code, report, _ = self.run_command("27")
            self.assertEqual(code, 0)
            self.assertEqual(report["live"], {"result": "passed", "tries": 6})

    def test_a_failure_the_commit_before_shares_stops_at_once_as_the_sites_own(self):
        shared = failing("test_the_table_wraps")
        self.answers[OWNERS_TESTS] = InTurn(shared, shared)
        code, report, printed = self.run_command("27")
        self.assertEqual(code, 1)
        self.assertEqual(self.slept, [])
        self.assertEqual(self.shell.count(OWNERS_TESTS), 2)
        self.assertEqual(
            report["live"],
            {
                "result": "failed",
                "tries": 1,
                "tests": 37,
                "failed before": ["test_the_table_wraps (owner_tests.test_it.Sentence.test_the_table_wraps)"],
            },
        )
        self.assertEqual(report["failed"], ["live"])
        self.assertTrue(self.shell.env[OWNERS_TESTS]["SITE"].startswith("http://127.0.0.1:"))
        (added,) = [line for line in self.shell.ran if line.startswith("git worktree add")]
        self.assertTrue(added.endswith(f" {MERGE}^"), added)

    def test_the_commit_before_is_tried_on_the_data_the_live_site_was_built_from(self):
        # On #441 a board day was published after the merge and brought the failure, and the commit before, built
        # with its own older data, passed (#482).
        self.answers["gh run view 500"] = jobs("skipped")
        self.answers[HEAD] = head(NEWER)
        self.answers[f"{DEPLOYS} --commit {NEWER}"] = [run(510, NEWER, done="12:05:00")]
        self.answers["gh run view 510"] = jobs("success")
        self.answers[f"{EVALS} --commit {NEWER}"] = [run(610, NEWER, made="12:05:02", done="12:07:30")]
        self.answers[OWNERS_TESTS] = failing("test_the_search")
        _, report, _ = self.run_command("27")
        self.assertIn("failed before", report["live"])
        self.assertEqual(
            [line for line in self.shell.ran if line.startswith("git checkout")],
            [f"git checkout {NEWER} -- site-data"],
        )

    def test_a_test_that_failed_otherwise_before_the_change_is_not_said_to_have_failed_before(self):
        # Its name and its exception are the same each time, and what went wrong is not (#482).
        now = str(failing("test_row")).replace("test_it.py", "owner_tests/test_it.py")
        # Playwright gives what a page held on the second line of its error, after what was expected of it.
        now = now.replace(
            "found nothing", "Locator expected to have count '5'\nActual value: 0\nCall log:\n  - of 'History'"
        )
        for was in (
            now.replace("count '5'", "count '6'"),
            now.replace("value: 0", "value: 9"),
            # Only the log names what was looked for, so another heading that was missing read as this one.
            now.replace("'History'", "'Root'"),
            now.replace("self.fail()", "self.assertFalse(rows)"),
        ):
            with self.subTest(was=was):
                self.answers[OWNERS_TESTS] = InTurn(shell.Failed(now), shell.Failed(was), shell.Failed(now))
                _, report, printed = self.run_command("27")
                self.assertEqual(report["live"]["result"], "failed")
                self.assertNotIn("failed before", report["live"])
                self.assertNotIn("failed before the change too", printed)

    def test_what_playwright_logged_of_its_call_does_not_tell_two_failures_apart(self):
        now = str(failing("test_row")).replace(
            "found nothing", "count '5'\nActual value: 9\nCall log:\n  - waiting for locator('i')\n    9 × resolved"
        )
        was = shell.Failed(now.replace("9 ×", "8 ×"))
        self.answers[OWNERS_TESTS] = InTurn(shell.Failed(now), was, shell.Failed(now))
        _, report, _ = self.run_command("27")
        self.assertIn("failed before", report["live"])

    def test_a_failure_whose_error_the_runner_did_not_give_matches_none(self):
        bare = shell.Failed(f"FAIL: test_row (owner_tests.test_it.Sentence.test_row)\n{'-' * 70}\n")
        self.answers[OWNERS_TESTS] = bare
        _, report, _ = self.run_command("27")
        self.assertNotIn("failed before", report["live"])

    def test_the_address_of_the_site_in_an_error_does_not_tell_two_failures_apart(self):
        def at(site: str) -> shell.Failed:
            return shell.Failed(str(failing("test_row")).replace("nothing", f"nothing at {site}/days/"))

        self.answers[OWNERS_TESTS] = InTurn(at(DEPLOYED_SITE), at("http://127.0.0.1:50213"), at(DEPLOYED_SITE))
        _, report, _ = self.run_command("27")
        self.assertEqual(report["live"]["failed before"], ["test_row (owner_tests.test_it.Sentence.test_row)"])

    def test_one_failure_whose_tries_take_minutes_is_tried_for_ten_minutes_and_not_eleven_times(self):
        # Eleven tries of one test on #441 took an hour, and the harness cut the command off (#482).
        passed = [0.0]
        self.enterContext(mock.patch.object(confirm, "clock", lambda: passed[0]))

        def slow(command: tuple[str, ...]):
            passed[0] += 150
            live = self.shell.env[" ".join(command)] == {"SITE": DEPLOYED_SITE}
            return failing("test_the_search") if live else ""

        self.answers[OWNERS_TESTS] = slow
        code, report, printed = self.run_command("27")
        self.assertEqual((code, report["live"]["result"], report["live"]["tries"]), (1, "failed", 4))
        self.assertIn("still fail 10 minutes after", printed)

    def test_how_often_a_test_that_still_fails_does_so_before_the_change_and_after_it_is_given(self):
        # On #672 only a run built by hand showed that the test failed some of the time on both commits (#482).
        source = "class Sentence:\n    def test_row(self): pass\n"
        self.answers["git show"] = source
        self.answers[OWNERS_TESTS] = InTurn(failing("test_row"), "", failing("test_row"))
        failed = failed_run(str(failing("test_row")))
        self.answers[ONE_TEST] = InTurn(failed, "", "", "", "", failed, "", failed, failed, "")
        code, report, _ = self.run_command("27")
        name = "test_row (owner_tests.test_it.Sentence.test_row)"
        self.assertEqual((code, report["live"]["result"]), (1, "failed"))
        self.assertEqual(report["live"]["rates"], {name: {"before": "1 of 5", "after": "3 of 5"}})

    def test_a_run_that_fails_otherwise_than_on_the_live_site_is_not_counted_with_those_that_fail_so(self):
        # A Chrome that did not start would have read as the fault being there before the change (#482).
        self.answers["git show"] = "class Sentence:\n    def test_row(self): pass\n"
        self.answers[OWNERS_TESTS] = InTurn(failing("test_row"), "", failing("test_row"))
        as_live = str(failing("test_row"))
        otherwise = failed_run(as_live.replace("AssertionError: test_row found nothing", "Error: no browser"))
        self.answers[ONE_TEST] = InTurn(*[otherwise] * 5, failed_run(as_live), "", "", otherwise, "")
        _, report, _ = self.run_command("27")
        (rates,) = report["live"]["rates"].values()
        self.assertEqual(rates, {"before": "0 of 5, 5 failed otherwise", "after": "1 of 5, 1 failed otherwise"})

    def test_a_test_skipped_on_the_commit_before_is_not_said_to_have_passed_there(self):
        self.answers["git show"] = "class Sentence:\n    def test_row(self): pass\n"
        self.answers[OWNERS_TESTS] = InTurn(failing("test_row"), "", failing("test_row"))
        self.answers[ONE_TEST] = InTurn(*[shell.Failed("skipped", 3)] * 5, failed_run(str(failing("test_row"))))
        _, report, _ = self.run_command("27")
        (rates,) = report["live"]["rates"].values()
        self.assertEqual(rates, {"before": "skipped", "after": "5 of 5"})

    def test_a_first_try_after_ten_minutes_is_tried_three_times_all_the_same(self):
        # The commit before is built and tried after the first, which can take the ten minutes by itself (#482).
        passed = [0.0]
        self.enterContext(mock.patch.object(confirm, "clock", lambda: passed[0]))

        def slow(command: tuple[str, ...]):
            passed[0] += 700
            return failing("test_row") if self.shell.env[" ".join(command)] == {"SITE": DEPLOYED_SITE} else ""

        self.answers[OWNERS_TESTS] = slow
        _, report, _ = self.run_command("27")
        self.assertEqual(report["live"]["tries"], 3)

    def test_a_test_the_change_added_is_not_said_to_have_failed_on_the_commit_before(self):
        # Run there by its name it would end in an error, which reads as a failure (#482).
        self.answers["git show"] = "class Sentence:\n    def test_row(self): pass\n"
        self.answers[f"git show {MERGE}^:"] = ""
        self.answers[OWNERS_TESTS] = InTurn(failing("test_row"), "", failing("test_row"))
        self.answers[ONE_TEST] = failed_run(str(failing("test_row")))
        _, report, _ = self.run_command("27")
        (rates,) = report["live"]["rates"].values()
        self.assertEqual(rates, {"before": "not there", "after": "5 of 5"})

    def test_the_summary_lists_each_failing_test_after_the_whole_failure_and_says_which_failed_before_the_change_too(
        self,
    ):
        self.answers[OWNERS_TESTS] = InTurn(failing("test_a", "test_b"), failing("test_a"), failing("test_a", "test_b"))
        _, _, printed = self.run_command("27")
        lines = printed.splitlines()
        heading = f"The owner's tests that failed on {DEPLOYED_SITE}, 2 of them:"
        self.assertIn(heading, lines)
        self.assertGreater(lines.index(heading), max(at for at, line in enumerate(lines) if line.startswith("FAILED")))
        self.assertEqual(
            lines[lines.index(heading) : lines.index(heading) + 3],
            [
                heading,
                "test_a (owner_tests.test_it.Sentence.test_a): AssertionError: test_a found nothing. It failed "
                "before the change too.",
                "test_b (owner_tests.test_it.Sentence.test_b): AssertionError: test_b found nothing.",
            ],
        )

    def test_how_many_of_the_owners_tests_ran_on_the_live_site_is_printed(self):
        self.answers[OWNERS_TESTS] = "\n".join(["....", "-" * 70, "Ran 37 tests in 31.512s", "", "OK"])
        _, report, _ = self.run_command("27")
        self.assertEqual(report["live"], {"result": "passed", "tries": 1, "tests": 37})

    def test_the_evals_medians_are_printed_beside_their_limits_as_the_commit_it_measured_has_them(self):
        measured = {"performance": {"median": 97, "runs": [96, 97, 97, 97, 98]}}
        slower = {"performance": {"median": 100, "runs": [100] * 5}}
        self.answers[DOWNLOAD] = uploads({"commit": NEWER, "pages": {"/": {"phone": measured, "desktop": slower}}})
        self.answers[LIMITS] = {
            "eval": {
                "phone": {"performance": {"limit": 90, "reason": "The owner lowered it."}},
                "desktop": {"performance": {"limit": 95, "reason": "Every run scored 100."}},
            }
        }
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 0)
        self.assertEqual(
            report["eval"],
            {
                "run": 600,
                "result": "success",
                "numbers": {
                    "/": {
                        "phone": {"performance": {"median": 97, "limit": 90}},
                        "desktop": {"performance": {"median": 100, "limit": 95}},
                    }
                },
            },
        )
        self.assertEqual(self.shell.count(f"{DOWNLOAD} 600 --name site-eval --dir "), 1)
        self.assertEqual(self.shell.count(f"{LIMITS}?ref={NEWER}"), 1)

    def test_an_eval_that_failed_exits_1_and_is_named_as_what_failed(self):
        self.answers[f"{EVALS} --commit {MERGE}"] = [run(600, conclusion="failure", made="12:02:03", done="12:04:30")]
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 1)
        self.assertEqual(report["eval"], {"run": 600, "result": "failure"})
        self.assertEqual(report["failed"], ["eval"])

    def test_it_looks_every_20_seconds_until_the_eval_has_finished(self):
        running = run(600, conclusion="", made="12:02:03", done="12:02:03")
        self.answers[f"{EVALS} --commit {MERGE}"] = InTurn([], [running], [run(600, made="12:02:03", done="12:04:30")])
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 0)
        self.assertEqual(self.slept, [20, 20])

    def test_an_eval_that_has_not_finished_after_20_minutes_fails(self):
        self.answers[f"{EVALS} --commit {MERGE}"] = [run(600, conclusion="", made="12:02:03", done="12:02:03")]
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 1)
        self.assertEqual(sum(self.slept), 20 * 60)
        self.assertEqual(report["eval"], {"run": 600, "result": "not finished"})

    def test_an_eval_that_measured_nothing_is_not_read_and_the_eval_of_the_newest_deploy_to_main_is_waited_for(self):
        for ended in ("cancelled", "skipped"):
            with self.subTest(ended=ended):
                self.slept.clear()
                self.answers[f"{EVALS} --commit {MERGE}"] = [
                    run(600, conclusion=ended, made="12:02:03", done="12:03:01")
                ]
                self.answers[DEPLOYS] = [run(510, NEWER, made="12:01:00", done="12:02:58")]
                running = run(610, NEWER, "", made="12:03:00", done="12:03:00")
                self.answers[f"{EVALS} --commit {NEWER}"] = InTurn(
                    [], [running], [run(610, NEWER, made="12:03:00", done="12:05:30")]
                )
                code, report, printed = self.run_command("27")
                self.assertEqual(code, 0)
                self.assertEqual(report["deploy"], {"run": 500, "commit": MERGE, "result": "success"})
                self.assertEqual(report["eval"], {"run": 610, "result": "success"})
                self.assertEqual(self.slept, [20, 20])
                for part in (ended, "actions/runs/600", NEWER[:7], "actions/runs/610"):
                    self.assertIn(part, printed)

    def test_the_eval_of_the_newest_deploy_that_failed_fails_and_is_the_run_that_is_named(self):
        self.answers[f"{EVALS} --commit {MERGE}"] = [run(600, conclusion="cancelled", made="12:02:03", done="12:03:01")]
        self.answers[DEPLOYS] = [run(510, NEWER, made="12:01:00", done="12:02:58")]
        self.answers[f"{EVALS} --commit {NEWER}"] = [run(610, NEWER, "failure", made="12:03:00", done="12:05:30")]
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 1)
        self.assertEqual(report["eval"], {"run": 610, "result": "failure"})
        self.assertEqual(report["failed"], ["eval"])

    def test_when_the_newest_deploys_eval_was_cancelled_in_its_turn_the_deploy_that_is_then_newest_is_followed(self):
        self.answers[f"{EVALS} --commit {MERGE}"] = [run(600, conclusion="cancelled", made="12:02:03", done="12:03:01")]
        self.answers[DEPLOYS] = InTurn(
            [run(510, NEWER, made="12:01:00", done="12:02:58")], [run(511, NEWEST, made="12:02:00", done="12:04:00")]
        )
        self.answers[f"{EVALS} --commit {NEWER}"] = [run(610, NEWER, "cancelled", made="12:03:00", done="12:04:02")]
        self.answers[f"{EVALS} --commit {NEWEST}"] = [run(611, NEWEST, made="12:04:01", done="12:06:30")]
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 0)
        self.assertEqual(report["eval"], {"run": 611, "result": "success"})

    def test_an_eval_that_measured_nothing_after_the_newest_deploy_itself_is_reported_as_it_ended(self):
        self.answers[f"{EVALS} --commit {MERGE}"] = [run(600, conclusion="cancelled", made="12:02:03", done="12:03:01")]
        self.answers[DEPLOYS] = [run(500)]
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 1)
        self.assertEqual(report["eval"], {"run": 600, "result": "cancelled"})
        self.assertEqual(self.slept, [])

    def test_an_eval_that_measured_is_read_without_asking_for_the_newest_deploy(self):
        for ended in ("success", "failure", "timed_out"):
            with self.subTest(ended=ended):
                self.answers[f"{EVALS} --commit {MERGE}"] = [
                    run(600, conclusion=ended, made="12:02:03", done="12:04:30")
                ]
                _, report, _ = self.run_command("27")
                self.assertEqual(report["eval"], {"run": 600, "result": ended})
        self.assertEqual([line for line in self.shell.ran if line.startswith(f"{DEPLOYS} --limit")], [])

    def test_after_a_mend_the_mends_merge_is_the_one_followed_since_it_is_the_features_newest(self):
        self.answers["gh pr list --state merged"] += [pull(42, "agent/27-stop-clipping", NEWER, "12:20:00")]
        self.answers[f"{DEPLOYS} --commit {NEWER}"] = [run(510, NEWER, made="12:20:02", done="12:22:00")]
        self.answers["gh run view 510"] = jobs("success")
        self.answers[f"{EVALS} --commit {NEWER}"] = [run(610, NEWER, made="12:22:03", done="12:24:30")]
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 0)
        self.assertEqual(report["merge"], NEWER)
        self.assertEqual(report["deploy"], {"run": 510, "commit": NEWER, "result": "success"})
        self.assertEqual(report["eval"], {"run": 610, "result": "success"})

    def test_an_issue_with_no_merged_pull_request_exits_1_and_waits_for_nothing(self):
        self.answers["gh pr list --state merged"] = []
        code, report, printed = self.run_command("27")
        self.assertEqual(code, 1)
        self.assertIsNone(report)
        self.assertIn("#27", printed)
        self.assertEqual(self.shell.count("gh run"), 0)


class ConfirmARevert(ConfirmTest):
    """The feature's merge failed its eval and was reverted, and the revert's merge was uploaded and measured in
    its turn. An older revert of the feature merged before it."""

    def setUp(self):
        super().setUp()
        self.answers["gh pr list --state merged"] += [
            pull(39, "agent/27-revert", "f" * 40, "09:00:00"),
            pull(41, "agent/27-revert", REVERT, "12:30:00"),
        ]
        self.answers[f"{EVALS} --commit {MERGE}"] = [run(600, conclusion="failure", made="12:02:03", done="12:04:30")]
        self.answers[f"{DEPLOYS} --commit {REVERT}"] = [run(520, REVERT, made="12:30:02", done="12:32:00")]
        self.answers["gh run view 520"] = jobs("success")
        self.answers[f"{EVALS} --commit {REVERT}"] = [run(620, REVERT, made="12:32:03", done="12:34:30")]

    def test_with_revert_the_merge_of_the_newest_merged_revert_is_followed_through_the_same_three_steps(self):
        code, report, _ = self.run_command("27", "--revert")
        self.assertEqual(code, 0)
        self.assertEqual(
            report,
            {
                "issue": 27,
                "merge": REVERT,
                "deploy": {"run": 520, "commit": REVERT, "result": "success"},
                "live": {"result": "passed", "tries": 1},
                "eval": {"run": 620, "result": "success"},
                "failed": [],
            },
        )
        self.assertEqual(self.shell.count(OWNERS_TESTS), 1)

    def test_with_revert_a_revert_whose_own_deploy_failed_is_not_confirmed_by_the_features_deploy(self):
        self.answers[f"{DEPLOYS} --commit {REVERT}"] = [run(520, REVERT, "failure")]
        code, report, _ = self.run_command("27", "--revert")
        self.assertEqual(code, 1)
        self.assertEqual(report["deploy"], {"run": 520, "commit": REVERT, "result": "failure"})
        self.assertEqual(report["failed"], ["deploy", "live", "eval"])

    def test_without_revert_the_features_merge_is_still_the_one_followed(self):
        code, report, _ = self.run_command("27")
        self.assertEqual(code, 1)
        self.assertEqual((report["merge"], report["eval"]), (MERGE, {"run": 600, "result": "failure"}))

    def test_with_revert_a_feature_and_its_mend_that_one_revert_undid_are_followed_by_that_reverts_deploy(self):
        self.answers["gh pr list --state merged"] += [pull(42, "agent/27-stop-clipping", NEWER, "12:20:00")]
        code, report, _ = self.run_command("27", "--revert")
        self.assertEqual(code, 0)
        self.assertEqual(report["merge"], REVERT)

    def test_with_revert_a_revert_that_merged_before_the_features_newest_merge_is_not_followed(self):
        # The feature was landed again after its revert. That revert's deploy passed, and says nothing of whether
        # the site was put back from the merge that is on main now.
        self.answers["gh pr list --state merged"] += [pull(42, "agent/27-stop-clipping", NEWER, "12:45:00")]
        code, report, printed = self.run_command("27", "--revert")
        self.assertEqual(code, 1)
        self.assertIsNone(report)
        self.assertIn("#27's newest merge has no merged pull request that reverts it", printed)
        self.assertEqual(self.shell.count("gh run"), 0)

    def test_with_revert_and_no_merged_revert_it_says_so_and_exits_1(self):
        self.answers["gh pr list --state merged"] = [pull(40, "agent/27-stop-clipping", MERGE, "11:59:58")]
        code, report, printed = self.run_command("27", "--revert")
        self.assertEqual(code, 1)
        self.assertIsNone(report)
        self.assertIn("#27", printed)
        self.assertIn("reverts", printed)
        self.assertEqual(self.shell.count("gh run"), 0)


if __name__ == "__main__":
    unittest.main()
