"""`stage` and `digest`: mark in a run's record where each stage begins, and make a digest of the run from it.

Reading a whole run costs about what the run cost, so no agent reads one. An agent's record of its run holds every
call it made and the tokens of every message, so this reads the record of each agent that took part and writes
about a page: where the tokens went, which model and which effort each agent ran at, which tools and files were
used most, how long the whole suite took, which checks failed, and where the run stopped. The look back reads that
page, and opens a record itself only where the page points at waste (docs/workflow-plan.md, section 18).

A run finds its own records with `--this-run`, so that no agent has to know where they are kept: the session's
record, and beside it the record of each fresh agent the session started. A session can hold several runs, one after
another, so with an issue the digest counts that issue's run alone, and says from where to where (#334).

The digest goes into the issue that `sitework feedback` files for the run, which is public. So it names a file by
its path in the repository, counts a file outside it without naming it, and takes nothing else from a record but
the names of its tools, of its models and their efforts, of the tests a check chose, of the step the check stopped
at, and of a fresh agent's own file: no command, no word of an agent's, no folder of the machine the run was made
on, and no name of the session.
"""

import argparse
import io
import json
import os
import posixpath
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple

from sitework import rules, shell
from sitework.issue import REPOSITORY

LOOK_BACK = "look back"
STAGES = ("sort", *rules.STAGES, LOOK_BACK)
"""The stages a run marks, in the order it meets them: each stage an issue can stop at, and the look back, which
comes after the last of them. The sort, which graded the ideas that wait and chose the lead's partners from 25
November 2026, is kept only so that the record of a run made before the owner dropped it on 29 November is still
read by its stages (#296)."""

PICK_UP = "pick up"
"""What the first record holds before its first stage: the choice of the issue, and the claim on it."""

KINDS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
"""The four kinds of token a message is charged for, as the record names them."""

FIGURES_HEADING = (
    "| Issue | Shape and build | Review | Look back | Every stage | Stopped | Hours from approval to close |"
)
FIGURES_RULE = "| --- | ---: | ---: | ---: | ---: | --- | ---: |"
"""The two rows above a feature's own in the table of its figures. They are written out, and not made by `table`,
because a column of words, `Stopped`, stands among the columns of numbers. A mend has no column of its own here:
its tokens are in `Every stage`, and the table of tokens by stage is where they are told apart."""

SESSION_RECORD = "the session"
"""What the digest calls the first record, of the agent that ran the feature. A fresh agent's record is called by
its file's name, but the session's file is named for the session, and the digest is public."""
NAME = re.compile(r"[\w.:@-]+")
"""The name of a model or of an effort as the digest writes one: letters, digits, and the few marks that the
places which serve a model put in its name. Claude Code writes `<synthetic>` as the model of a message of its own,
which no model wrote, and an issue would show that as nothing at all. A value with a `/` or a `\\` could be a
path, and one with a `|` would make a cell of its own in the table."""
UNNAMED = "unnamed"
"""What a message is counted under when its line names no model, or no effort, that can be written."""

SUITE = ("unittest discover -s tests", "sitework check")
"""The two checks that run the whole suite, as `check_names` names them. A run of `unittest discover -s tests`
that chooses a part of it, with `-p` or `-k`, has a longer name, and is not one."""

