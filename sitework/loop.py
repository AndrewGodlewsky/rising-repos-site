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
import io
import json
import re
import sys
import tempfile
import time
from collections.abc import Iterator
from datetime import date, datetime, timedelta
from fnmatch import fnmatchcase
from pathlib import Path

from sitework import confirm, feedback, guard, issue, keeper, pickup, rules, shell, ship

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


OF_A_RUN = re.compile(rf"({rules.LOOP_BRANCH.format(date='[0-9-]{10}')}(?:-[0-9]+)?)(?:-[a-z][a-z-]*)?")
"""A branch of a run's: the run's name, which is its own branch's, and what the page branch, a mend, or a revert has
after it."""


def loop_feedback() -> list[dict]:
    """Every issue a run filed about the loop itself, open or not, with its title and its address."""
    asked = ("--label", rules.LOOP_FEEDBACK, "--state", "all", "--limit", "1000", "--json", "title,url")
    return shell.gh_json("issue", "list", *asked)


def names_used(day: date, owner: str) -> set[str]:
    """The name of every run that left a trace of its own under this day: a branch on GitHub, a pull request, open
    or not, a comment of the loop's, or its `loop feedback` issue. A run deletes its branches when it ends, so the
    branches alone would free its name, and a second run under it would take the first one's comments for its own
    and post nothing (#478)."""
    base = rules.LOOP_BRANCH.format(date=day.isoformat())
    heads = shell.git("ls-remote", "origin", f"refs/heads/{base}*").splitlines()
    found = [line.partition("refs/heads/")[2] for line in heads]
    found += [pull["headRefName"] for pull in issue.pulls() if not pull["isCrossRepository"]]
    # A comment that names the day was written on it or later. The day before is asked for as well, since GitHub's
    # moments are UTC and the run's day is this machine's.
    since = (day - timedelta(days=1)).isoformat()
    asked = f"{issue.REPOSITORY}/issues/comments?since={since}T00:00:00Z&per_page=100"
    for comment in shell.gh_json("api", asked, "--paginate"):
        if comment["user"]["login"] == owner and rules.loop_kind_of(comment["body"]):
            found.append(issue.value(comment["body"], "Run") or "")
    found += [word for one in loop_feedback() for word in one["title"].split()]
    return {run[1] for name in found if (run := OF_A_RUN.fullmatch(name))}


def run_branch(day: date, owner: str) -> str:
    """The branch of a run on this day: `loop/<day>`, or with `-2`, `-3` after it when a run has used that name
    already, so that no run ever takes up another's branch or its comments."""
    base = rules.LOOP_BRANCH.format(date=day.isoformat())
    used = names_used(day, owner)
    name, count = base, 1
    while name in used:
        count += 1
        name = f"{base}-{count}"
    return name


def open_loop_pulls() -> list[dict]:
    """Every open pull request runs of the loop left: into main, from this repository, on a branch of the loop's.
    A run that ended before it landed leaves them, and a fix to a page goes in a pull request of its own, so there
    may be more than one. The next run lands them before it weighs anything (the review of the first pull request,
    28 November 2026)."""
    prefix = rules.LOOP_BRANCH.partition("{")[0]
    return [
        {"number": pull["number"], "headRefName": pull["headRefName"]}
        for pull in issue.pulls("open")
        if pull["headRefName"].startswith(prefix) and not pull["isCrossRepository"]
    ]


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
        "branch": run_branch(today(), owner),
        "pulls": open_loop_pulls(),
        "open": opened,
        "precedent": precedent,
        "closed": [{"number": one["number"], "title": one["title"]} for one in closed],
    }


GROUPED = ("fix", "defer")
"""The verdicts whose issues are worked in a group, under a lead: a group is the unit of implementation, the
issues that share one fix or change the same part of the same file (the design, "Assess")."""

ASKED_OR_CLOSED = ("ask the owner", "close: already fixed", "close: not worth it")


def said(value) -> bool:
    """Whether a field of a verdict holds words."""
    return isinstance(value, str) and bool(value.strip())


def faults_of(verdict: dict, by_number: dict) -> list[str]:
    """What is wrong with one issue's verdict, each fault in words."""
    found = []
    still, given, marks = verdict.get("still_true"), verdict.get("verdict"), verdict.get("grades")
    if still not in rules.STILL_TRUE:
        found.append(f"still_true is {still!r}, and not one of {', '.join(rules.STILL_TRUE)}")
    if not said(verdict.get("evidence")):
        found.append("it gives no evidence for whether its fault is still true")
    if marks is None:
        if still != "no":
            found.append("it has no grades, which only a fault that is no longer true may lack")
    elif (
        not isinstance(marks, dict)
        or set(marks) != set(rules.GRADES)
        or not all(type(mark) is int and 1 <= mark <= 3 for mark in marks.values())
    ):
        found.append(f"its grades are not {', '.join(rules.GRADES)}, each a whole number from 1 to 3")
    if given not in rules.VERDICTS:
        found.append(f"its verdict {given!r} is not one of {', '.join(rules.VERDICTS)}")
    if not said(verdict.get("reason")):
        found.append("it gives no reason")
    if still == "no" and given != "close: already fixed":
        found.append("its fault is no longer true, so its verdict is close: already fixed")
    # The closing comment would tell the owner that a fault still there was mended.
    if given == "close: already fixed" and still in ("yes", "partly"):
        found.append(f"its fault is still true ({still}), so it is not closed as already fixed")
    needs = verdict.get("needs_owner")
    if type(needs) is not bool:
        found.append("needs_owner is neither true nor false")
    # The loop asks the owner what it may not decide, and nothing else (the design, "Anti-goals").
    if needs is True and given not in ASKED_OR_CLOSED:
        found.append("it needs the owner, so the loop asks or closes it, and does not fix or defer it alone")
    if given == "ask the owner":
        if needs is not True:
            found.append("the owner is asked only what needs the owner")
        if not (said(verdict.get("question")) and said(verdict.get("choice"))):
            found.append("a question for the owner says what it asks and what the loop would choose")
    lead = verdict.get("lead")
    if given in GROUPED:
        head = by_number.get(lead) if type(lead) is int else None
        if head is None:
            found.append(f"its lead {lead!r} is not an open issue of this run")
        else:
            if head.get("lead") != lead:
                found.append(f"its lead #{lead} does not lead itself")
            if head.get("verdict") != given:
                found.append(f"its lead #{lead} is to {head.get('verdict')}, and a group's issues share one verdict")
            if lead != verdict.get("number") and not said(verdict.get("why_grouped")):
                found.append(f"it says nothing of why it goes with #{lead}")
    elif lead is not None:
        found.append("only an issue to fix or to defer is in a group")
    return found


