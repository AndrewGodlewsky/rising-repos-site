"""`check`: run every check a change has to pass, the cheapest first, and stop at the first that fails.

No agent is in it, so it costs time and no tokens (docs/workflow-plan.md, section 6). The agent that builds runs
it on the machine before the pull request exists, with the issue, so that the plan's criteria are checked too,
and the guard lets through what the owner allowed for that issue, as it does when the ship script runs it.
The pull request's job and main's build job run it with `--suite`: a checkout there holds no history to read a
change from, and a push to main is not a feature.

A change that touches no guarded path is not run against the tests of what is guarded (`rules.OWN_TESTS`): it
cannot alter what they find, and they are a third of the time the agents' tests take. `--suite` runs every
test, and so does a change the owner let touch a guarded path.

A step that passes says so in one line. A step that fails shows what it printed.
"""

import argparse
import concurrent.futures
import fnmatch
import functools
import os
import re
import sys
import threading
import time
from pathlib import Path, PurePosixPath

from sitework import issue, loop, newtests, rules, shell, ship

NAMED = "import sys, unittest; sys.path.insert(0, 'tests'); unittest.main(module=None)"
"""Runs the files of tests named after it as `unittest discover -s tests` runs them: each found in `tests` and
taken under its own name. Discovery can take a file in and cannot leave one out, so when some are left out the
rest are named."""


JOBS = "SITEWORK_JOBS"
"""The environment variable that says how many tests run side by side, as `--jobs` does. One runs every step one
after the other, as the check did before 29 November 2026, which a machine short of memory may want: on 25 and
26 November the browser of the owner's tests was stopped twice for this machine's low memory (#233)."""

SLOWEST = (
    "test_site_eval",
    "test_filters_together",
    "test_baseline_chart",
    "test_sitework_guard",
    "test_build",
    "test_the_opened_drawing",
    "test_star_bands_on_a_phone",
    "test_history_calendar",
    "test_sitework_ship",
    "test_card_view",
    "test_sitework_new_tests",
)
"""The files of the agents' tests that took longest, the slowest first, each over 24 s when the files ran four at a
time on the owner's machine on 29 November 2026, from 112 s down. They start first, so that the last file to
start is a short one and no worker is left running a long file alone at the end. A file not named starts after
them, in the order of its name. A list that has aged only spreads the time less evenly: every file still runs
(#289)."""

ALONE = ("test_published_boards",)
"""The files of the agents' tests that run before any other command of tests starts. This one builds every page of
every published board within the 60 seconds `helpers.build` allows. On GitHub's runner that build takes about 16
seconds by itself, and beside the browsers of three other commands it passed the 60 and failed jobs whose change had
nothing to do with it (#482). The limit is left as it is, and now times the build and not what runs beside it."""

TESTS = (
    "the agents' tests",
    "the agents' tests, but for the workflow's own",
    "the owner's tests",
    "the agents' tests the change touches, and those of the files it edits",
    "the owner's tests the change touches",
)
"""The steps that run tests, which run side by side when more than one job is asked for. Every step before them
reads the code or the change in seconds, and each after them reads what the tests left, so they run alone."""


def jobs(given: int | None) -> int:
    """How many tests run side by side: what `--jobs` gave, or else the environment's `SITEWORK_JOBS`, or else
    four, or fewer on a machine with fewer processors. GitHub's runner for a public repository has four."""
    if given is not None:
        return max(1, given)
    told = os.environ.get(JOBS, "")
    return max(1, int(told)) if told.isdigit() else min(4, os.cpu_count() or 2)


def units(batch: list[tuple[str, list[str]]]) -> list[tuple[str, list[str]]]:
    """Each command the steps of tests run side by side, with the step it is of. The owner's tests stay one
    command, since they build one made-up site and share one Chrome, and start first, as the longest. The agents'
    tests are a command for each file, the slowest first (`SLOWEST`), run as discovery runs them (`NAMED`)."""
    owners, agents = [], []
    for name, command in batch:
        if command[:3] == [sys.executable, "-c", NAMED]:
            agents += [(name, file) for file in command[3:]]
        elif command[:5] == [sys.executable, "-m", "unittest", "discover", "-s"] and command[5] == "tests":
            agents += [(name, file) for file in the_files()]
        else:
            owners.append((name, command))
    rank = {file: place for place, file in enumerate(SLOWEST)}
    agents.sort(key=lambda unit: (rank.get(unit[1], len(rank)), unit[1]))
    return [*owners, *((name, [sys.executable, "-c", NAMED, file]) for name, file in agents)]