SITEWORK = r"-m\s+sitework\s+"
"""How every command of the workflow is run. A command is read as a call only in this form, so that a sentence
which names one is not taken for it."""
STAGE_CALL = re.compile(SITEWORK + r"stage\s+[\"']?(" + "|".join(name.replace(" ", r"\s+") for name in STAGES) + r")\b")
SITEWORK_CHECK = re.compile(
    SITEWORK + r"(check|submit|guard|new-tests|criteria|ship|confirm)\b(?![^&|;\n]*\s(?:--help|-h)\b)"
)
"""A call of one of the workflow's checks. One that only asks for its help checks nothing, and was listed as a run of
the whole suite that passed in a second (#413)."""
CLAIM = re.compile(SITEWORK + r"pickup\b(?=[^&|;\n]*\s--claim\b)(?![^&|;\n]*\s(?:--help|-h)\b)")
DIGEST = re.compile(SITEWORK + r"digest\b")
FILED = re.compile(SITEWORK + r"feedback\s+file\b(?=[^&|;\n]*\s--digest\b)[^&|;\n]*\s--run[\s=]+(\d+)\b")
"""The call that files a run's own record, by the issue of the run."""
BRANCH = re.compile(SITEWORK + r"branch\s+(\d+)\b")
"""With the claim, the two calls that say which issue a run is on: the claim by what it printed, and the branch that is
made after it."""
TOOK = re.compile(r'"issue":\s*(\d+)')
"""How a claim's answer names the issue it took. One that took none gives only its `why`."""
STOP = re.compile(SITEWORK + r"stop\b([^&|;\n]*)")
STEP = re.compile(r"^([A-Za-z' ]+): failed after [\d.]+ s\s*$", re.MULTILINE)
"""The line `sitework check` prints for the step it stopped at. A step's name is plain words, so a line that
holds anything else, such as a path, is not read as one."""
UNITTEST = re.compile(r"-m\s+unittest\b((?:[^&|;\n]|&\d)*)")
RUFF = re.compile(r"\bruff\s+(check|format)\b")
WRITTEN = re.compile(r"<<-?\s*([\"']?)(\w+)\1[^\n]*\n.*?^\s*\2\s*$", re.DOTALL | re.MULTILINE)
"""A file's text given to a command in the shell, from the word that opens it to the same word on a line of its
own. It is what a command writes, and not what it runs."""
AFTER_CHECK = re.compile(
    r"(?:-m\s+(?:unittest|sitework\s+(?:check|submit|guard|new-tests|criteria|ship|confirm))|\bruff\s+(?:check|format))"
    r"\b(.*)",
    re.DOTALL,
)
"""What a command holds after the first check it names, of all that `check_names` knows. It knew the runs of tests
alone, so a `confirm` whose exit the command wrote to a file read as passed, whatever it found (#413)."""
ENDS = {
    "unittest": (r"^OK(?: \([^)\n]*\))?\s*\Z", r"^FAILED \([^)\n]*\)\s*$"),
    "sitework check": (None, STEP.pattern),
    "sitework confirm": (r'^  "failed": \[\]\s*$', r'^  "failed": \[\s*$'),
    "sitework ship": (r"^[0-9a-f]{40}\s*\Z", r"^Nothing was merged\.$"),
    "sitework criteria": (None, r"(?:^|: )not proven: "),
    "sitework new-tests": (
        None,
        r"^(?:passes before, (?:so it|and no commit)|in no row of the plan)|proves nothing: |^fails before, though",
    ),
    "ruff check": (r"^All checks passed!\s*$", r"^Found \d+ errors?"),
    "ruff format": (r"^\d+ files? already formatted\s*\Z", r"would be reformatted"),
}
"""What the output of each check holds when it passed, and when it failed, by how `check_names` begins its name. A
check that a pipe follows ends as the pipe does, so its end is read from what came through. `criteria` and
`new-tests` say of each criterion and test how it is, and a pipe may have cut off the one that failed, so nothing
they print shows that they passed, and neither does anything of `guard`. What shows that `sitework check` passed
depends on how it was called, and `check_passed` reads it (#413)."""
CHECK_RUN = re.compile(SITEWORK + r"(check|submit)\b([^&|;\n]*)")
"""A run of the check, by itself or as `submit` runs it, with what it was given."""
STEP_PASSED = re.compile(r"^([A-Za-z' ,]+): passed in [\d.]+ s$", re.MULTILINE)
"""The line `sitework check` prints for a step that passed."""
SUBMITTED = re.compile(r"^the pull request: passed: [^\n]*\n\d+\s*\Z", re.MULTILINE)
"""How what `submit` prints ends when all of it passed: the pull request, and its number."""
GOES_ON = re.compile(r"[;\n]\s*\S|\|\||(?<![&|<>])&(?![&>])")
"""How a command goes on past its check so that it ends as a later part does and not as the check did: a `;`, a
line's end, an `||`, or an `&` that leaves it running. An `&&` is none of these, since it stops at a check that
failed."""
CONTINUED = re.compile(r"^([^#\n]*)(?<!\\)((?:\\\\)*)\\\r?\n", re.MULTILINE)
"""A line that a backslash carries on to the next. One that holds a `#` is left as it is: in a comment a backslash
carries nothing on, and what stands on the next line is a command."""
MOVES = re.compile(
    r"(?:^|[;&|\n]|\bdo\b|\bthen\b)[ \t]*(?:(?:export[ \t]+)?(?P<name>\w+)=|cd[ \t]+)"
    r"(?P<value>\"[^\"\n]*\"|'[^'\n]*'|[^\s;&|()]*)"
)
"""A `cd` of a shell command, with where it goes, or a name it gives a value, which a later `cd` may be written with.
One inside brackets is not read, since it moves nothing outside them."""
GIVEN = re.compile(r"\$(?:\{(\w+)\}|(\w+))")
"""A name in a command that stands for its value."""
DRIVE = re.compile(r"/([a-zA-Z])(?=/|$)")
"""How Git Bash writes a drive of Windows at the start of a path."""
REDIRECT = re.compile(r"\d*>>?\s*(?:&\d|\S+)|<\s*\S+")
QUIET = {"-v", "--verbose", "-q", "--quiet", "-f", "--failfast", "-b", "--buffer", "-c", "--catch"}
"""The options of unittest that change what it prints or when it gives up, and not which tests it runs."""
CHOOSES = {"-s", "--start-directory", "-p", "--pattern", "-k", "-t", "--top-level-directory"}
"""The options of unittest that choose its tests, each followed by its value."""
NAMEABLE = re.compile(r"[\w.*?\[\]-]+")
"""A value that can be written in the digest: the name of a test or a pattern for one, with no part of a path."""
STARTED = re.compile(r"Command running in background with ID: ([\w-]+)")
"""What the result of a command left to run in the background says. A fresh agent's record keeps these words alone,
without the `toolUseResult` that the run's own record names the command in (#413)."""
ENDED = re.compile(r"<task-id>([^<]+)</task-id>")
STATUS = re.compile(r"<status>([^<]+)</status>")
STARTED_BY = re.compile(r"<tool-use-id>([^<]+)</tool-use-id>")
"""The call that a notice of an end is about: what started the command or the agent."""
STARTS_AGENT = ("Agent", "Task")
"""The names of the tool that starts a fresh agent."""
LEFT_TO_RUN = re.compile(r"Async agent launched|Command running in background")
"""How the result begins of a call whose work goes on after it."""

CONFIG, SESSION = "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_SESSION_ID"
"""The two variables Claude Code gives a session: the folder it keeps its records in, and the session's name."""

RECORDS_ENV = "SITEWORK_RECORDS"
"""Optional os.pathsep-separated list of transcript paths, letting non-Claude harnesses use `--this-run` (#255)."""

TIMELINE = '.[] | select(.event == "labeled" or .event == "closed") | [.event, .label.name // "", .created_at] | @tsv'
"""What is kept of an issue's timeline: each label put on it and each close, as a line of three fields."""


@dataclass
class Call:
    """One tool call of a run, and what the record holds of its result."""

    stage: str
    tool: str
    given: dict
    at: datetime
    failed: bool | None = None
    """None while the record holds no result for the call."""
    ended: datetime | None = None
    left: bool = False
    """Whether the command was left to run in the background, so that the record holds nothing of what it printed."""
    said_passed: bool = False
    """Whether what the command printed says that each check it runs passed."""
    background: str = ""
    """What the record calls a command that was left to run in the background. Its result line comes at once and
    says only that it started, so its end is the notice that names it."""
    step: str = ""
    """The step a failed run of `sitework check` stopped at, when the record holds what the run printed."""
    size: int = 0
    """How many characters the call's result held, which every message after it read again."""
    record: int = 0
    """Which record made the call: 0 for the run's own, which waits on the run's behalf."""

    @property
    def command(self) -> str:
        return shell_command(self.given)

    @property
    def untold(self) -> bool:
        """Whether the record holds that the command ended and not how its check did. A maker's
        `sitework check > file; echo "exit $?" >> file` ends well whatever the check found, and so does a check in
        the background that is piped into `tail`. A pipe in the foreground is passed over, since the record holds
        what it printed, where the step a check stopped at is read (#56, #413), and how any check ended, unless
        the pipe let through nothing that says so (`ENDS`)."""
        after = AFTER_CHECK.search(CONTINUED.sub(r"\1\2 ", self.command))
        if self.failed is not False or not after:
            return False
        return bool(GOES_ON.search(after[1])) or ("|" in after[1] and not self.said_passed)