def check_verdicts(verdicts: dict, gathered: dict) -> list[str]:
    """Each fault of the verdicts Assess wrote, as one line, or none when nothing may be posted from them. They
    are of the head of main the run gathered, they give every open issue one verdict, and each verdict keeps to
    the rules of docs/feedback-loop/assess.md."""
    found = []
    if verdicts.get("main") != gathered["main"]:
        found.append(
            f"the verdicts are of {str(verdicts.get('main'))[:7]}, and the run gathered {gathered['main'][:7]}"
        )
    given = verdicts.get("issues") or []
    numbers = [verdict.get("number") for verdict in given]
    wanted = {one["number"] for one in gathered["open"]}
    found += [f"#{number} is open and has no verdict" for number in sorted(wanted - set(numbers))]
    found += [f"#{number} has more than one verdict" for number in sorted({n for n in numbers if numbers.count(n) > 1})]
    found += [f"#{number} is no open issue of this run" for number in sorted(set(numbers) - wanted, key=str)]
    by_number = {verdict.get("number"): verdict for verdict in given}
    for verdict in given:
        found += [f"#{verdict.get('number')}: {fault}" for fault in faults_of(verdict, by_number)]
    # A run that defers an issue starts the next run as it ends, and that run fixes or closes it: an issue is
    # deferred once, so that what one run leaves never piles up week after week (the owner, 28 November 2026).
    deferred = {
        one["number"]
        for one in gathered["open"]
        if any(
            issue.value(comment["body"], "Verdict") == "defer"
            for comment in issue.of_loop_kind(one.get("comments", []), "graded")
        )
    }
    found += [
        f"#{verdict.get('number')}: an earlier run deferred it, so this run fixes it or closes it"
        for verdict in given
        if verdict.get("verdict") == "defer" and verdict.get("number") in deferred
    ]
    return found


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def totals(verdicts: dict) -> list[str]:
    """How many issues have each verdict, and how many groups those to fix or to defer make. A run takes each count
    it publishes from here: an agent's own summary said 26 where its verdicts held 25 (#269)."""
    lines = []
    for kind in rules.VERDICTS:
        held = [verdict for verdict in verdicts["issues"] if verdict["verdict"] == kind]
        groups = f" (groups: {len({verdict['lead'] for verdict in held})})" if kind in GROUPED else ""
        lines.append(f"{kind}: {len(held)}{groups}")
    return lines


def verdicts(file: Path, gathered: Path) -> int:
    """Print each fault of the verdicts, or that they are sound and how many issues have each. 0 when they are
    sound, and 1 when not."""
    held = read_json(file)
    found = check_verdicts(held, read_json(gathered))
    for line in found or ["The verdicts are sound.", *totals(held)]:
        print(line)
    return 1 if found else 0


CLOSES = {"close: already fixed": "completed", "close: not worth it": "not planned"}
"""The reason GitHub is given when a verdict closes an issue with no change."""

POSTED_BY_HAND = ("plan", "review", "deferred", "question")
"""The kinds of comment the run's agent writes the words of, and `loop post` posts. The others `loop record` and
`loop close` write from the verdicts and the pull request. A question is also `loop record`'s, from a verdict: the
run asks one by hand when a group's change meets a path that asks the owner, or when its one mend failed."""

HEAD_OF = "Head of"
"""The name of the line of a review that says which of the loop's branches its commit was the head of when it was
posted. `loop post` writes it, and never the reviewer."""

COMMIT = re.compile(r"[0-9a-f]{40}")
"""A commit by its whole name, as `sitework ship` asks a review to name it."""


def body(kind: str, run: str, text: str) -> str:
    """A comment of the loop's: its first line, the run it is of, and its words."""
    return f"{rules.loop_first_line(kind)}\n\nRun: {run}\n\n{text.strip()}\n"


def has(said: list[dict], kind: str, run: str) -> bool:
    """Whether this run posted its comment of this kind already: a run whose record was cut off is taken up again,
    and posts nothing twice (the plan's Review Focus)."""
    return any(issue.value(comment["body"], "Run") == run for comment in issue.of_loop_kind(said, kind))


def comment_on(number: int, kind: str, run: str, text: str) -> str:
    posted = shell.gh("issue", "comment", str(number), "--body-file", "-", stdin=body(kind, run, text))
    return f"#{number}: posted the {kind} comment: {posted}"


def graded(verdict: dict, seen: int) -> str:
    """The words of an issue's `graded` comment: each line a script or a later run reads back by its name, then
    the reason."""
    lines = [f"Verdict: {verdict['verdict']}"]
    if verdict["verdict"] in GROUPED:
        lines.append(f"Lead: #{verdict['lead']}")
    lines.append(f"Still true: {verdict['still_true']}, {verdict['evidence']}")
    marks = verdict.get("grades") or {}
    names = {"value": "Value", "effort": "Effort", "recur": "Will recur", "risk": "Risk"}
    lines += [f"{names[grade]}: {marks[grade]}" for grade in rules.GRADES if grade in marks]
    lines += [f"Seen so far: {seen}", f"Needs the owner: {'yes' if verdict['needs_owner'] else 'no'}"]
    return "\n".join(lines) + "\n\n" + verdict["reason"].strip()