def the_files() -> list[str]:
    """Every file of the agents' tests, each as unittest names it: what `unittest discover -s tests` finds."""
    return sorted(path.stem for path in (shell.ROOT / "tests").glob("test*.py"))


def together(batch: list[tuple[str, list[str]]], workers: int) -> bool:
    """Run the steps of tests side by side, `workers` commands at a time, once the files of `ALONE` have run one
    after the other, and say how each step ended once every command that started has ended. Each step is said to
    have passed or failed in the order the steps were given, with how long it took from the start, so that what is
    printed does not turn on which command ended first.

    Once a command fails, no other starts: as one step after another stops at the first that fails, the check
    stops spending time once it has its answer. Those already running end by themselves, and a step with a
    command that never started is said to have stopped, and not to have passed."""
    began = time.monotonic()
    for name, _ in batch:
        print(f"{name}: started", flush=True)
    ended: dict[str, float] = {}
    failed: dict[str, list[str]] = {}
    left: set[str] = set()
    stop, held = threading.Event(), threading.Lock()

    def one(name: str, command: list[str]) -> None:
        if stop.is_set():
            with held:
                left.add(name)
            return
        try:
            shell.run(*command)
        except shell.Failed as failure:
            stop.set()
            with held:
                failed.setdefault(name, []).append(str(failure))
        with held:
            ended[name] = max(ended.get(name, 0.0), time.monotonic() - began)

    commands = units(batch)
    for name, command in commands:
        if command[-1] in ALONE:
            one(name, command)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        beside = [unit for unit in commands if unit[1][-1] not in ALONE]
        for future in [pool.submit(one, name, command) for name, command in beside]:
            future.result()
    for name, _ in batch:
        took = ended.get(name, 0.0)
        if name in failed:
            print(f"{name}: failed after {took:.1f} s")
            for what in failed[name]:
                newtests.say(what)
        elif name in left:
            print(f"{name}: stopped after {took:.1f} s, since another step failed", flush=True)
        else:
            print(f"{name}: passed in {took:.1f} s", flush=True)
    return not failed


def alone(name: str, step: list[str]) -> bool:
    """Run one step, and say as it starts and as it ends how it ended and how long it took."""
    print(f"{name}: started", flush=True)
    began = time.monotonic()
    try:
        shell.run(*step)
    except shell.Failed as failure:
        print(f"{name}: failed after {time.monotonic() - began:.1f} s")
        newtests.say(str(failure))
        return False
    print(f"{name}: passed in {time.monotonic() - began:.1f} s", flush=True)
    return True


def the_rest() -> list[str]:
    """The files of the agents' tests but for those of what no feature changes, each as unittest names it. They
    are the files that discovery finds, less the ones a pattern of `rules.OWN_TESTS` names."""
    return sorted(
        path.stem
        for path in (shell.ROOT / "tests").glob("test*.py")
        if not any(fnmatch.fnmatch(f"tests/{path.name}", pattern) for pattern in rules.OWN_TESTS)
    )


DIFF = ("diff", "--name-only", "--diff-filter=d", "origin/main...HEAD")
"""The files the change adds or edits, as git names them from the top of the checkout. A file the change deleted
is left out, since it has no tests to run."""


PAGES = ("test_build", "test_data", "test_owner_text", "test_published_boards", "test_old_board")
"""The files of the agents' tests that build every page and read it, which a change to any template runs too. A
template reaches every page that includes it, and a test of one of those pages need not name it (#311). `test_data`
is among them for its comparison of every page with and without the fields an earlier board day's file lacks, which
only the pull request's job ran when Search began to read two of them (#640)."""


CHROME = re.compile(r"^from sitework\.layout import (?:\([^)]*|[^\n(]*)\bchrome\b", re.MULTILINE)
"""How a file of the agents' tests that opens a built page in the machine's Chrome begins to do so."""


def browsers(texts: dict[str, str]) -> set[str]:
    """The files of the agents' tests, given by name with their text, that open a built page in the browser: each
    that imports `chrome` from `sitework.layout`, and each that imports from one of those, as a file that takes
    another's class of tests does. They measure what a stylesheet lays out and what a script does, which no test
    names by the stylesheet's or the script's file (#311). They are found from what they import, so that a new
    one is found without a list kept by hand."""
    found = {name for name, text in texts.items() if CHROME.search(text)}
    while more := {
        name
        for name, text in texts.items()
        if name not in found and any(re.search(rf"^from {other} import", text, re.MULTILINE) for other in found)
    }:
        found |= more
    return found