@dataclass
class Run:
    """What the records of one run hold, gathered once for every part of the digest."""

    records: int = 0
    tokens: dict[str, list[int]] = field(default_factory=dict)
    """Each stage's tokens in the four kinds, in the order the run first met the stages."""
    said: dict[str, int] = field(default_factory=dict)
    """How many messages each stage took."""
    messages: int = 0
    calls: list[Call] = field(default_factory=list)
    roots: list[str] = field(default_factory=list)
    """Each folder that is the repository: this checkout, and the folder each record's agent was started in."""
    times: list[datetime] = field(default_factory=list)
    agents: list[tuple[str, str, int]] = field(default_factory=list)
    """Each fresh agent: its record's name, the stage it began in, and its tokens of every kind together."""
    ran_at: list[tuple[str, str, str, int]] = field(default_factory=list)
    """Each pair of a model and an effort that a record's messages ran at: what the digest calls the record, the
    model, the effort, and how many messages. A record that changed either part way has a pair for each, in the
    order it met them."""
    span: str = ""
    """What part of the records was counted, as a sentence of the digest."""
    told: bool = True
    """Whether the records show where the issue's run begins and ends. When they do not, everything is counted, and
    the digest gives no figure as the run's own."""
    minutes: dict[str, list[float]] = field(default_factory=dict)
    """Each stage's clock time in the run's own record, from its mark to the next, and the part of it spent in
    calls of the run's own that took longer than `WAITED`, in minutes (#294)."""


NOT_TOLD = (
    "**Where the run on #{issue} begins and ends could not be told from the record.** This counts all the session did, "
    "which can hold other runs, so the figures at the end give no tokens and no stop."
)

WAITED = 60
"""The seconds a call of the run's own takes before its time is counted as a wait: a pull request's job, a check
run in the background, or a deploy being followed."""


class NoRecord(Exception):
    """The run's own record cannot be found. The message says which of the two leads to it is missing, and names
    no folder."""


def when(text: str) -> datetime:
    return datetime.fromisoformat(text).astimezone(UTC)


def plain(path: str) -> str:
    return path.replace("\\", "/").rstrip("/")


def name_of(value) -> str:
    """What a record gives as a model or as an effort, when it is a name the digest can write, and `UNNAMED` when
    it is not one or is not there."""
    return value if isinstance(value, str) and NAME.fullmatch(value) else UNNAMED


def tool_calls(line: dict) -> list[dict]:
    """The tool calls in one line of an agent's message."""
    content = line["message"].get("content")
    blocks = content if isinstance(content, list) else []
    return [block for block in blocks if isinstance(block, dict) and block.get("type") == "tool_use"]


def shell_command(given: dict) -> str:
    """The shell command a tool call was given, without the text of any file it writes, or nothing for a call of
    a tool that runs no command."""
    command = given.get("command")
    return WRITTEN.sub("", command) if isinstance(command, str) else ""


def stage_begun(block: dict) -> str | None:
    """The stage a tool call begins, when it is `sitework stage <name>`."""
    called = STAGE_CALL.search(shell_command(block.get("input", {})))
    return " ".join(called[1].split()) if called else None


def first_stage(lines: list[dict]) -> str | None:
    for line in lines:
        if line.get("type") == "assistant":
            for block in tool_calls(line):
                if begun := stage_begun(block):
                    return begun
    return None


def started(record: Path) -> str:
    """When a record's first line was written, as the record writes a time."""
    with record.open(encoding="utf-8") as lines:
        return next((json.loads(line).get("timestamp", "") for line in lines if line.strip()), "")


def this_run() -> list[Path]:
    """The records of the run this is called from: its session's, and then the record of each fresh agent the
    session started, oldest first, so that an agent is read after the one that started it.

    When `SITEWORK_RECORDS` is set, those paths are used directly so harnesses other than Claude Code can run
    `--this-run` (#255). Otherwise Claude Code's `CLAUDE_CONFIG_DIR` and `CLAUDE_CODE_SESSION_ID` are read: that
    folder's name under `projects` is Claude Code's to choose, so it is found by the record it holds, and is never
    worked out from the folder the agent works in."""
    if explicit := os.environ.get(RECORDS_ENV):
        found = [Path(part) for part in explicit.split(os.pathsep) if part.strip()]
        if not found or not all(path.is_file() for path in found):
            raise NoRecord(f"{RECORDS_ENV} names a record that does not exist")
        return found
    unset = [name for name in (CONFIG, SESSION) if not os.environ.get(name)]
    if unset:
        raise NoRecord(f"{' and '.join(unset)} {'is' if len(unset) == 1 else 'are'} not set, so this run has no record")
    session = sorted(Path(os.environ[CONFIG], "projects").glob(f"*/{os.environ[SESSION]}.jsonl"))
    if not session:
        raise NoRecord(f"no folder under `projects` in {CONFIG} holds the record of the session {SESSION} names")
    agents = session[0].with_suffix("").glob("subagents/agent-*.jsonl")
    return [session[0], *sorted(agents, key=lambda record: (started(record), record.name))]


def started_by(record: Path) -> str | None:
    """The call that started a fresh agent. Claude Code keeps a file beside an agent's record that names that call.
    Nothing else is read from the file, since what it says of the agent's task is the words of the agent that started
    it, and the digest is public. None for a record with no such file."""
    beside = record.with_suffix(".meta.json")
    return json.loads(beside.read_text(encoding="utf-8")).get("toolUseId") if beside.is_file() else None


def calls_in(lines: list[dict]) -> set[str]:
    """The name of each tool call these lines of a record make."""
    return {block["id"] for line in lines if line.get("type") == "assistant" for block in tool_calls(line)}


def stage_of_start(record: Path, calls: dict[str, Call]) -> str | None:
    """The stage a fresh agent was started in: the stage of the call that started it. None for one started by a call
    that no record read so far holds."""
    start = calls.get(started_by(record))
    return start.stage if start else None