def link(lead: int, member: int) -> str:
    """Make the member a sub-issue of its lead. GitHub's API takes the sub-issue by its `id`, not its number, and
    `replace_parent` moves one that an earlier run put under another lead
    (https://docs.github.com/en/rest/issues/sub-issues, read on 28 November 2026)."""
    known = shell.gh("api", f"{issue.REPOSITORY}/issues/{member}", "--jq", ".id")
    path = f"{issue.REPOSITORY}/issues/{lead}/sub_issues"
    shell.gh("api", "--method", "POST", path, "-F", f"sub_issue_id={known}", "-F", "replace_parent=true")
    return f"#{member}: made a sub-issue of #{lead}"


def unlink(lead: int, member: int) -> str:
    """Take a sub-issue out from under a lead whose group it is no longer in, by its `id`, as `link` puts it there
    (the same page of GitHub's API)."""
    known = shell.gh("api", f"{issue.REPOSITORY}/issues/{member}", "--jq", ".id")
    shell.gh("api", "--method", "DELETE", f"{issue.REPOSITORY}/issues/{lead}/sub_issue", "-F", f"sub_issue_id={known}")
    return f"#{member}: no longer a sub-issue of #{lead}"


def members(lead: int) -> list[dict]:
    """The sub-issues of a group's lead, each with its number and state, as GitHub lists them a page of a hundred
    at a time."""
    return shell.gh_json("api", f"{issue.REPOSITORY}/issues/{lead}/sub_issues?per_page=100", "--paginate")


def allowed_for(lead: int) -> list[str]:
    """The paths the owner let a group's change touch: each `Allowed:` line of the owner's own words on the lead
    and on each of its members, as `sitework ship` reads them for a feature. The owner answers the loop's question
    this way. It opens a path that asks the owner, and never one the loop never changes (`guard --loop`). A member
    an earlier run closed is left out: its leave was given for that run's change."""
    owner = issue.owner()
    said = [*issue.comments(lead, owner)]
    for member in members(lead):
        if member["state"] == "open":
            said += issue.comments(member["number"], owner)
    return ship.allowed(said)


def asked_before(said: list[dict], question: str) -> bool:
    """Whether any run has put this question to the owner on the issue, however its lines were broken."""
    words = f"Question: {' '.join(question.split())}"
    return any(words in " ".join(one["body"].split()) for one in issue.of_loop_kind(said, "question"))


def record(verdicts: dict, gathered: dict, run: str) -> list[str]:
    """Post each verdict on its issue, link each group under its lead, ask the owner, and close what needs no
    change, and give a line for each thing done. The closes come here and not after the pull request, since they
    need none: a run that ends early has still done them (the design, "Record and link")."""
    owner = issue.owner()
    seen = {one["number"]: one.get("seen_again", 0) for one in gathered["open"]}
    marked = {one["number"]: one.get("labels", []) for one in gathered["open"]}
    held = {one["number"]: len(issue.of_loop_kind(one.get("comments", []), "question")) for one in gathered["open"]}
    done = []
    group = {}
    for verdict in verdicts["issues"]:
        if verdict["verdict"] in GROUPED and verdict["lead"] != verdict["number"]:
            group.setdefault(verdict["lead"], set()).add(verdict["number"])
    # Each issue's open sub-issues become the members of its group in this run, and no others. One an earlier run
    # linked would hold its lead open and lend the lead's group the owner's leave given for it alone (the review of
    # the second pull request, 28 November 2026). The links that go are taken out before any is made, so that a
    # lead and a member that changed places are never linked both ways.
    under = {}
    for number in sorted(verdict["number"] for verdict in verdicts["issues"]):
        for child in members(number):
            if child["state"] != "open":
                continue
            if child["number"] in group.get(number, set()):
                under.setdefault(number, set()).add(child["number"])
            else:
                done.append(unlink(number, child["number"]))
    for verdict in sorted(verdicts["issues"], key=lambda one: one["number"]):
        number, given = verdict["number"], verdict["verdict"]
        said = issue.comments(number, owner)
        # An issue that carries `needs-owner` holds an earlier run's question, unanswered or answered.
        waiting = rules.NEEDS_OWNER in marked.get(number, [])
        if not has(said, "graded", run):
            done.append(comment_on(number, "graded", run, graded(verdict, seen.get(number, 0))))
        if given in GROUPED and verdict["lead"] != number:
            if number not in under.get(verdict["lead"], set()):
                done.append(link(verdict["lead"], number))
            if not has(said, "grouped", run):
                text = f"{rules.LEAD}: #{verdict['lead']}\n\n{verdict['why_grouped'].strip()}"
                done.append(comment_on(number, "grouped", run, text))
        # The question is asked once, and asked again only by being left open: a run posts no new one while the
        # issue waits for the owner (the review of the first pull request, 28 November 2026). The label is read as
        # it is now, and the questions on the issue are read under every run's name, so that no saved verdicts ask
        # twice (#303). The label alone does not say that the owner was asked: it goes on before the question, so a
        # record cut off between the two left it on with nothing asked, and so does an owner who puts it on by hand.
        # It counts when the gathered file had it with a question of the loop's, or when a question was put since.
        # Otherwise the question is posted, whichever run meets the label.
        if given == "ask the owner" and not has(said, "question", run):
            put = len(issue.of_loop_kind(said, "question")) > held.get(number, 0)
            if ((waiting and held.get(number)) or put) and rules.NEEDS_OWNER in issue.labels(issue.read(number)):
                done.append(f"#{number}: waits for the owner already, so nothing new was asked")
            elif asked_before(said, verdict["question"]):
                done.append(f"#{number}: this question was asked before, so it was not asked again")
            else:
                shell.gh("issue", "edit", str(number), "--add-label", rules.NEEDS_OWNER)
                text = f"Question: {verdict['question'].strip()}\nChoice: {verdict['choice'].strip()}"
                done.append(comment_on(number, "question", run, text))
        # An answer that let the loop decide ends the wait, so that a later run may ask the issue a question of its
        # own. The label is read again first, since a record taken up again has taken it off already.
        if given != "ask the owner" and waiting and rules.NEEDS_OWNER in issue.labels(issue.read(number)):
            shell.gh("issue", "edit", str(number), "--remove-label", rules.NEEDS_OWNER)
            done.append(f"#{number}: waits for the owner no longer")
        if given in CLOSES:
            if not has(said, "closed", run):
                text = f"Verdict: {given}\n\n{verdict['reason'].strip()}\n\nThe evidence: {verdict['evidence']}"
                done.append(comment_on(number, "closed", run, text))
            if issue.read(number)["state"] == "OPEN":
                shell.gh("issue", "close", str(number), "--reason", CLOSES[given])
                done.append(f"#{number}: closed as {CLOSES[given]}")
    return done


