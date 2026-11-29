"""`keeper`: carry a run's case for room under a limit, and the keeper's answer, on the issue's thread (#261).

The keeper is a fresh agent that holds the numbers of limits.json for the site's readers. A run that cannot fit a
number, after it has tried at least once to fit, asks it on the issue: what it tried, what it breaks, and why the
feature is worth it. The keeper names other ways first, and moves a number only when none of them fits and the
feature is worth its cost to readers. Everything between them is on the thread, so that the owner can read it, and
so that none of the building agent's reasoning reaches the keeper by another way.

So this command writes the keeper's prompt itself: the run starts the keeper with exactly that text, and the keeper
reads the thread from GitHub. A new keeper starts each round, since a message to one still open would be a way
around the thread. The command also checks a request and an answer before it posts either, and counts the rounds,
of which an issue has at most five, with one or two expected (the owner, 28 November 2026).
"""

import argparse
import json
import re
import sys
from pathlib import Path

from sitework import issue, limits, rules, shell

ROUNDS = 5
"""The most rounds an issue has, each a request and an answer. After the fifth, a run that still does not fit and
holds no grant stops for the owner where it stands, and reverts nothing."""

VERDICTS = ("fits", "try", "grant", "refuse", "owner")
"""What an answer's `Keeper:` line may say. `fits`: the change fits as the keeper measured it. `try`: other ways,
under `## Try`. `grant`: the numbers that move, each on a `Grant: <key> <value>` line. `refuse`: no number moves.
`owner`: the request touches a number the owner decides, and the keeper's advice is above."""

PARTS = ("## What it tried", "## What it breaks", "## Why it is worth it")
"""The three parts of a request, which the owner named: the run's own attempts to fit, with their figures, the number
it breaks and by how much, and why the feature is worth what it costs readers."""

PROMPT = """You are the keeper of this site's limits, for issue #{issue}, in the checkout at {root}.
Follow docs/workflow/keeper.md. Read the issue and its whole thread from GitHub yourself:
gh issue view {issue} --comments
This is round {round} of at most {rounds}. You are handed nothing else, on purpose: what the asking agent wants
you to know is on the thread.
Post your answer with: uv run --locked python -m sitework keeper {issue} --answer --file <file>
Then hand back its verdict line and nothing more."""
"""The keeper's whole prompt. The run hands it to a fresh agent as it is, and adds nothing."""

REQUEST, ANSWER = rules.KEEPER_KINDS
LIMIT = re.compile(r"^Limit: (\S+)\s*$", re.MULTILINE)
GRANT = re.compile(r"^Grant: (\S+) (.+?)\s*$", re.MULTILINE)
NUMBER = re.compile(r"\d+(?:\.\d+)?")
"""A request's lines naming the numbers it breaks, an answer's lines naming what it grants, and the plain number a
grant must give, which the merge compares with limits.json value for value. `560,000` and `560_000` are refused
when posted, so that they never fail to match at the merge."""


class Refused(Exception):
    """What makes the command refuse, with the reason it prints. Nothing is posted."""


def talk(said: list[dict]) -> list[dict]:
    """The workflow's requests and answers, oldest first. A comment that only nearly opens as one is none."""
    return [comment for comment in said if rules.kind_of(comment["body"]) in rules.KEEPER_KINDS]


def answers(said: list[dict]) -> list[dict]:
    """The keeper's answers, oldest first. A round is one of these."""
    return [comment for comment in said if rules.kind_of(comment["body"]) == ANSWER]


def waiting(said: list[dict]) -> bool:
    """Whether a request is newer than the newest answer, so that it is the keeper's turn."""
    spoken = talk(said)
    return bool(spoken) and rules.kind_of(spoken[-1]["body"]) == REQUEST


def verdict(comment: dict) -> str:
    """The value of an answer's `Keeper:` line."""
    return issue.value(comment["body"], "Keeper") or ""


def plain(text: str) -> int | float | None:
    """A grant's value, when it is a plain number."""
    if not NUMBER.fullmatch(text):
        return None
    return float(text) if "." in text else int(text)


