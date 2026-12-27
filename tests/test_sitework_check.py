"""One command runs every check a change has to pass, the cheapest first: `python -m sitework check`.

No test here runs a check. A stand-in takes the place of `sitework.shell.run`, notes each command it is asked to
run, and fails the ones a test names, so that the owner's tests and the rest of the suite are only ever named.
"""

import contextlib
import fnmatch
import io
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from helpers import ROOT
from test_sitework_guard import said

from sitework import check, issue, loop, rules, shell

PYTHON = (sys.executable, "-m")
LINT = (*PYTHON, "ruff", "check", ".")
FORMAT = (*PYTHON, "ruff", "format", "--check", ".")
WHITE_SPACE = ("git", "diff", "--check", "origin/main...HEAD")
PROSE = (*PYTHON, "sitework", "prose")
GUARD = (*PYTHON, "sitework", "guard")
AGENTS = (*PYTHON, "unittest", "discover", "-s", "tests")
THE_REST = ("the agents' tests, each file named",)  # stands for that command below, whichever files it names
OWNERS = (*PYTHON, "unittest", "discover", "-s", "owner_tests", "-t", ".")
NEW = (*PYTHON, "sitework", "new-tests")
DIFF = ("git", "diff", "--name-only", "--diff-filter=d", "origin/main...HEAD")
"""How a feature's check reads which files the change touches, to run their tests alone (26 November 2026)."""
CRITERIA = (*PYTHON, "sitework", "criteria", "--issue", "12")
NEW_OF_ISSUE = (*NEW, "--issue", "12")
"""The new tests as they are asked for a feature: with its issue, whose plan says which of them hold what stays
the same."""