def ended_notice(line: dict) -> str:
    """The text of the notice that a command left in the background ended, or "" when the line is not one. The
    run's own record keeps it as a line put on the queue. A fresh agent's record, such as the maker's, keeps it
    as a line attached before the agent's next message, which is why a suite the maker ran in the background
    read "no result" (#413)."""
    if line.get("type") == "queue-operation" and line.get("operation") == "enqueue":
        notice = line.get("content")
    elif line.get("type") == "attachment" and isinstance(line.get("attachment"), dict):
        notice = line["attachment"].get("prompt") if line["attachment"].get("type") == "queued_command" else ""
    else:
        notice = ""
    return notice if isinstance(notice, str) else ""


class Part(NamedTuple):
    """The part of the session's record that one issue's run took."""

    first: int
    last: int
    """The run's first line, and the line after its last."""
    words: str
    """From where to where it is, as the digest says it."""
    alone: bool
    """Whether the record holds no other run, of this issue or of another."""


def points(lines: list[dict]) -> list[tuple[int, int | None, bool]]:
    """Each place in a session's record where one run ends or another begins: the line, the issue taken up there, and
    whether the record says which. A run claims once, so whatever a claim answered, the run before it is over: on 18
    December 2026 a session claimed again only after hours of mending the site. A claim whose answer went to a file is
    told by the branch that is made next. One that was refused, or that failed, took nothing."""
    answers = {
        block.get("tool_use_id"): (printed(block), bool(block.get("is_error")))
        for line in lines
        if line.get("type") == "user" and isinstance(line["message"].get("content"), list)
        for block in line["message"]["content"]
        if isinstance(block, dict) and block.get("type") == "tool_result"
    }
    found: list[tuple[int, int | None, bool]] = []
    for at, line in enumerate(lines):
        for block in tool_calls(line) if line.get("type") == "assistant" else ():
            command = CONTINUED.sub(r"\1\2 ", shell_command(block.get("input", {})))
            if CLAIM.search(command):
                answer, failed = answers.get(block["id"], ("", False))
                took = {int(number) for number in TOOK.findall(answer)}
                refused = not took and '"why"' in answer
                found.append((at, *took, True) if len(took) == 1 else (at, None, refused or failed))
                if refused:
                    continue  # the branch that the same command names was never made
            for number in map(int, BRANCH.findall(command)):
                if found and not found[-1][2]:
                    found[-1] = (found[-1][0], number, True)
                elif not found or found[-1][1] != number:
                    found.append((at, number, True))
    return found


def looked_back(lines: list[dict], first: int, last: int, issue: int) -> int | None:
    """The line in which the run's look back ended, or None when these lines do not show it. The look back is the
    last stage of a run, and what it files is a run's last act: the run's own record. A fresh agent files it, so the
    look back ends as the agent does, or as the `sitework feedback` ends that files the record from the session. A run
    that marks another stage after that is carried on, as one whose stop was answered can be, and it ends with a later
    look back."""
    waited: set[str] = set()
    looks, end = False, None
    for at in range(first, last):
        line = lines[at]
        if line.get("type") == "assistant":
            for block in tool_calls(line):
                command = CONTINUED.sub(r"\1\2 ", shell_command(block.get("input", {})))
                if begun := stage_begun(block):
                    looks = begun == LOOK_BACK
                    end = end if looks else None
                filed = (own := FILED.search(command)) and int(own[1]) == issue
                if filed or (looks and block["name"] in STARTS_AGENT):
                    waited.add(block["id"])
        elif notice := ended_notice(line):
            call, status = STARTED_BY.search(notice), STATUS.search(notice)
            if call and call[1] in waited and status and status[1] == "completed":
                end = end or at
        elif line.get("type") == "user" and isinstance(line["message"].get("content"), list):
            for block in line["message"]["content"]:
                if isinstance(block, dict) and block.get("tool_use_id") in waited and not block.get("is_error"):
                    # The result of an agent left to run says only that it started. Its end is a notice.
                    if not LEFT_TO_RUN.match(printed(block)):
                        end = end or at
    return end


def part_of(lines: list[dict], issue: int) -> Part | None:
    """Where the newest run on the issue is in a session's record, or None when the record does not say where it
    begins. Without a claim or a branch of any issue, the run is the only one, and begins at its first stage.

    It ends with its look back, or at the next pick up when that comes first. A digest made at the look back is made
    before either, and is the last thing its session called. In any other record the end is not known, and what the
    session did after the run may be in it: counted so, the run on #477 came to 315 million tokens, and it took 104
    (#334)."""

    def whole(at: int) -> int:
        """The first line of the message that the line is a part of, so that no message is counted in two runs."""
        same = lines[at]["message"].get("id")
        return next(
            place
            for place, line in enumerate(lines)
            if line.get("type") == "assistant" and line["message"].get("id") == same
        )

    def time(at: int) -> str:
        return f"{when(lines[at]['timestamp']):%Y-%m-%d %H:%M} UTC"

    found = points(lines)
    own = [place for place, (_, number, _) in enumerate(found) if number == issue]
    if found:
        if not own or not all(told for _, _, told in found[own[-1] :]):
            return None
        first, after = found[own[-1]][0], found[own[-1] + 1 :]
        last = whole(after[0][0]) if after else len(lines)
        begins = f"from where #{issue} was taken up, at {time(first)},"
    else:
        stages = (at for at, line in enumerate(lines) if line.get("type") == "assistant" and first_stage([line]))
        first = next(stages, None)
        if first is None:
            return None
        after, last, begins = [], len(lines), f"from its first stage, at {time(first)},"
    if (end := looked_back(lines, first, last, issue)) is not None:
        last, ends = end + 1, f"to the end of its look back, at {time(end)}."
    elif after:
        ends = f"to the next pick up, at {time(after[0][0])}."
    else:
        called = [block for line in lines if line.get("type") == "assistant" for block in tool_calls(line)]
        if DIGEST.search(shell_command(called[-1].get("input", {}))):
            ends = "to the digest made at its end."
        else:
            ends = (
                "to the end of the record. **The record does not show where the run ended**, so what the session did "
                "after it may be counted too."
            )
    if len(own) > 1:
        ends += f" #{issue} was taken up {len(own)} times in this record, and this counts the last alone."
    alone = len(own) < 2 and all(number in (issue, None) for _, number, _ in found)
    return Part(whole(first), last, f"{begins} {ends}", alone)