def names(path: str) -> list[re.Pattern[str]]:
    """How a file of the agents' tests names a file under `sitebuild/`: a module of Python by its dotted name, or
    as a name its package's import lists, and any other file, a template, a stylesheet, or a script, by its file
    name. The package's own `__init__.py` is named by none: nearly every test imports from it, so its tests would
    be half the suite, which the owner chose on 26 November 2026 to run once, on GitHub."""
    file = PurePosixPath(path)
    if file.suffix != ".py":
        return [re.compile(rf"(?<![\w-]){re.escape(file.name)}(?![\w-])")]
    if file.name == "__init__.py":
        return []
    package = re.escape(".".join(file.parent.parts))
    return [
        re.compile(rf"\b{package}\.{file.stem}\b"),
        re.compile(rf"\bfrom {package} import (?:\([^)]*|[^\n(]*)\b{file.stem}\b"),
    ]


def touched_tests(touched: list[str]) -> tuple[list[str], list[str]]:
    """The files of the agents' tests and of the owner's tests that a change's check runs: the first as unittest
    names a file in `tests`, the second by its dotted name from the top of the checkout. They are the files of
    tests among the files the change touches, each file of the agents' tests that names a file it touches under
    `sitebuild/`, `PAGES` when one of those is a template, and the tests that open a page in the browser when one
    is a stylesheet or a script among the templates (#311)."""
    built = [path for path in touched if path.startswith("sitebuild/")]
    patterns = [pattern for path in built for pattern in names(path)]
    texts = {path.stem: path.read_text(encoding="utf-8") for path in (shell.ROOT / "tests").glob("test*.py")}
    neighbours = {name for name, text in texts.items() if any(pattern.search(text) for pattern in patterns)}
    templates = [PurePosixPath(path) for path in built if path.startswith("sitebuild/templates/")]
    if templates:
        neighbours.update(PAGES)
    if any(path.suffix in (".css", ".js") for path in templates):
        neighbours.update(browsers(texts))
    edited = {Path(path).stem for path in touched if fnmatch.fnmatch(path, "tests/test*.py")}
    agents = sorted(edited | neighbours)
    owners = sorted(
        f"owner_tests.{Path(path).stem}" for path in touched if fnmatch.fnmatch(path, "owner_tests/test*.py")
    )
    return agents, owners


def steps(
    number: int | None,
    suite: bool,
    allowed: list[str],
    rest: list[str] | None = None,
    touched: list[str] | None = None,
    loop: int | None = None,
) -> list[tuple[str, list[str]]]:
    """Each step's name and its command, in the order they run. The lint reads the code in a moment, the steps
    that read the change need only git, and the tests take minutes, so a fault is met by the cheapest step that
    can find it. A step of Python runs under the Python that runs this, which is the one `uv run` chose.

    `number` is the feature's issue, when one was given, and `allowed` the patterns of the guarded paths its owner
    let the change touch. The guard lets those through here as it does when the ship script runs it, so that a
    change the owner allowed can pass on the machine.

    `rest` is the files of the agents' tests to run when those of what no feature changes are left out, and
    None when every test runs.

    `touched` is the files a feature's change adds or edits, given for a feature's check alone. The tests of those
    files run, and their neighbours, the tests that name them, build every page, or open one in the browser
    (`touched_tests`, #311). That is still not the whole suite: the pull request's job runs every test, and on 25
    November 2026 a run's check took eight minutes on the machine to run the suite that the job then ran again in
    seven. The owner chose on 26 November 2026 to run it once, on GitHub, which also spares the machine the
    browser that its low memory had stopped twice that night.

    `loop` is the lead of a group of the feedback loop's, whose change has no feature's issue: the guard holds it to
    what the loop may change alone and what the owner allowed for its group, and there is no plan's criteria to check
    (docs/superpowers/specs/2026-11-28-feedback-loop-design.md, "Constraints"). The branch it is on is held to being
    the one for it, and the new tests are read with the plan of each group on the branch, since a group's fix can be
    a test of what the code does already (#478).

    The prose comes after the white space, among the steps that read the change: a line of a document that
    breaks its paragraph's wrap, or a size written as `12px`, had been left for a review to find, and the review
    of #34 found both (#103, #131). The suite has no history to read the added lines from, so it does not run
    there."""
    python = [sys.executable, "-m"]
    code = [
        ("the lint", [*python, "ruff", "check", "."]),
        ("the format", [*python, "ruff", "format", "--check", "."]),
    ]
    every = ("the agents' tests", [*python, "unittest", "discover", "-s", "tests"])
    fewer = ("the agents' tests, but for the workflow's own", [sys.executable, "-c", NAMED, *(rest or [])])
    tests = [
        every if rest is None else fewer,
        ("the owner's tests", [*python, "unittest", "discover", "-s", "owner_tests", "-t", "."]),
    ]
    if touched is not None and not suite:
        agents, owners = touched_tests(touched)
        near = "the agents' tests the change touches, and those of the files it edits"
        tests = [
            *([(near, [sys.executable, "-c", NAMED, *agents])] if agents else []),
            *([("the owner's tests the change touches", [*python, "unittest", *owners])] if owners else []),
        ]
    if suite:
        return [*code, *tests]
    change = [
        ("white space", ["git", "diff", "--check", "origin/main...HEAD"]),
        ("the prose", [*python, "sitework", "prose"]),
        (
            "the guarded paths",
            [
                *python,
                "sitework",
                "guard",
                *(["--loop"] if loop is not None else []),
                *(["--allow", *allowed] if allowed else []),
            ],
        ),
    ]
    of_issue = [] if number is None else ["--issue", str(number)]
    of_group = []
    if loop is not None:
        of_group = ["--loop", str(loop)]
        change.append(("the branch", [*python, "sitework", "loop", "place", str(loop)]))
    proofs = [("the new tests", [*python, "sitework", "new-tests", *of_issue, *of_group])]
    if number is not None:
        proofs.append(("the criteria", [*python, "sitework", "criteria", *of_issue]))
    return [*code, *change, *tests, *proofs]