class TheCheck(unittest.TestCase):
    def setUp(self):
        self.ran: list[tuple[str, ...]] = []
        self.failing: dict[tuple[str, ...], str] = {}  # what each command that is to fail prints
        self.said: list[dict] = []  # the comments of the owner's account on the issue
        self.touched = ""  # the files the change touches, as git names them
        self.enterContext(mock.patch.object(shell, "run", self.stand_in))
        self.enterContext(mock.patch.object(issue, "owner", return_value="the-owner"))
        self.comments = self.enterContext(mock.patch.object(issue, "comments", side_effect=lambda *asked: self.said))
        # One job runs each step after the one before, as the check did before the tests ran side by side (#289).
        self.enterContext(mock.patch.dict(os.environ, {check.JOBS: "1"}))

    def stand_in(self, *command: str, **options) -> str:
        self.ran.append(command)
        if command in self.failing:
            raise shell.Failed(self.failing[command])
        return self.touched if command == DIFF else ""

    def check(self, *arguments: str) -> tuple[int, list[str]]:
        return said(check.main, "check", *arguments)

    def steps_run(self) -> list[tuple[str, ...]]:
        """What was run, with the command that names the files of the agents' tests as `THE_REST`."""
        named = (sys.executable, "-c", check.NAMED)
        return [THE_REST if command[:3] == named else command for command in self.ran if command != DIFF]

    def test_it_runs_every_check_of_a_change_the_cheapest_first(self):
        code, _ = self.check()
        self.assertEqual(
            (code, self.steps_run()), (0, [LINT, FORMAT, WHITE_SPACE, PROSE, GUARD, THE_REST, OWNERS, NEW])
        )

    def test_the_criteria_are_checked_last_and_only_when_an_issue_is_given(self):
        code, _ = self.check("--issue", "12")
        self.assertEqual(
            (code, self.steps_run()), (0, [LINT, FORMAT, WHITE_SPACE, PROSE, GUARD, NEW_OF_ISSUE, CRITERIA])
        )

    def test_with_an_issue_only_the_test_files_the_change_touches_run_on_the_machine(self):
        # The owner chose on 26 November 2026 that a feature's check run the tests of the files its change adds or
        # edits, and leave every test to the pull request's job, which ran the same suite again after it.
        self.touched = "sitebuild/__init__.py\ntests/test_board.py\nowner_tests/test_a_board.py\n"
        code, _ = self.check("--issue", "12")
        self.assertEqual(code, 0)
        self.assertIn((sys.executable, "-c", check.NAMED, "test_board"), self.ran)
        self.assertIn((*PYTHON, "unittest", "owner_tests.test_a_board"), self.ran)
        self.assertNotIn(AGENTS, self.ran)
        self.assertNotIn(OWNERS, self.ran)

    def test_a_change_that_touches_no_guarded_path_is_not_run_against_the_tests_of_what_is_guarded(self):
        # A feature cannot change the workflow's scripts or the stale check, so their tests can tell it nothing,
        # and they were a third of the time the agents' tests took. The eval's tests build real pages: they stay.
        self.check()
        (named,) = [command for command in self.ran if command[:3] == (sys.executable, "-c", check.NAMED)]
        files = set(named[3:])
        every = {path.stem for path in (ROOT / "tests").glob("test*.py")}
        left_out = {"test_stale_check"} | {name for name in every if name.startswith("test_sitework_")}
        self.assertEqual(files, every - left_out)
        self.assertLessEqual({"test_build", "test_site_eval", "test_workflow", "test_page_weight"}, files)
        self.assertNotIn(AGENTS, self.ran)

    def test_every_file_of_tests_that_is_left_out_is_one_no_feature_may_change(self):
        # A file a feature may change has to run for that feature. Each pattern that leaves files out is a
        # guarded one, so the guard's step has already failed a change that touched such a file.
        guarded = [pattern for patterns in rules.GUARDED.values() for pattern in patterns]
        for path in (ROOT / "tests").glob("test*.py"):
            name = f"tests/{path.name}"
            if any(fnmatch.fnmatch(name, pattern) for pattern in rules.OWN_TESTS):
                with self.subTest(file=name):
                    self.assertTrue(any(fnmatch.fnmatch(name, pattern) for pattern in guarded))

    def test_with_an_issue_the_guard_lets_through_what_the_owner_allowed_for_it(self):
        # Without this a change the owner allowed could never pass on the machine, though the ship script lets it by.
        self.said = [
            {"body": "Go on.\n\nAllowed: pyproject.toml, uv.lock"},
            {"body": "Site workflow: picked up"},
            {"body": "Allowed: docs/adr/*"},
        ]
        code, _ = self.check("--issue", "12")
        allowing = (*GUARD, "--allow", "pyproject.toml", "uv.lock", "docs/adr/*")
        self.assertEqual(
            (code, self.steps_run()), (0, [LINT, FORMAT, WHITE_SPACE, PROSE, allowing, NEW_OF_ISSUE, CRITERIA])
        )
        self.assertEqual(self.comments.mock_calls, [mock.call(12, "the-owner")])

    def test_without_an_issue_no_comment_is_read_and_the_guard_allows_nothing(self):
        self.said = [{"body": "Allowed: uv.lock"}]
        for arguments in ([], ["--suite"]):
            with self.subTest(arguments=arguments):
                self.check(*arguments)
                self.assertEqual((issue.owner.mock_calls, self.comments.mock_calls), ([], []))
                self.assertFalse([command for command in self.ran if "--allow" in command])

    def test_the_steps_are_made_from_what_they_are_given_and_read_nothing(self):
        steps = dict(check.steps(12, False, ["uv.lock", "docs/adr/*"]))
        self.assertEqual(tuple(steps["the guarded paths"]), (*GUARD, "--allow", "uv.lock", "docs/adr/*"))
        self.assertEqual(tuple(dict(check.steps(12, False, []))["the guarded paths"]), GUARD)
        self.assertEqual((self.ran, issue.owner.mock_calls, self.comments.mock_calls), ([], [], []))

    def test_the_suite_is_the_lint_the_format_and_the_two_sets_of_tests_alone(self):
        # A checkout on GitHub holds no history, so nothing that reads the change runs there.
        code, _ = self.check("--suite")
        self.assertEqual((code, self.ran), (0, [LINT, FORMAT, AGENTS, OWNERS]))

    def test_it_stops_at_the_first_step_that_fails_and_shows_what_that_step_printed(self):
        self.failing = {GUARD: "uv.lock: a dependency\nAGENTS.md: the workflow's own scripts and documents"}
        code, lines = self.check()
        self.assertEqual((code, self.steps_run()), (1, [LINT, FORMAT, WHITE_SPACE, PROSE, GUARD]))
        self.assertEqual(lines[-2:], ["uv.lock: a dependency", "AGENTS.md: the workflow's own scripts and documents"])

    def test_it_prints_a_line_as_each_step_starts_and_one_as_it_ends_with_how_long_it_took(self):
        self.failing = {OWNERS: "FAILED (failures=1)"}
        clock = mock.Mock(monotonic=mock.Mock(side_effect=[0.0, 0.3, 10.0, 12.1, 20.0, 261.4, 300.0, 301.0]))
        with mock.patch.object(check, "time", clock):
            code, lines = self.check("--suite")
        self.assertEqual(
            (code, lines),
            (
                1,
                [
                    "the lint: started",
                    "the lint: passed in 0.3 s",
                    "the format: started",
                    "the format: passed in 2.1 s",
                    "the agents' tests: started",
                    "the agents' tests: passed in 241.4 s",
                    "the owner's tests: started",
                    "the owner's tests: failed after 1.0 s",
                    "FAILED (failures=1)",
                ],
            ),
        )

    def test_every_step_is_named_as_it_starts(self):
        self.touched = "tests/test_board.py\nowner_tests/test_a_board.py\n"
        _, lines = self.check("--issue", "12")
        self.assertEqual(
            [line.removesuffix(": started") for line in lines[::2]],
            [
                "the lint",
                "the format",
                "white space",
                "the prose",
                "the guarded paths",
                "the agents' tests the change touches, and those of the files it edits",
                "the owner's tests the change touches",
                "the new tests",
                "the criteria",
            ],
        )

    def test_what_a_step_printed_is_shown_where_the_output_cannot_write_one_of_its_characters(self):
        self.failing = {LINT: "a row reads 1 → 2"}
        written = io.BytesIO()
        pipe = io.TextIOWrapper(written, encoding="cp1252")
        with mock.patch.object(sys, "stdout", pipe):
            code = check.main("check", [])
        pipe.flush()
        self.assertEqual(code, 1)
        self.assertEqual(written.getvalue().decode("cp1252").splitlines()[-1], "a row reads 1 \\u2192 2")

    def test_the_loop_s_check_runs_the_loop_s_guard_and_no_criteria(self):
        steps = dict(check.steps(None, False, [".github/workflows/deploy.yml"], touched=[], loop=189))
        self.assertEqual(
            tuple(steps["the guarded paths"]), (*GUARD, "--loop", "--allow", ".github/workflows/deploy.yml")
        )
        self.assertNotIn("the criteria", steps)
        # The plan of each group says which tests hold what the code does already (#478).
        self.assertEqual(tuple(steps["the new tests"]), (*NEW, "--loop", "189"))
        self.assertEqual(tuple(steps["the branch"]), (*PYTHON, "sitework", "loop", "place", "189"))

    def test_the_loop_s_check_lets_through_what_the_owner_allowed_for_any_group_on_the_branch(self):
        # Each group's check guards the whole branch, as the landing does, so it reads the same allowances: a later
        # group's check would otherwise stop for a path the owner let an earlier group change (the review of the
        # second pull request, 28 November 2026).
        allowances = {189: [".github/workflows/deploy.yml"], 232: []}
        with (
            mock.patch.object(loop, "leads", return_value=[189]),
            mock.patch.object(loop, "allowed_for", side_effect=allowances.__getitem__),
        ):
            code, _ = self.check("--loop", "232")
        self.assertEqual(code, 0)
        self.assertIn((*GUARD, "--loop", "--allow", ".github/workflows/deploy.yml", *rules.KEEPER_OWN), self.ran)

    def test_the_loop_s_check_lets_through_what_the_owner_allowed_for_its_group(self):
        self.touched = "sitework/pickup.py\ntests/test_sitework_pickup.py\n"
        with mock.patch.object(loop, "allowed_for", return_value=[".github/workflows/deploy.yml"]) as allowed:
            code, _ = self.check("--loop", "189")
        self.assertEqual(code, 0)
        allowed.assert_called_once_with(189)
        self.assertIn((*GUARD, "--loop", "--allow", ".github/workflows/deploy.yml", *rules.KEEPER_OWN), self.ran)
        self.assertIn((sys.executable, "-c", check.NAMED, "test_sitework_pickup"), self.ran)
        self.assertNotIn(CRITERIA, self.ran)

    def test_the_loop_s_check_lets_the_keeper_s_own_files_wait_for_its_grant_and_names_them(self):
        # The landing holds them to the keeper's grant, so a group's check names them for the run to ask the keeper,
        # and runs their tests (the owner, 28 November 2026, on #261).
        self.touched = "sitework/keeper.py\ntests/test_sitework_keeper.py\n"
        with mock.patch.object(loop, "allowed_for", return_value=[]):
            code, printed = self.check("--loop", "189")
        self.assertEqual(code, 0)
        self.assertIn((*GUARD, "--loop", "--allow", *rules.KEEPER_OWN), self.ran)
        self.assertIn(
            "the keeper's own files, which wait for its grant: sitework/keeper.py, tests/test_sitework_keeper.py",
            printed,
        )

    def test_the_suite_and_an_issue_are_not_given_together(self):
        with mock.patch.object(sys, "stderr", io.StringIO()), self.assertRaises(SystemExit) as stopped:
            check.main("check", ["--suite", "--issue", "12"])
        self.assertEqual((stopped.exception.code, self.ran), (2, []))


