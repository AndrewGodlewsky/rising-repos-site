"""`confirm`: see that a merged feature is live, works, and left the site within its limits. Also the reading of
the two workflows' runs, which `pickup` shares to judge whether the site is healthy.

Every merge is a deploy (docs/adr/0006), so a merge is not the end of a feature: its pages have to be uploaded,
the owner's tests have to pass on the live site, and the site eval that follows the deploy has to pass
(docs/workflow-plan.md, section 10). This script reads each of the three and judges none of them. When one fails
because of the change, the agent puts the site back with `revert` at once, and a fresh run then tries the fix
(#297). Only a change that does not fit a number the keeper weighs is mended live, and a mend's merge is followed
here as the feature's was. The revert's merge is a deploy as well, so `--revert` reads the same three for it: the
feature's own deploy and eval say nothing of whether the site was put back.

The "Shipped" note gives the eval's numbers beside their limits, so what is printed holds them, and how many
of the owner's tests ran on the live site: a run that had only "success" to go on found, downloaded, and read
them in five further messages (#63).

A failure of the owner's tests can be the site's own and not the change's, such as one that the board day's data
brought, and no wait and no revert mends it (#355). So the commit before the merge is tried as well, on the data
the live site was built from, and a failure it shares, word for word, is named as the site's own. A failure it does
not share may still come and go, so each such test is run several times on both commits and the rates are given
(#482). Neither turns a failure into a pass: they are what the run, or the owner, judges the failure by.

Progress goes to the error stream, so that what is printed is the one JSON object.
"""

import argparse
import contextlib
import json
import re
import sys
import tempfile
import time
from collections import deque
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

from sitework import issue, rules, shell

DEPLOY = "Build and deploy"
EVAL = "Site eval"
JOB, UPLOAD = "deploy", "Upload to Cloudflare Pages"
"""The two workflows, and the job and the step that upload the pages, by the names .github/workflows/deploy.yml
and site-eval.yml give them."""

RUN = "databaseId,headSha,status,conclusion,createdAt,updatedAt,url"

UNMEASURED = ("cancelled", "skipped")
"""How a run of the eval ends when it did not measure the site. The eval's workflow cancels a running eval when
the eval of the next deploy starts, and skips its one job after a deploy that failed. Neither says anything
against the pages."""

MEASURED = ("success", "failure")
"""How a run of the eval ends when it may have written its numbers. One that failed did so on a number outside its
limit, or before it measured any, and only the first of those leaves numbers to read."""
ARTIFACT, RESULTS, LIMITS = "site-eval", "results.json", "limits.json"
"""The artifact the eval's workflow uploads, the file in it that holds each median, and the file of the limits."""
RAN = re.compile(r"^Ran (\d+) tests? in ", re.MULTILINE)
"""The line in which the tests' runner says how many tests it ran."""

WAIT = 20
LOOKS = 60
"""A run is looked at every 20 seconds, 60 times, which is 20 minutes."""
LIVE_WAIT = 60
LIVE_TRIES = 11
"""The owner's tests are tried once, and then once a minute for 10 minutes: a cache can serve the old page for a
while after a deploy. A failure that the commit before the merge shares is not tried again, since no wait mends it
(#355)."""
LIVE_FOR = 600
"""How many seconds after the first failure a cache can be to blame: the 10 minutes above. The tests themselves take
minutes, so 11 tries of one fault ran for an hour on #441, and the harness cut the command off (#482)."""
REPEATED_FAILURES = 3
"""How many consecutive runs of the same failing tests with changing details end the wait (#550), and how many tries
there are before `LIVE_FOR` ends it (#482)."""
ABSENT = "not there"
"""What is said of a test that one of the two commits does not have, in the place of how often it failed there."""
RATE_RUNS = 5
RATED = 3
"""How many times a test that still fails is run on each of the two commits, and how many such tests are (#482)."""
NEWEST_RUNS = 20
"""How many of the newest runs of the deploy are read for a commit's run when GitHub lists none by the commit."""
FAILED = re.compile(r"^(?:FAIL|ERROR): (.+)$", re.MULTILINE)
"""The line in which the tests' runner names a test that failed, or one that raised an error."""
CLOSES = re.compile(r"\s*(?:Call log|Aria snapshot):|-{70}$")
"""The line after which a failure's report says no more of what was found, but for what a call log was looking for."""
FRAME = re.compile(r'  File "[^"]*owner_tests[\\/][^"]*", line \d+, in ')
"""A traceback's line that names a place in the owner's tests. The line after it is that place as it is written."""
NAMED = re.compile(r"\((owner_tests\.\w+)\.(\w+)\.(\w+)\)")
"""A test's module, class, and name, as the runner writes them in that line."""
ADDRESS = re.compile(r"https?://[^\s/'\"]+")
"""The address of a site in an error, which differs between the live site and a build served from this machine."""

