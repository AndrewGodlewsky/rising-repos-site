"""`pickup`: choose the issue this run works on, and with `--claim`, claim it.

It judges nothing and does not read what an issue asks for (docs/workflow-plan.md, section 3). It asks four
things in order: whether the site is healthy, whether an issue is in flight, whether a stopped issue has been
answered, and otherwise which approved idea is next. It prints one JSON object. It exits 0 when there is an issue
to work on, 3 when there is nothing to do, and 4 when the site is not healthy.

Without `--claim` it changes nothing on GitHub. An Orca automation runs it that way before each scheduled run, and
starts an agent only when it exits 0, so a run with nothing to do starts no agent. The agent then runs it with
`--claim`.

With `--issue` it takes up the idea it names, and no other: the route of an idea the owner directs in a working
session, which the run claims at once, before the schedule can take another (#218). Whatever ends a run without a
claim still ends it.
"""

import argparse
import contextlib
import functools
import json
import os
import re
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import NamedTuple

from sitework import confirm, issue, keeper, rules, shell

NOTHING, UNHEALTHY = 3, 4
"""The exit codes when there is nothing to do, and when the site is not healthy."""

REFUSED = 1
"""The exit code when the issue `--issue` names is not one a run may take up."""

WORKFLOWS = {rules.IN_PROGRESS, rules.NEEDS_OWNER, rules.BLOCKED_ON_DATA}
"""The labels the workflow sets. An idea that carries one is not new."""

SLUG_WORDS = 5

FEATURES = "refs/heads/" + rules.BRANCH.partition("{")[0]
"""How git names every feature's branch begins, the branch that reverts one among them."""

RUNS = "sitework-runs"
"""The file under git's common directory that holds the checkout of each run that claimed an issue and has not
ended, a line to a checkout. A run is known by where it works, and not by the branch that checkout is on, since
a run may leave its feature's branch once its issue is closed and still be looking back over itself. A run ends
when it files its record, the issue that holds its digest (`ended`), or when its workspace holds no agent."""

Comments = Callable[[int], list[dict]]
"""Gives the comments the owner's account wrote on an issue. A run reads an issue's comments once, however many
of its steps ask for them."""


class End(Exception):
    """The run ends with no issue to work on. Its message says why."""

    def __init__(self, code: int, why: str):
        super().__init__(why)
        self.code = code


class Taken(NamedTuple):
    """An issue to work on: the issue, how it is taken up, why, and the comments the owner's account wrote on
    it."""

    issue: dict
    take_up: str
    why: str
    said: list[dict]


def healthy(opened: list[dict], comments: Comments) -> None:
    """End the run unless the newest deploy to main succeeded, the site eval that followed it passed, and no issue
    stands stopped at Confirm. A run that has not finished is not a failure: the next run looks again. A wait
    names the deploy and the eval together, since the eval follows the deploy, so that one wait serves for both
    (#359).

    A stop at Confirm can be for a failure of the live site that the deploy and its eval do not see, such as the
    owner's tests failing for a fault already on main. A feature built on that site could then only stop at
    Confirm for the same reason, so nothing starts until the owner answers the stop (#455)."""
    deploy = confirm.deploy_run()
    commit = deploy["headSha"][:7]
    if deploy["status"] != "completed":
        raise End(
            NOTHING, f"The deploy of {commit} to main has not finished, and the site eval follows it: {deploy['url']}"
        )
    if deploy["conclusion"] != "success":
        raise unhealthy(f"The newest deploy to main ended in {deploy['conclusion']}: {deploy['url']}")
    measured = confirm.eval_after(deploy)
    if measured is None or measured["status"] != "completed":
        started = f"has not finished: {measured['url']}" if measured else "has not started"
        raise End(NOTHING, f"The site eval that follows the deploy of {commit}, {deploy['url']}, {started}.")
    if measured["conclusion"] != "success":
        raise unhealthy(f"The site eval after the newest deploy ended in {measured['conclusion']}: {measured['url']}")
    for one in sorted(opened, key=lambda one: one["number"]):
        if rules.NEEDS_OWNER not in issue.labels(one):
            continue
        last = issue.newest(comments(one["number"]))
        if last and rules.kind_of(last["body"]) == "stopped" and issue.value(last["body"], "Stage") == "confirm":
            raise unhealthy(
                f"#{one['number']} stands stopped at Confirm, and nothing starts until the owner answers it: "
                f"{last['html_url']}"
            )