class TheTestsOfAChange(unittest.TestCase):
    """A feature's check runs, beside the files of tests its change edits, the agents' tests that name a file it
    edits under `sitebuild/`, and still not the whole suite (#311). Each test here reads a `tests` folder of its
    own, made in a temporary directory."""

    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / "tests").mkdir()
        self.enterContext(mock.patch.object(shell, "ROOT", root))
        self.tests = root / "tests"

    def write(self, name: str, text: str) -> None:
        (self.tests / f"{name}.py").write_text(text, encoding="utf-8")

    def test_a_change_to_a_stylesheet_under_sitebuild_runs_the_tests_that_name_that_stylesheet(self):
        self.write("test_cards", 'STYLES = "sitebuild/templates/css/board.css"\n')
        agents, _ = check.touched_tests(["sitebuild/templates/css/board.css"])
        self.assertIn("test_cards", agents)

    def test_a_change_to_a_stylesheet_runs_the_tests_that_open_a_page_in_the_browser_and_not_the_rest(self):
        # A test opens a page in Chrome through `sitework.layout.chrome`, or through the class of another file of
        # tests that does.
        self.write("test_measured", "from sitework.layout import chrome, served\n")
        self.write("test_shared", "from test_measured import PhoneTest\n")
        self.write("test_unopened", "from sitework.layout import served\n")
        agents, _ = check.touched_tests(["sitebuild/templates/css/cards.css"])
        self.assertLessEqual({"test_measured", "test_shared"}, set(agents))
        self.assertNotIn("test_unopened", agents)

    def test_a_change_to_a_template_also_runs_the_tests_that_build_and_read_every_page(self):
        agents, _ = check.touched_tests(["sitebuild/templates/days.html"])
        pages = {"test_build", "test_owner_text", "test_published_boards", "test_old_board"}
        self.assertLessEqual(pages, set(agents))

    def test_a_change_to_the_search_page_alone_runs_the_comparison_with_older_board_day_files(self):
        # Search began to read two fields older files lack, and only the pull request's job found that the list of
        # the pages which change without them had left it out (#640).
        agents, _ = check.touched_tests(["sitebuild/templates/search.html"])
        self.assertIn("test_data", agents)

    def test_a_change_to_a_module_under_sitebuild_runs_the_tests_that_import_it(self):
        self.write("test_dotted", "from sitebuild.history import History\n")
        self.write("test_listed", "from sitebuild import (\n    board_day_page,\n    history,\n)\n")
        self.write("test_history_file", "from sitebuild import history_file\n")
        agents, _ = check.touched_tests(["sitebuild/history.py"])
        self.assertEqual(agents, ["test_dotted", "test_listed"])