def recording(file: Path, gathered: Path, run: str) -> int:
    held, weighed = read_json(file), read_json(gathered)
    found = check_verdicts(held, weighed)
    if found:
        for fault in found:
            print(fault)
        print("Nothing was posted.")
        return 1
    for line in record(held, weighed, run):
        print(line, flush=True)
    return 0


def post(number: int, kind: str, run: str, text: str) -> int:
    """Post one of the comments the run's agent writes: a group's plan, a review, a deferral, or a question. A
    review names its verdict and the whole commit it read, as `land` reads them, or it is refused before anything
    is posted. It is posted with the name of each branch of the loop's on GitHub that the commit is the head of, so
    that `land` can tell the reviews of a run's two pull requests apart (#476). A question puts `needs-owner` on the
    issue, as `loop record` does, so that the next run waits for the answer. A plan given again with other words is
    edited in place, as when the implementer finds that a new test holds what the code does already and the plan has
    no row for it (#478)."""
    if kind == "review":
        verdict, commit = issue.value(text, "Verdict"), issue.value(text, "Commit")
        if verdict not in ("pass", "changes needed") or not COMMIT.fullmatch(commit or ""):
            print("A review gives `Verdict: pass` or `Verdict: changes needed`, and `Commit: ` with all 40 digits.")
            print("Nothing was posted.")
            return 1
        heads = shell.git("ls-remote", "origin", f"refs/heads/{rules.LOOP_BRANCH.format(date='*')}").splitlines()
        at = [line.partition("refs/heads/")[2] for line in heads if line.startswith(commit)]
        text = f"{HEAD_OF}: {', '.join(at)}\n{text}" if at else text
    # A plan, a deferral, or a question is posted once in a run, so that a step cut short is run again whole; a
    # plan edited after its review would also fail the review. A review is posted for each head it read.
    elif has(said := issue.comments(number, issue.owner()), kind, run):
        ours = [one for one in issue.of_loop_kind(said, kind) if issue.value(one["body"], "Run") == run][-1]
        words = body(kind, run, text)
        if kind == "plan" and ours["body"].split() != words.split():
            path = f"{issue.REPOSITORY}/issues/comments/{ours['id']}"
            shell.gh("api", "--method", "PATCH", path, "--input", "-", stdin=json.dumps({"body": words}))
            print(f"#{number}: edited this run's plan, which a review from before the edit no longer passes.")
            return 0
        print(f"#{number}: this run posted its {kind} comment already, so nothing was posted.")
        return 0
    if kind == "question":
        shell.gh("issue", "edit", str(number), "--add-label", rules.NEEDS_OWNER)
    print(comment_on(number, kind, run, text))
    return 0


REFS = re.compile(r"^Refs #(\d+)", re.MULTILINE)
REVERTS = re.compile(r"^This reverts commit ([0-9a-f]{40})", re.MULTILINE)

sleep = time.sleep
"""How the loop waits for GitHub to name a merge commit. A test waits for nothing."""


def leads(base: str, head: str) -> list[int]:
    """The leads of the groups a branch holds: the first issue of each commit's `Refs` line, lead first, as the
    implementer's brief has it, each once and in the order of the commits. A group whose commit was reverted on the
    branch, because its review still failed, is not in the pull request, so it needs no review to merge."""
    printed = shell.git("log", "--reverse", "--format=%H%x00%B%x01", f"{base}..{head}")
    found = [entry.split("\0", 1) for entry in printed.split("\x01") if "\0" in entry]
    undone = {name for _, message in found for name in REVERTS.findall(message)}
    named = []
    for name, message in found:
        if name.strip() in undone or REVERTS.search(message):
            continue
        for number in (int(first) for first in REFS.findall(message)):
            if number not in named:
                named.append(number)
    return named


def diff_id(start: str, end: str) -> str:
    """What `git patch-id` names the change from one commit to another by, which is the same for two changes that
    are the same whatever their commits. It reads the diff as `ship.patch_id` does, from a file and never as text,
    so that two changes that differ only in a byte or a line's end do not share one id."""
    with tempfile.TemporaryDirectory() as folder:
        diff = Path(folder) / "change.diff"
        shell.git("diff", "--full-index", "--binary", f"--output={diff}", start, end)
        return shell.run("git", "patch-id", "--verbatim", stdin=diff).split(" ")[0]


def leads_on(head: str, lead: int | None = None) -> list[int]:
    """The lead of each group a branch holds, and the one a check is run for, whose commit may not be in yet."""
    named = leads(shell.git("merge-base", "origin/main", head), head)
    return list(dict.fromkeys([*named, *([lead] if lead is not None else [])]))


def plans_on(head: str, lead: int) -> list[str]:
    """The newest plan of the loop's on the lead of each group a branch holds. `sitework new-tests --loop` reads the
    rows that begin "stays the same:" from them. It reads them all, since it runs every test the branch adds, and
    not those of the last group alone (#478)."""
    owner = issue.owner()
    plans = [issue.of_loop_kind(issue.comments(one, owner), "plan") for one in leads_on(head, lead)]
    return [plan[-1]["body"] for plan in plans if plan]


def allowed_on(head: str, lead: int | None = None) -> list[str]:
    """The paths the owner let a branch's change touch: the `Allowed:` lines on the group of each lead its commits
    name, and on the group of the lead a check is run for, whose commit may not be in yet. `sitework check --loop`
    and `land` both read it, since each guards the whole branch, so that the two never differ on what the guard
    lets through (the review of the second pull request, 28 November 2026)."""
    every = leads_on(head, lead)
    patterns = {pattern for one in every for pattern in allowed_for(one)}
    if granted_on(head, every):
        patterns.update(rules.KEEPER_OWN)
    return sorted(patterns)


