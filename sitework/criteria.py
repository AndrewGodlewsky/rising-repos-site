"""`criteria`: show that each criterion of a feature's plan has a proof that passed.

A plan is the workflow's comment on the issue, in Markdown. Its section "Criteria" is a numbered list, and its
section "How each is proven" is a table with a row for each criterion: the criterion's number, and its proof. A
criterion may have several rows, and each has to be proven by itself (#334). A row may name several criteria, with
commas between their numbers, and is a row of each (#799). A proof is one test or more,
each named in backticks as `tests/test_x.py::Class::test_name`, or the words "looked at:" and what will be looked
at, for what no test can show. A criterion with no test that ran and passed is what this command catches
(docs/workflow-plan.md, section 6).

One of the owner's tests may read what only a real board day holds, and skips itself on the made-up boards. It is run
again on the boards of `site-data/`, built and served for it, and proves its criterion when it runs and passes there
(#585, #677). One those boards skip as well proves nothing.

A row that begins "stays the same:" is the proof of a criterion that keeps something as it was. Its tests are
judged here as any others are. `new-tests` reads the mark, and lets such a test pass on the commit before (#52).
"""

import argparse
import re
from pathlib import Path

from sitework import altered, issue, newtests, rules

CRITERIA = "Criteria"
PROOFS = "How each is proven"
"""The headings of the two sections of a plan that are read here."""

CRITERION = re.compile(r"(\d+)[.)]\s")
"""A criterion: a line of the list that begins with its number. A line set in from the margin carries on the
criterion above it."""

ROW = re.compile(r"\|\s*(\d+(?:\s*,\s*\d+)*)\s*\|(.*)\|$")
"""A row of the table: a criterion's number, or several with commas between them (#799), and the proof. The table's
heading has no number, and is passed over."""

RULE = re.compile(r"\|?[\s:|-]*-[\s:|-]*")
"""The line under the table's heading."""
A_ROW = re.compile(r"\||\d+\w*(?:\s*,\s*\d+\w*)*[.)]?\s*\|")
"""How a line begins that Markdown reads as a row of the table, or that was meant as one."""

TEST = re.compile(rf"`((?:{altered.TESTS}|{rules.OWNERS_TESTS})[^`\s:]+\.py::\w+::\w+)`")
"""A test a proof names: one of the agents' or of the owner's, by its file, its class, and its name."""

LOOKED_AT = re.compile(r"looked at:\s*(\S.*)", re.IGNORECASE)
"""The proof of what no test can show, which has to say what will be looked at. A row may begin with a capital."""


STAYS = re.compile(r"stays the same:", re.IGNORECASE)
"""How the proof begins of a criterion that keeps something as it was."""


def kept_the_same(plan: str) -> set[str]:
    """Each test the plan names in a row that begins "stays the same:". Such a test holds what the change must
    leave as it was, so it passes on the commit before, where every other new test has to fail."""
    rows = [row for line in section(plan, PROOFS) if (row := ROW.match(line.strip()))]
    return {test for row in rows if STAYS.match(row[2].strip()) for test in TEST.findall(row[2])}


def named(plan: str) -> set[str]:
    """Each test the plan names in a row of its proofs, whatever the row begins with."""
    rows = [row for line in section(plan, PROOFS) if (row := ROW.match(line.strip()))]
    return {test for row in rows for test in TEST.findall(row[2])}


def plan_of(number: int) -> str | None:
    """The plan of an issue: the newest of the workflow's plans that the owner's account posted on it, or None when
    there is none. The repository is public, so a comment by any other account counts for nothing here, whatever
    its first line says: a stranger's plan, with nothing but things looked at for proofs, would pass any change."""
    plans = issue.of_kind(issue.comments(number, issue.owner()), "plan")
    return plans[-1]["body"] if plans else None


def section(plan: str, heading: str) -> list[str]:
    """The lines of the plan under `## <heading>`, as far as the next heading of that level."""
    lines, inside = [], False
    for line in plan.splitlines():
        if line.startswith("## "):
            inside = line[3:].strip() == heading
        elif inside:
            lines.append(line)
    return lines