def grants(said: list[dict]) -> dict[str, int | float]:
    """Each number the keeper's answers grant, by its key. A later grant of a key replaces an earlier one."""
    found = {}
    for comment in answers(said):
        if verdict(comment) == "grant":
            found.update({key: plain(value) for key, value in GRANT.findall(comment["body"])})
    return found


def status(said: list[dict]) -> dict:
    """Where the talk stands, and what the run does next: `answer` while a request waits for the keeper, `carry on`
    after `fits` or `grant`, `ask again` after `try` while rounds are left, and `stop` after `refuse`, after
    `owner`, and after a fifth round with no way through. None when no request was made."""
    done = answers(said)
    last = verdict(done[-1]) if done else None
    if not talk(said):
        step = None
    elif waiting(said):
        step = "answer"
    elif last in ("fits", "grant"):
        step = "carry on"
    elif last == "try" and len(done) < ROUNDS:
        step = "ask again"
    else:
        step = "stop"
    return {"rounds": len(done), "verdict": last, "waiting": waiting(said), "grants": grants(said), "next": step}


REVOKE = (
    "To revoke it, say so here, and work the change through with an AI session. The old number goes back into "
    "limits.json in the same pull request as whatever brings the site back under it, since every push to main runs "
    "the whole suite before it deploys."
)
"""The last paragraph of a keeper ruling, in the words the owner chose (#261)."""


def file_ruling(number: int, said: list[dict], before: str, after: str) -> str | None:
    """Tell the owner, in an issue of its own, of each number the keeper granted for an issue whose feature is
    live, and say what was done: the owner is told after, and revokes a ruling there (#261). `before` is main
    before the feature's first merge, and `after` its newest merge, so that the table says what the site was held
    to and what it is held to now, whether or not the run wrote a ruling into limits.json. A ruling that a close
    cut short has filed already is named and not filed twice. None when the keeper granted nothing."""
    given = grants(said)
    if not given:
        return None
    title = f"Keeper ruling on #{number}"
    there = shell.gh_json(
        "issue", "list", "--label", rules.KEEPER_RULING, "--state", "all", "--search", title, "--json", "title,url"
    )
    filed = [one["url"] for one in there if one["title"] == title]
    if filed:
        return f"the keeper ruling was filed before: {filed[0]}"
    # GitHub made the merges, so the checkout holds them only once main is fetched.
    shell.git("fetch", "origin", "main")
    was, now = limits.at(before), limits.at(after)
    rows = [f"| {key} | {(was.get(key) or {}).get('limit')} | {(now.get(key) or {}).get('limit')} |" for key in given]
    grant = [comment for comment in answers(said) if verdict(comment) == "grant"][-1]
    words = grant["body"].split("\n", 1)[-1].strip()
    body = "\n\n".join(
        [
            f"The keeper moved these numbers for #{number}, which is live.",
            "| Number | From | To |\n| --- | --- | --- |\n" + "\n".join(rows),
            f"The keeper's grant, at {grant['html_url']}:",
            "\n".join(f"> {line}".rstrip() for line in words.splitlines()),
            REVOKE,
        ]
    )
    address = shell.gh(
        "issue", "create", "--title", title, "--label", rules.KEEPER_RULING, "--body-file", "-", stdin=body + "\n"
    )
    return f"filed the keeper ruling: {address}"


def prompt(number: int, said: list[dict]) -> str:
    """The keeper's prompt for the request that waits."""
    if not waiting(said):
        raise Refused(f"no request on #{number} waits for the keeper's answer")
    return PROMPT.format(issue=number, root=shell.ROOT, round=len(answers(said)) + 1, rounds=ROUNDS)


def closed(said: list[dict]) -> set[str]:
    """The numbers of each request that the keeper answered `refuse` or `owner`. A run asks again of none of them,
    since its talk with the keeper on them is over and a fresh keeper is not asked the same thing until one grants
    it (#261)."""
    shut, named = set(), []
    for comment in talk(said):
        if rules.kind_of(comment["body"]) == REQUEST:
            named = LIMIT.findall(comment["body"])
        elif verdict(comment) in ("refuse", "owner"):
            shut.update(named)
    return shut