BUILT = "sitebuild/"
"""What makes the pages. A change to it goes on the run's page branch, so that a fault on the live site is reverted
alone and not with the week's work."""

PAGE = "-page"
"""What the name of a run's page branch has after the run's own."""


def joined(one: str, other: str) -> tuple[str, list[str]]:
    """The commit that merging one commit into another gives, which is on no branch, and each of the workflow's
    documents that the two change in ways git cannot join."""
    asked = ("merge-tree", "--write-tree", "--name-only", "--no-messages", one, other)
    # It exits 1 when the two conflict, and still prints the tree and then each path that does.
    printed = shell.git(*asked, check=False).splitlines()
    if not printed or not COMMIT.fullmatch(printed[0]):
        raise shell.Failed(f"git {' '.join(asked)}: it printed no tree")
    commit = shell.git("commit-tree", printed[0], "-p", one, "-p", other, "-m", "The two together")
    return commit, [path for path in printed[1:] if fnmatchcase(path, rules.LOOP_SHORTER)]


def documents_once_both_land(run: str, first: str, second: str) -> tuple[int, list[str]]:
    """How many lines the run's page branch, at `second`, adds to the workflow's documents once the run's own, at
    `first`, has landed, and a line for each two that cannot be joined in one. A line both branches take out is
    taken out once. Each branch alone would count it, and the second would be refused after the first had landed
    (#476). Main can be what a branch clashes with, and is then named, since the other branch cannot mend that."""
    landed, own = joined("origin/main", first)
    _, page = joined("origin/main", second)
    whole, both = joined(landed, second)
    told = [(own, run, "main"), (page, run + PAGE, "main")]
    if not own and not page:
        told.append((both, run, run + PAGE))
    clashes = [f"{', '.join(paths)}: {one} and {other} change the same lines" for paths, one, other in told if paths]
    return guard.grown(landed, whole), clashes


def tip(branch: str) -> str:
    """The commit a branch of the run's ends at: the one in this repository, or GitHub's when it is only there, as
    after its worktree and its branch here were removed. Nothing when neither has it."""
    here = shell.git("rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", check=False)
    if here:
        return here
    there = shell.git("ls-remote", "origin", f"refs/heads/{branch}").split("\t")[0]
    if there:
        shell.git("fetch", "--quiet", "origin", f"refs/heads/{branch}")
    return there


def place(lead: int, staged: bool) -> int:
    """Say whether this checkout's branch is the one for the change it holds: 0 when it is, and 1 when not. The
    change is what the branch commits, and with `staged` what is staged on top of it as well, so that an implementer
    asks before the commit is made (#478).

    A run's own branch holds nothing under `sitebuild/`, whatever the group's plan said of its pages: the plan for
    #392 said it changed none, and its implementer found that one had to change. And the workflow's documents are
    held to `rules.LOOP_SHORTER` as they will be once the run's branch and then its page branch have landed."""
    branch = shell.git("branch", "--show-current")
    named = OF_A_RUN.fullmatch(branch)
    if not named:
        print(f"This checkout is on {branch or 'no branch'}, and not on a branch of the loop's.")
        return 1
    end = shell.git("rev-parse", "HEAD")
    if staged:
        if not shell.git("diff", "--cached", "--name-only"):
            print("Nothing is staged, so there is nothing to say. Stage the change with `git add` first.")
            return 1
        # The commit is on no branch: it only gives what is staged a name that git can compare.
        end = shell.git("commit-tree", shell.git("write-tree"), "-p", end, "-m", "What is staged")
    faults = []
    pages = guard.changed(shell.git("merge-base", "origin/main", end), end, BUILT)
    if branch == named[1] and pages:
        faults.append(f"{', '.join(pages)}: a change to a page goes on {named[1]}{PAGE}, and not on {branch}")
    pair = (named[1], named[1] + PAGE)
    tips = [end if name == branch else tip(name) for name in pair] if branch in pair else []
    if tips and all(tips):
        more, clashes = documents_once_both_land(named[1], *tips)
        faults += clashes
        if not clashes and more > 0:
            # The landing reads the allowances of the branch that lands second, so they are read here as well.
            allowed = allowed_on(tips[1], lead if branch == pair[1] else None)
            if not any(fnmatchcase(rules.LOOP_SHORTER, pattern) for pattern in allowed):
                faults.append(
                    f"{rules.LOOP_SHORTER}: once {pair[0]} has landed, {pair[1]} adds {more} more than it takes out, "
                    "since a line both take out counts once"
                )
    for fault in faults:
        print(fault)
    if not faults:
        print(f"{branch} is the branch for the change of #{lead}'s group.")
    return 1 if faults else 0


def granted_on(head: str, numbers) -> bool:
    """Whether the keeper granted, on one of these leads, a change to its own files that they still hold at the
    head: each file of `rules.KEEPER_OWN` as it is in the commit the keeper read, while main's copy of them is still
    the one the keeper's diff began from. A change made to them after the grant asks the keeper again, and so does
    one of main's since, which a branch that kept its own side would otherwise undo unread (the review of #265, 29
    November 2026). A commit this checkout does not hold grants nothing (#261)."""
    owner = issue.owner()
    for number in numbers:
        for commit in keeper.granted_commits(issue.comments(number, owner)):
            try:
                if shell.git("diff", "--name-only", commit, head, "--", *rules.KEEPER_OWN):
                    continue
                start = shell.git("merge-base", commit, "origin/main")
                if not shell.git("diff", "--name-only", start, "origin/main", "--", *rules.KEEPER_OWN):
                    return True
            except shell.Failed:
                continue
    return False


NOT_BUILT = (
    "sitework/**",
    "docs/**",
    "tests/**",
    ".claude/**",
    "AGENTS.md",
    "CLAUDE.md",
    "GLOSSARY.md",
    "README.md",
    "RUNBOOK.md",
    "STANDARDS.md",
    "STYLE.md",
)
"""What the build is known to read nothing of. Whatever is not here may alter a page: the generator and its data, a
dependency, a limit, a workflow, and any path added since. The owner's tests and the eval are left out too, since a
change to one alters what the live site is held to (#476)."""