def read_run(records: list[Path], issue: int | None = None) -> Run:
    """Read each record once. The first is the record of the agent that ran the feature. Each one after it is a
    fresh agent's. What it did before its first stage call belongs to that stage. When it made no such call, it
    belongs to the stage the agent was started in, so that the reviewer's tokens are the review's, or, when
    nothing says which call started it, to a stage named by its file.

    With an issue, only its own run is read: its part of the first record, and the fresh agents that part started, or
    that those started. A session that worked eleven ideas filed up to 436 million tokens for the last of them, which
    held the ten before it (#334). When the first record does not say where the run is, everything is read, and the
    digest says that (`Run.told`)."""
    run = Run(records=len(records), roots=[plain(str(shell.ROOT))])
    counted: dict[str, tuple[str, list[int], int, str, str]] = {}
    calls: dict[str, Call] = {}
    began = {}
    marks: list[tuple[str, datetime]] = []
    last_line = None
    """Where the run's own record moved from one stage to another, and its last line, for the minutes."""
    part, others, unplaced = None, set(), 0
    read: list[Path] = []
    for record in records:
        with record.open(encoding="utf-8") as text:
            lines = [json.loads(line) for line in text if line.strip()]
        if not read and issue is not None:
            part = part_of(lines, issue)
            run.told = part is not None
        if part and not read:
            others = calls_in(lines[: part.first] + lines[part.last :])
            lines = lines[part.first : part.last]
            during = [when(line["timestamp"]) for line in lines if isinstance(line.get("timestamp"), str)]
        elif part and (starter := started_by(record)) not in calls:
            if starter in others:
                others |= calls_in(lines)
                continue
            # Nothing says who started this one. It is the run's only when the record holds no other run and it
            # began while this one was at work.
            if not (part.alone and (began_at := started(record)) and min(during) <= when(began_at) <= max(during)):
                unplaced += 1
                continue
        number = len(read)
        read.append(record)
        stage = PICK_UP if number == 0 else first_stage(lines) or stage_of_start(record, calls) or record.stem
        began[number] = stage
        started_in = next((line["cwd"] for line in lines if isinstance(line.get("cwd"), str)), None)
        if started_in and plain(started_in) not in run.roots:
            run.roots.append(plain(started_in))
        for line in lines:
            kind = line.get("type")
            if number == 0 and isinstance(line.get("timestamp"), str):
                last_line = when(line["timestamp"])
            if kind == "assistant":
                at = when(line["timestamp"])
                run.times.append(at)
                for block in tool_calls(line):
                    stage = stage_begun(block) or stage
                    calls[block["id"]] = Call(stage, block["name"], block.get("input", {}), at, record=number)
                if number == 0 and (not marks or marks[-1][0] != stage):
                    marks.append((stage, at))
                # One message is written as several lines, each with the whole message's tokens, so it is
                # counted once, and in the stage its last line was in: the line with a stage call may not be
                # its first. Each of its lines names the model that wrote it and the effort it ran at.
                message = line["message"]
                tokens = [message["usage"].get(kind_, 0) for kind_ in KINDS]
                model, effort = name_of(message.get("model")), name_of(line.get("effort"))
                counted[message["id"]] = (stage, tokens, number, model, effort)
            elif kind == "user" and isinstance(line["message"].get("content"), list):
                kept = line.get("toolUseResult")
                for block in line["message"]["content"]:
                    call = calls.get(block.get("tool_use_id")) if block.get("type") == "tool_result" else None
                    if call:
                        call.ended = when(line["timestamp"])
                        call.size = len(printed(block))
                        begun = STARTED.match(printed(block))
                        call.background = kept.get("backgroundTaskId", "") if isinstance(kept, dict) else ""
                        call.background = call.background or (begun[1] if begun else "")
                        call.left = bool(call.background)
                        stopped = STEP.search(printed(block)) if SUITE[1] in check_names(call.command) else None
                        call.step = stopped[1] if stopped else ""
                        # A command that ends in a pipe exits as the pipe's last command does. A check
                        # run as `... sitework check | tail -30` exits 0 when it failed, so a check that
                        # printed the step it stopped at failed, whatever its call exited with (#56). So did
                        # any check whose output says so, as `unittest discover ... | tail -30` shows it.
                        ends = [ends_as(name, printed(block), call.command) for name in check_names(call.command)]
                        call.said_passed = bool(ends) and not call.left and all(end is False for end in ends)
                        call.failed = bool(block.get("is_error")) or bool(stopped) or True in ends
            elif notice := ended_notice(line):
                named, status = ENDED.search(notice), STATUS.search(notice)
                for call in calls.values():
                    if named and status and call.background == named[1]:
                        call.background, call.ended = "", when(line["timestamp"])
                        call.failed = status[1] != "completed"
    records, run.records = read, len(read)
    if issue is not None:
        run.span = f"It counts the run on #{issue} alone, {part.words}" if part else NOT_TOLD.format(issue=issue)
    if unplaced:
        run.span += f" Fresh agents left out, since nothing says which run started them: {unplaced}."
    used = Counter()
    pairs = Counter()
    for stage, tokens, number, model, effort in counted.values():
        total = run.tokens.setdefault(stage, [0, 0, 0, 0])
        run.tokens[stage] = [had + more for had, more in zip(total, tokens, strict=True)]
        run.said[stage] = run.said.get(stage, 0) + 1
        used[number] += sum(tokens)
        pairs[number, model, effort] += 1
    run.agents = [(record.stem, began[number], used[number]) for number, record in enumerate(records) if number]
    # The pairs are in the order the messages were first met. The sort puts them in the order of the records and
    # moves nothing within a record, so that a record's pairs stay in the order it met them.
    run.ran_at = [
        (records[number].stem if number else SESSION_RECORD, model, effort, messages)
        for (number, model, effort), messages in sorted(pairs.items(), key=lambda pair: pair[0][0])
    ]
    run.messages = len(counted)
    run.calls = list(calls.values())
    if marks:
        for (stage, began_at), (_, next_at) in zip(marks, [*marks[1:], ("", last_line)], strict=True):
            spent = run.minutes.setdefault(stage, [0.0, 0.0])
            spent[0] += (next_at - began_at).total_seconds() / 60
        for call in run.calls:
            seconds = (call.ended - call.at).total_seconds() if call.ended and not call.background else 0
            if call.record == 0 and seconds > WAITED and call.stage in run.minutes:
                run.minutes[call.stage][1] += seconds / 60
    return run


