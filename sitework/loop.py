"""`loop`: the steps of the feedback loop that a script can decide.

The feature workflow's look back files what each run taught as issues labelled `workflow feedback`. The feedback
loop is the second workflow, which weighs them and acts on the ones worth acting on: it grades every open one,
links the ones that share a fix, plans on the issues, makes the changes, lands them through a pull request, and
closes each issue with a note. Its purpose is to make the feature workflow more efficient and more effective,
since that workflow is what builds the site (docs/superpowers/specs/2026-11-28-feedback-loop-design.md).

A run follows docs/feedback-loop/README.md. Judgement is in that folder's briefs, and the mechanics are here, so
that a step a script can decide costs no tokens and is the same from one week to the next (the owner, 28 November
2026). The loop never changes this file: `rules.LOOP_NEVER` names it.
"""

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

from sitework import feedback, issue, pickup, rules, shell

RUN_RECORD = "The run on #"
"""How the title of a run's own record begins: the issue the look back files for the run as a whole and closes at
once (docs/workflow/look-back.md). It holds a digest and nothing to mend, so the loop reads past it."""

SEEN_AGAIN = feedback.SEEN_AGAIN.partition("{")[0]
"""How the comment begins that adds a finding to an issue when a later run met it again."""


def today() -> date:
    """The day of the run, which names its branch. A test gives its own."""
    return date.today()


def seen_again(said: list[dict]) -> int:
    """How many runs met the issue's fault again after the run that filed it: the comments `feedback add` wrote.
    A script counts it, so that the agent that grades the issue never guesses it (the owner, 28 November 2026)."""
    return sum(1 for comment in said if comment["body"].lstrip().startswith(SEEN_AGAIN))


def run_branch(day: date) -> str:
    """The branch of a run on this day: `loop/<day>`, or with `-2`, `-3` after it when GitHub has that name
    already, so that a second run on one day never takes up the first one's branch."""
    base = rules.LOOP_BRANCH.format(date=day.isoformat())
    name, count = base, 1
    while shell.git("ls-remote", "origin", f"refs/heads/{name}"):
        count += 1
        name = f"{base}-{count}"
    return name


def open_loop_pull() -> dict | None:
    """The open pull request a run of the loop left, if one did: into main, from this repository, on a branch of
    the loop's. A run that ended before it landed leaves it, and the next run lands it before it weighs anything."""
    prefix = rules.LOOP_BRANCH.partition("{")[0]
    ours = [
        pull for pull in issue.pulls("open") if pull["headRefName"].startswith(prefix) and not pull["isCrossRepository"]
    ]
    return {"number": ours[0]["number"], "headRefName": ours[0]["headRefName"]} if ours else None


def listed(state: str, fields: str) -> list[dict]:
    """The feedback issues in this state, oldest first."""
    found = shell.gh_json(
        "issue", "list", "--label", rules.FEEDBACK, "--state", state, "--limit", "1000", "--json", fields
    )
    return sorted(found, key=lambda one: one["number"])


def gather() -> dict:
    """What a run weighs, as one object: the head of main it is judged against, the run's branch, a pull request
    an earlier run left, every open feedback issue with the owner's account's comments, the loop's verdicts on the
    issues it closed lately, and the title of every closed feedback issue, so that a fault that comes back can be
    found.

    Only the owner's account's comments are read (`issue.comments`): the repository is public, and anyone can
    comment on an issue. An issue labelled `loop feedback` is never read, since it is what the loop said of
    itself, for the owner."""
    owner = issue.owner()
    opened = []
    for one in listed("open", "number,title,labels,body"):
        names = [label["name"] for label in one["labels"]]
        if rules.LOOP_FEEDBACK in names:
            continue
        said = issue.comments(one["number"], owner)
        opened.append(
            {
                "number": one["number"],
                "title": one["title"],
                "labels": names,
                "body": one["body"],
                "seen_again": seen_again(said),
                "comments": [{"created_at": each["created_at"], "body": each["body"]} for each in said],
            }
        )
    # GitHub writes a moment as UTC in one form, and a day in that form sorts before every moment of the day.
    since = (today() - timedelta(days=rules.PRECEDENT_DAYS)).isoformat()
    closed = [one for one in listed("closed", "number,title,closedAt") if not one["title"].startswith(RUN_RECORD)]
    precedent = []
    for one in closed:
        if one["closedAt"] < since:
            continue
        graded = issue.of_loop_kind(issue.comments(one["number"], owner), "graded")
        if graded:
            precedent.append(
                {
                    "number": one["number"],
                    "title": one["title"],
                    "closed_at": one["closedAt"],
                    "graded": graded[-1]["body"],
                }
            )
    return {
        "main": shell.git("rev-parse", "origin/main"),
        "branch": run_branch(today()),
        "pull": open_loop_pull(),
        "open": opened,
        "precedent": precedent,
        "closed": [{"number": one["number"], "title": one["title"]} for one in closed],
    }