sleep, clock = time.sleep, time.monotonic
"""The wait between two looks, and the time that has passed. A test replaces them, so that no test waits."""


def deploy_run(commit: str | None = None) -> dict | None:
    """The run of "Build and deploy" for the push of `commit` to main, or with no commit the newest run for any
    push to main. None when there is none yet. Only a push counts: a pull request from a fork's own main also
    names main as its branch."""
    pushes = ["run", "list", "--workflow", DEPLOY, "--branch", "main", "--event", "push"]
    which = ["--commit", commit] if commit else []
    runs = shell.gh_json(*pushes, *which, "--limit", "1", "--json", RUN)
    if commit and not runs:
        # GitHub can list a run by its commit only some time after the run began, so a run it has not yet indexed
        # is looked for among the newest by the commit it ran for (#355).
        newest = shell.gh_json(*pushes, "--limit", str(NEWEST_RUNS), "--json", RUN)
        runs = [run for run in newest if run["headSha"] == commit]
    return runs[0] if runs else None


def eval_after(deploy: dict) -> dict | None:
    """The run of "Site eval" that followed a deploy's run: the first one made for the deploy's commit once that
    run had finished. None when there is none yet. The eval's workflow starts a run when a deploy's run completes,
    and a run of the eval does not name the run it follows, so it is told by its commit and by when it was made."""
    followed = ["--workflow", EVAL, "--event", "workflow_run", "--commit", deploy["headSha"]]
    runs = shell.gh_json("run", "list", *followed, "--limit", "20", "--json", RUN)
    after = [run for run in runs if run["createdAt"] >= deploy["updatedAt"]]
    return min(after, key=lambda run: run["createdAt"]) if after else None


def uploaded(run: dict) -> bool:
    """Whether a deploy's run uploaded its pages. Its deploy job uploads only while its commit is the head of
    main, and leaves the step out when a newer push has arrived."""
    jobs = shell.gh_json("run", "view", str(run["databaseId"]), "--json", "jobs")["jobs"]
    steps = [step for job in jobs if job["name"] == JOB for step in job["steps"] if step["name"] == UPLOAD]
    return any(step["conclusion"] == "success" for step in steps)


def say(progress: str) -> None:
    print(progress, file=sys.stderr, flush=True)


def deployed(merge: str) -> tuple[dict, dict | None]:
    """Wait for the deploy that uploads the merge, and give its result with its run. When the merge's own run left
    the upload to a newer push, the run that uploads the merge is the one for the newer head of main, which
    holds the merge because main is never rewritten. Every push to main starts a run, so the head always has one
    to wait for. The head is asked of GitHub itself, because the checkout's own `origin/main` is as old as its
    last fetch: a head read from it could be the merge, and the deploy would then be said not to have uploaded."""
    commit = merge
    for _ in range(LOOKS):
        run = deploy_run(commit)
        if run is None or run["status"] != "completed":
            say(f"The deploy of {commit[:7]} has not finished.")
            sleep(WAIT)
            continue
        report = {"run": run["databaseId"], "commit": commit, "result": run["conclusion"]}
        if run["conclusion"] != "success":
            return report, run
        if uploaded(run):
            say(f"The deploy of {commit[:7]} uploaded its pages: {run['url']}")
            return report, run
        head = shell.git("ls-remote", "origin", "refs/heads/main").split("\t")[0]
        if head == commit:
            return report | {"result": "not uploaded"}, run
        say(f"The deploy of {commit[:7]} left its upload to a newer push, so the run for {head[:7]} is followed.")
        commit = head
    return {"run": None, "commit": commit, "result": "not finished"}, None


def ran(printed: str) -> dict:
    """How many tests the runner says it ran, as the one entry `tests`, and nothing when it did not say."""
    counts = RAN.findall(printed)
    return {"tests": int(counts[-1])} if counts else {}