def unhealthy(why: str) -> End:
    """The end of a run that starts nothing because the site is not healthy. What is printed says why, and
    nothing is sent to the owner: the notice on Discord was dropped on 24 November 2026 (#53)."""
    return End(UNHEALTHY, why)


def common(name: str) -> Path:
    """A file under git's common directory, which is in no commit and which every worktree of the repository
    shares."""
    return Path(shell.git("rev-parse", "--path-format=absolute", "--git-common-dir")) / name


LOCK_STALE_SECONDS = 300
LOCK_WAIT_SECONDS = 5


@contextlib.contextmanager
def _runs_lock(runs: Path) -> Iterator[None]:
    """Serialise read-modify-write access to `.git/sitework-runs` across concurrent processes (#255)."""
    lock = runs.with_name(runs.name + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + LOCK_WAIT_SECONDS
    acquired = False
    while True:
        try:
            descriptor = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(descriptor)
            acquired = True
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > LOCK_STALE_SECONDS:
                    lock.unlink(missing_ok=True)
                    continue
            except OSError:
                pass
            if time.monotonic() >= deadline:
                break
            time.sleep(0.05)
    try:
        yield
    finally:
        if acquired:
            lock.unlink(missing_ok=True)


def _write_runs(runs: Path, entries: list[str]) -> None:
    """Atomically replace `.git/sitework-runs` via a sibling temporary file (#255)."""
    runs.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temp = tempfile.mkstemp(prefix=runs.name + ".", dir=str(runs.parent))
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("".join(f"{checkout}\n" for checkout in entries))
        os.replace(temp, runs)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise


QUIET_FOR = 24 * 60 * 60
"""How many seconds with nothing happening in a workspace whose every agent is done make its run one that died. A run
that waits for the owner's answer looks the same to Orca, and is given a day (#95). One that had died held the
schedule for three (#482)."""

RELEASE = (
    f"It is let go of after a day with nothing happening in its workspace. To let a dead run go sooner, take its line "
    f"out of the file `{RUNS}` in git's common folder; its workspace and its branch stay as they are"
)
"""How the owner lets a dead run go, which its refusal says. Closing the workspace did not do it for the run of 22
December 2026: Orca went on listing it, with its one agent done (#482)."""


def died(worktree: dict) -> bool:
    """Whether a workspace, as Orca lists it, holds a run that died: Orca calls it inactive, each of its agents is
    done, and nothing has happened in it for `QUIET_FOR`. Without each of the three to go by it did not.

    When something last happened is the newest of what Orca says of the workspace and of its agents. The workspace's
    own moment lags: three of the 120 listed on 26 December 2026 had an agent that moved 36 to 49 hours after it."""
    last = worktree.get("lastActivityAt")
    if not last:
        return False
    moved = [agent.get(moment) or 0 for agent in worktree["agents"] for moment in ("stateStartedAt", "updatedAt")]
    return (
        worktree.get("status") == "inactive"
        and all(agent["state"] == "done" for agent in worktree["agents"])
        and time.time() - max([last, *moved]) / 1000 > QUIET_FOR
    )


def at_work() -> list[str]:
    """Each run that an agent is still at work on, by the name of its checkout's folder. A run's checkout is one
    that claimed an issue, which `claim` wrote down, or one that is on a feature's branch. Orca says which agents
    are open in each. An agent that has finished its turn is `done` there. The agent that runs this command is
    left out, since it is the one asking.

    A run that claimed is at work while its workspace holds an agent, whether that agent is working or has only
    finished its turn, until the run files its record. On 25 November 2026 the run on #30 had a command stopped
    by its harness, asked the owner what to do, and finished its turn to wait for the answer. Its agent was `done`,
    so the next check of the schedule took #30 up again, and two runs worked it at once (#95). An agent that is
    only waiting is still the run's, for a day (`died`). Closing its workspace is how the owner lets the next run
    go, and where Orca lists the workspace still, `RELEASE` says how.

    A checkout that was not written down, one that is only on a feature's branch, is at work while its agent is
    working, as before: no run claimed from it, so no record of its will end it.

    The labels alone do not say this. A run takes `in-progress` off its issue when it closes it, and then looks
    back over itself for some minutes more. Asked of the labels in those minutes, a check of the schedule would
    start the next issue beside a run that has not ended.

    A checkout that was written down and whose workspace holds no agent at all, or a run that died, is forgotten
    here, so that the file names only the runs that may still be going. The agent that asks counts for that, though
    it holds nothing up: a run that asked again would otherwise take its own checkout out of the file while it was
    at work."""
    held, path = {}, ""
    for line in shell.git("worktree", "list", "--porcelain").splitlines():
        name, _, rest = line.partition(" ")
        if name == "worktree":
            path = rest
        elif name == "branch" and rest.startswith(FEATURES):
            held[same(path)] = f"{Path(path).name}, on {rest.removeprefix('refs/heads/')}"
    runs = common(RUNS)
    written = runs.read_text(encoding="utf-8").splitlines() if runs.is_file() else []
    for checkout in written:
        held.setdefault(same(checkout), Path(checkout).name)
    if not held:
        return []
    listed = json.loads(shell.run("orca", "worktree", "ps", "--json", "--limit", "1000"))["result"]["worktrees"]
    asking = os.environ.get("ORCA_AGENT_SESSION_ID")
    agents_in = {same(worktree["path"]): [] if died(worktree) else worktree["agents"] for worktree in listed}
    claimed = {same(checkout) for checkout in written}

    def holds(checkout: str) -> bool:
        """Whether an agent other than the one asking holds the checkout: any agent, for a run that claimed, and
        one that is working, for a checkout that is only on a feature's branch."""
        return any(
            agent["orcaSessionId"] != asking and (checkout in claimed or agent["state"] != "done")
            for agent in agents_in.get(checkout, [])
        )

    busy = {checkout for checkout in held if holds(checkout)}
    stale = {same(checkout) for checkout in written if not agents_in.get(same(checkout))}
    if stale:
        with _runs_lock(runs):
            current = runs.read_text(encoding="utf-8").splitlines() if runs.is_file() else []
            going = [checkout for checkout in current if same(checkout) not in stale]
            if going != current:
                _write_runs(runs, going)
    return sorted(name for checkout, name in held.items() if checkout in busy)


def ended() -> None:
    """Forget the run of this checkout: it has filed its record, which is the last thing a run does, so the next
    check of the schedule may start the next run while its agent's workspace is still open."""
    runs = common(RUNS)
    with _runs_lock(runs):
        written = runs.read_text(encoding="utf-8").splitlines() if runs.is_file() else []
        going = [checkout for checkout in written if same(checkout) != same(str(shell.ROOT))]
        if going != written:
            _write_runs(runs, going)


def same(path: str) -> str:
    """A folder's path in one spelling, so that git's and Orca's can be compared."""
    return os.path.normcase(os.path.normpath(path))


def in_flight(opened: list[dict], comments: Comments) -> Taken | None:
    """The issue that carries `in-progress`, which a run began and did not end. No agent is at work on it, or
    `pickup` would have ended before it asked, so the run that asks takes it up again.

    A run that claimed it may have left nothing: no plan, no stop, and no commit on the feature's branch past
    main. Then why says so, and names that run's claim, since there is nothing of it to carry on (#449). The
    branch is read as origin holds it, which the run fetched before it asked."""
    held = sorted((one for one in opened if rules.IN_PROGRESS in issue.labels(one)), key=lambda one: one["number"])
    if not held:
        return None
    said = comments(held[0]["number"])
    taken = Taken(held[0], "resume", "It is in progress, and no agent is at work on its branch.", said)
    claims = issue.of_kind(said, "picked up")
    if not claims or issue.of_kind(said, "plan") or issue.of_kind(said, "stopped"):
        return taken
    ahead = shell.git("rev-list", "--count", f"origin/main..origin/{branch(taken)}", check=False)
    if ahead.isdigit() and int(ahead) > 0:
        return taken
    left = f"The run that claimed it, {claims[-1]['html_url']}, left no plan, no stop, and no commit."
    return taken._replace(why=f"{taken.why} {left}")


def answered(opened: list[dict], comments: Comments) -> Taken | None:
    """An approved issue that stopped and can go on: the owner removed `needs-owner` from it, or the field it
    waited for has arrived (docs/workflow-plan.md, sections 12 and 14)."""
    for one in sorted(opened, key=lambda one: one["number"]):
        marks = issue.labels(one)
        if rules.APPROVED not in marks:
            continue
        said = comments(one["number"])
        if rules.BLOCKED_ON_DATA in marks:
            waits = issue.of_kind(said, "waiting on data")
            field = issue.value(waits[-1]["body"], "Field") if waits else None
            if field and issue.arrived(field):
                return Taken(
                    one, "data arrived", f"The field {field} is in the daily schema and the newest board.", said
                )
        elif rules.NEEDS_OWNER not in marks:
            last = issue.newest(said)
            if last and rules.kind_of(last["body"]) == "stopped":
                return Taken(one, "answered", "It was stopped for the owner, who has removed needs-owner.", said)
    return None


def waiting(said: list[dict]) -> bool:
    """Whether nothing a run did to the idea stands: it has no comment of the workflow's but a grade or a note."""
    return issue.newest(said) is None


def ideas_waiting(
    opened: list[dict], owner: str, comments: Comments, pulls: list[dict]
) -> list[tuple[str, int, dict, list[dict]]]:
    """The approved ideas nothing has been done on, each as when it was approved, its number, the issue, and the
    comments the owner's account wrote on it, the one approved earliest first. The owner's account wrote each and
    put both labels on it, which keeps a stranger's issue out. `pickup` takes the first, and `queue` lists them all,
    so that the two never differ on which ideas wait."""
    branches = [
        line.split("refs/heads/")[1] for line in shell.git("ls-remote", "--heads", "origin", "agent/*").splitlines()
    ]
    ideas = []
    for one in opened:
        number, marks = one["number"], set(issue.labels(one))
        start = issue.branch_start(number)
        if not {rules.IDEA, rules.APPROVED} <= marks or marks & WORKFLOWS or one["author"]["login"] != owner:
            continue
        if (
            issue.feature(pulls, number)
            or issue.revert(pulls, number)
            or any(name.startswith(start) for name in branches)
        ):
            continue
        said = comments(number)
        when = approved(number, owner)
        if when and waiting(said):
            ideas.append((when, number, one, said))
    return sorted(ideas, key=lambda found: found[:2])


def new_idea(opened: list[dict], owner: str, comments: Comments, pulls: list[dict]) -> Taken:
    """The approved idea that was approved earliest, of those nothing has been done on."""
    ideas = ideas_waiting(opened, owner, comments, pulls)
    if not ideas:
        raise End(NOTHING, "No issue is ready to be worked on.")
    when, _, one, said = ideas[0]
    return Taken(one, "new", f"It is the approved idea that was approved earliest, at {when}.", said)


def named(number: int, opened: list[dict], owner: str, comments: Comments, pulls: list[dict]) -> Taken:
    """The idea the owner named for this run. It is open and carries both `site-idea` and `approved`, and no run
    has it in progress. The owner applied `approved`, filing the idea with it or approving one filed already, and
    the run never does (#218).

    It is taken only when it is among the ideas the schedule would take (`ideas_waiting`), so that the two routes
    never differ on which ideas a run may claim. The repository is public, and an issue a stranger wrote and
    labelled is never claimed by its number."""
    one = next((one for one in opened if one["number"] == number), None)
    if one is None:
        raise End(REFUSED, f"#{number} is not open.")
    marks = issue.labels(one)
    missing = [label for label in (rules.IDEA, rules.APPROVED) if label not in marks]
    if missing:
        raise End(REFUSED, f"#{number} does not carry {' or '.join(missing)}.")
    if rules.IN_PROGRESS in marks:
        raise End(REFUSED, f"#{number} is in progress already.")
    if all(found != number for _, found, _, _ in ideas_waiting(opened, owner, comments, pulls)):
        # An answered stop is taken up by the plain route, and the refusal says so (#359).
        if answered([one], comments):
            raise End(
                REFUSED,
                f"#{number} is a stop that can go on, and not an idea that waits for a run: the plain "
                "`sitework pickup --claim` takes it up.",
            )
        raise End(REFUSED, f"#{number} is not an approved idea of the owner's that waits for a run.")
    return Taken(one, "named by the owner", "The owner named it for this run.", comments(number))


def open_issues() -> list[dict]:
    """Every open issue, with what the choice of one reads of it."""
    return shell.gh_json("issue", "list", "--state", "open", "--limit", "1000", "--json", "number,title,labels,author")


def queue() -> dict:
    """The ideas that wait, the one approved earliest first, each with its grade, which the agent that shapes an
    idea writes when the idea is taken up (#296). It changes nothing on GitHub."""
    owner = issue.owner()
    opened = open_issues()
    comments = functools.cache(lambda number: issue.comments(number, owner))
    ideas = ideas_waiting(opened, owner, comments, issue.pulls())
    return {
        "waiting": [
            {"number": number, "title": one["title"], "approved": when, "grade": issue.grade(comments(number))}
            for when, number, one, _ in ideas
        ]
    }


def approved(number: int, owner: str) -> str | None:
    """When the owner's account approved the idea: the time `approved` was last put on it. None when another
    account put on that label or `site-idea`. The issue's timeline says who applied a label, and when."""
    events = shell.gh_json("api", f"{issue.REPOSITORY}/issues/{number}/timeline?per_page=100", "--paginate")
    last = {event["label"]["name"]: event for event in events if event.get("event") == "labeled"}
    for label in (rules.IDEA, rules.APPROVED):
        if label not in last or (last[label]["actor"] or {}).get("login") != owner:
            return None
    return last[rules.APPROVED]["created_at"]


def branch(taken: Taken) -> str:
    """The feature's branch: the one the issue's newest `picked up` comment names, so that an issue taken up
    again keeps its branch, and for a new idea one made from its number and the first words of its title."""
    picked = issue.of_kind(taken.said, "picked up")
    named = issue.value(picked[-1]["body"], "Branch") if picked else None
    words = re.findall(r"[a-z0-9]+", taken.issue["title"].lower())[:SLUG_WORDS]
    slug = "-".join(words)
    # An issue titled just "Revert" would get the slug of the branch that reverts a feature. The scripts would
    # then take the feature's own branch for the one that reverts it, and `ship --revert` merges that one with
    # no review. So that one slug is given a word before it, and no feature's branch has the revert's name.
    if slug == issue.REVERT:
        slug = f"idea-{slug}"
    return named or rules.BRANCH.format(issue=taken.issue["number"], slug=slug)


def facts(taken: Taken, pulls: list[dict]) -> dict:
    """What the issue, its comments, and its pull requests show of how far the feature came, for the agent to
    find the stage to carry on from.

    The newest pull request alone does not say whether the site was put back, or how often. `standing` is how
    many of the feature's merges are on main with no revert after them. `reverted` is whether the feature was
    merged and nothing of it stands, which is a site that was put back. `reverts` names the merge commit of each
    revert that put it back, oldest first. A Confirm that failed because of the change is put back at once, and
    a fresh run then tries the fix once, so one revert leaves a retry to make, which undoes the newest of these
    merges on the feature's branch, and a second stops for the owner (#297). `keeper` is how far the talk with
    the keeper came: its rounds, the newest verdict, whether a request waits, the numbers granted, and what the
    run does next. A run talking to the keeper may mend once for each way the keeper names, bounded by the
    rounds, so the number of merges alone does not say when a run is done (#261).

    `pull_request` is the newest on the branch the issue's newest `picked up` comment names, and None when that
    branch has none. With no such comment, no branch is known to be the feature's, and it is the newest of all. A mend
    the owner directs after the feature is on a branch that cites the issue as well, and was named as the feature's
    own (#578). Such pull requests are listed under `others`. They count among `standing` all the same, since a
    revert that left one on main would not put the site back."""
    plans, reviews = issue.of_kind(taken.said, "plan"), issue.of_kind(taken.said, "review")
    ours = issue.feature(pulls, taken.issue["number"])
    claimed = bool(issue.of_kind(taken.said, "picked up"))
    on_its_branch = [pull for pull in ours if not claimed or pull["headRefName"] == branch(taken)]
    newest = on_its_branch[-1] if on_its_branch else None
    standing = issue.standing_among(pulls, taken.issue["number"])
    put_back = [pull for pull in issue.revert(pulls, taken.issue["number"]) if pull["state"] == "MERGED"]
    return {
        "labels": issue.labels(taken.issue),
        "plan": {"exists": bool(plans), "verdict": plan_verdict(plans[-1]["body"]) if plans else None},
        "pull_request": {"number": newest["number"], "state": newest["state"]} if newest else None,
        "others": [pull["number"] for pull in ours if pull not in on_its_branch],
        "review": {name.lower(): issue.value(reviews[-1]["body"], name) for name in ("Verdict", "Commit")}
        if reviews
        else None,
        "merged": bool(newest and newest["state"] == "MERGED"),
        "standing": len(standing),
        "reverted": not standing and any(pull["state"] == "MERGED" for pull in ours),
        "reverts": [pull["mergeCommit"]["oid"] for pull in put_back],
        "keeper": keeper.status(taken.said),
    }


def plan_verdict(body: str) -> str | None:
    """A plan's verdict: the first line with words after its `## Verdict` heading."""
    lines = [line.strip() for line in body.splitlines()]
    after = lines[lines.index("## Verdict") + 1 :] if "## Verdict" in lines else []
    return next((line for line in after if line), None)


def claim(taken: Taken, branch: str, owner: str) -> None:
    """Claim the issue: it carries `in-progress`, it is assigned to the owner, it no longer waits on data, and a
    `picked up` comment names its branch.

    The issues assigned to the owner are then the ones a run is at work on, which is how the owner sees at a
    glance what is being worked on. A stop takes the issue off that list again (`issue.stop`), and a close
    leaves the closed issue with the owner's name on it. An issue that is assigned already stays so.

    The issue is set to In progress after the owner is assigned, since assigning moves an issue from Backlog to
    Todo by itself, and GitHub shows either under its Active tab (25 November 2026). A status GitHub refuses is
    told on standard error, since standard output holds the JSON the run reads."""
    number = taken.issue["number"]
    labels = [] if rules.IN_PROGRESS in issue.labels(taken.issue) else ["--add-label", rules.IN_PROGRESS]
    if taken.take_up == "data arrived":
        labels += ["--remove-label", rules.BLOCKED_ON_DATA]
    shell.gh("issue", "edit", str(number), *labels, "--add-assignee", owner)
    told(issue.set_status(number, rules.WORKING))
    issue.post(number, "picked up", f"Branch: {branch}\nTaken up: {taken.take_up}. {taken.why}")
    hold()
    told(unrecorded())


def hold() -> None:
    """Write this checkout down as a run at work, so that the schedule starts no other run beside it until it
    ends (`ended`). The run is written down by the checkout it works in, so that a later look finds it for as long
    as its agent is at work there, whatever branch the checkout is on by then. A run of the feedback loop holds the
    schedule the same way, from its start, so that no feature run starts under it."""
    runs = common(RUNS)
    with _runs_lock(runs):
        written = runs.read_text(encoding="utf-8").splitlines() if runs.is_file() else []
        if not any(same(checkout) == same(str(shell.ROOT)) for checkout in written):
            _write_runs(runs, [*written, str(shell.ROOT)])


def unrecorded() -> str | None:
    """The line to print when this run leaves no record `sitework digest` can read, so that the run keeps its own
    account from the start. Five runs, #600 to #604, learnt it at the look back, when their figures were gone
    (#413)."""
    from sitework import digest

    try:
        digest.this_run()
    except digest.NoRecord as error:
        return (
            f"This run leaves no record that `sitework digest` can read: {error}. Note as it goes when each stage "
            "begins and how long each check takes, for the look back."
        )
    return None


def told(refused: str | None) -> None:
    """Say on standard error what was refused or is missing, if anything."""
    if refused:
        print(refused, file=sys.stderr)


def pickup(claiming: bool, number: int | None = None) -> tuple[int, dict]:
    """The exit code, and the JSON object to print.

    Whether the site is healthy is asked before anything new is started, and before an issue in flight that
    is not yet on the site is carried on. A feature that is live is taken up again whatever the site's health:
    the fault may be its own, and the run that puts the site back, or mends it for the keeper, is this one.
    Asked first of all, a feature that broke the site eval and lost its run would have kept every later run from
    starting.

    Before any of that, nothing starts while a run is still at work: features go one at a time, and the next
    waits until the one before has wholly ended, its look back with it.

    An issue named by `number` is asked of once the site is healthy, and is the only one taken up (#218)."""
    try:
        busy = at_work()
        if busy:
            still = f"A run is still at work in {'; '.join(busy)}. Nothing starts until it has ended."
            raise End(NOTHING, f"{still} {RELEASE}.")
        owner = issue.owner()
        opened = open_issues()
        pulls = issue.pulls()
        comments = functools.cache(lambda number: issue.comments(number, owner))
        if number is not None:
            # Features go one at a time, so an issue in flight is carried on before any other is named.
            flying = in_flight(opened, comments)
            if flying and flying.issue["number"] != number:
                held = flying.issue["number"]
                raise End(
                    REFUSED,
                    f"#{held} is in flight, and is carried on before #{number}: the plain `sitework pickup --claim` "
                    f"takes it up. Where the owner wants it left, taking {rules.IN_PROGRESS} off #{held} lets it go.",
                )
            healthy(opened, comments)
            taken = named(number, opened, owner, comments, pulls)
        else:
            taken = in_flight(opened, comments)
            if not (taken and issue.standing_among(pulls, taken.issue["number"])):
                healthy(opened, comments)
                taken = taken or answered(opened, comments) or new_idea(opened, owner, comments, pulls)
    except End as end:
        return end.code, {"why": str(end)}
    answer = {
        "issue": taken.issue["number"],
        "title": taken.issue["title"],
        "branch": branch(taken),
        "take_up": taken.take_up,
        "why": taken.why,
        "facts": facts(taken, pulls),
    }
    if claiming:
        claim(taken, answer["branch"], owner)
    return 0, answer


def main(command: str, arguments: list[str]) -> int:
    if command == "queue":
        return main_queue(command, arguments)
    parser = argparse.ArgumentParser(
        prog=f"python -m sitework {command}",
        description="Choose the issue this run works on. Exit 0 with an issue to work on, 3 with nothing to do, and 4 "
        "when the site is not healthy.",
    )
    parser.add_argument("--claim", action="store_true", help="claim the issue: add in-progress and post picked up")
    parser.add_argument(
        "--issue",
        type=int,
        metavar="N",
        help="take up this approved idea, one the owner named, and no other; exit 1 when another issue is in "
        "flight, or when it is not an approved idea of the owner's that waits for a run",
    )
    options = parser.parse_args(arguments)
    try:
        code, answer = pickup(options.claim, options.issue)
    except shell.Failed as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps(answer, indent=2))
    return code


def main_queue(command: str, arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog=f"python -m sitework {command}",
        description="List the approved ideas that wait for a run, the one approved earliest first, each with its "
        "grade or null, as JSON. It changes nothing on GitHub.",
    )
    parser.parse_args(arguments)
    try:
        listed = queue()
    except shell.Failed as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps(listed, indent=2))
    return 0
