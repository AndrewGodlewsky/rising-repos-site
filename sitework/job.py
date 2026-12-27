"""`job`: wait for a pull request's own job, and say how it ended.

A run pushes a commit and then has to know whether the pull request's job passed on it, before it asks for the
review, before the reviewer writes its verdict, and before `ship`. Waiting with `gh pr checks --watch` ended at
once with "no checks reported" when it was asked before GitHub had listed the job, and a wait left in the
background brought a message that only read the whole context again (#62). So this waits in one call, in the
foreground: it looks until every check of the head has ended, and a head with no check yet is one whose checks
have not been listed. That call fits inside the harness's foreground limit, and a job that has not ended by then is
waited for by running this again (#395).

It judges by the rule `ship` merges by, which is `ship.checks`, so that a job this calls passed is one `ship`
takes. It prints one JSON object, last, and its progress before it on the same stream: a harness that showed the
two streams one after the other put the result above the lines that came while it waited (#423).

Run straight after a push, GitHub can still show the commit before as the pull request's head (#111). So when the
pull request is the one of the branch the checkout is on, by its number or with none, this waits for GitHub to show
the checkout's own commit, for about two minutes, and only then refuses: a commit that was never pushed has no job.
And `gh pr view` can fail once on an error of GitHub's that the next look does not meet (#110), so a failed look
is said and made again, and only three failures in a row end the command.

The job runs every test, the workflow's own among them, in about four minutes, where the machine's check takes
seven to thirteen (#74). So a commit that adds only a test is better waited for here than checked again on the
machine (#61).
"""

import argparse
import json
import re
import sys
import time

from sitework import shell, ship

WAIT = 20
LOOKS = 24
"""The job is looked at every 20 seconds, 24 times, which is 8 minutes. The harness moves a call still running after
10 minutes to the background, so the looks and the `gh` calls between them stay inside one foreground call, and a
job still running after them is waited for by running this again (#395)."""

SAID = 60 // WAIT
"""A line of progress is written at every third look, once a minute: each line is read again by every message after
it (#395)."""

PUSHED = 7
"""GitHub is looked at 7 times for the checkout's commit as the pull request's head, which is two minutes of waits
(#111). A push shows there in seconds, so a head still not shown after that is one that was never pushed."""

FAILURES = 3
"""A failed `gh pr view` is looked at again, and the third failure in a row ends the command (#110)."""

RUN = re.compile(r"/actions/runs/(\d+)")
"""The number of a workflow's run in the address of one of its jobs, which is what `gh run rerun` takes."""

sleep = time.sleep
"""The wait between two looks. A test replaces it, so that no test waits."""


def say(progress: str) -> None:
    print(progress, flush=True)


def ended(rollup: list[dict]) -> bool:
    """Whether every check has ended, and there is at least one. A check that is queued or running gives no
    conclusion yet."""
    return bool(rollup) and all(check.get("conclusion") for check in rollup)


def report(pull: dict) -> dict:
    """What is printed of a pull request whose checks have ended: each check that was not skipped, with how it
    ended and the run to read or to run again."""
    head = pull["headRefOid"]
    passed, why = ship.checks(pull["statusCheckRollup"], head)
    checks = []
    for check in pull["statusCheckRollup"]:
        result = check["conclusion"].lower()
        if result == "skipped":
            continue
        run = RUN.search(check.get("detailsUrl") or "")
        checks.append(
            {
                "name": check.get("name") or check["__typename"],
                "result": result,
                "run": int(run[1]) if run else None,
                "url": check.get("detailsUrl"),
            }
        )
    return {
        "pull": pull["number"],
        "commit": head,
        "result": "passed" if passed else "failed",
        "why": why,
        "checks": checks,
    }


def job(number: int | None) -> int:
    """Wait for the checks of the pull request's head, and exit 0 when every one passed.

    With no number the pull request is the one of the branch the checkout is on, and so is one named by its number
    whose head branch is the checkout's. Its head on GitHub has to be the checkout's own commit: a commit that was
    not pushed has no job, and the job of the commit before it says nothing of this one. So that head is waited for,
    within `PUSHED` looks, and a failed look is made again, up to `FAILURES` in a row."""
    which = [str(number)] if number else []
    pull = None
    mine = None
    failed = unpushed = 0
    for look in range(LOOKS):
        try:
            pull = shell.gh_json(
                "pr", "view", *which, "--json", "number,headRefName,headRefOid,mergeable,statusCheckRollup"
            )
        except shell.Failed as error:
            failed += 1
            if failed == FAILURES:
                raise
            say(f"gh pr view failed, and is looked at again: {error}")
            sleep(WAIT)
            continue
        failed = 0
        head = pull["headRefOid"]
        if mine is None:
            mine = not number or pull["headRefName"] == shell.git("branch", "--show-current")
        if mine and shell.git("rev-parse", "HEAD") != head:
            unpushed += 1
            if unpushed == PUSHED:
                print(
                    f"The head of pull request #{pull['number']} on GitHub is {head[:7]}, and the checkout is on "
                    "another commit. Push first: the job of another commit says nothing of this one."
                )
                return 1
            if look % SAID == 0:
                say(f"GitHub shows {head[:7]} as the head of pull request #{pull['number']}, and not the checkout's.")
            sleep(WAIT)
            continue
        if pull.get("mergeable") == "CONFLICTING":
            # GitHub starts no job for a head in conflict, and lets one it started before main moved run to its end.
            why = "so its checks never start"
            if pull["statusCheckRollup"]:
                why = "though its checks started before that. Whatever they find, this head cannot be merged"
            print(
                f"Pull request #{pull['number']} is in conflict with main, {why}. Merge main into the branch, push, "
                "and wait again (#395)."
            )
            return 1
        if ended(pull["statusCheckRollup"]):
            said = report(pull)
            print(json.dumps(said, indent=2))
            return 0 if said["result"] == "passed" else 1
        if look % SAID == 0:
            say(f"The job of pull request #{pull['number']} has not ended for {head[:7]}.")
        sleep(WAIT)
    say("The job is still running. Run sitework job again to go on waiting for it.")
    print(json.dumps({"pull": pull["number"], "commit": pull["headRefOid"], "result": "not finished"}, indent=2))
    return 1


def main(command: str, arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog=f"python -m sitework {command}",
        description="Wait for a pull request's own job, for up to 8 minutes, and print how each check ended as "
        "one JSON object. Exit 0 when every check passed, and 1 when one failed or none has ended, or the pull "
        "request is in conflict with main. When the pull request is the one of the checkout's branch, wait first, "
        "for up to two minutes, for GitHub to show the checkout's commit as its head, and refuse after that. Look "
        "again after a failed gh pr view, and end on the third failure in a row. Run it in the foreground after the "
        "push, and again while it prints not finished.",
    )
    parser.add_argument(
        "pull",
        nargs="?",
        type=int,
        help="the pull request's number. With none, the pull request of the branch the checkout is on",
    )
    try:
        return job(parser.parse_args(arguments).pull)
    except shell.Failed as error:
        print(error, file=sys.stderr)
        return 1