def unread(plan: str) -> list[str]:
    """Each line of the plan's proofs that is a row of the table and is not in the form `ROW` reads, as one with no
    closing bar or numbered `1b`. Such a row was dropped without a word, so what it was to prove went unproven behind
    another row of its criterion that was (#334). The heading, which is the line above the rule, is no such row."""
    lines = [line.strip() for line in section(plan, PROOFS)]
    after = [*lines[1:], ""]
    return [
        line
        for line, below in zip(lines, after, strict=True)
        if A_ROW.match(line) and not ROW.match(line) and not RULE.fullmatch(line) and not RULE.fullmatch(below)
    ]


def judged(proof: str | None, ended: dict[str, tuple[str, bool]], boards: newtests.RealBoards) -> tuple[bool, str]:
    """Whether a criterion is proven by its row of the table, and the words that say how, or say what is wrong.
    A test it names has to be at HEAD, and to pass when run in this repository. `ended` holds how each test that
    has been run ended, and whether it ran on the published boards, so that a test which proves two criteria runs
    once."""
    if proof is None:
        return False, "no row of the table says how it is proven"
    tests = TEST.findall(proof)
    for test in tests:
        path, _, method = test.split("::")
        held = altered.tests_at("HEAD", path)
        if test not in held:
            # A test of that name under another class of the file is named, since the plan of #270 named the wrong
            # class and these words alone sent the maker to look for a missing test (#334).
            elsewhere = [other for other in held if other.split("::")[2] == method]
            if elsewhere:
                return False, f"{test} is not at HEAD; the file has it as {', '.join(elsewhere)}"
            return False, f"{test} is not at HEAD"
        if test not in ended:
            ended[test] = boards.judge(test)
        how, published = ended[test]
        if how == newtests.SKIPPED:
            return False, f"{test} is skipped{', on the published boards too' if published else ''}"
        if how != newtests.PASSED:
            return False, f"{test} fails{' on the published boards' if published else ''}"
    if tests:
        return True, "proven by " + ", ".join(
            f"{test}{' on the published boards' if ended[test][1] else ''}" for test in tests
        )
    if looked_at := LOOKED_AT.search(proof):
        return True, looked_at[0].strip()
    # The refusal names the form that LOOKED_AT reads, since a row of #35 put words before the colon and was read as
    # naming nothing.
    return False, 'its row names no test, and nothing that was looked at, written "looked at:" with the colon at once'


def main(command: str, arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog=f"python -m sitework {command}",
        description="Show that each criterion of a feature's plan has a proof that passed. Exit 0 when every one "
        "is proven, and 1 otherwise. Every test a row of the table names in backticks, anywhere in the row, is a "
        'proof, and has to pass, also in a row that says "looked at:". The words after "looked at:" prove a '
        "criterion only when its row names no test (#192). One of the owner's tests that the made-up boards skip is "
        "run on the published boards, and has to pass there (#585).",
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--plan", metavar="FILE", type=Path, help="a file that holds the plan")
    source.add_argument("--issue", metavar="N", type=int, help="the issue whose newest plan is read")
    options = parser.parse_args(arguments)
    plan = options.plan.read_text(encoding="utf-8") if options.plan else plan_of(options.issue)
    if plan is None:
        print(f'issue {options.issue} has no comment that begins "{rules.first_line("plan")}"')
        return 1
    criteria = [int(criterion[1]) for line in section(plan, CRITERIA) if (criterion := CRITERION.match(line))]
    if not criteria:
        print(f'the plan has no numbered criterion under "## {CRITERIA}"')
        return 1
    rows = [row for line in section(plan, PROOFS) if (row := ROW.match(line.strip()))]
    # A later row of a criterion took the place of an earlier one unsaid, and the earlier one's tests were never run
    # (#495). Each row is judged by itself, so that one which proves nothing cannot hide behind one that does (#334).
    proofs: dict[int, list[str]] = {}
    for row in rows:
        for number in row[1].split(","):
            proofs.setdefault(int(number), []).append(row[2])
    ran: dict[str, tuple[str, bool]] = {}
    lost = unread(plan)
    for line in lost:
        newtests.say(f"not proven: a row of the table is not in the form `| <number> | <proof> |`: {line}")
    every = not lost
    with newtests.RealBoards() as boards:
        for number in criteria:
            ended = [judged(proof, ran, boards) for proof in proofs.get(number, [None])]
            proven = all(holds for holds, _ in ended)
            words = "; ".join(said for holds, said in ended if holds == proven)
            every = every and proven
            newtests.say(f"{number}: {words}" if proven else f"{number}: not proven: {words}")
    return 0 if every else 1