def may_alter_a_page(merge: str) -> list[str]:
    """The paths a merge changed that the build may read: all but those `NOT_BUILT` names."""
    changed = guard.changed(f"{merge}^1", merge)
    return [path for path in changed if not any(fnmatchcase(path, pattern) for pattern in NOT_BUILT)]


def report_of(merge: str, printed: str) -> dict | None:
    """The newest report of following this merge in what `land` or `follow` printed, which other lines stand
    round, or None when it holds none."""
    found = None
    for start in re.finditer(r"^\{", printed, re.MULTILINE):
        try:
            report, _ = json.JSONDecoder().raw_decode(printed, start.start())
        except json.JSONDecodeError:
            continue
        found = report if report.get("merge") == merge else found
    return found


def follow(merge: str, earlier: Path | None = None) -> int:
    """Follow a merge of the loop's again: 0 when its deploy, the owner's tests on the live site, and the eval after
    it all held, and 2 when one did not. `earlier` is the file of what `land` or `follow` printed of it before. When
    the merge changed nothing the build may read, how the owner's tests ended there on the same deploy stands, and
    they are not tried again (#476)."""
    before = report_of(merge, earlier.read_text(encoding="utf-8")) if earlier else None
    if before:
        shell.git("fetch", "origin")
        built = may_alter_a_page(merge)
        if built:
            confirm.say(f"The owner's tests are tried again, since the merge changed {', '.join(built)}.")
            before = None
    elif earlier:
        confirm.say(f"{earlier} holds no report of following {merge[:7]}, so every step is followed.")
    report = confirm.follow(merge, before)
    print(json.dumps(report, indent=2))
    return 2 if report["failed"] else 0


def merge_commit(pull: int) -> str | None:
    """The merge commit GitHub made, once it has named it."""
    for _ in range(6):
        merged = shell.gh_json("pr", "view", str(pull), "--json", "mergeCommit")["mergeCommit"]
        if merged:
            return merged["oid"]
        sleep(10)
    return None


def reviews_of(branch: str):
    """How `ship.reviewed` reads the loop's comments for the pull request from this branch: every comment of a kind,
    but for a review whose commit was the head of other branches alone when it was posted. A group with a commit on
    both of a run's branches has a review of each on its one lead, and the newest may be of the other (#476). A
    review whose branch is not known counts for every pull request, so that a request for changes is never passed
    over for an older pass."""

    def of(said: list[dict], kind: str) -> list[dict]:
        found = issue.of_loop_kind(said, kind)
        if kind != "review":
            return found
        heads = [(one, issue.value(one["body"], HEAD_OF)) for one in found]
        return [one for one, names in heads if names is None or branch in names.split(", ")]

    return of


def merges(pull: int, head: str, subject: str, words: str) -> bool:
    """Merge the pull request at this head, and say whether it merged. A command that failed may still have merged
    it, as when the answer was lost on the way, so GitHub is then asked how it stands. When that cannot be read
    either, the failure goes on to the run, which has to look before it does anything else (#476)."""
    try:
        shell.gh(
            "pr", "merge", str(pull), "--merge", "--match-head-commit", head, "--subject", subject, "--body", words
        )
    except shell.Failed as error:
        print(f"fails: {error}")
        try:
            state = shell.gh_json("pr", "view", str(pull), "--json", "state")["state"]
        except shell.Failed, OSError, ValueError:
            print(f"GitHub did not say whether #{pull} merged.")
            raise error from None
        print(f"GitHub says that #{pull} is {state.lower()}.")
        return state == "MERGED"
    return True


def land(pull: int, revert: str | None = None) -> int:
    """Merge the run's pull request once every condition holds, and follow its deploy. 0 when it merged and the
    live site and the eval passed, 1 when nothing was merged, and 2 when it merged and the follow failed, which the
    run mends once and then reverts (the design, "Land"). A git or gh command that fails before the merge ends it as
    `shell.COMMAND_FAILED`, and one that fails after the merge as a follow that failed (#476).

    It holds the loop to what `sitework ship` holds a feature to: the job passed for the head, a review passed the
    head on each lead, the head holds main's head, and main's copy of the guard, which a branch cannot loosen,
    finds nothing the loop may not change alone. A revert of one of the loop's merges needs no review, and has to
    be that merge undone and nothing else."""
    fields = "number,title,state,baseRefName,headRefName,headRefOid,isCrossRepository,statusCheckRollup"
    read = shell.gh_json("pr", "view", str(pull), "--json", fields)
    head = read["headRefOid"]
    shell.git("fetch", "origin")
    main = shell.git("rev-parse", "origin/main")
    base = shell.git("merge-base", "origin/main", head)
    found = [] if revert else leads(base, head)
    prefix = rules.LOOP_BRANCH.partition("{")[0]

    def conditions() -> Iterator[tuple[bool, str]]:
        ours = (
            read["state"] == "OPEN"
            and read["baseRefName"] == "main"
            and not read["isCrossRepository"]
            and read["headRefName"].startswith(prefix)
        )
        where = f"#{pull} is {read['state'].lower()}, into {read['baseRefName']}, from {read['headRefName']}"
        yield ours, where + ("" if ours else f", and the loop lands only its own open {prefix} branches into main")
        # Every condition below is judged by the scripts of the checkout that runs this. Run from the branch, they
        # would be the branch's own, which its change could have loosened (the review of the second pull request,
        # 28 November 2026). So they have to be main's, as the guard's copy is.
        drift = shell.git("diff", "--name-only", "origin/main", "--", "sitework").split()
        yield (
            not drift,
            (
                f"this checkout's scripts differ from main's in {', '.join(drift)}, so it may not judge a merge"
                if drift
                else "this checkout's scripts are main's"
            ),
        )
        yield ship.checks(read["statusCheckRollup"], head)
        contains = "contains" if base == main else "does not contain"
        yield base == main, f"{head[:7]} {contains} the head of main, {main[:7]}"
        if revert:
            # A revert needs no review and meets no guard, so what it undoes has to be a merge of the loop's own.
            ours_merged = COMMIT.fullmatch(revert) and any(
                (one.get("mergeCommit") or {}).get("oid") == revert
                and one["headRefName"].startswith(prefix)
                and not one["isCrossRepository"]
                for one in issue.pulls("merged")
            )
            yield bool(ours_merged), f"{revert[:7]} {'is' if ours_merged else 'is not'} a merge of the loop's own"
            same = diff_id(base, head) == diff_id(revert, f"{revert}^1")
            yield same, f"#{pull} {'is' if same else 'is not'} {revert[:7]} undone and nothing else"
            return
        yield bool(found), f"the branch's commits name {len(found)} lead in their Refs lines"
        owner = issue.owner()
        for lead in found:
            holds, what = ship.reviewed(issue.comments(lead, owner), head, of=reviews_of(read["headRefName"]))
            yield holds, f"#{lead}: {what}"
        yield ship.guarded(base, head, allowed_on(head), loop=True)

    every = True
    for holds, what in conditions():
        print(f"{'holds' if holds else 'fails'}: {what}", flush=True)
        every = every and holds
    if not every:
        print("Nothing was merged.")
        return 1
    now = shell.git("ls-remote", "origin", "refs/heads/main").split("\t")[0]
    if now != main:
        print(f"fails: main moved from {main[:7]} to {now[:7] or 'no commit'} while the conditions were judged.")
        print("Nothing was merged. Run it again.")
        return 1
    words = f"Reverts {revert}" if revert else "Refs " + ", ".join(f"#{lead}" for lead in found)
    subject = f"Merge #{pull}: {read['title']}"
    if not merges(pull, head, subject, words):
        print("Nothing was merged.")
        return 1
    try:
        merge = merge_commit(pull)
        if merge is None:
            print("It is merged, and GitHub has not named the merge commit, so its deploy was not followed.")
            return 2
        report = confirm.follow(merge)
    # An answer that is no JSON, or a file that cannot be read, would otherwise reach `main`, which says of either
    # that nothing was done.
    except (shell.Failed, OSError, ValueError) as error:
        print(f"fails: {error}")
        print("It is merged, and its deploy was not followed to the end.")
        return 2
    print(json.dumps(report, indent=2))
    return 2 if report["failed"] else 0


