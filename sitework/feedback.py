"""`feedback`: file what a run taught as issues, and push nothing into the repository.

The look back says how a run could have cost less and what went wrong in the workflow itself
(docs/workflow-plan.md, section 18). Each thing it says is an issue here, so that the owner and another agent can
mend one and close it by itself. A run files one issue for the run as a whole, which holds its digest, and one for
each fault or saving that can be mended alone. A finding that an open issue already holds is added to that issue
as a comment, so that a fault seen in three runs is one issue and not three.

The issue for the run as a whole is a record: it holds the digest, and nothing to mend. So it is closed as soon
as it is filed, and the open issues that carry the label are the ones with something to do. The owner chose that on
25 November 2026, when three of the fifteen open issues were records of runs. A closed issue keeps its digest and
can be searched and linked as an open one can.

An issue is filed with the label `sitework.rules.FEEDBACK` and with no other. `pickup` takes up only an issue that
carries both `site-idea` and `approved`, so none of these is ever built as a feature.

Nothing here commits or pushes. What a run taught was a folder of notes on main until 24 November 2026. A push to
main is a deploy, so that folder needed an exception in the deploy workflow, and two scripts had to know that its
commits had no deploy of their own. An issue needs neither.
"""

import argparse
import codecs
import io
import sys
from pathlib import Path

from sitework import issue, pickup, rules, shell

FROM = "From the run on #{run}."
"""The last line of a filed issue's body. It names the feature's issue that the run worked on, so that GitHub
links the two and a reader of either finds the other."""

SEEN_AGAIN = "Seen again in the run on #{run}."
"""The first line of the comment that adds a finding to an issue, for the same reason."""

AT_MOST = 1
"""How many new issues a run's look back files, besides the run's own record. From 24 to 29 November 2026 the runs
filed 129 issues, a look back up to four of them, and most became new rules: the workflow's document grew from 283
lines when it was written on 23 November to 913 at its longest, and its scripts from 2,875 lines of Python to 6,430.
So the owner capped what a run files (#298). A finding beyond it is added to an open issue close to it, or left
out."""


def read_text(path: Path) -> str:
    """A file's words, whichever of the encodings a shell on Windows writes with `>` it is in, and with the ends
    of its lines as git keeps them."""
    written = path.read_bytes()
    wide = written.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE))
    return written.decode("utf-16" if wide else "utf-8-sig").replace("\r\n", "\n")


def one_line(title: str) -> str:
    """A new issue's title, without the white space at its ends. `feedback list` prints an issue as one line, its
    number and then its title, and the look back reads those lines to see what is already filed. What follows a
    line break in a title would be read there as an issue of its own, and an empty title tells that reader
    nothing, so both are refused while the command's line is read, before anything is asked of GitHub."""
    lines = title.strip().splitlines()
    if len(lines) != 1:
        raise argparse.ArgumentTypeError("a title is one line with words in it")
    return lines[0]


def filed() -> list[dict]:
    """Every open issue that carries the label, oldest first. An issue takes its number when it is opened, so the
    lowest number is the oldest. GitHub gives 30 issues unless it is asked for more."""
    asked = ("--label", rules.FEEDBACK, "--state", "open", "--limit", "1000", "--json", "number,title")
    return sorted(shell.gh_json("issue", "list", *asked), key=lambda there: there["number"])


def ideas() -> list[dict]:
    """Every open approved idea, oldest first. A finding close to one is added to it as a note, and not filed as an
    issue of its own, so that the agent that works the idea finds it there (25 November 2026)."""
    asked = ("--label", rules.IDEA, "--label", rules.APPROVED, "--state", "open", "--limit", "1000")
    found = shell.gh_json("issue", "list", *asked, "--json", "number,title")
    return sorted(found, key=lambda there: there["number"])


def filed_by(run: int) -> list[dict]:
    """The open issues with the label that this run filed already: each whose body ends with the run's line, and
    that was opened since the run's issue was last picked up, which is when this run began. An earlier run of the
    same issue, before it was stopped and taken up again, filed its own. The run's record is closed as soon as it
    is filed, so it is never among them. GitHub writes each moment as UTC in one form, so they compare as text."""
    picked = issue.of_kind(issue.comments(run, issue.owner()), "picked up")
    began = picked[-1]["created_at"] if picked else ""
    asked = ("--label", rules.FEEDBACK, "--state", "open", "--limit", "1000", "--json", "number,body,createdAt")
    line = FROM.format(run=run)
    return [
        there
        for there in shell.gh_json("issue", "list", *asked)
        if there["body"].rstrip().endswith(line) and there["createdAt"] >= began
    ]


def show(options: argparse.Namespace) -> int:
    """Print what is already filed, and then the open approved ideas, so that the look back adds a finding to an
    issue or an idea it is close to, and files as few issues as it can."""
    found = filed()
    for there in found:
        print(f"#{there['number']} {there['title']}")
    if not found:
        print(f"No open issue carries `{rules.FEEDBACK}`.")
    for there in ideas():
        print(f"#{there['number']} [idea] {there['title']}")
    return 0