def owners_tests(site: str, code: Path | None = None) -> str:
    """Run the owner's tests of the checkout `code`, or of this one, against the site at the address `site`, and
    give what they printed. The address goes to this one command, so that nothing run later reads it by mistake."""
    folder = rules.OWNERS_TESTS.rstrip("/")
    return shell.run(
        sys.executable, "-m", "unittest", "discover", "-s", folder, "-t", ".", cwd=code, env={"SITE": site}, both=True
    )


class Failure(NamedTuple):
    """How one test failed."""

    error: str
    """The first line of its error: the line after the last traceback's frames, which names the exception, or the
    first line of the report when it has no traceback."""
    whole: str = ""
    """All of the error that says what was found: from that line as far as Playwright's log of its call, its picture of
    the page's outline, or the runner's rule. Playwright gives what a page held on the second line, so 9 found before a
    change and 0 after it have the same first line. It names what it looked for only in the first line of its log, so
    that line is kept too: a heading that was missing before the change does not excuse another that is missing after
    it. The rest of the log counts tries and waits, which differ from one run to the next (#482)."""
    at: tuple[str, ...] = ()
    """The lines of the owner's tests the error came through, as they are written and without their numbers, which
    move from one commit to another."""


def failures(printed: str) -> dict[str, Failure]:
    """Each test the runner named as failed, by its name, with how it failed."""
    found = {}
    for header in FAILED.finditer(printed):
        report = printed[header.end() :].split("\n" + "=" * 70)[0].splitlines()
        frames = [place for place, line in enumerate(report) if line.startswith("Traceback")]
        lines = report[frames[-1] + 1 :] if frames else report
        said = [line for line in lines if line.strip() and not line[0].isspace() and set(line) != {"-"}]
        at = tuple(line.strip() for frame, line in zip(report, report[1:], strict=False) if FRAME.match(frame))
        whole = []
        rest = iter(lines[lines.index(said[0]) :] if said else [])
        for line in rest:
            if CLOSES.match(line):
                whole += [next(rest, "").strip()] if line.strip() == "Call log:" else []
                break
            whole.append(line)
        found[header[1].strip()] = Failure(said[0] if said else "", "\n".join(whole).strip(), at)
    return found


def same_failure(one: Failure, other: Failure | None) -> bool:
    """Whether two failures of one test are the same: the same words, but for the site's address, from the same line
    of the test. The exception alone was compared before, and nearly every failure is an AssertionError, so a new
    fault in a test that failed for another reason before the change would have been said to be the site's own. One
    whose words the runner did not give matches nothing (#482)."""
    if other is None or not one.error:
        return False
    return ADDRESS.sub("", one.whole) == ADDRESS.sub("", other.whole) and one.at == other.at


@contextlib.contextmanager
def built(commit: str, live: str) -> Iterator[tuple[str, Path]]:
    """`commit` built with the data of `live`, the commit whose pages are on the site, and served from this machine:
    the address, and the checkout it was built from. The two sites then differ only by their code, so a failure that
    a new board day brought shows on the commit before too. On #441 a board day was published after the merge, the
    commit before was built with its own older data, and the failure the new day brought was not matched (#482)."""
    # The generator comes with `layout`, which `pickup` has no use for when it reads the runs through this module.
    from sitework import layout

    with tempfile.TemporaryDirectory() as folder, shell.worktree(commit) as code:
        shell.git("checkout", live, "--", "site-data", cwd=code)
        out = Path(folder) / "dist"
        shell.run(sys.executable, "-m", "sitebuild", str(out), "--data", str(code / "site-data"), cwd=code)
        with layout.served(out) as site:
            yield site, code


def before(merge: str, live: str) -> dict[str, Failure]:
    """The owner's tests that fail on the commit before `merge`, its first parent, with how each failed. It is
    tried with its own owner's tests, so that a test the change added is not run where it cannot pass. Nothing is
    named when it cannot be built or served, which is said in the progress (#355)."""
    try:
        shell.git("fetch", "origin", "main")
        with built(f"{merge}^", live) as (site, code):
            try:
                owners_tests(site, code)
            except shell.Failed as error:
                return failures(str(error))
            return {}
    except (shell.Failed, OSError) as error:
        say(f"The commit before {merge[:7]} could not be built and tried: {str(error).splitlines()[0]}")
        return {}


