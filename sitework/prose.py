"""`prose`: name each line of prose a change adds that breaks its paragraph's wrap or writes a size as `12px`.

The review of #34 found a line its change added that ran to 91 characters in a paragraph wrapped at 80, and sizes
written as "768px" where the design note writes "768 px", and the review of #30 had met such a line before it
(#103, #131). Both are found by reading the lines, so a check finds them before a review is asked to.

A line the change added breaks the wrap when it is longer than 80 characters and than every line of its paragraph
that the change did not add. Only the lines the change added are read, so that a file's older lines never fail
a change that did not write them. A paragraph is a run of lines between blank lines, outside a fenced block of
code. A table's row, a heading, and a line that holds a word longer than 80 characters, as a long link or a
path does, are never read for the wrap: none of them can be wrapped to fit. Nor is a line the change only rewrote,
when the line it took the place of was too long already and at least as long: taking one word out of a line that was
90 characters long failed the check for a fault older than the branch (#571).

With no head named, the change is this checkout as it stands, what is not yet committed with it, as `layout` reads
it: a check run before the first commit had read only what was committed, and said all was well of lines that
were not (#362). With a head named, the all-clear says which commit it read.
"""

import argparse
import difflib
import re

from sitework import guard, shell

WIDTH = 80
"""The width this repository's documents are wrapped at. A line the change added is named only when it is longer
than this and than every older line of its paragraph. Its older lines alone are no measure: a paragraph's lines
end where a word does, and on the branch of 28 November 2026 a paragraph wrapped at 80 whose one older line held
76 characters would have had fifteen of its new lines named. A paragraph wrapped wider than this is held to its
own width."""

FENCE = re.compile(r"^\s*(```|~~~)")
"""The line that opens or closes a fenced block of code."""

CODE = re.compile(r"(`+).*?\1")
"""A span of inline code, from its backticks to as many again. CSS written there is code, and keeps `12px`."""

JOINED = re.compile(r"(?<![\w.-])\d+(?:\.\d+)?px\b")
"""A size whose number is joined to its unit, where the design note writes `12 px` (README.md, "The design
note")."""

HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", re.MULTILINE)
"""The head of one part of a diff, which says where the lines it adds begin in the new file and how many there
are."""


UNTRACKED = "?"
"""The letter for a file this checkout holds and git does not yet track, all of whose lines the change added."""


def changed(base: str, head: str | None) -> dict[str, str]:
    """Each path the change touches, with git's letter for how, as `guard.changed` gives them. With no head, the
    change ends at this checkout as it stands, and a file git does not yet track is one it added."""
    if head:
        return guard.changed(base, head)
    printed = shell.git("diff", "--name-status", "--no-renames", "-z", base)
    fields = printed.split("\0")[:-1]
    untracked = shell.git("ls-files", "--others", "--exclude-standard", "-z").split("\0")[:-1]
    return {**dict(zip(fields[1::2], fields[::2], strict=True)), **dict.fromkeys(untracked, UNTRACKED)}


def added_lines(base: str, head: str | None, path: str) -> set[int]:
    """The number of each line, counted from 1, that the change added to the file as the head has it, or as this
    checkout has it when no head is named. A line reworded is one taken and one added, and is read as added."""
    printed = shell.git("diff", "--unified=0", "--no-renames", base, *([head] if head else []), "--", path)
    added = set()
    for start, count in HUNK.findall(printed):
        added.update(range(int(start), int(start) + (1 if count == "" else int(count))))
    return added