class TestsSideBySide(unittest.TestCase):
    """With more than one job, the steps of tests run side by side: the owner's tests as one command, and each file
    of the agents' tests as its own, so that the suite takes less of each pull request's job (#289). The stand-in
    of `TheCheck` takes the place of each command here too."""

    def setUp(self):
        self.ran: list[tuple[str, ...]] = []
        self.failing: dict[tuple[str, ...], str] = {}
        self.enterContext(mock.patch.object(shell, "run", self.stand_in))

    def stand_in(self, *command: str, **options) -> str:
        self.ran.append(command)
        if command in self.failing:
            raise shell.Failed(self.failing[command])
        if self.failing and command[:3] == (sys.executable, "-c", check.NAMED):
            # A file of the agents' tests takes a moment, as a real one does, so that a command that fails at once
            # has failed before the next file would start.
            time.sleep(0.05)
        return ""

    def test_the_owner_s_tests_run_as_one_command_and_each_file_of_the_agents_tests_as_its_own(self):
        code, _ = said(check.main, "check", "--suite", "--jobs", "3")
        files = {(sys.executable, "-c", check.NAMED, path.stem) for path in (ROOT / "tests").glob("test*.py")}
        self.assertEqual((code, self.ran[:2]), (0, [LINT, FORMAT]))
        self.assertEqual(set(self.ran[2:]), {OWNERS, *files})
        self.assertEqual(len(self.ran[2:]), len(files) + 1)

    def test_a_command_that_fails_fails_its_step_shows_what_it_printed_and_no_other_command_starts(self):
        # Two run side by side: the owner's tests, which fail at once, and the files of the agents' tests. Once
        # the owner's tests have failed no other file starts, and the agents' step is not said to have passed.
        self.failing = {OWNERS: "FAILED (failures=1)"}
        code, lines = said(check.main, "check", "--suite", "--jobs", "2")
        named = [command for command in self.ran if command[:3] == (sys.executable, "-c", check.NAMED)]
        self.assertEqual(code, 1)
        self.assertLess(len(named), len(check.the_files()))
        self.assertIn("FAILED (failures=1)", lines)
        steps = dict(line.split(": ", 1) for line in lines if line.startswith("the ") and not line.endswith("started"))
        self.assertRegex(steps["the owner's tests"], r"^failed after [\d.]+ s$")
        self.assertRegex(steps["the agents' tests"], r"^stopped after [\d.]+ s, since another step failed$")

    def test_the_owner_s_tests_start_first_and_then_the_slowest_file_of_the_agents_tests(self):
        # The owner's tests are the longest single command, and a long file left to start last would leave one
        # worker running it alone at the end.
        batch = [("the agents' tests", list(AGENTS)), ("the owner's tests", list(OWNERS))]
        started = check.units(batch)
        self.assertEqual(started[0], ("the owner's tests", list(OWNERS)))
        self.assertEqual(started[1], ("the agents' tests", [sys.executable, "-c", check.NAMED, check.SLOWEST[0]]))

    def test_the_build_of_every_published_board_ends_before_any_other_command_of_tests_starts(self):
        # The build has 60 seconds, and beside three other commands it passed them on GitHub's runner (#482).
        boards = (sys.executable, "-c", check.NAMED, "test_published_boards")
        order = []

        def stand_in(*command: str, **options) -> str:
            order.append(("started", command))
            if command == boards:
                time.sleep(0.05)
            order.append(("ended", command))
            return ""

        batch = [("the agents' tests", list(AGENTS)), ("the owner's tests", list(OWNERS))]
        with mock.patch.object(shell, "run", stand_in), contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(check.together(batch, 4))
        self.assertEqual(order[:2], [("started", boards), ("ended", boards)])
        self.assertIn(("ended", OWNERS), order)