MARKS = shell.ROOT / "evals" / "feedback-loop" / "marks.json"
"""The owner's own verdicts on the calibration set: added to by the owner, and never changed by an agent, as the
owner's tests are (evals/feedback-loop/README.md)."""


def compare(verdicts: dict, marks: dict) -> tuple[int, list[str]]:
    """How many of the owner's marks a dry run's verdicts agree with, and a line for each that differs or that the
    dry run left out."""
    given = {verdict.get("number"): verdict.get("verdict") for verdict in verdicts.get("issues") or []}
    agree, differ = 0, []
    for one in marks["marks"]:
        theirs = given.get(one["number"])
        if theirs == one["verdict"]:
            agree += 1
        elif theirs is None:
            differ.append(f"#{one['number']}: the owner's verdict is {one['verdict']}, and the dry run gave none")
        else:
            differ.append(f"#{one['number']}: the owner's verdict is {one['verdict']}, and the dry run's is {theirs}")
    return agree, differ


def calibrate(file: Path, marks: Path) -> int:
    held = read_json(marks)
    agree, differ = compare(read_json(file), held)
    print(f"{agree} of {len(held['marks'])} agree")
    for line in differ:
        print(line)
    return 1 if differ else 0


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
        if not waiting and not open_loop_pulls():
            print("No feedback issue is open, and no pull request of the loop's waits.")
            return 3
        print("There is work for the feedback loop.")
        return 0
    # The hold comes before the reading, which takes a minute or more: a feature run that started in that minute
    # would work beside the loop (the review of the first pull request, 28 November 2026).
    if not dry:
        pickup.hold()
    gathered = gather()
    if not dry and not gathered["open"] and not gathered["pulls"]:
        pickup.ended()
        print("No feedback issue is open, and no pull request of the loop's waits.")
        return 3
    print(json.dumps(gathered, indent=2, ensure_ascii=False))
    return 0


def close(number: int, pull: int, run: str, text: str) -> int:
    """Close an issue the run changed, once the change is on main: a `closed` comment that says which pull request
    changed it and when it merged, then the agent's words, and then the close. 0 when it is closed, and 1, with
    nothing posted, when the pull request has not merged, the issue is no open feedback issue, or the issue leads a
    group a member of which is still open: a lead closes last, so that the group's note is whole (the design,
    "Close"). A close cut off after its note posts the note once. On a lead whose change to the keeper's own files
    the keeper granted, it first files the keeper ruling that tells the owner, once, and refuses while GitHub has not
    named the merge commit the ruling reads (#261)."""
    merged = shell.gh_json("pr", "view", str(pull), "--json", "number,state,mergedAt,mergeCommit")
    found = issue.read(number)
    said = issue.comments(number, issue.owner())
    merge = (merged.get("mergeCommit") or {}).get("oid")
    refused = []
    if merged["state"] != "MERGED" or not merged.get("mergedAt"):
        refused.append(f"#{pull} has not merged, so #{number} is not changed on main yet")
    if found["state"] != "OPEN":
        refused.append(f"#{number} is closed already")
    if rules.FEEDBACK not in issue.labels(found):
        refused.append(f"#{number} is no {rules.FEEDBACK} issue")
    still = [f"#{one['number']}" for one in members(number) if one["state"] == "open"]
    if still:
        refused.append(f"#{number} leads {', '.join(still)}, still open, and closes after them")
    if keeper.granted_commits(said) and not merge:
        refused.append(f"GitHub has not named the merge commit of #{pull}, which the keeper's ruling reads")
    if refused:
        for why in refused:
            print(why)
        print("Nothing was posted.")
        return 1
    told = keeper.file_change_ruling(number, said, merge) if merge else None
    if told:
        print(told)
    if not has(said, "closed", run):
        moment = datetime.fromisoformat(merged["mergedAt"])
        words = f"Changed in #{pull}, which merged on {moment.day} {moment:%B %Y}.\n\n{text.strip()}"
        print(comment_on(number, "closed", run, words))
    shell.gh("issue", "close", str(number), "--reason", "completed")
    print(f"#{number}: closed as completed")
    return 0