def rates(merge: str, live: str, failing: dict[str, Failure]) -> dict[str, dict[str, str]]:
    """How often each of these tests fails as it did on the live site, on the commit before the merge and on the one
    that is live, both built with the same data and served from this machine, as `2 of 5`. A run that failed in any
    other way, as one whose browser did not start, is not counted with them, and is told apart: `0 of 5, 5 failed
    otherwise`. A test that fails the same way some of the time before the merge had the fault then, which one try of
    it cannot tell: on #672 a run built both commits by hand to find it (#482). Five runs that pass before it do not
    show that the merge brought the fault in, since one that is rare can pass five times.

    A test the commit before does not have, or that was skipped there, says so, and never counts as one that failed.
    Nothing is given when either cannot be built."""
    from sitework import altered, newtests

    tests = {}
    for name in failing:
        if (found := NAMED.search(name)) and len(tests) < RATED:
            tests[test_name(name)] = f"{found[1].replace('.', '/')}.py::{found[2]}::{found[3]}"
    as_live = {name: [failed for each, failed in failing.items() if test_name(each) == name] for name in tests}

    def the_same(name: str, printed: str) -> bool:
        ways = [failed for each, failed in failures(printed).items() if test_name(each) == name]
        return any(same_failure(way, one) for way in ways for one in as_live[name])

    counted: dict[str, dict[str, str]] = {name: {} for name in tests}
    try:
        for when, commit in (("before", f"{merge}^"), ("after", live)) if tests else ():
            with built(commit, live) as (site, code):
                for name, test in tests.items():
                    if test not in altered.tests_at(commit, test.split("::")[0]):
                        counted[name][when] = ABSENT
                        continue
                    ended = [newtests.tried(test, code, site) for _ in range(RATE_RUNS)]
                    failed = [printed for how, printed in ended if how == newtests.FAILED]
                    same = sum(the_same(name, printed) for printed in failed)
                    counted[name][when] = f"{same} of {RATE_RUNS}"
                    if len(failed) > same:
                        counted[name][when] += f", {len(failed) - same} failed otherwise"
                    if newtests.SKIPPED in [how for how, _ in ended]:
                        counted[name][when] = "skipped"
    except (shell.Failed, OSError) as error:
        say(f"How often the tests fail on each commit could not be measured: {str(error).splitlines()[0]}")
        return {}
    return {name: found for name, found in counted.items() if set(found.values()) != {ABSENT}}


def summary(site: str, failing: dict[str, Failure], shared: list[str]) -> str:
    """One line for each test that failed on `site`, with the first line of its error, and whether it failed
    before the change too. It is printed last, after the whole of what the tests printed, which can run to
    thousands of lines (#452)."""
    lines = [f"The owner's tests that failed on {site}, {len(failing)} of them:"]
    for name, failed in failing.items():
        lines.append(f"{name}: {failed.error}." + (" It failed before the change too." if name in shared else ""))
    return "\n".join(lines)


def test_name(name: str) -> str:
    """A failure's test without unittest's subtest details, which only the retry decision and the rates ignore
    (#550)."""
    start, closed, _ = name.partition(") ")
    return start + ")" if closed else name


def test_names(failing: dict[str, Failure]) -> set[str]:
    return {test_name(name) for name in failing}


def first_lines(failing: dict[str, Failure]) -> dict[str, str]:
    """Each failure by its first line, which is what the retry decision reads for a change (#550). The rest of an
    error can differ from one try to the next of a page a cache serves alike, and would end the wait too soon."""
    return {name: failed.error for name, failed in failing.items()}


