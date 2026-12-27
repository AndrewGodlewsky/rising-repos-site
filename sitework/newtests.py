"""`new-tests`: show that each test a change adds fails on the commit before.

A test that passes with the feature and without it proves nothing (docs/workflow-plan.md, section 6, and D18
there, and standard C18). So each test the change adds, among the agents' tests and the owner's, is run on the
code as it was where the change began, and has to fail or error there.

One kind of test cannot fail there: the test of a criterion that keeps something as it was, such as "from 768
pixels up the table is as it was". On #27 no such test could be added, the criterion was measured by hand three
times, and nothing holds it since. On #28 and #29 it was folded into a test of something new to get past this
check (#52). So a plan marks such a criterion's proof with "stays the same:", and a test it names there has to
pass on the commit before. The mark cuts both ways, so that it says something exact: a test that is marked and
fails before is not a test of what stayed the same. Whether a marked test holds anything is the reviewer's to
show, by taking away the lines of the change that keep the thing as it was.

The feedback loop often mends a finding with a test of code that is right already, so its groups' plans have such
rows as well (#478). Its implementer has to say what such a test showed with its condition out of the code, in a
line of the commit that begins "Taken out for", or the test is refused.
"""

import argparse
import contextlib
import re
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path, PurePosixPath

from sitework import altered, guard, rules, shell

RUN_ONE = """\
import os, sys, unittest
sys.path[:0] = [os.path.abspath(folder) for folder in sys.argv[2:]]
result = unittest.main(module=None, argv=sys.argv[:2], exit=False).result
passed = result.wasSuccessful() and result.testsRun and not result.expectedFailures
sys.exit(1 if not passed else 3 if result.skipped else 0)
"""
"""A program that runs the one test named by its first argument, with each folder after it put on the path first,
as `unittest discover -s` puts the folder it is given. It exits with 0 only when the test ran and passed, and with 3
when nothing of it failed and it, or a part of it, was skipped. unittest's own exit is 0 as well after a test that
was skipped, and after one that failed as it was expected to, and neither of those shows that what the test is about
is so."""

PASSED, FAILED, SKIPPED = "passed", "failed", "skipped"
"""How a run of one test ends."""


def say(words: str) -> None:
    """Print words this workflow did not write: a plan's, or what a command printed. Where the output's encoding
    has no way to write one of their characters, as a pipe on Windows has none for an arrow, that character is
    shown by its number, and the command goes on."""
    encoding = sys.stdout.encoding or "utf-8"
    print(words.encode(encoding, "backslashreplace").decode(encoding))


def command(test: str) -> list[str]:
    """The command that runs the one test `test` from the top of a checkout, under the name the check's own runs
    of unittest import it by: an agents' test from its file's name, with the folder of the agents' tests on the
    path, and an owner's test as a module of its folder. A test of this module replaces it."""
    path, *names = test.split("::")
    module = PurePosixPath(path).with_suffix("").parts
    if path.startswith(altered.TESTS):
        return [sys.executable, "-c", RUN_ONE, ".".join((*module[1:], *names)), altered.TESTS]
    return [sys.executable, "-c", RUN_ONE, ".".join((*module, *names))]


def tried(test: str, checkout: Path | None = None, site: str | None = None) -> tuple[str, str]:
    """How the test ends when run in `checkout`, which is this repository when none is given, and what a run that did
    not pass printed. With `site`, one of the owner's tests reads the site at that address in place of the made-up
    boards."""
    try:
        shell.run(*command(test), cwd=checkout, env={"SITE": site} if site else None)
    except shell.Failed as error:
        return SKIPPED if error.code == 3 else FAILED, str(error)
    return PASSED, ""


def outcome(test: str, checkout: Path | None = None, site: str | None = None) -> str:
    """How the test ends, as `tried` runs it."""
    return tried(test, checkout, site)[0]


class RealBoards:
    """The published boards, for one of the owner's tests that the made-up boards cannot hold. Such a test reads what
    only a real board day carries, as sentence 61 reads a row's activity, and skips itself on the made-up boards. No
    plan could then cite it, and what it proved was a run by hand that lived in prose (#585, #677).

    The site is built from `site-data/` by the code of `checkout`, with this checkout's data, and served from this
    machine. It is built when the first such test asks for it, and once, since the build takes most of a minute."""

    def __init__(self, checkout: Path | None = None):
        self.checkout = checkout
        self.open = contextlib.ExitStack()
        self.site: str | None = None

    def __enter__(self) -> RealBoards:
        return self

    def __exit__(self, *error) -> None:
        self.open.close()

    def address(self) -> str:
        if self.site is None:
            from sitework import layout

            out = Path(self.open.enter_context(tempfile.TemporaryDirectory())) / "dist"
            layout.make(self.checkout or shell.ROOT, out, images=True)
            self.site = self.open.enter_context(layout.served(out))
        return self.site

    def judge(self, test: str) -> tuple[str, bool]:
        """How the test ends, and whether that is how it ended on the published boards. A test runs on them only when
        it is one of the owner's and the made-up boards skipped it. One that failed there is not tried again
        anywhere, and one that the published boards skip as well is still skipped."""
        ended = outcome(test, self.checkout)
        if ended != SKIPPED or not test.startswith(rules.OWNERS_TESTS):
            return ended, False
        return outcome(test, self.checkout, self.address()), True