def printed(block: dict) -> str:
    """What a command printed, from a result the record keeps as text or as a list of parts."""
    content = block.get("content")
    if isinstance(content, list):
        return "\n".join(part.get("text", "") for part in content if isinstance(part, dict))
    return content if isinstance(content, str) else ""


def in_repository(path: str, roots: list[str]) -> str | None:
    """`path` as the repository names it, or None for a file outside the repository. A drive's letter is written
    in either case, so the folders are compared without regard to it."""
    path = plain(path)
    for root in roots:
        if path.casefold().startswith(root.casefold() + "/"):
            name = path[len(root) + 1 :]
            return None if ".." in name.split("/") else name
    return None


def lines_of(name: str) -> str:
    """How many lines the file has in this checkout, or a dash when the checkout holds no such file."""
    path = shell.ROOT / name
    return f"{len(path.read_bytes().splitlines()):,}" if path.is_file() else "-"


def check_names(command: str) -> list[str]:
    """Each check a shell command runs. A check is named by the words that choose its tests and by nothing else
    of the command: a run of unittest by `discover`, the options in `CHOOSES` with their values, and the tests it
    names, up to the first word that is none of those. So the name holds no folder, and no words of the agent's."""
    # `submit` runs the check first and prints its lines, so it is read as one (#301).
    names = [f"sitework {'check' if name == 'submit' else name}" for name in SITEWORK_CHECK.findall(command)]
    for arguments in UNITTEST.findall(command):
        words = [word.strip("\"'") for word in REDIRECT.sub(" ", arguments).split()]
        name, value_of = ["unittest"], None
        for word in words:
            if value_of:
                name += [word] if NAMEABLE.fullmatch(word) else []
                value_of = None
            elif word in CHOOSES:
                name.append(word)
                value_of = word
            elif word == "discover" or re.fullmatch(r"tests?[\w.]*", word):
                name.append(word)
            elif word not in QUIET:
                break
        names.append(" ".join(name))
    names += [f"ruff {name}" for name in RUFF.findall(command)]
    return list(dict.fromkeys(names))


def check_passed(command: str, output: str) -> bool:
    """Whether the output shows that the `sitework check` the command runs went through its last step. A pipe into
    `head` lets through the first steps alone, so a step that passed shows it only when it is the last there is. The
    suite's two kinds of tests run side by side and end in either order, so it takes both of them (#413)."""
    from sitework import check

    lines = output.strip().splitlines()
    last = STEP_PASSED.fullmatch(lines[-1]) if lines else None
    runs = CHECK_RUN.findall(CONTINUED.sub(r"\1\2 ", command))
    for kind, given in runs:
        if kind == "submit":
            shown = bool(SUBMITTED.search(output))
        elif "--suite" in given:
            tests = {name for name, _ in check.steps(None, True, []) if name in check.TESTS}
            shown = bool(last) and tests <= set(STEP_PASSED.findall(output))
        else:
            number = 0 if "--issue" in given else None
            shown = bool(last) and last[1] == check.steps(number, False, [])[-1][0]
        if not shown:
            return False
    return bool(runs)


def ends_as(name: str, output: str, command: str) -> bool | None:
    """Whether the check of this name failed, by what the command printed, or None when the output does not say."""
    passed, failed = next((words for start, words in ENDS.items() if name.startswith(start)), (None, None))
    if failed and re.search(failed, output, re.MULTILINE):
        return True
    if name == SUITE[1]:
        return False if check_passed(command, output) else None
    return False if passed and re.search(passed, output, re.MULTILINE) else None


def folder_at(command: str, end: int) -> str | None:
    """The folder a shell command is in at its character `end`, or None when it is not known: before the first `cd`,
    after one to a relative path from there, and after one whose value the command does not hold."""
    given: dict[str, str | None] = {}
    folder = None
    for move in MOVES.finditer(command, 0, end):
        value = move["value"]
        if value.startswith("'"):
            value = value.strip("'")
        else:
            value = value.strip('"')
            names = [braced or bare for braced, bare in GIVEN.findall(value)]
            if any(given.get(name) is None for name in names):
                value = ""
            value = GIVEN.sub(lambda name: given[name[1] or name[2]], value) if value else ""
        path = DRIVE.sub(r"\1:", plain(value), count=1) if value.startswith("/") else plain(value)
        if "$" in path or "`" in path:
            path = ""
        if move["name"]:
            given[move["name"]] = path or None
        elif re.match(r"(?:[a-zA-Z]:)?/", path):
            folder = posixpath.normpath(path)
        elif folder and path and path[0] not in "~-":
            folder = posixpath.normpath(f"{folder}/{path}")
        else:
            folder = None
    return folder


def in_a_copy(command: str, roots: list[str]) -> bool:
    """Whether each check the command runs is run in a folder outside every checkout: a copy of the files, which has no
    `.git` in it or above it as a checkout has. A folder that cannot be told is taken for a checkout, so that no
    failure is left out for want of knowing."""
    command = CONTINUED.sub(r"\1\2 ", command)
    starts = [check.start() for pattern in (SITEWORK_CHECK, UNITTEST, RUFF) for check in pattern.finditer(command)]
    folders = {folder_at(command, start) for start in starts}
    return bool(folders) and all(
        folder
        and in_repository(f"{folder}/a file", roots) is None
        and not any((above / ".git").exists() for above in (Path(folder), *Path(folder).parents))
        for folder in folders
    )


