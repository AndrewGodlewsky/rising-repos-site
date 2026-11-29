"""`prose`: name each line of prose a change adds that breaks its paragraph's wrap or writes a size as `12px`.

The review of #34 found a line its change added that ran to 91 characters in a paragraph wrapped at 80, and sizes
written as "768px" where the design note writes "768 px", and the review of #30 had met such a line before it
(#103, #131). Both are found by reading the lines, so a check finds them before a review is asked to.

A line the change added breaks the wrap when it is longer than 80 characters and than every line of its paragraph
that the change did not add. Only the lines the change added are read, so that a file's older lines never fail
a change that did not write them. A paragraph is a run of lines between blank lines, outside a fenced block of
code. A table's row, a heading, and a line that holds a word longer than 80 characters, as a long link or a
path does, are never read for the wrap: none of them can be wrapped to fit.
"""

import argparse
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


def added_lines(base: str, head: str, path: str) -> set[int]:
    """The number of each line, counted from 1, that the change added to the file as the head has it. A line
    reworded is one taken and one added, and is read as added."""
    printed = shell.git("diff", "--unified=0", "--no-renames", base, head, "--", path)
    added = set()
    for start, count in HUNK.findall(printed):
        added.update(range(int(start), int(start) + (1 if count == "" else int(count))))
    return added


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


def faults(text: str, added: set[int]) -> list[tuple[int, str]]:
    """Each line among `added` that breaks its paragraph's wrap or writes a size without its space, by its number,
    with what is wrong with it."""
    found = []
    for paragraph in paragraphs(text):
        held = [(number, line) for number, line in paragraph if wraps(line)]
        older = [len(line) for number, line in held if number not in added]
        width = max([*older, WIDTH])
        for number, line in paragraph:
            if number not in added:
                continue
            if (number, line) in held and len(line) > width:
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
    guard.add_change(parser)
    options = parser.parse_args(arguments)
    base = guard.base_of(options)
    named = []
    for path, how in sorted(guard.changed(base, options.head).items()):
        if how != "D" and path.endswith(".md"):
            added = added_lines(base, options.head, path)
            named += [f"{path}:{number}: {what}" for number, what in faults(guard.read(options.head, path), added)]
    print("\n".join(named) or "no line of prose the change adds breaks its wrap or writes a size without its space")
    return 1 if named else 0
