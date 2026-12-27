"""`branch` and `submit`: a run's routine steps of git and GitHub, each as one command.

A run had chained them one at a time: a fetch, a switch, a worktree freed (#96), a merge of main, a push, a pull
request opened. Every message of an agent reads its whole context again, which in the later stages of the run on
#214 was 423,000 to 521,000 tokens a message (#224), so each step that is one more message costs that much. Each
command here says in one line what each of its steps did, stops at the first that fails, and can be run again
(#301). The commands they are made of stay, for a step that has to be done again by hand.
"""

import argparse
import os
import sys
from pathlib import Path

from sitework import check, issue, shell


def said(name: str, what: str) -> None:
    print(f"{name}: {what}", flush=True)


def named_branch(number: int, said_on_issue: list[dict]) -> str | None:
    """The branch the issue's newest `picked up` comment names, which `pickup --claim` wrote."""
    picked = issue.of_kind(said_on_issue, "picked up")
    return issue.value(picked[-1]["body"], "Branch") if picked else None


def holders(branch: str) -> list[str]:
    """The other checkouts of this repository that have the branch checked out. Git refuses to switch to a branch
    that another worktree holds, and a run that stopped leaves its worktree on the feature's branch (#96)."""
    found, folder = [], None
    for line in shell.git("worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            folder = line.removeprefix("worktree ")
        elif line == f"branch refs/heads/{branch}" and folder and not same(folder, shell.ROOT):
            found.append(folder)
    return found


def same(folder: str, other: Path) -> bool:
    """Whether two folders are one, however git and Python spell them."""
    return os.path.normcase(os.path.normpath(folder)) == os.path.normcase(os.path.normpath(str(other)))


def on_github(branch: str) -> bool:
    return bool(shell.git("ls-remote", "--heads", "origin", branch))


def local(branch: str) -> bool:
    return bool(shell.git("branch", "--list", branch))


def branch(number: int) -> int:
    """Make the feature's branch ready in this checkout: fetched, freed from a worktree that holds no work, made
    from main or brought up to it, and pushed with its upstream on GitHub."""
    name = named_branch(number, issue.comments(number, issue.owner()))
    if not name:
        said("the branch", f"failed: no `picked up` comment on #{number} names one. Claim it with `pickup --claim`")
        return 1
    shell.git("fetch", "origin")
    said("the fetch", "passed")
    for folder in holders(name):
        if shell.git("-C", folder, "status", "--porcelain"):
            said("the worktree that holds it", f"failed: {folder} holds work that is not committed. Stop for the owner")
            return 1
        shell.git("-C", folder, "switch", "--detach")
        said("the worktree that holds it", f"passed: {folder} is moved off {name}, since it held no work")
    try:
        if on_github(name) or local(name):
            shell.git("switch", name)
            if on_github(name):
                shell.git("merge", "--ff-only", f"origin/{name}")
            shell.git("merge", "--no-edit", "origin/main")
            said("the branch", f"passed: on {name}, with what GitHub holds of it and the newest main")
        else:
            shell.git("switch", "--create", name, "origin/main")
            said("the branch", f"passed: {name} is made from the newest main")
        shell.git("push", "--set-upstream", "origin", name)
    except shell.Failed as failure:
        said("the branch", "failed")
        print(failure)
        return 1
    said("the push", f"passed: {name} is on GitHub")
    return 0


def behind() -> int:
    """How many commits GitHub's main has that this branch does not."""
    shell.git("fetch", "origin", "main")
    return int(shell.git("rev-list", "--count", "HEAD..origin/main"))


def clash() -> str | None:
    """What git says of a merge of GitHub's main into this branch that conflicts, or None when it makes the merge by
    itself. The merge is made among git's objects alone, so the branch and the checkout stay as they are."""
    try:
        shell.git("merge-tree", "--write-tree", "--name-only", "--no-messages", "HEAD", "origin/main")
    except shell.Failed as failure:
        return str(failure)
    return None


def body_of(number: int, body: Path | None) -> str:
    """The pull request's body: `Refs`, the address of the issue's newest plan, and what the file holds."""
    plans = issue.of_kind(issue.comments(number, issue.owner()), "plan")
    words = [f"Refs #{number}", *([f"The plan: {plans[-1]['html_url']}"] if plans else [])]
    if body:
        words.append(body.read_text(encoding="utf-8").strip())
    return "\n\n".join(words) + "\n"


def submit(number: int, title: str | None, body: Path | None) -> int:
    """Check the change, push it, and open its pull request against main when none of the issue's is open, with
    `Refs` and the plan's address in its body. The pull request's number is the last line it prints. One that is open
    keeps its body, unless a file of more for it is given: then its body is written again with that, since the
    figures of a first submission stood on after a mend had changed them (#567).

    A branch that main has passed is neither checked nor pushed: a merge needs main's head on it, so the minutes of
    the check, and the pull request's job after it, would be spent on a head that has to change (#567). Main is asked
    again once the check has ended. When it moved meanwhile, the branch is pushed all the same, unless the two
    conflict: with several branches at work main moved during nearly every check, of 20 to 50 minutes, and #721
    passed four times and was not pushed once. Nothing reaches main sooner for it. The pull request's job runs every
    test, on the branch merged into main, and `ship` merges only a head that holds main's and whose job passed. A
    branch in conflict is not pushed, since GitHub starts no job for it.

    It does not wait for the pull request's job: the run starts the reviewer as soon as the pull request is open,
    and waits for the job beside it (#295)."""
    on = shell.git("branch", "--show-current")
    if not on.startswith(issue.branch_start(number)):
        said("the branch", f"failed: this checkout is on {on or 'no branch'}, which is not one of #{number}'s")
        return 1
    for when in ("before the check", "after the check"):
        try:
            passed_by = behind()
        except shell.Failed as failure:
            said("main", "failed: it could not be fetched")
            print(failure)
            return 1
        held = f"GitHub's main has {passed_by} commit{'' if passed_by == 1 else 's'} this branch does not hold"
        again = "Merge origin/main, and submit again. Nothing was pushed"
        if when == "before the check":
            if passed_by:
                said("main", f"failed {when}: {held}. {again}")
                return 1
            if check.main("check", ["--issue", str(number)]) != 0:
                return 1
        elif passed_by:
            if conflict := clash():
                said("main", f"failed {when}: {held}, and the two conflict. {again}")
                print(conflict)
                return 1
            merges = "The two merge without a conflict, so the branch is pushed as it was checked"
            said("main", f"moved during the check: {held}. {merges}. Merge origin/main before `sitework ship`")
    try:
        shell.git("push", "--set-upstream", "origin", on)
    except shell.Failed as failure:
        said("the push", "failed")
        print(failure)
        return 1
    said("the push", f"passed: {on} is on GitHub")
    # Another branch may cite the issue too, as a mend the owner directs does, and its pull request is not this one.
    opened = [pull for pull in issue.feature(issue.pulls("open"), number) if pull["headRefName"] == on]
    if opened:
        open_one = str(opened[-1]["number"])
        if body:
            shell.gh("pr", "edit", open_one, "--body", body_of(number, body))
        said(
            "the pull request", f"passed: #{open_one} is open, and holds the push{' and the new body' if body else ''}"
        )
        print(open_one)
        return 0
    if not title:
        said("the pull request", "failed: none is open, and opening one takes `--title`")
        return 1
    address = shell.gh(
        "pr", "create", "--base", "main", "--head", on, "--title", title, "--body", body_of(number, body)
    )
    # `gh pr create` prints the new pull request's address, which ends in its number.
    pull = address.rstrip("/").rsplit("/", 1)[-1]
    said("the pull request", f"passed: #{pull} is opened")
    print(pull)
    return 0


def main(command: str, arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog=f"python -m sitework {command}")
    parser.add_argument("issue", type=int, help="the feature's issue")
    if command == "submit":
        parser.description = (
            "Run the check for the issue, push the branch, and open its pull request when none is open. A branch that "
            "does not hold main's head is not checked, and one that main passed during the check is pushed unless the "
            "two conflict. Print one line for each step, and the pull request's number last. Exit 0 when every step "
            "passed."
        )
        parser.add_argument("--title", help="the pull request's title, when one is to be opened")
        parser.add_argument(
            "--body-file",
            type=Path,
            help="more for the pull request's body, after Refs and the plan. A pull request that is open has its body "
            "written again with it",
        )
        options = parser.parse_args(arguments)
        return submit(options.issue, options.title, options.body_file)
    parser.description = (
        "Make the issue's branch ready in this checkout: fetch, free a worktree that holds it and no work, make it "
        "from main or merge main into it, and push it. Print one line for each step. Exit 0 when every step passed."
    )
    options = parser.parse_args(arguments)
    try:
        return branch(options.issue)
    except shell.Failed as failure:
        print(failure, file=sys.stderr)
        return 1