def file(options: argparse.Namespace) -> int:
    """Open a new issue with the label, and print its address. Its body is the file's words, then the digest when
    one is given, as `sitework digest` printed it, then the line that names the run. Both files are read before
    GitHub is asked anything, so that a file which cannot be read opens no issue.

    A finding is refused once the run has filed `AT_MOST` of them, and nothing is opened (#298). The run's record
    is never refused: it holds the digest, and filing it is how a run ends."""
    parts = [read_text(options.file).strip()]
    if options.digest:
        parts.append(read_text(options.digest).strip())
    else:
        already = filed_by(options.run)
        if len(already) >= AT_MOST:
            numbers = ", ".join(f"#{there['number']}" for there in already)
            print(
                f"feedback: the run on #{options.run} has filed {numbers} already, and a run files {AT_MOST} new issue "
                "at most (#298), so nothing was filed. Add the finding to an open issue it is close to with "
                "`feedback add`, or leave it out.",
                file=sys.stderr,
            )
            return 1
    body = "\n\n".join([*parts, FROM.format(run=options.run)]) + "\n"
    labelled = ("--title", options.title, "--label", rules.FEEDBACK)
    address = shell.gh("issue", "create", *labelled, "--body-file", "-", stdin=body)
    print(address)
    if options.digest:
        # The issue that holds a digest is the run's record, and is closed once it is filed. Filing it is the
        # last thing a run does, so the run has ended, and the next check of the schedule may start another (#95).
        shell.gh("issue", "close", address.rstrip("/").rpartition("/")[2])
        pickup.ended()
    return 0


def add(options: argparse.Namespace) -> int:
    """Add a finding to an open issue it is close to, as a comment, and print the comment's address: to an issue
    that carries the label, or to an approved idea, which the owner asked for on 25 November 2026 so that a run
    files as few issues as it can. On an idea the comment is the workflow's `note`: agents act under the owner's
    account, and a comment without the workflow's first line would be read by the idea's run as the owner's own
    words. Any other issue is refused, since a number is easily a wrong one."""
    words = read_text(options.file).strip()
    there = issue.read(options.issue)
    marks = issue.labels(there)
    if there["state"] != "OPEN":
        why = "is closed"
    elif rules.FEEDBACK in marks:
        body = f"{SEEN_AGAIN.format(run=options.run)}\n\n{words}\n"
        print(shell.gh("issue", "comment", str(options.issue), "--body-file", "-", stdin=body))
        return 0
    elif {rules.IDEA, rules.APPROVED} <= set(marks):
        # On an idea, the finding is the workflow's note, so that no run reads it as the owner's own words.
        body = f"{rules.first_line(rules.NOTE)}\n\n{FROM.format(run=options.run)}\n\n{words}\n"
        print(shell.gh("issue", "comment", str(options.issue), "--body-file", "-", stdin=body))
        return 0
    else:
        why = f"carries neither `{rules.FEEDBACK}` nor both `{rules.IDEA}` and `{rules.APPROVED}`"
    print(
        f"feedback: #{options.issue} {why}, so nothing was added to it. `feedback list` prints each issue a "
        "finding can be added to, and `feedback file` opens a new one.",
        file=sys.stderr,
    )
    return 1


def main(command: str, arguments: list[str]) -> int:
    prog = f"python -m sitework {command}"
    parser = argparse.ArgumentParser(
        prog=prog,
        description=f"File what a run taught as issues that carry the label `{rules.FEEDBACK}`. Nothing is pushed "
        "into the repository.",
    )
    forms = parser.add_subparsers(dest="form", required=True, metavar="{list,file,add}")
    forms.add_parser(
        "list",
        help="print each open issue that carries the label, then each open approved idea",
        description=f"Print each open issue that carries the label `{rules.FEEDBACK}` as `#<number> <title>`, "
        "oldest first, and then each open approved idea as `#<number> [idea] <title>`, so that a finding close to "
        "one of them is added to it and not filed again.",
    )
    filing = forms.add_parser(
        "file",
        help="open a new issue with the label",
        description=f"Open a new issue that carries the label `{rules.FEEDBACK}`, and print its address. Its body "
        "is the file's words, then the digest when one is given, then a last line that names the run.",
    )
    filing.add_argument("--run", type=int, required=True, metavar="N", help="the number of the feature's issue")
    filing.add_argument("--title", type=one_line, required=True, metavar="T", help="the new issue's title, one line")
    filing.add_argument("--file", type=Path, required=True, metavar="F", help="the file that holds the issue's words")
    filing.add_argument(
        "--digest",
        type=Path,
        metavar="D",
        help="what `sitework digest` printed, for the issue of the run as a whole, which is closed once it is filed",
    )
    adding = forms.add_parser(
        "add",
        help="add a finding to an open feedback issue or approved idea it is close to",
        description="Add a finding to an open issue it is close to, as a comment that names the run, and print the "
        f"comment's address: to an issue that carries the label `{rules.FEEDBACK}`, or to an approved idea, where "
        f"the comment is the workflow's `{rules.NOTE}`. An issue that is closed, or that is neither, is refused and "
        "left as it is.",
    )
    adding.add_argument("issue", type=int, metavar="ISSUE", help="the number of the open issue the finding is in")
    adding.add_argument("--run", type=int, required=True, metavar="N", help="the number of the feature's issue")
    adding.add_argument("--file", type=Path, required=True, metavar="F", help="the file that holds the finding")
    options = parser.parse_args(arguments)
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")  # a title may hold a letter the console's own encoding lacks
    try:
        return {"list": show, "file": file, "add": add}[options.form](options)
    except (OSError, UnicodeError) as error:
        print(f"feedback: a file could not be read, so nothing was asked of GitHub: {error}", file=sys.stderr)
        return 1
    except shell.Failed as error:
        print(f"feedback: {error}", file=sys.stderr)
        return 1