def added(base: str, head: str, files: dict[str, str]) -> list[str]:
    """Each test the change adds: one that `head` has, and `base` does not have under that file, class, and
    name. `files` is what the change did to each file of the tests."""
    new = []
    for path in sorted(files):
        if files[path] != "D" and altered.is_test_file(path):
            before = altered.tests_at(base, path)
            new += [test for test in altered.tests_at(head, path) if test not in before]
    return new


@contextlib.contextmanager
def before(base: str, head: str, files: dict[str, str]) -> Iterator[Path]:
    """A checkout of the code as `base` has it, with each file of the tests that the change added or altered as
    `head` has it. It is a worktree of this repository in a temporary folder, and is removed when the block ends,
    also when the block ends with an error. `head` is a commit's own name, since `HEAD` there is the checkout's."""
    folders = sorted({path.split("/")[0] for path, how in files.items() if how != "D"})
    with shell.worktree(base) as checkout:
        # Every other file of these folders is the same in both commits, so this copies what the change wrote.
        shell.git("checkout", head, "--", *folders, cwd=checkout)
        yield checkout


TAKEN_OUT = re.compile(r"^Taken out for `([^`\s]+)`: \S", re.MULTILINE)
"""The line of a commit of the feedback loop's that says what a test of what stays the same showed: what was taken out
of the code, and how the test then failed (#478)."""


def planned(options: argparse.Namespace) -> tuple[set[str], set[str] | None]:
    """The tests the feature's plan marks as holding what stays the same, and every test it names as a proof, which
    is None when no plan was given or the issue has none. With `--loop` the first are those of the plan of each group
    on the branch, and the second is None, since only a feature's plan has to name each of its tests. `criteria` and
    `loop` read a plan, and `criteria` reads this module, so they are brought in here and not above."""
    from sitework import criteria, loop

    if options.loop is not None:
        return set().union(*map(criteria.kept_the_same, loop.plans_on(options.head, options.loop))), None
    if options.plan:
        plan = options.plan.read_text(encoding="utf-8")
    else:
        plan = criteria.plan_of(options.issue) if options.issue is not None else None
    return (criteria.kept_the_same(plan), criteria.named(plan)) if plan else (set(), None)


def main(command: str, arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog=f"python -m sitework {command}",
        description="Run each test a change adds on the code before the change. Exit 0 when each fails there, or "
        "when the change adds none, and 1 when one passes there, or when the feature's plan names it in no row. It "
        "reads the agents' tests and the owner's. One of the owner's that the made-up boards skip is run on the "
        "published boards. A test is added when its file, class, or name is new, so a test whose name stays and "
        "whose body changes is not run, and is not reported (#192).",
    )
    guard.add_change(parser)
    plan = parser.add_mutually_exclusive_group()
    plan.add_argument(
        "--issue",
        metavar="N",
        type=int,
        help='the feature\'s issue: a test its plan names in a row that begins "stays the same:" has to pass before',
    )
    plan.add_argument("--plan", metavar="FILE", type=Path, help="a file that holds the plan, in the place of --issue")
    plan.add_argument(
        "--loop",
        metavar="LEAD",
        type=int,
        help="the lead of a feedback loop's group: the plan of each group on the branch is read as --issue's is, and "
        'a test that holds what stays the same also needs a line in a commit, "Taken out for `<the test>`: ", that '
        "says how it failed with its condition out of the code",
    )
    options = parser.parse_args(arguments)
    kept, named = planned(options)
    base = guard.base_of(options)
    head = shell.git("rev-parse", "--verify", f"{options.head}^{{commit}}")
    files = guard.changed(base, head, altered.TESTS, rules.OWNERS_TESTS)
    new = added(base, head, files)
    if not new:
        print("the change adds no test")
        return 0
    # A feature's reviewer shows what such a test holds. The loop's commits say it, so that a script can ask.
    shown = kept
    if options.loop is not None:
        shown = set(TAKEN_OUT.findall(shell.git("log", "--format=%B", f"{base}..{head}")))
    # A test outside the plan reached the review of #477, which had to ask what it was for. Nearly every test is in
    # its plan: 148 of the 151 that 20 features added by 26 December 2026 were, and two of the other three were the
    # owner's tests no plan could cite until now (#482).
    outside = [test for test in new if named is not None and test not in named]
    for test in outside:
        print(f"in no row of the plan, which has to say what it proves: {test}")
    proved_nothing = bool(outside)
    with before(base, head, files) as checkout, RealBoards(checkout) as boards:
        for test in new:
            how, published = boards.judge(test)
            passed = how == PASSED
            if published and how == SKIPPED:
                # Neither kind of board gave it a start, so whether it holds anything was not seen (#585).
                proved_nothing = True
                print(f"is skipped before, on the published boards too, so it proves nothing: {test}")
            elif test in kept and passed and test not in shown:
                proved_nothing = True
                print(f"passes before, and no commit says how it failed with its condition taken out: {test}")
            elif test in kept and passed:
                print(f"passes before, as the plan says of what stays the same: {test}")
            elif test in kept:
                proved_nothing = True
                print(f"fails before, though the plan says it holds what stays the same: {test}")
            elif passed:
                proved_nothing = True
                print(f"passes before, so it proves nothing: {test}")
            else:
                print(f"fails before: {test}")
    return 1 if proved_nothing else 0