def rewritten(base: str, head: str | None, path: str) -> set[int]:
    """The number of each line of the file that took the place of a line which was over the wrap already and no
    shorter. A line no wrap held, as a table's row, was at no fault, and excuses nothing. The two stand in one part
    of the diff and share at least half of their words, so that a new line is not let through because some other
    long line was taken out beside it, and each old line answers for one new one."""
    printed = shell.git("diff", "--unified=0", "--no-renames", base, *([head] if head else []), "--", path)
    found, old, number = set(), [], 0
    for line in printed.splitlines():
        if begun := HUNK.match(line):
            old, number = [], int(begun[1])
        elif line.startswith("-") and len(line[1:].rstrip("\r")) > WIDTH and wraps(line[1:].rstrip("\r")):
            old.append(line[1:].rstrip("\r"))
        elif line.startswith("+") and number:
            new = line[1:].rstrip("\r")
            for was in old:
                alike = difflib.SequenceMatcher(None, was.split(), new.split(), autojunk=False).ratio()
                if len(was) >= len(new) and alike >= 0.5:
                    found.add(number)
                    old.remove(was)
                    break
            number += 1
    return found


def paragraphs(text: str) -> list[list[tuple[int, str]]]:
    """Each paragraph of a Markdown file, as its lines with their numbers. A fenced block's lines, and the fences
    themselves, are in none."""
    found, current, fenced = [], [], False
    for number, line in enumerate(text.splitlines(), start=1):
        if FENCE.match(line):
            fenced = not fenced
        if fenced or FENCE.match(line) or not line.strip():
            if current:
                found.append(current)
            current = []
            continue
        current.append((number, line.rstrip("\r")))
    if current:
        found.append(current)
    return found


def wraps(line: str) -> bool:
    """Whether a line is one that a paragraph's wrap holds: not a table's row, not a heading, and not one that
    holds a word longer than 80 characters, which no wrap could fit. A link or a path alone on its line is one,
    and so is the last of the tests a standard names, which STANDARDS.md writes after an "and" (#131)."""
    words = line.lstrip()
    return not words.startswith(("|", "#")) and all(len(word) <= WIDTH for word in words.split())


def faults(text: str, added: set[int], older: set[int] = frozenset()) -> list[tuple[int, str]]:
    """Each line among `added` that breaks its paragraph's wrap or writes a size without its space, by its number,
    with what is wrong with it. A line among `older` is not read for the wrap (`rewritten`)."""
    found = []
    for paragraph in paragraphs(text):
        held = [(number, line) for number, line in paragraph if wraps(line)]
        width = max([*(len(line) for number, line in held if number not in added), WIDTH])
        for number, line in paragraph:
            if number not in added:
                continue
            if (number, line) in held and len(line) > width and number not in older:
                found.append((number, f"{len(line)} characters, where its paragraph is wrapped at {width}"))
            for size in JOINED.findall(CODE.sub("", line)):
                found.append((number, f"writes {size}, where the design note writes {size[:-2]} px"))
    return found


def main(command: str, arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog=f"python -m sitework {command}",
        description="Name each line of prose a change adds, in a Markdown file, that breaks its paragraph's wrap or "
        "writes a size as 12px. Exit 0 when it names none, and 1 when it names one. Only the lines the change "
        "added are read (#131).",
    )
    parser.add_argument(
        "--base", metavar="REF", help="the commit the change began from (default: where the head left origin/main)"
    )
    parser.add_argument(
        "--head",
        metavar="REF",
        help="the commit the change ends at (default: this checkout as it stands: HEAD, and what is not yet committed)",
    )
    options = parser.parse_args(arguments)
    base = options.base or shell.git("merge-base", "origin/main", options.head or "HEAD")
    named = []
    for path, how in sorted(changed(base, options.head).items()):
        if how != "D" and path.endswith(".md"):
            text = guard.read(options.head, path) if options.head else (shell.ROOT / path).read_text(encoding="utf-8")
            added = (
                set(range(1, len(text.splitlines()) + 1)) if how == UNTRACKED else added_lines(base, options.head, path)
            )
            older = set() if how == UNTRACKED else rewritten(base, options.head, path)
            named += [f"{path}:{number}: {what}" for number, what in faults(text, added, older)]
    read = f"as committed at {options.head}" if options.head else "committed or not"
    print(
        "\n".join(named)
        or f"no line of prose the change adds, {read}, breaks its wrap or writes a size without its space"
    )
    return 1 if named else 0