def live(merge: str, deployed: str) -> dict:
    """Run the owner's tests against the live site, until they pass or the tries run out. The result holds how
    many tests the last try ran, when the runner said. `deployed` is the commit whose pages are on the site, which
    is a newer one than `merge` when a later push uploaded them.

    After the first failure the commit before the merge is tried once. When every test that failed fails the
    same way there, with the same error, the failure is the site's own, which no wait mends, so the tries stop
    at once and the result names those tests under "failed before". Otherwise the tries end once a cache can no
    longer be to blame, and how often each test fails before the change and after it is given under "rates" (#482).
    The result is still `failed`: what the live site does is what is confirmed, and a failure there is never read as
    a pass (#355)."""
    # The live address has one owner, the eval, where RUNBOOK.md's table and tests/test_runbook.py hold it. It is
    # imported here and not above because the eval's module brings the generator with it, which `pickup` has no
    # use for when it reads the runs through this module.
    from evals.site.measure import DEPLOYED_SITE

    earlier, first = None, 0.0
    recent = deque(maxlen=REPEATED_FAILURES)
    for tries in range(1, LIVE_TRIES + 1):
        try:
            printed = owners_tests(DEPLOYED_SITE)
        except shell.Failed as error:
            failure = error
        else:
            say(f"The owner's tests pass on {DEPLOYED_SITE}.")
            return {"result": "passed", "tries": tries} | ran(printed)
        failing = failures(str(failure))
        if earlier is None:
            first = clock()
            earlier = before(merge, deployed)
        shared = [name for name, failed in failing.items() if same_failure(failed, earlier.get(name))]
        if failing and len(shared) == len(failing):
            say(f"Each of the owner's tests that fail on {DEPLOYED_SITE} failed before the change too.")
            break
        # A cache can give the same old answer for several minutes. Changing rows in the same assertions
        # suggest a persistent fault instead. An error or an incomplete run gives no such evidence (#550).
        if failing and ran(str(failure)) and not re.search(r"^ERROR: ", str(failure), re.MULTILINE):
            recent.append(failing)
        else:
            recent.clear()
        if (
            len(recent) == REPEATED_FAILURES
            and all(test_names(previous) == test_names(failing) for previous in recent)
            and any(first_lines(previous) != first_lines(failing) for previous in recent)
        ):
            say(f"The same tests failed {REPEATED_FAILURES} times with changing details. Stopping at try {tries}.")
            break
        if tries >= REPEATED_FAILURES and clock() - first >= LIVE_FOR:
            say(f"The owner's tests still fail {LIVE_FOR // 60} minutes after they first did. Stopping at try {tries}.")
            break
        if tries < LIVE_TRIES:
            say(f"The owner's tests do not pass on {DEPLOYED_SITE} yet. Try {tries} of {LIVE_TRIES}.")
            sleep(LIVE_WAIT)
    say(f"The owner's tests fail on {DEPLOYED_SITE}:\n{failure}")
    found = rates(merge, deployed, {name: failed for name, failed in failing.items() if name not in shared})
    say(summary(DEPLOYED_SITE, failing, shared))
    for name, counted in found.items():
        say(f"Built here with the live data, {name} failed: {counted['before']} before, {counted['after']} after.")
    more = ({"failed before": shared} if shared else {}) | ({"rates": found} if found else {})
    return {"result": "failed", "tries": tries} | ran(str(failure)) | more


def measured(deploy: dict) -> dict:
    """Wait for the site eval that followed the deploy's run, and give its result with the run that was read.

    An eval that did not measure the site is not read as a failure of the change: a revert would then take out
    a feature that did nothing wrong. Such an eval was most often cancelled for the eval of a newer deploy, whose
    pages hold the merge as well, because main is never rewritten. So the eval of the newest deploy to main is
    waited for in its place, as `deployed` follows a newer push. When the newest deploy is the one already
    followed, no other eval measures these pages, and the result is how this one ended."""
    run = None
    for _ in range(LOOKS):
        run = eval_after(deploy)
        if run and run["status"] == "completed":
            newest = deploy_run() if run["conclusion"] in UNMEASURED else None
            if newest is None or newest["databaseId"] == deploy["databaseId"]:
                say(f"The site eval that followed the deploy of {deploy['headSha'][:7]} finished: {run['url']}")
                return {"run": run["databaseId"], "result": run["conclusion"]}
            say(
                f"The site eval that followed the deploy of {deploy['headSha'][:7]} ended as {run['conclusion']} "
                f"and measured nothing ({run['url']}), so the eval that follows the newest deploy to main, of "
                f"{newest['headSha'][:7]}, is read in its place."
            )
            deploy = newest
            continue
        say(f"The site eval that follows the deploy of {deploy['headSha'][:7]} has not finished.")
        sleep(WAIT)
    return {"run": run["databaseId"] if run else None, "result": "not finished"}