def failed_checks(calls: list[Call], roots: list[str]) -> list[str]:
    """A line for each time a check began to fail: how many tries it took to pass, or that it did not, and each
    step that `sitework check` stopped at on the way. A reviewer takes a feature's fix away in a copy of the files, to
    see its test fail, so what a review ran in a copy says nothing of the feature, whichever way it ended (#785)."""
    failing: dict[str, dict] = {}
    found = []
    for call in calls:
        name = " and ".join(check_names(call.command))
        if not name or call.failed is None or call.background or call.untold:
            continue
        if call.stage == "review" and in_a_copy(call.command, roots):
            continue
        if call.failed and name not in failing:
            failing[name] = {"name": name, "stage": call.stage, "failed": 0, "passed": False, "steps": []}
            found.append(failing[name])
        if call.failed:
            failing[name]["failed"] += 1
            if call.step and call.step not in failing[name]["steps"]:
                failing[name]["steps"].append(call.step)
        elif name in failing:
            failing.pop(name)["passed"] = True
    lines = []
    for check in found:
        at = "at " + ", then at ".join(check["steps"]) if check["steps"] else ""
        if check["passed"]:
            outcome = f"{'failed ' + at + ', and ' if at else ''}passed on try {check['failed'] + 1}"
        else:
            times = "1 time" if check["failed"] == 1 else f"{check['failed']} times"
            outcome = f"failed {times}{', ' + at if at else ''}, and did not pass in the record"
        lines.append(f"- `{check['name']}`, in {check['stage']}: {outcome}.")
    return lines


def took(call: Call) -> list[str]:
    """How long one run of the whole suite took, and how it ended, as far as the record shows."""
    if call.failed is None or call.background:
        return [call.stage, "-", "no result"]
    seconds = round((call.ended - call.at).total_seconds())
    result = "passed" if not call.failed else f"failed at {call.step}" if call.step else "failed"
    result = "ended, and the record does not say how" if call.untold else result
    return [call.stage, f"{seconds // 60}m {seconds % 60:02}s", result]


def hours_to_close(issue: int) -> float | None:
    """The hours from the idea's approval to the close of its issue, asked of GitHub. The approval is the last
    time the label was put on before the close, so that an idea approved twice is timed from the approval that
    led to this run. None for an issue that was never approved, or is still open."""
    timeline = shell.gh("api", "--paginate", f"{REPOSITORY}/issues/{issue}/timeline", "--jq", TIMELINE)
    events = [line.split("\t") for line in timeline.splitlines() if line.strip()]
    closes = [when(at) for event, _, at in events if event == "closed"]
    if not closes:
        return None
    approvals = [
        when(at)
        for event, label, at in events
        if (event, label) == ("labeled", rules.APPROVED) and when(at) <= max(closes)
    ]
    return (max(closes) - max(approvals)).total_seconds() / 3600 if approvals else None


def table(heading: list[str], rows: list[list[str]], numbers_from: int = 1) -> list[str]:
    """A Markdown table whose columns from `numbers_from` on are numbers, set to the right."""
    rule = ["---" if number < numbers_from else "---:" for number in range(len(heading))]
    return ["| " + " | ".join(row) + " |" for row in (heading, rule, *rows)]


def read_by(counts: list[int]) -> int:
    """The tokens a stage's messages read between them: every kind but the output, in the order of KINDS.
    Each message reads the whole context again, so this over the count of messages is the size of the
    context, which the look back on #27 had to take from the records (#56)."""
    return counts[0] + counts[2] + counts[3]


LARGEST = 8
"""How many of a run's largest results the digest lists."""


def largest(run: Run) -> list[list[str]]:
    """The run's largest results, as rows of a table: the stage, the tool, how many characters the result held,
    and for a reading of a file of the repository, the file.

    The table of files counts the Read tool alone, and the agents read far more through the shell: 112 of the 131
    calls of the run on #28 were the shell's (#56). What a command read cannot be told from its words without
    writing those words here, and the digest is public. The size of what came back can, and it is the size that
    costs: every message after a result reads it again."""
    rows = []
    for call in sorted(run.calls, key=lambda call: call.size, reverse=True)[:LARGEST]:
        if not call.size:
            break
        file = in_repository(call.given.get("file_path") or "", run.roots) if call.tool == "Read" else None
        rows.append([call.stage, call.tool, f"{call.size:,}", f"`{file}`" if file else "-"])
    return rows


def lasted(run: Run) -> str:
    """How long the run took, from the first message of its records to the last, as `1h 12m`."""
    minutes = round((max(run.times) - min(run.times)).total_seconds() / 60)
    return f"{minutes // 60}h {minutes % 60:02}m"