AUTOMATION = "Feedback loop"
"""The name of the Orca automation that starts a run of the loop."""


def next_run() -> int:
    """Start the loop's automation once more, as Orca's Run now does. 0 when it started, and 1, with nothing
    started, when Orca has no automation of that name."""
    listed = json.loads(shell.run("orca", "automations", "list", "--json"))["result"]["automations"]
    ids = [one["id"] for one in listed if one["name"] == AUTOMATION]
    if not ids:
        print(f"Orca has no automation named {AUTOMATION}, so the next run was not started: start it by hand.")
        return 1
    shell.run("orca", "automations", "run", ids[0], "--json")
    print(f"Started the next run of the {AUTOMATION} automation, for what this run deferred.")
    return 0


def end(run: str | None, words: Path | None, verdicts: Path | None = None) -> int:
    """End the run: let go of the schedule, and, when the run has something to change about the loop itself, file
    it as the one `loop feedback` issue for the owner (the owner, 28 November 2026). When the run's verdicts
    deferred an issue, start the next run, which takes it up at once and may not defer it again (the owner, the
    same day). The schedule is let go of first, so that the next run's start does not find this one at work. An end
    run again, as when Orca failed after the issue was filed, files no second one."""
    pickup.ended()
    title = f"What the feedback loop's run {run} would change about itself"
    filed = [one["url"] for one in loop_feedback() if one["title"] == title] if words is not None else []
    if filed:
        print(f"This run's issue was filed before: {filed[0]}")
    elif words is not None:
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
    if verdicts is not None and any(one.get("verdict") == "defer" for one in read_json(verdicts).get("issues", [])):
        return next_run()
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
    finish.add_argument(
        "--verdicts", metavar="FILE", type=Path, help="the run's verdicts: when they defer an issue, start the next run"
    )
    check = steps.add_parser("verdicts", help="check the verdicts Assess wrote before anything is posted from them")
    check.add_argument("--file", metavar="FILE", type=Path, required=True, help="the verdicts, as JSON")
    check.add_argument("--gathered", metavar="FILE", type=Path, required=True, help="what `loop start` printed")
    held = steps.add_parser("calibrate", help="hold a dry run's verdicts to the owner's own on the calibration set")
    held.add_argument("--file", metavar="FILE", type=Path, required=True, help="the dry run's verdicts, as JSON")
    held.add_argument("--marks", metavar="FILE", type=Path, default=MARKS, help="the owner's verdicts")
    writes = steps.add_parser("record", help="post the verdicts, link each group, ask the owner, and close the rest")
    writes.add_argument("--file", metavar="FILE", type=Path, required=True, help="the verdicts, as JSON")
    writes.add_argument("--gathered", metavar="FILE", type=Path, required=True, help="what `loop start` printed")
    writes.add_argument("--run", metavar="BRANCH", required=True, help="the run's branch, written in each comment")
    one = steps.add_parser("post", help="post a group's plan, a review, a deferral, or a question on an issue")
    one.add_argument("issue", type=int, metavar="ISSUE", help="the issue, a group's lead for a plan or a review")
    one.add_argument("--kind", choices=POSTED_BY_HAND, required=True, help="the kind of the comment")
    one.add_argument("--run", metavar="BRANCH", required=True, help="the run's branch, written in the comment")
    one.add_argument("--file", metavar="FILE", type=Path, required=True, help="the comment's words")
    lands = steps.add_parser("land", help="merge the run's pull request once every condition holds, and follow it")
    lands.add_argument("pull", type=int, metavar="PULL", help="the number of the pull request")
    lands.add_argument("--revert", metavar="MERGE", help="the merge commit this pull request undoes, all 40 digits")
    after = steps.add_parser("follow", help="follow a merge of the loop's again: its deploy, the live site, the eval")
    after.add_argument("merge", metavar="MERGE", help="the merge commit, all 40 digits")
    after.add_argument(
        "--earlier",
        metavar="FILE",
        type=Path,
        help="what `land` or `follow` printed of this merge before: the owner's tests are not tried again on the "
        "same deploy when the merge changed nothing the build may read",
    )
    where = steps.add_parser("place", help="say whether this checkout's branch is the one for the change it holds")
    where.add_argument("lead", type=int, metavar="LEAD", help="the lead of the group whose change it is")
    where.add_argument("--staged", action="store_true", help="read what is staged too, before it is committed")
    shut = steps.add_parser("close", help="close an issue the run changed, once its pull request merged")
    shut.add_argument("issue", type=int, metavar="ISSUE", help="the issue, closed after every member if it leads")
    shut.add_argument("--pull", type=int, metavar="PULL", required=True, help="the pull request that changed it")
    shut.add_argument("--run", metavar="BRANCH", required=True, help="the run's branch, written in the comment")
    shut.add_argument("--file", metavar="FILE", type=Path, required=True, help="what changed, in the agent's words")
    options = parser.parse_args(arguments)
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")  # an issue's words hold letters the console's own encoding lacks
    if options.step == "end" and options.feedback is not None and not options.run:
        parser.error("--feedback needs --run, which names the issue")
    try:
        if options.step == "start":
            return start(options.dry, options.check)
        if options.step == "verdicts":
            return verdicts(options.file, options.gathered)
        if options.step == "calibrate":
            return calibrate(options.file, options.marks)
        if options.step == "record":
            return recording(options.file, options.gathered, options.run)
        if options.step == "land":
            return land(options.pull, options.revert)
        if options.step == "post":
            return post(options.issue, options.kind, options.run, feedback.read_text(options.file))
        if options.step == "place":
            return place(options.lead, options.staged)
        if options.step == "follow":
            return follow(options.merge, options.earlier)
        if options.step == "close":
            return close(options.issue, options.pull, options.run, feedback.read_text(options.file))
        return end(options.run, options.feedback, options.verdicts)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        print(f"loop: a file could not be read, so nothing was done: {error}", file=sys.stderr)
        return 1