def numbers(run: int) -> dict:
    """Each median an eval's run measured beside its limit, by page, profile, and measure, as the one entry
    `numbers`. Nothing when they could not be read, which is said in the progress and fails no confirm: the
    eval's own result is what a feature is held to, and the numbers are for the "Shipped" note.

    The medians are in the results the run uploaded. The limits are read from GitHub at the commit the run
    measured, since the eval judged by that commit's limits and the checkout may be on another."""
    try:
        with tempfile.TemporaryDirectory() as folder:
            shell.gh("run", "download", str(run), "--name", ARTIFACT, "--dir", folder)
            results = json.loads((Path(folder) / RESULTS).read_text(encoding="utf-8"))
        limits = shell.gh_json(
            "api",
            "-H",
            "Accept: application/vnd.github.raw",
            f"repos/{{owner}}/{{repo}}/contents/{LIMITS}?ref={results['commit']}",
        )
        return {
            "numbers": {
                page: {
                    profile: {
                        measure: {"median": found["median"], "limit": limits["eval"][profile][measure]["limit"]}
                        for measure, found in measures.items()
                    }
                    for profile, measures in profiles.items()
                }
                for page, profiles in results["pages"].items()
            }
        }
    except (shell.Failed, OSError, ValueError, LookupError, TypeError, AttributeError) as error:
        say(f"The numbers of the site eval's run {run} could not be read: {str(error).splitlines()[0]}")
        return {}


def confirm(number: int, reverting: bool = False) -> int:
    """Follow the merge of the feature's pull request, or with `reverting` the merge of the pull request that
    reverts it, through the three steps. `issue.merged` never gives a revert, so without the choice a second
    `confirm` would follow the feature's merge again: a revert whose own deploy failed would read as confirmed,
    and one that mended the site would read as failed.

    Without `reverting` the merge that is followed is the feature's newest, which after a mend is the mend's.
    With it, the revert has to be of what stands. A feature can be reverted and landed again, so its newest
    merged revert may be older than its newest merge, and that revert's deploy says nothing of whether the site
    was put back from the merge that is on main now. So the newest merged revert is followed only when no merge
    of the feature stands after it."""
    if reverting and issue.standing(number):
        print(f"#{number}'s newest merge has no merged pull request that reverts it, so there is nothing to confirm.")
        return 1
    pull = issue.reverted(number) if reverting else issue.merged(number)
    if pull is None:
        what = "merged pull request that reverts it" if reverting else "pull request that merged"
        print(f"#{number} has no {what}, so there is nothing to confirm.")
        return 1
    report = {"issue": number, **follow(pull["mergeCommit"]["oid"])}
    print(json.dumps(report, indent=2))
    return 1 if report["failed"] else 0


def follow(merge: str, earlier: dict | None = None) -> dict:
    """Follow one merge through the three steps: its deploy, the owner's tests on the live site, and the eval
    after the deploy. The feedback loop follows its own merges this way too, since a merge of the loop's is a
    deploy as a feature's is (docs/superpowers/specs/2026-11-28-feedback-loop-design.md, "Land").

    `earlier` is what following this merge gave before, when the caller knows that the merge changed nothing the
    build reads. The owner's tests are then not tried again on the same deploy if they were tried to their end, and
    how they ended stands, a failure as much as a pass (#476)."""
    deploy, run = deployed(merge)
    report = {
        "merge": merge,
        "deploy": deploy,
        "live": {"result": "not run"},
        "eval": {"run": None, "result": "not run"},
    }
    if deploy["result"] == "success":
        tried = (earlier or {}).get("live", {})
        if tried.get("result") in ("passed", "failed") and earlier["deploy"] == deploy:
            say("The owner's tests were tried to their end on this deploy before, and are not tried again.")
            report["live"] = tried
        else:
            report["live"] = live(merge, deploy["commit"])
        report["eval"] = measured(run)
        if report["eval"]["result"] in MEASURED:
            report["eval"] |= numbers(report["eval"]["run"])
    wanted = {"deploy": "success", "live": "passed", "eval": "success"}
    report["failed"] = [step for step, result in wanted.items() if report[step]["result"] != result]
    return report


def main(command: str, arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog=f"python -m sitework {command}",
        description="See that a merged feature was uploaded, passes the owner's tests on the live site, and passed "
        "the site eval. Exit 0 when all three hold, and 1 when one does not.",
    )
    parser.add_argument("issue", type=int, help="the issue's number")
    parser.add_argument(
        "--revert", action="store_true", help="follow the merge of the pull request that reverts the feature"
    )
    options = parser.parse_args(arguments)
    try:
        return confirm(options.issue, options.revert)
    except shell.Failed as error:
        print(error, file=sys.stderr)
        return 1