def render(run: Run, issue: int | None = None, hours: float | None = None) -> str:
    """The digest of a run, as Markdown."""
    tokens = {stage: [*kinds, sum(kinds)] for stage, kinds in run.tokens.items()}
    total = [sum(column) for column in zip(*tokens.values(), strict=True)] if tokens else [0] * 5
    stops = [call for call in run.calls if STOP.search(call.command)]
    suite = [call for call in run.calls if set(SUITE) & set(check_names(call.command))]
    reads = [in_repository(call.given.get("file_path") or "", run.roots) for call in run.calls if call.tool == "Read"]
    most_read = Counter(name for name in reads if name).most_common(10)
    tools = Counter(call.tool for call in run.calls).most_common()

    def all_of(*stages: str) -> str:
        return f"{sum(tokens[stage][-1] for stage in stages if stage in tokens):,}"

    span = f", from {min(run.times):%Y-%m-%d %H:%M} to {max(run.times):%Y-%m-%d %H:%M} UTC" if run.times else ""
    records = "1 record" if run.records == 1 else f"{run.records} records"
    lines = [
        f"# Digest of the run on #{issue}" if issue else "# Digest of a run",
        "",
        f"Made from {records}: {run.messages:,} messages and {len(run.calls):,} tool calls{span}.",
        *([run.span] if run.span else []),
        "",
        "## Tokens by stage",
        "",
        *table(
            ["Stage", "Input", "Output", "Cache written", "Cache read", "All"],
            [[stage, *(f"{count:,}" for count in counts)] for stage, counts in [*tokens.items(), ("Total", total)]],
        ),
        "",
        "## Messages by stage",
        "",
        *table(
            ["Stage", "Messages", "Read by each"],
            [
                [stage, f"{said:,}", f"{read // said if said else 0:,}"]
                for stage, said, read in [
                    *((stage, run.said.get(stage, 0), read_by(counts)) for stage, counts in run.tokens.items()),
                    ("Total", run.messages, read_by(total)),
                ]
            ],
        ),
        "",
        "Read by each is the context a message of the stage read, on average: its input and what it wrote "
        "to the cache and read from it. A stage costs about its messages times that.",
        "",
        "## Minutes by stage",
        "",
        *(
            table(
                ["Stage", "Minutes", "In calls over a minute"],
                [
                    [stage, f"{spent:.1f}", f"{waited:.1f}"]
                    for stage, (spent, waited) in [
                        *run.minutes.items(),
                        ("Total", [sum(column) for column in zip(*run.minutes.values(), strict=True)]),
                    ]
                ],
            )
            if run.minutes
            else ["The run's own record holds no message."]
        ),
        "",
        "A stage's minutes run from its mark in the run's own record to the next. The calls over a minute are the "
        "run's own waits in it: a pull request's job, a check left to run in the background, a deploy followed.",
        "",
        "## Fresh agents",
        "",
        *(
            table(["Record", "Began in", "All"], [[name, stage, f"{used:,}"] for name, stage, used in run.agents], 2)
            if run.agents
            else ["None was started."]
        ),
        "",
        "## Model and effort",
        "",
        *(
            table(
                ["Record", "Model", "Effort", "Messages"],
                [[record, model, effort, f"{messages:,}"] for record, model, effort, messages in run.ran_at],
                numbers_from=3,
            )
            if run.ran_at
            else ["The records hold no message."]
        ),
        "",
        "## Tools",
        "",
        ", ".join(f"{tool} {count:,}" for tool, count in tools) + "." if tools else "None was called.",
        "",
        "## Files read most often",
        "",
        *table(["File", "Reads", "Lines"], [[name, f"{count:,}", lines_of(name)] for name, count in most_read]),
        "",
        f"{reads.count(None):,} reads were of files outside the repository, which are not named.",
        "",
        "## The largest results",
        "",
        *(
            table(["Stage", "Tool", "Characters", "File"], largest(run), numbers_from=2)
            if largest(run)
            else ["The records hold no result."]
        ),
        "",
        "Each is what one call gave back, which every message after it read again. A file is named for the Read "
        "tool alone.",
        "",
        "## The whole suite",
        "",
    ]
    if suite:
        lines += [f"It ran {len(suite)} times." if len(suite) > 1 else "It ran once.", ""]
        lines += table(["Stage", "Took", "Result"], [took(call) for call in suite], numbers_from=3)
    else:
        lines += ["It did not run."]
    lines += ["", "## Checks that failed", "", *(failed_checks(run.calls, run.roots) or ["None."])]
    lines += ["", "## Stops", ""]
    for call in stops:
        # `sitework stop` is given `--data` when the issue waits for a field, and stops for the owner otherwise.
        waits_for = "data" if "--data" in STOP.search(call.command)[1].split() else "the owner"
        lines += [f"- in {call.stage}, at {call.at:%Y-%m-%d %H:%M} UTC, for {waits_for}."]
    lines += [] if stops else ["None."]
    figures = [
        f"#{issue}" if issue else "-",
        *(
            [all_of("shape", "build"), all_of("review"), all_of("look back"), f"{total[-1]:,}"]
            if run.told
            else ["-"] * 4
        ),
        ("yes" if stops else "no") if run.told else "-",
        "-" if hours is None else f"{hours:.1f}",
    ]
    lines += ["", "## Figures", "", FIGURES_HEADING, FIGURES_RULE, "| " + " | ".join(figures) + " |", ""]
    lines += ["A figure in tokens is the sum of the four kinds. Every stage includes the pick up."]
    if run.times and run.told:
        # The hours from approval to close hold the wait for a run to begin, which was 36 of #27's 37.3 (#56).
        lines += ["", f"The run itself took {lasted(run)}, from the first message of its records to the last."]
    return "\n".join(lines)


def digest(records: list[Path], issue: int | None = None) -> str:
    """The digest of the run these records hold. With an issue, it asks GitHub for the hours the idea took."""
    return render(read_run(records, issue), issue, hours_to_close(issue) if issue else None)


def begin_stage(command: str, arguments: list[str]) -> int:
    """Print the stage's name, so that the call and its place are in the run's record. It does nothing else."""
    parser = argparse.ArgumentParser(
        prog=f"python -m sitework {command}",
        description="Mark in the run's record that a stage begins. The digest reads the mark, and nothing else does.",
    )
    parser.add_argument("name", nargs="+", help="the stage: " + ", ".join(STAGES))
    name = " ".join(parser.parse_args(arguments).name)
    if name not in STAGES:
        parser.error(f"{name!r} is not a stage. The stages are: {', '.join(STAGES)}")
    print(f"stage: {name}")
    return 0


def main(command: str, arguments: list[str]) -> int:
    if command == "stage":
        return begin_stage(command, arguments)
    parser = argparse.ArgumentParser(
        prog=f"python -m sitework {command}",
        usage="%(prog)s [-h] [--issue N] (--this-run | RECORD [RECORD ...])",
        description="Make a one-page digest of a run from its record, as Markdown on standard output. Give "
        "--this-run or the records, and not both.",
    )
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument(
        "--this-run",
        action="store_true",
        help=f"read the records of the run this is called from: its session's, then each fresh agent's. They are "
        f"found from {CONFIG} and {SESSION}",
    )
    which.add_argument(
        "records",
        nargs="*",
        type=Path,
        default=[],
        metavar="RECORD",
        help="the record of each agent that took part, the one that ran the feature first",
    )
    parser.add_argument(
        "--issue",
        type=int,
        metavar="N",
        help="the run's issue: only its own run is counted, where the records hold others too, and its number goes in "
        "the figures, with its hours from approval to close",
    )
    options = parser.parse_args(arguments)
    try:
        run = read_run(this_run() if options.this_run else options.records, options.issue)
    except NoRecord as error:
        print(f"digest: {error}.", file=sys.stderr)
        return 1
    except (OSError, json.JSONDecodeError) as error:
        print(f"digest: a record could not be read: {error}", file=sys.stderr)
        return 1
    hours, unanswered = None, None
    if options.issue:
        try:
            hours = hours_to_close(options.issue)
        except shell.Failed as error:
            unanswered = error
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")  # a file's name may hold a letter the console's encoding lacks
    print(render(run, options.issue, hours))
    if unanswered:
        print(
            f"digest: GitHub did not give the issue's timeline, so the hours are left out.\n{unanswered}",
            file=sys.stderr,
        )
        return 1
    return 0