class AStepOfPython(unittest.TestCase):
    """A step is run for real here, and it is a short program of this test's own."""

    def test_what_it_prints_outside_ascii_is_read_and_shown(self):
        # A failing test's message often holds such a character. `shell.run` has each Python it starts write UTF-8.
        program = "import sys; sys.stderr.write('a row reads 1 ' + chr(8594) + ' 2 ' + chr(183)); sys.exit(1)"
        with mock.patch.object(check, "steps", return_value=[("a step", [sys.executable, "-c", program])]):
            code, lines = said(check.main, "check")
        self.assertEqual((code, lines[-1]), (1, "a row reads 1 → 2 ·"))

    def test_files_of_tests_that_are_named_run_as_discovery_runs_them(self):
        # Each is found in `tests` and taken under its own name, beside the helpers the tests import. A file
        # that is not there fails the step, as a file discovery could not import does.
        named = [sys.executable, "-c", check.NAMED]
        ran = subprocess.run([*named, "test_runbook"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual((ran.returncode, ran.stderr.strip().splitlines()[-1]), (0, "OK"))
        self.assertRegex(ran.stderr, r"Ran [1-9]\d* tests? in")
        missing = subprocess.run([*named, "test_no_such_file"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(missing.returncode, 1)


if __name__ == "__main__":
    unittest.main()