def start(dry: bool, check: bool) -> int:
    """Begin a run: refuse one beside a run at work, end one that has nothing to do, and otherwise hold the
    schedule and print what the run weighs. The loop holds the schedule from its start, so that no feature run
    starts under it and the loop never merges beneath one that is working (the design, "Start"). A dry start only
    prints, whoever is at work: it makes the calibration's snapshot."""
    shell.git("fetch", "origin")
    if not dry:
        busy = pickup.at_work()
        if busy:
            print(f"A run is at work, so the loop does not start beside it: {', '.join(busy)}.")
            return 4
    if check:
        waiting = [one for one in listed("open", "number,labels") if rules.LOOP_FEEDBACK not in issue.labels(one)]
        if not waiting and open_loop_pull() is None:
            print("No feedback issue is open, and no pull request of the loop's waits.")
            return 3
        print("There is work for the feedback loop.")
        return 0
    gathered = gather()
    if not dry and not gathered["open"] and gathered["pull"] is None:
        print("No feedback issue is open, and no pull request of the loop's waits.")
        return 3
    if not dry:
        pickup.hold()
    print(json.dumps(gathered, indent=2, ensure_ascii=False))
    return 0


def end(run: str | None, words: Path | None) -> int:
    """End the run: let go of the schedule, and, when the run has something to change about the loop itself, file
    it as the one `loop feedback` issue for the owner (the owner, 28 November 2026)."""
    pickup.ended()
    if words is not None:
        title = f"What the feedback loop's run {run} would change about itself"
        print(
            shell.gh(
                "issue",
                "create",
                "--label",
                rules.LOOP_FEEDBACK,
                "--title",
                title,
                "--body-file",
                "-",
                stdin=feedback.read_text(words),
            )
        )
    return 0


def main(command: str, arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog=f"python -m sitework {command}",
        description="Run the steps of the feedback loop that a script can decide (docs/feedback-loop/README.md).",
    )
    steps = parser.add_subparsers(dest="step", required=True)
    begin = steps.add_parser("start", help="hold the schedule and print what the run weighs, as JSON")
    how = begin.add_mutually_exclusive_group()
    how.add_argument("--dry", action="store_true", help="print what a run would weigh, and hold nothing")
    how.add_argument("--check", action="store_true", help="say only whether there is work: the schedule's precheck")
    finish = steps.add_parser("end", help="let go of the schedule, and file what the loop would change of itself")
    finish.add_argument("--run", metavar="BRANCH", help="the run's branch, which names its loop feedback issue")
    finish.add_argument("--feedback", metavar="FILE", type=Path, help="what the loop would change about itself")
    options = parser.parse_args(arguments)
    if options.step == "start":
        return start(options.dry, options.check)
    if options.feedback is not None and not options.run:
        parser.error("--feedback needs --run, which names the issue")
    try:
        return end(options.run, options.feedback)
    except (OSError, UnicodeDecodeError) as error:
        print(f"loop: the file could not be read, so nothing was filed: {error}", file=sys.stderr)
        return 1