def ask(number: int, text: str, said: list[dict], known: dict[str, dict]) -> str:
    """Post a run's request, once it holds the three parts and names numbers limits.json holds, and only when the
    talk leaves room for one more round."""
    if len(answers(said)) >= ROUNDS:
        raise Refused(f"#{number} has had its {ROUNDS} rounds with the keeper, and stops for the owner")
    if waiting(said):
        raise Refused(f"a request on #{number} still waits for the keeper's answer")
    asked = [index for index, comment in enumerate(said) if rules.kind_of(comment["body"]) == REQUEST]
    if asked and any(rules.kind_of(comment["body"]) == "stopped" for comment in said[asked[0] :]):
        raise Refused(
            f"#{number} was stopped after its talk with the keeper began, so a number moves on it only by the "
            "owner's word, and the count does not start again"
        )
    for part in PARTS:
        if not re.search(rf"^{re.escape(part)}\s*$", text, re.MULTILINE):
            raise Refused(f"a request holds `{part}`, and this one does not")
    named = LIMIT.findall(text)
    if not named:
        raise Refused("a request names each number it breaks on a line `Limit: <key>`, and this one names none")
    for key in named:
        if key not in known:
            raise Refused(f"`{key}` is not a number limits.json holds, so the keeper cannot move it")
    over = sorted(set(named) & closed(said))
    if over:
        raise Refused(f"the keeper answered for {', '.join(over)} on #{number} already: the run stops for the owner")
    return issue.post(number, REQUEST, text)


def answer(number: int, text: str, said: list[dict], known: dict[str, dict]) -> str:
    """Post the keeper's answer, once its verdict is one the scripts read and a grant is one the merge can take."""
    if not waiting(said):
        raise Refused(f"no request on #{number} waits for an answer")
    said_verdict = issue.value(text, "Keeper")
    if said_verdict not in VERDICTS:
        raise Refused(f"an answer has a line `Keeper: <verdict>`, one of {', '.join(VERDICTS)}")
    if said_verdict == "try" and not re.search(r"^## Try\s*$", text, re.MULTILINE):
        raise Refused("a `try` names each way to try under `## Try`")
    if said_verdict == "grant":
        given = GRANT.findall(text)
        if not given:
            raise Refused("a `grant` names each number it moves on a line `Grant: <key> <value>`")
        for key, value in given:
            if key not in known:
                raise Refused(f"`{key}` is not a number limits.json holds")
            if known[key]["tier"] == "owner":
                raise Refused(f"`{key}` is the owner's to move: answer `owner`, with the keeper's advice")
            if plain(value) is None:
                raise Refused(f"`{value}` is not a plain number, as limits.json writes one: no commas and no units")
            if known[key]["tier"] == "floor" and limits.looser(known[key], plain(value)):
                raise Refused(f"`{key}` is a floor, which the keeper may raise and never lower")
    return issue.post(number, ANSWER, text)


def main(command: str, arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog=f"python -m sitework {command}",
        description="With no option, print the keeper's prompt for the request that waits, to start a fresh agent "
        "with as it is. Post a run's request with --ask, or the keeper's answer with --answer, or print where the "
        "talk stands with --status. A request or an answer the scripts cannot read is refused, and exits 1.",
    )
    parser.add_argument("issue", type=int, help="the issue's number")
    which = parser.add_mutually_exclusive_group()
    which.add_argument("--ask", action="store_true", help="post a run's request, from --file")
    which.add_argument("--answer", action="store_true", help="post the keeper's answer, from --file")
    which.add_argument("--status", action="store_true", help="print where the talk stands, as JSON")
    parser.add_argument("--file", type=Path, metavar="F", help="the file that holds the request or the answer")
    options = parser.parse_args(arguments)
    if (options.ask or options.answer) != (options.file is not None):
        parser.error("--file is given with --ask or --answer, and with neither of the others")
    try:
        said = issue.comments(options.issue, issue.owner())
        if options.status:
            print(json.dumps(status(said), indent=2))
        elif options.ask or options.answer:
            post = ask if options.ask else answer
            print(post(options.issue, options.file.read_text(encoding="utf-8"), said, limits.read()))
        else:
            print(prompt(options.issue, said))
    except Refused as why:
        print(f"refused: {why}")
        return 1
    except shell.Failed as error:
        print(error, file=sys.stderr)
        return 1
    return 0