def main(command: str, arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog=f"python -m sitework {command}",
        description="Run every check a change has to pass, the cheapest first, and stop at the first that fails. "
        "Exit 0 when every step passes, and 1 otherwise.",
    )
    which = parser.add_mutually_exclusive_group()
    which.add_argument(
        "--issue",
        metavar="N",
        type=int,
        help="the feature's issue: the guard lets through what its owner allowed, and its plan's criteria are "
        "checked last",
    )
    which.add_argument(
        "--suite",
        action="store_true",
        help="run the lint, the format, and the two sets of tests alone, which is every step that needs no history",
    )
    which.add_argument(
        "--loop",
        metavar="LEAD",
        type=int,
        help="the lead of a feedback loop's group: the guard holds the change to what the loop may change alone "
        "and to what the owner allowed for the group, the new tests are read with the plan of each group on the "
        "branch, and there are no criteria",
    )
    parser.add_argument(
        "--jobs",
        metavar="N",
        type=int,
        help=f"how many tests run side by side (default: ${JOBS}, or else 4, or fewer on a machine with fewer "
        "processors). 1 runs every step one after the other",
    )
    options = parser.parse_args(arguments)
    # The owner's comments are read once, before the first step, and only when there is an issue to read, as the
    # merge reads them.
    allowed = []
    if options.issue is not None:
        owner = issue.owner()
        allowed = ship.allowed_for(options.issue, functools.cache(lambda number: issue.comments(number, owner)))
    elif options.loop is not None:
        # The guard reads the whole branch, so it lets through what the owner allowed for every group on it, as
        # the landing does (the review of the second pull request, 28 November 2026).
        allowed = loop.allowed_on("HEAD", options.loop)
    # With nothing allowed, the guard's step, which comes before the tests, fails a change that touches a guarded
    # path. So the tests are reached only by a change that cannot alter the ones that are left out.
    rest = None if options.suite or allowed or options.loop is not None else the_rest()
    # A feature's check runs the tests of the files its change touches, and leaves every test to the pull
    # request's job (26 November 2026).
    either = options.issue is not None or options.loop is not None
    touched = shell.git(*DIFF).splitlines() if either and not options.suite else None
    if options.loop is not None:
        # The keeper's own files wait for its grant, which the landing holds them to, so that a group's check
        # passes them and names them for the run to ask the keeper (the owner, 28 November 2026, on #261).
        waits = [
            path
            for path in touched
            if any(fnmatch.fnmatchcase(path, pattern) for pattern in rules.KEEPER_OWN)
            and not any(fnmatch.fnmatchcase(path, pattern) for pattern in allowed)
        ]
        if waits:
            print(f"the keeper's own files, which wait for its grant: {', '.join(waits)}", flush=True)
        allowed = [*allowed, *(path for path in rules.KEEPER_OWN if path not in allowed)]
    workers = jobs(options.jobs)
    batch: list[tuple[str, list[str]]] = []
    for name, step in steps(options.issue, options.suite, allowed, rest, touched, loop=options.loop):
        # The steps of tests that come one after another are gathered, and run side by side once a step of
        # another kind comes, or none does (#289).
        if workers > 1 and name in TESTS:
            batch.append((name, step))
            continue
        if batch:
            if not together(batch, workers):
                return 1
            batch = []
        if not alone(name, step):
            return 1
    return 0 if not batch or together(batch, workers) else 1
