"""The digest of a run, and the `stage` call that lets it tell a run's stages apart.

Every record here is made up, in the shape an agent's record of its run has: one JSON object a line, an agent's
message with its count of tokens and its tool calls, and each call's result in a line after it. No test reads a
real record, and none reaches GitHub: the one that needs an issue's timeline replaces `sitework.shell.run`. The
tests of a run that finds its own records make the folder they are kept in, in a temporary folder, and set the
two variables that lead to it for the length of the test alone.
"""

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sitework import digest, shell

CHECKOUT = "C:\\made-up\\checkout"
"""Where the made-up agent worked. It is no folder of this machine, and no digest may name it."""

SUITE = "uv run --locked python -m unittest discover -s tests"


MODEL, EFFORT = "invented-model-5", "high"
"""The model and the effort a made-up message ran at, unless its test gives others."""
SMALL = "invented-small-4"
"""A second model, for a record that ran at more than one."""


def said(
    message: str,
    *blocks: dict,
    at: str = "2026-11-02T10:00:00.000Z",
    tokens=(1, 2, 3, 4),
    model: str | None = MODEL,
    effort: str | None = EFFORT,
) -> dict:
    """A line of a record: part of the agent's message `message`, with the message's count of tokens, the model
    that wrote it, and the effort it ran at. With None for either of the last two, the line does not name it."""
    kinds = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    line = {
        "type": "assistant",
        "timestamp": at,
        "cwd": CHECKOUT,
        "message": {"id": message, "content": list(blocks), "usage": dict(zip(kinds, tokens, strict=True))},
    }
    if model is not None:
        line["message"]["model"] = model
    if effort is not None:
        line["effort"] = effort
    return line


def call(call_id: str, tool: str, **given) -> dict:
    return {"type": "tool_use", "id": call_id, "name": tool, "input": given}


def shell_call(call_id: str, command: str) -> dict:
    return call(call_id, "Bash", command=command)


def stage(name: str, message: str = "", **more) -> dict:
    """The agent's message that begins the stage `name`."""
    return said(
        message or f"stage {name}", shell_call(f"call {name}", f"uv run python -m sitework stage {name}"), **more
    )


def claimed(issue: int, **more) -> dict:
    """The agent's message that takes up the issue. What it claimed is told by the branch it makes."""
    command = f"python -m sitework pickup --claim > claim.json && python -m sitework branch {issue}"
    return said(f"claim {issue}", shell_call(f"claim {issue}", command), **more)


def result(call_id: str, at: str = "2026-11-02T10:00:01.000Z", failed: bool = False, background: str = "", printed=""):
    """The line that holds a call's result, as the record keeps it. `printed` is what the command printed, which
    the record keeps as text or as a list of parts."""
    block = {"type": "tool_result", "tool_use_id": call_id, "is_error": failed, "content": printed}
    line = {
        "type": "user",
        "timestamp": at,
        "cwd": CHECKOUT,
        "message": {"content": [block]},
        "toolUseResult": {"stdout": ""},
    }
    if background:
        line["toolUseResult"]["backgroundTaskId"] = background
    return line


def left_running(call_id: str, background: str, at: str) -> dict:
    """The line that holds the result of a command left to run in the background, as a fresh agent's record keeps it:
    the words that name the command, and no `toolUseResult` (#413)."""
    words = f"Command running in background with ID: {background}. Output is being written to: a file."
    line = result(call_id, at=at, printed=words)
    del line["toolUseResult"]
    return line


def ended(background: str, at: str, status: str = "completed") -> dict:
    """The notice the record keeps when a command that ran in the background ends."""
    notice = f"<task-notification><task-id>{background}</task-id><status>{status}</status></task-notification>"
    return {"type": "queue-operation", "operation": "enqueue", "timestamp": at, "content": notice}


def ended_in_an_agent(background: str, at: str, status: str = "completed") -> dict:
    """The same notice as a fresh agent's record keeps it: a line put before the agent's next message (#413)."""
    notice = f"<task-notification><task-id>{background}</task-id><status>{status}</status></task-notification>"
    return {"type": "attachment", "timestamp": at, "attachment": {"type": "queued_command", "prompt": notice}}


class RecordTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = self.folder / "repository"
        self.root.mkdir()
        self.enterContext(mock.patch.object(shell, "ROOT", self.root))

    def record(self, name: str, *lines: dict) -> Path:
        path = self.folder / f"{name}.jsonl"
        path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
        return path

    def digest(self, *lines: dict, **options) -> str:
        return digest.digest([self.record("first", *lines)], **options)

    def run_digest(self, *arguments: str) -> tuple[int, str, str]:
        printed, complained = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(complained):
            code = digest.main("digest", list(arguments))
        return code, printed.getvalue(), complained.getvalue()

    def section(self, text: str, heading: str) -> str:
        """What the digest says under `heading`, up to the next heading."""
        after = text.split(f"\n## {heading}\n", 1)[1]
        return after.split("\n## ", 1)[0].strip()

    def rows(self, text: str, heading: str) -> list[list[str]]:
        """The rows of the table under `heading`, without its heading row and its rule."""
        table = [line for line in self.section(text, heading).splitlines() if line.startswith("|")]
        return [[cell.strip() for cell in line.strip("|").split("|")] for line in table[2:]]


class TheStage(unittest.TestCase):
    def run_stage(self, *arguments: str) -> tuple[int, str]:
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = digest.main("stage", list(arguments))
        return code, printed.getvalue()

    def test_it_prints_the_stage_it_was_given_and_nothing_else(self):
        self.assertEqual(self.run_stage("build"), (0, "stage: build\n"))

    def test_the_look_back_is_named_in_two_words_with_or_without_quotes(self):
        self.assertEqual(self.run_stage("look", "back"), (0, "stage: look back\n"))
        self.assertEqual(self.run_stage("look back"), (0, "stage: look back\n"))

    def test_it_refuses_a_name_that_is_not_a_stage(self):
        with contextlib.redirect_stderr(io.StringIO()) as refused, self.assertRaises(SystemExit) as exit_:
            self.run_stage("biuld")
        self.assertEqual(exit_.exception.code, 2)
        self.assertIn("biuld", refused.getvalue())

    def test_a_mend_is_a_stage_a_run_can_mark(self):
        self.assertEqual(self.run_stage("mend"), (0, "stage: mend\n"))

    def test_sort_is_a_stage_a_run_can_mark(self):
        # The sort grades the ideas that wait and chooses the lead's partners, after the pick up (25 November 2026).
        self.assertEqual(self.run_stage("sort"), (0, "stage: sort\n"))

    def test_the_refusal_of_a_name_lists_the_mend_among_the_stages_after_confirm_and_before_the_look_back(self):
        with contextlib.redirect_stderr(io.StringIO()) as refused, self.assertRaises(SystemExit):
            self.run_stage("biuld")
        self.assertIn("ship, confirm, mend, look back", refused.getvalue())


class TheTokens(RecordTest):
    def test_what_comes_before_the_first_stage_is_the_pick_up_and_each_stage_runs_to_the_next(self):
        text = self.digest(
            said("a", tokens=(1, 2, 3, 4)),
            stage("shape", tokens=(10, 20, 30, 40)),
            said("b", tokens=(100, 200, 300, 400)),
            stage("build", tokens=(1000, 2000, 3000, 4000)),
        )
        self.assertEqual(
            self.rows(text, "Tokens by stage"),
            [
                ["pick up", "1", "2", "3", "4", "10"],
                ["shape", "110", "220", "330", "440", "1,100"],
                ["build", "1,000", "2,000", "3,000", "4,000", "10,000"],
                ["Total", "1,111", "2,222", "3,333", "4,444", "11,110"],
            ],
        )

    def test_each_stage_gives_its_count_of_messages_and_the_context_each_of_them_read(self):
        # A stage costs its messages times its context, and the look back on #27 took both from the records (#56).
        text = self.digest(
            said("a", tokens=(1, 2, 3, 4)),
            stage("shape", tokens=(10, 20, 30, 40)),
            said("b", tokens=(100, 200, 300, 400)),
            stage("build", tokens=(1000, 2000, 3000, 4000)),
        )
        self.assertEqual(
            self.rows(text, "Messages by stage"),
            [["pick up", "1", "8"], ["shape", "2", "440"], ["build", "1", "8,000"], ["Total", "4", "2,222"]],
        )

    def test_the_largest_results_are_listed_by_stage_and_tool_with_a_file_named_for_the_read_tool_alone(self):
        # 112 of the 131 calls of the run on #28 were the shell's, and the table of files showed one read (#56).
        (self.root / "STANDARDS.md").write_text("a standard\n", encoding="utf-8")
        text = self.digest(
            stage("review"),
            said("a", shell_call("1", "sed -n 1,320p STANDARDS.md")),
            result("1", printed="s" * 18066),
            said("b", call("2", "Read", file_path=f"{CHECKOUT}/STANDARDS.md")),
            result("2", printed="r" * 900),
            said("c", call("3", "Write", file_path=f"{CHECKOUT}/STANDARDS.md")),
            result("3", printed="w" * 500),
        )
        self.assertEqual(
            self.rows(text, "The largest results"),
            [
                ["review", "Bash", "18,066", "-"],
                ["review", "Read", "900", "`STANDARDS.md`"],
                ["review", "Write", "500", "-"],
            ],
        )
        self.assertNotIn("sed -n", text)

    def test_the_run_itself_is_timed_from_its_first_message_to_its_last_apart_from_the_wait_to_begin(self):
        # #27 read as 37.3 hours from approval to close, and the run took 1 hour 12 minutes (#56).
        text = self.digest(
            said("a", at="2026-11-24T05:06:00.000Z"),
            stage("shape", at="2026-11-24T05:30:00.000Z"),
            said("b", at="2026-11-24T06:18:00.000Z"),
        )
        self.assertIn("The run itself took 1h 12m, from the first message of its records to the last.", text)

    def test_a_message_the_record_holds_as_several_lines_is_counted_once(self):
        text = self.digest(
            said("a", {"type": "thinking"}, tokens=(5, 5, 5, 5)),
            said("a", {"type": "text"}, tokens=(5, 5, 5, 5)),
            said("a", call("1", "Read", file_path="x"), tokens=(5, 5, 5, 5)),
        )
        self.assertEqual(self.rows(text, "Tokens by stage")[-1], ["Total", "5", "5", "5", "5", "20"])

    def test_the_message_that_begins_a_stage_is_counted_in_it_whichever_of_its_lines_holds_the_call(self):
        text = self.digest(
            said("a", {"type": "thinking"}, tokens=(7, 0, 0, 0)),
            stage("review", message="a", tokens=(7, 0, 0, 0)),
        )
        self.assertEqual(self.rows(text, "Tokens by stage")[0], ["review", "7", "0", "0", "0", "7"])

    def test_a_stage_the_run_comes_back_to_is_one_row(self):
        text = self.digest(stage("build", "a"), stage("check", "b"), stage("build", "c"), said("d"))
        self.assertEqual([row[0] for row in self.rows(text, "Tokens by stage")], ["build", "check", "Total"])
        self.assertEqual(self.rows(text, "Tokens by stage")[0][-1], "30")

    def test_what_follows_the_mark_of_a_mend_is_counted_under_mend_and_not_under_the_stage_before_it(self):
        text = self.digest(
            stage("confirm", tokens=(1, 0, 0, 0)),
            said("a", tokens=(10, 0, 0, 0)),
            stage("mend", tokens=(0, 100, 0, 0)),
            said("b", tokens=(0, 1000, 0, 0)),
            stage("look back", tokens=(0, 0, 0, 10000)),
        )
        self.assertEqual(
            self.rows(text, "Tokens by stage"),
            [
                ["confirm", "11", "0", "0", "0", "11"],
                ["mend", "0", "1,100", "0", "0", "1,100"],
                ["look back", "0", "0", "0", "10,000", "10,000"],
                ["Total", "11", "1,100", "0", "10,000", "11,111"],
            ],
        )

    def test_a_fresh_agent_started_in_a_mend_is_counted_under_mend(self):
        first = self.record(
            "first",
            stage("review", tokens=(1, 0, 0, 0)),
            stage("mend", tokens=(10, 0, 0, 0)),
            said("b", call("start-1", "Agent", prompt="Review the mend."), tokens=(100, 0, 0, 0)),
        )
        reviewer = self.record("agent-reviewer", said("r", tokens=(1000, 0, 0, 0)))
        about = {"agentType": "general-purpose", "toolUseId": "start-1"}
        reviewer.with_suffix(".meta.json").write_text(json.dumps(about), encoding="utf-8")
        text = digest.digest([first, reviewer])
        rows = {row[0]: row[-1] for row in self.rows(text, "Tokens by stage")}
        self.assertEqual(rows, {"review": "1", "mend": "1,110", "Total": "1,111"})
        self.assertEqual(self.rows(text, "Fresh agents"), [["agent-reviewer", "mend", "1,000"]])

    def test_a_later_record_is_named_by_its_file_unless_it_holds_a_stage_call(self):
        first = self.record("first", stage("build"))
        reviewer = self.record("reviewer", said("r1", tokens=(1, 0, 0, 0)), stage("review", tokens=(2, 0, 0, 0)))
        helper = self.record("agent-helper", said("h1", tokens=(4, 0, 0, 0)))
        text = digest.digest([first, reviewer, helper])
        rows = {row[0]: row[-1] for row in self.rows(text, "Tokens by stage")}
        self.assertEqual(rows, {"build": "10", "review": "3", "agent-helper": "4", "Total": "17"})


class TheMinutes(RecordTest):
    """The simplification of the workflow is judged by how much sooner a run ends, and the digest gave no stage's
    clock time (#294)."""

    def test_each_stage_runs_from_its_mark_to_the_next_and_its_waits_are_its_calls_over_a_minute(self):
        text = self.digest(
            said("a", at="2026-11-02T10:00:00.000Z"),
            stage("shape", at="2026-11-02T10:02:00.000Z"),
            said("b", shell_call("1", "uv run --locked python -m sitework job"), at="2026-11-02T10:05:00.000Z"),
            result("1", at="2026-11-02T10:08:00.000Z"),
            stage("build", at="2026-11-02T10:12:00.000Z"),
            said("c", shell_call("2", "git status"), at="2026-11-02T10:15:00.000Z"),
            result("2", at="2026-11-02T10:15:30.000Z"),
            said("d", at="2026-11-02T10:20:00.000Z"),
        )
        self.assertEqual(
            self.rows(text, "Minutes by stage"),
            [
                ["pick up", "2.0", "0.0"],
                ["shape", "10.0", "3.0"],
                ["build", "8.0", "0.0"],
                ["Total", "20.0", "3.0"],
            ],
        )

    def test_a_fresh_agents_long_call_is_not_a_wait_of_the_run(self):
        first = self.record(
            "first",
            stage("review", at="2026-11-02T10:00:00.000Z"),
            said("a", call("start-1", "Agent", prompt="Review the change."), at="2026-11-02T10:00:30.000Z"),
            said("b", at="2026-11-02T10:10:00.000Z"),
        )
        reviewer = self.record(
            "agent-reviewer",
            said("r1", shell_call("9", "uv run --locked python -m sitework job"), at="2026-11-02T10:01:00.000Z"),
            result("9", at="2026-11-02T10:06:00.000Z"),
        )
        about = {"agentType": "general-purpose", "toolUseId": "start-1"}
        reviewer.with_suffix(".meta.json").write_text(json.dumps(about), encoding="utf-8")
        text = digest.digest([first, reviewer])
        self.assertEqual(self.rows(text, "Minutes by stage")[0], ["review", "10.0", "0.0"])


class TheModels(RecordTest):
    """Which model and which effort each agent of a run ran at, so that the look back can say where a cheaper
    model or a lower effort would have done."""

    HEADING = "Model and effort"

    def test_the_session_has_a_row_with_its_model_its_effort_and_how_many_messages_ran_at_them(self):
        text = self.digest(said("a"), said("b"), stage("build"))
        self.assertEqual(self.rows(text, self.HEADING), [["the session", MODEL, EFFORT, "3"]])

    def test_each_fresh_agent_has_a_row_of_its_own_under_the_name_of_its_file(self):
        first = self.record("first", said("a", effort="xhigh"))
        reviewer = self.record("agent-reviewer", said("r1", model=SMALL, effort="low"), said("r2"))
        helper = self.record("agent-helper", said("h", model=SMALL, effort="low"))
        self.assertEqual(
            self.rows(digest.digest([first, reviewer, helper]), self.HEADING),
            [
                ["the session", MODEL, "xhigh", "1"],
                ["agent-reviewer", SMALL, "low", "1"],
                ["agent-reviewer", MODEL, EFFORT, "1"],
                ["agent-helper", SMALL, "low", "1"],
            ],
        )

    def test_a_record_that_changed_model_or_effort_part_way_has_a_row_for_each_pair(self):
        # The rows are in the order the record met the pairs, and a pair it came back to has one row.
        text = self.digest(
            said("a", effort="xhigh"),
            said("b", effort="xhigh"),
            said("c", model=SMALL, effort="xhigh"),
            said("d", effort="medium"),
            said("e", effort="xhigh"),
        )
        self.assertEqual(
            self.rows(text, self.HEADING),
            [
                ["the session", MODEL, "xhigh", "3"],
                ["the session", SMALL, "xhigh", "1"],
                ["the session", MODEL, "medium", "1"],
            ],
        )

    def test_a_message_the_record_holds_as_several_lines_is_counted_once_at_its_pair(self):
        text = self.digest(
            said("a", {"type": "thinking"}),
            said("a", {"type": "text"}),
            said("a", call("1", "Read", file_path="x")),
            said("b"),
        )
        self.assertEqual(self.rows(text, self.HEADING), [["the session", MODEL, EFFORT, "2"]])
        self.assertIn("Made from 1 record: 2 messages", text)

    def test_a_line_that_names_no_model_or_no_effort_is_counted_under_a_word_that_says_so(self):
        text = self.digest(said("a", model=None), said("b", effort=None), said("c", model=None, effort=None))
        self.assertEqual(
            self.rows(text, self.HEADING),
            [
                ["the session", "unnamed", EFFORT, "1"],
                ["the session", MODEL, "unnamed", "1"],
                ["the session", "unnamed", "unnamed", "1"],
            ],
        )

    def test_a_value_that_is_no_plain_name_is_not_written_and_is_counted_as_unnamed(self):
        # Claude Code writes the first of these for a message of its own, which no model wrote, and an issue
        # would show it as nothing at all. The second could be a path, and the third is no text.
        text = self.digest(
            said("a", model="<synthetic>", effort=None),
            said("b", model="D:\\somebody\\private\\model", effort="high | a cell of its own |"),
            said("c", model=[MODEL], effort=3),
        )
        self.assertEqual(self.rows(text, self.HEADING), [["the session", "unnamed", "unnamed", "3"]])
        for private in ("synthetic", "somebody", "a cell of its own"):
            self.assertNotIn(private, text)

    def test_the_names_a_model_is_given_by_each_place_that_serves_one_are_written(self):
        names = ["claude-fable-5-2", "us.invented.model-5-v1:0", "invented-model-5@20261102"]
        lines = [said(str(number), model=name) for number, name in enumerate(names)]
        self.assertEqual([row[1] for row in self.rows(self.digest(*lines), self.HEADING)], names)

    def test_the_section_comes_after_the_fresh_agents_and_a_run_with_no_message_says_so(self):
        text = self.digest(said("a"))
        self.assertLess(text.index("\n## Fresh agents\n"), text.index(f"\n## {self.HEADING}\n"))
        self.assertLess(text.index(f"\n## {self.HEADING}\n"), text.index("\n## Tools\n"))
        self.assertEqual(self.section(self.digest(), self.HEADING), "The records hold no message.")


class TheCalls(RecordTest):
    def test_each_tool_is_counted_and_the_one_called_most_comes_first(self):
        text = self.digest(
            said("a", call("1", "Read", file_path="x"), call("2", "Edit", file_path="x")),
            said("b", call("3", "Read", file_path="y")),
        )
        self.assertEqual(self.section(text, "Tools"), "Read 2, Edit 1.")

    def test_a_file_read_is_named_by_its_path_in_the_repository_with_its_reads_and_its_lines(self):
        (self.root / "sitebuild").mkdir()
        (self.root / "sitebuild" / "page.py").write_text("one\ntwo\nthree\n", encoding="utf-8")
        text = self.digest(
            said("a", call("1", "Read", file_path=CHECKOUT + "\\sitebuild\\page.py")),
            said("b", call("2", "Read", file_path=CHECKOUT.lower() + "/sitebuild/page.py")),
            said("c", call("3", "Read", file_path=CHECKOUT + "\\gone.md")),
        )
        self.assertEqual(
            self.rows(text, "Files read most often"), [["sitebuild/page.py", "2", "3"], ["gone.md", "1", "-"]]
        )

    def test_a_file_under_this_checkout_is_in_the_repository_too(self):
        (self.root / "README.md").write_text("one\n", encoding="utf-8")
        text = self.digest(said("a", call("1", "Read", file_path=str(self.root / "README.md"))))
        self.assertEqual(self.rows(text, "Files read most often"), [["README.md", "1", "1"]])

    def test_a_file_outside_the_repository_is_counted_and_never_named(self):
        text = self.digest(
            said("a", call("1", "Read", file_path="D:\\somebody\\private\\notes.txt")),
            said("b", call("2", "Read", file_path=CHECKOUT + "-other\\secret.md")),
            said("c", call("3", "Read", file_path=CHECKOUT + "\\..\\beside\\climbed.md")),
        )
        self.assertEqual(self.rows(text, "Files read most often"), [])
        self.assertIn("3 reads were of files outside the repository", self.section(text, "Files read most often"))
        for private in ("somebody", "notes.txt", "secret.md", "climbed.md", "made-up"):
            self.assertNotIn(private, text)

    def test_only_the_ten_files_read_most_often_are_listed(self):
        reads = [
            said(f"m{number}-{again}", call(f"c{number}-{again}", "Read", file_path=f"{CHECKOUT}\\f{number:02}.py"))
            for number in range(12)
            for again in range(number + 1)
        ]
        rows = self.rows(self.digest(*reads), "Files read most often")
        self.assertEqual(len(rows), 10)
        self.assertEqual(rows[0][:2], ["f11.py", "12"])
        self.assertEqual(rows[-1][:2], ["f02.py", "3"])

    def test_no_digest_names_the_folder_the_agent_worked_in(self):
        text = self.digest(
            stage("build"),
            said("a", call("1", "Read", file_path=CHECKOUT + "\\README.md")),
            said("b", shell_call("2", f"cd {CHECKOUT} && {SUITE}")),
            result("2", failed=True),
            said("c", shell_call("3", f"uv run python -m sitework stop 7 --note {CHECKOUT}\\note.md")),
        )
        self.assertNotIn("made-up", text)


class TheSuite(RecordTest):
    def test_each_run_of_the_whole_suite_is_timed_from_its_call_to_its_result(self):
        text = self.digest(
            stage("build"),
            said("a", shell_call("1", SUITE), at="2026-11-02T10:00:00.000Z"),
            result("1", at="2026-11-02T10:04:31.000Z", failed=True),
            said("b", shell_call("2", "uv run --locked python -m sitework check"), at="2026-11-02T11:00:00.000Z"),
            result("2", at="2026-11-02T11:05:02.500Z"),
            said("c", shell_call("3", "uv run --locked python -m unittest tests.test_build")),
            result("3"),
        )
        self.assertIn("ran 2 times", self.section(text, "The whole suite"))
        self.assertEqual(
            self.rows(text, "The whole suite"), [["build", "4m 31s", "failed"], ["build", "5m 02s", "passed"]]
        )

    def test_a_run_in_the_background_is_timed_to_the_notice_that_it_ended(self):
        text = self.digest(
            said("a", shell_call("1", SUITE), at="2026-11-02T10:00:00.000Z"),
            result("1", at="2026-11-02T10:00:01.000Z", background="task9"),
            ended("task9", at="2026-11-02T10:04:40.000Z", status="failed"),
        )
        self.assertEqual(self.rows(text, "The whole suite"), [["pick up", "4m 40s", "failed"]])

    def test_a_suite_run_in_the_background_shows_its_time_and_outcome_in_the_digests_table(self):
        first = self.record("first", stage("build"))
        maker = self.record(
            "maker",
            stage("build"),
            said("a", shell_call("1", SUITE), at="2026-11-02T10:00:00.000Z"),
            result("1", at="2026-11-02T10:00:01.000Z", background="task9"),
            ended_in_an_agent("task9", at="2026-11-02T10:06:15.000Z"),
            said("b", shell_call("2", SUITE), at="2026-11-02T10:10:00.000Z"),
            left_running("2", "task10", at="2026-11-02T10:10:01.000Z"),
            ended_in_an_agent("task10", at="2026-11-02T10:13:20.000Z", status="failed"),
        )
        text = digest.digest([first, maker])
        self.assertEqual(
            self.rows(text, "The whole suite"), [["build", "6m 15s", "passed"], ["build", "3m 20s", "failed"]]
        )

    def test_a_check_whose_exit_the_command_wrote_to_a_file_is_not_said_to_have_passed(self):
        # Each check of the run on #501 ran in the background as this one does, and ended well whatever it found (#413).
        kept = 'uv run --locked python -m sitework check --issue 7 > check.txt 2>&1; echo "exit $?" >> check.txt'
        text = self.digest(
            stage("build"),
            said("a", shell_call("1", kept), at="2026-11-02T10:00:00.000Z"),
            left_running("1", "task9", at="2026-11-02T10:00:01.000Z"),
            ended_in_an_agent("task9", at="2026-11-02T10:04:43.000Z"),
        )
        self.assertEqual(
            self.rows(text, "The whole suite"), [["build", "4m 43s", "ended, and the record does not say how"]]
        )

    def in_the_background(self, command: str) -> list[str]:
        """The time and the result the whole suite's table gives `command`, left to run for 5 minutes in the background,
        where it ended well."""
        text = self.digest(
            said("a", shell_call("1", command), at="2026-11-02T10:00:00.000Z"),
            left_running("1", "task9", at="2026-11-02T10:00:01.000Z"),
            ended_in_an_agent("task9", at="2026-11-02T10:05:00.000Z"),
        )
        return self.rows(text, "The whole suite")[0][1:]

    def test_a_background_check_that_is_piped_or_whose_failure_is_passed_over_is_not_said_to_have_passed(self):
        """Each of these ends as its last part does, whatever the check found, and what it printed is not in the
        record (#413)."""
        for check in ("uv run --locked python -m sitework check --issue 7", SUITE):
            for after in (
                " 2>&1 | tail -30",
                " 2>&1 | tee check.txt",
                " 2>&1 | tail -30; echo done",
                " || true",
                " > check.txt 2>&1 || echo failed >> check.txt",
                " > check.txt 2>&1 &",
                " > check.txt 2>&1 # to a file \\\necho done",
            ):
                with self.subTest(command=check + after):
                    self.assertEqual(
                        self.in_the_background(check + after), ["5m 00s", "ended, and the record does not say how"]
                    )

    def test_a_background_check_that_its_command_ends_as_is_said_to_have_passed(self):
        check = "uv run --locked python -m sitework check"
        for command in (f"{check} \\\n  --issue 7 > check.txt 2>&1", f"git status; {check} &> check.txt && echo done"):
            with self.subTest(command=command):
                self.assertEqual(self.in_the_background(command), ["5m 00s", "passed"])

    def test_a_call_that_asks_a_check_for_its_help_is_not_a_run_of_the_suite(self):
        # The digest of the run on #501 listed such a call as a pass within a second (#413).
        text = self.digest(
            said("a", shell_call("1", "uv run --locked python -m sitework submit --help 2>&1 | head -20")), result("1")
        )
        self.assertEqual(self.section(text, "The whole suite"), "It did not run.")

    def test_a_run_whose_result_the_record_does_not_hold_is_said_to_have_none(self):
        text = self.digest(
            said("a", shell_call("1", SUITE)),
            said("b", shell_call("2", SUITE)),
            result("2", background="task9"),
        )
        self.assertEqual(self.rows(text, "The whole suite"), [["pick up", "-", "no result"]] * 2)

    def test_a_run_of_a_part_of_the_suite_is_not_a_run_of_the_whole(self):
        text = self.digest(
            said("a", shell_call("1", SUITE + ' -p "test_build*" 2>&1 | tail -3')),
            result("1"),
            said("b", shell_call("2", SUITE + " -k test_the_root")),
            result("2"),
            said("c", shell_call("3", f"cd tests/.. && {SUITE} -v 2>&1 | tail -3"), at="2026-11-02T10:00:00.000Z"),
            result("3", at="2026-11-02T10:04:00.000Z", printed="Ran 900 tests in 239.1s\n\nOK"),
        )
        self.assertEqual(self.rows(text, "The whole suite"), [["pick up", "4m 00s", "passed"]])

    def test_a_command_that_a_file_written_in_the_shell_only_names_is_not_run(self):
        written = (
            "cat > note.md <<'EOF'\n"
            f"Run `{SUITE}` first.\n"
            "Then uv run python -m sitework stage review, and uv run python -m sitework stop 7.\n"
            "EOF\n"
            "git status"
        )
        text = self.digest(said("a", shell_call("1", written)), result("1", failed=True))
        self.assertEqual([row[0] for row in self.rows(text, "Tokens by stage")], ["pick up", "Total"])
        self.assertEqual(self.section(text, "The whole suite"), "It did not run.")
        self.assertEqual(self.section(text, "Checks that failed"), "None.")
        self.assertEqual(self.section(text, "Stops"), "None.")

    def test_a_run_that_never_ran_the_suite_says_so(self):
        self.assertEqual(self.section(self.digest(said("a")), "The whole suite"), "It did not run.")


class TheChecks(RecordTest):
    def test_a_check_that_failed_is_listed_with_the_tries_it_took_to_pass(self):
        check = "uv run --locked python -m sitework check"
        text = self.digest(
            stage("check"),
            said("a", shell_call("1", check)),
            result("1", failed=True),
            said("b", shell_call("2", check)),
            result("2", failed=True),
            said("c", shell_call("3", "uv run --locked ruff check sitebuild")),
            result("3"),
            said("d", shell_call("4", check)),
            result("4"),
        )
        self.assertEqual(self.section(text, "Checks that failed"), "- `sitework check`, in check: passed on try 3.")

    def test_a_run_of_the_check_that_failed_names_each_step_it_stopped_at(self):
        check = "uv run --locked python -m sitework check --issue 7"
        lint = "the lint: started\nthe lint: failed after 0.4 s\nsitebuild\\page.py:3:1: F401 unused"
        tests = "Exit code 1\nthe lint: passed in 0.4 s\nthe agents' tests: failed after 201.3 s\nFAIL: test_the_root"
        text = self.digest(
            stage("check"),
            said("a", shell_call("1", check), at="2026-11-02T10:00:00.000Z"),
            result("1", at="2026-11-02T10:00:03.000Z", failed=True, printed=lint),
            said("b", shell_call("2", check), at="2026-11-02T10:10:00.000Z"),
            result("2", at="2026-11-02T10:13:25.000Z", failed=True, printed=[{"type": "text", "text": tests}]),
            said("c", shell_call("3", check)),
            result("3", failed=True, printed="the lint: started\nthe lint: failed after 0.5 s"),
            said("d", shell_call("4", check)),
            result("4", printed="the lint: passed in 0.4 s"),
        )
        self.assertEqual(
            self.section(text, "Checks that failed"),
            "- `sitework check`, in check: failed at the lint, then at the agents' tests, and passed on try 4.",
        )
        self.assertEqual(
            self.rows(text, "The whole suite")[:2],
            [["check", "0m 03s", "failed at the lint"], ["check", "3m 25s", "failed at the agents' tests"]],
        )
        self.assertNotIn("page.py", text)

    def test_a_check_that_submit_ran_is_read_as_the_check_with_the_step_it_stopped_at(self):
        # `submit` runs the check first and prints its lines, so a run that submits still shows its checks (#301).
        submit = "uv run --locked python -m sitework submit 7 --title Show the cards"
        tests = "the lint: passed in 0.4 s\nthe agents' tests the change touches: failed after 12.0 s\nFAIL: test_x"
        text = self.digest(
            stage("build"),
            said("a", shell_call("1", submit), at="2026-11-02T10:00:00.000Z"),
            result("1", at="2026-11-02T10:00:15.000Z", failed=True, printed=tests),
            said("b", shell_call("2", submit)),
            result("2", printed="the lint: passed in 0.4 s"),
        )
        self.assertEqual(
            self.section(text, "Checks that failed"),
            "- `sitework check`, in build: failed at the agents' tests the change touches, and passed on try 2.",
        )

    def test_a_check_that_was_piped_and_so_exited_0_failed_when_it_printed_the_step_it_stopped_at(self):
        # On #29 two failed checks ended in `| tail`, and the digest gave both as passed (#56).
        check = "uv run --locked python -m sitework check --issue 29 2>&1 | tail -30"
        tests = "the lint: passed in 0.4 s\nthe agents' tests: failed after 251.6 s\nFAIL: test_the_lines"
        text = self.digest(
            stage("build"),
            said("a", shell_call("1", check), at="2026-11-02T10:00:00.000Z"),
            result("1", at="2026-11-02T10:04:12.000Z", printed=tests),
            said("b", shell_call("2", check)),
            result("2", printed="the new tests: passed in 9.1 s\nthe criteria: passed in 0.4 s"),
        )
        self.assertEqual(
            self.section(text, "Checks that failed"),
            "- `sitework check`, in build: failed at the agents' tests, and passed on try 2.",
        )
        self.assertEqual(self.rows(text, "The whole suite")[0], ["build", "4m 12s", "failed at the agents' tests"])

    def test_a_check_that_failed_is_not_said_to_pass_on_a_run_whose_end_the_record_does_not_hold(self):
        check = "uv run --locked python -m sitework check"
        for untold in (f'{check} > check.txt 2>&1; echo "exit $?" >> check.txt', f"{check} > check.txt 2>&1 || true"):
            with self.subTest(command=untold):
                text = self.digest(
                    said("a", shell_call("1", check)),
                    result("1", failed=True),
                    said("b", shell_call("2", untold)),
                    result("2"),
                )
                self.assertEqual(
                    self.section(text, "Checks that failed"),
                    "- `sitework check`, in pick up: failed 1 time, and did not pass in the record.",
                )

    def test_no_check_whose_exit_the_command_wrote_to_a_file_is_said_to_pass_after_it_failed(self):
        # Only the runs of tests were read so, and a Confirm "passed on try 2" whatever it had found (#413).
        for check in ("sitework confirm 7", "sitework criteria --issue 7", "sitework new-tests", "sitework guard"):
            command = f"uv run --locked python -m {check}"
            with self.subTest(check=check):
                text = self.digest(
                    stage("build"),
                    said("a", shell_call("1", command)),
                    result("1", failed=True),
                    said("b", shell_call("2", f'{command} > f.txt 2>&1; echo "exit $?" >> f.txt')),
                    result("2", background="task9"),
                    ended("task9", at="2026-11-02T10:05:00.000Z"),
                )
                (line,) = self.section(text, "Checks that failed").strip().splitlines()
                self.assertIn("did not pass in the record", line)

    def test_a_piped_run_of_tests_is_read_from_the_last_line_the_tests_printed(self):
        # The pipe exits as `tail` does, so a run that printed how many of its tests failed read as passed (#413).
        command = "uv run --locked python -m unittest discover -s tests 2>&1 | tail -30"
        for printed, outcome in (
            ("Ran 9 tests in 1.2s\n\nFAILED (failures=2)", "failed"),
            ("Ran 9 tests in 1.2s\n\nOK (skipped=1)", "passed"),
            ("....", "ended, and the record does not say how"),
        ):
            with self.subTest(printed=printed):
                text = self.digest(stage("build"), said("a", shell_call("1", command)), result("1", printed=printed))
                self.assertEqual(self.rows(text, "The whole suite")[0][2], outcome)

    def test_a_piped_check_passes_after_it_failed_only_where_what_came_through_says_so(self):
        # A pipe exits as its last command does, so each of these read "passed on try 2" whatever it found (#413).
        cases = (
            ("confirm 7", '  },\n  "failed": []\n}', True),
            ("confirm 7", '  "failed": [\n    "live"\n  ]\n}', False),
            ("confirm 7", "The deploy has not finished.", False),
            ("ship 7", "a" * 40, True),
            ("ship 7", "Nothing was merged.", False),
            ("criteria --issue 7", "3: proven by a test", False),
            ("new-tests", "fails before: a test", False),
            ("check --issue 7", "the criteria: passed in 4.0 s", True),
            ("check --issue 7", "the end of what a step printed", False),
            # Cut off by `head`, a step that passed says nothing of the steps after it.
            ("check --issue 7", "the lint: passed in 0.4 s", False),
            ("check --issue 7", "the new tests: passed in 9.1 s", False),
            ("check \\\n  --issue 7", "the new tests: passed in 9.1 s", False),
            ("check", "the new tests: passed in 9.1 s", True),
            ("check --suite", "the agents' tests: passed in 9.1 s\nthe owner's tests: passed in 9.2 s", True),
            ("check --suite", "the owner's tests: passed in 9.2 s", False),
            ("submit 7", "the criteria: passed in 0.4 s", False),
            ("submit 7", "the pull request: passed: #9 is open, and holds the push\n9", True),
        )
        for check, printed, passed in cases:
            command = f"uv run --locked python -m sitework {check}"
            with self.subTest(check=check, printed=printed):
                text = self.digest(
                    stage("build"),
                    said("a", shell_call("1", command)),
                    result("1", failed=True),
                    said("b", shell_call("2", f"{command} 2>&1 | tail -5")),
                    result("2", printed=printed),
                )
                (line,) = self.section(text, "Checks that failed").strip().splitlines()
                self.assertEqual("passed on try 2" in line, passed, line)

    def test_a_step_is_read_only_from_what_the_check_itself_printed(self):
        printed = "a line of the test: failed after 3 s"
        text = self.digest(
            said("a", shell_call("1", "uv run --locked python -m unittest tests.test_build")),
            result("1", failed=True, printed=printed),
            said("b", shell_call("2", "uv run --locked python -m sitework check")),
            result("2", failed=True, printed="C:\\made-up\\checkout: failed after 3 s"),
        )
        self.assertEqual(
            self.section(text, "Checks that failed").splitlines(),
            [
                "- `unittest tests.test_build`, in pick up: failed 1 time, and did not pass in the record.",
                "- `sitework check`, in pick up: failed 1 time, and did not pass in the record.",
            ],
        )

    def test_a_part_of_the_suite_is_a_check_of_its_own_named_by_the_part(self):
        text = self.digest(
            said("a", shell_call("1", SUITE + ' -p "test_build*" -v 2>&1')),
            result("1", failed=True),
            said("b", shell_call("2", SUITE + " -p 'test_data*'")),
            result("2"),
            said("c", shell_call("3", SUITE + f" -p {CHECKOUT}\\tests\\test_build.py")),
            result("3", failed=True),
        )
        never = "in pick up: failed 1 time, and did not pass in the record."
        self.assertEqual(
            self.section(text, "Checks that failed").splitlines(),
            [f"- `unittest discover -s tests -p test_build*`, {never}", f"- `unittest discover -s tests -p`, {never}"],
        )

    def test_the_name_of_a_check_ends_at_the_first_word_that_chooses_no_test(self):
        sentence = 'git commit -m "Run python -m unittest tests.test_build before the tests.pass, on my testimony"'
        text = self.digest(said("a", shell_call("1", sentence)), result("1", failed=True))
        self.assertIn("- `unittest tests.test_build`, in pick up:", self.section(text, "Checks that failed"))
        self.assertNotIn("testimony", text)

    def test_a_check_that_never_passed_is_said_not_to_have(self):
        text = self.digest(
            said("a", shell_call("1", "uv run --locked python -m unittest tests.test_build -v")),
            result("1", failed=True),
            said("b", shell_call("2", "uv run --locked python -m unittest tests.test_build")),
            result("2", failed=True),
        )
        self.assertEqual(
            self.section(text, "Checks that failed"),
            "- `unittest tests.test_build`, in pick up: failed 2 times, and did not pass in the record.",
        )

    def test_a_check_a_reviewer_ran_in_a_copy_is_not_listed_as_one_that_never_passed_and_any_other_is(self):
        # The reviewers of #771 and #769 took the fix away in a copy and saw its test fail, as they are asked to, and
        # each digest said that the test never passed (#785).
        test = "python -m unittest discover -s tests -p test_months.py"
        folder = self.folder.as_posix()
        copy, other = f"{folder}/copy", f"{folder}/another"
        (self.folder / "another" / "tests").mkdir(parents=True)
        (self.folder / "another" / ".git").write_text("gitdir: elsewhere", encoding="utf-8")
        never = (
            "- `unittest discover -s tests -p test_months.py`, in {}: failed 1 time, and did not pass in the record."
        )
        for command, marked, listed in (
            (f"cd {copy} && {test}", "review", False),
            (
                f'cd {CHECKOUT}\nS={folder}\ncp -r $S/head $S/copy; cd "$S/copy"; sed -i d a.css; {test}',
                "review",
                False,
            ),
            (f"cd {folder}; mkdir copy; cd copy; run() {{ {test} | tail -4; }}; run", "review", False),
            (f"cd {copy} && {test}", "build", True),
            (test, "review", True),
            (f"cd {CHECKOUT.replace(chr(92), '/')} && {test}", "review", True),
            (f"cd {other} && {test}", "review", True),
            (f"cd {copy}; cd {other}/tests/..; {test}", "review", True),
            (f"(cd {copy} && ls); {test}", "review", True),
            (f"cd $COPY; {test}", "review", True),
            (f"{test}; cd {copy}; {test}", "review", True),
        ):
            with self.subTest(command=command, stage=marked):
                text = self.digest(
                    stage(marked),
                    said("a", shell_call("1", command)),
                    result("1", printed="FAILED (failures=6)", failed=True),
                )
                self.assertEqual(self.section(text, "Checks that failed"), never.format(marked) if listed else "None.")

    def test_a_check_that_fails_again_after_it_passed_is_listed_again(self):
        ruff = "uv run --locked ruff format --check sitework"
        lines = []
        for number, failed in enumerate((True, False, True, False)):
            lines += [said(f"m{number}", shell_call(str(number), ruff)), result(str(number), failed=failed)]
        self.assertEqual(
            self.section(self.digest(*lines), "Checks that failed").splitlines(),
            ["- `ruff format`, in pick up: passed on try 2."] * 2,
        )

    def test_a_command_that_is_no_check_is_not_listed_when_it_fails(self):
        text = self.digest(said("a", shell_call("1", "git push")), result("1", failed=True))
        self.assertEqual(self.section(text, "Checks that failed"), "None.")


class TheStops(RecordTest):
    def test_each_stop_is_listed_with_its_stage_its_time_and_whom_it_waits_for(self):
        stop = "uv run --locked python -m sitework stop 7"
        text = self.digest(
            stage("review"),
            said("a", shell_call("1", f"{stop} --stage review --file note.md"), at="2026-11-02T12:30:00.000Z"),
            stage("build"),
            said("b", shell_call("2", f"{stop} --data 212 --field pace --file n.md"), at="2026-11-03T08:05:00.000Z"),
        )
        self.assertEqual(
            self.section(text, "Stops").splitlines(),
            ["- in review, at 2026-11-02 12:30 UTC, for the owner.", "- in build, at 2026-11-03 08:05 UTC, for data."],
        )

    def test_a_stop_after_the_mark_of_a_mend_is_listed_as_a_stop_in_mend(self):
        stop = "uv run --locked python -m sitework stop 7 --stage mend --file note.md"
        text = self.digest(
            stage("confirm"), stage("mend"), said("a", shell_call("1", stop), at="2026-11-02T12:30:00.000Z")
        )
        self.assertEqual(self.section(text, "Stops"), "- in mend, at 2026-11-02 12:30 UTC, for the owner.")

    def test_a_run_that_did_not_stop_says_so(self):
        self.assertEqual(self.section(self.digest(said("a")), "Stops"), "None.")


class TheFigures(RecordTest):
    def figures(self, text: str) -> list[str]:
        return self.section(text, "Figures").splitlines()[:3]

    def test_the_row_adds_shape_to_build_and_gives_review_the_look_back_and_every_stage(self):
        text = self.digest(
            said("a", tokens=(1, 0, 0, 0)),
            stage("shape", tokens=(10, 0, 0, 0)),
            stage("build", tokens=(0, 100, 0, 0)),
            stage("review", tokens=(0, 0, 1000, 0)),
            stage("look back", tokens=(0, 0, 0, 10000)),
            issue=None,
        )
        self.assertEqual(
            self.figures(text),
            [digest.FIGURES_HEADING, digest.FIGURES_RULE, "| - | 110 | 1,000 | 10,000 | 11,111 | no | - |"],
        )

    def test_a_mends_tokens_are_in_every_stage_and_in_no_other_figure_of_the_row(self):
        text = self.digest(
            stage("shape", tokens=(10, 0, 0, 0)),
            stage("build", tokens=(0, 100, 0, 0)),
            stage("review", tokens=(0, 0, 1000, 0)),
            stage("mend", tokens=(0, 50000, 0, 0)),
            stage("look back", tokens=(0, 0, 0, 10000)),
        )
        self.assertEqual(self.figures(text)[2], "| - | 110 | 1,000 | 10,000 | 61,110 | no | - |")

    def test_a_run_that_stopped_says_so_in_its_row(self):
        text = self.digest(said("a", shell_call("1", "uv run python -m sitework stop 7 --stage build --file n.md")))
        self.assertEqual(self.figures(text)[2].split("|")[6].strip(), "yes")

    def test_the_hours_run_from_the_last_approval_before_the_close_to_the_close(self):
        timeline = "\n".join(
            [
                "labeled\tsite-idea\t2026-11-01T08:00:00Z",
                "labeled\tapproved\t2026-11-01T09:00:00Z",
                "labeled\tapproved\t2026-11-02T09:00:00Z",
                "closed\t\t2026-11-02T14:30:00Z",
                "labeled\tapproved\t2026-11-03T00:00:00Z",
            ]
        )
        with mock.patch.object(shell, "run", return_value=timeline) as asked:
            text = self.digest(claimed(7, tokens=(1, 1, 1, 1)), issue=7)
        self.assertEqual(self.figures(text)[2], "| #7 | 0 | 0 | 0 | 4 | no | 5.5 |")
        self.assertEqual(asked.call_args.args[:2], ("gh", "api"))
        self.assertIn("issues/7/timeline", " ".join(asked.call_args.args))

    def test_an_issue_that_is_still_open_has_no_hours(self):
        with mock.patch.object(shell, "run", return_value="labeled\tapproved\t2026-11-01T09:00:00Z"):
            text = self.digest(said("a"), issue=7)
        self.assertEqual(self.figures(text)[2].split("|")[7].strip(), "-")


class TheCommand(RecordTest):
    def test_it_prints_the_digest_of_the_records_it_is_given(self):
        first = self.record("first", stage("build"))
        second = self.record("second", said("x"))
        code, printed, _ = self.run_digest(str(first), str(second))
        self.assertEqual(code, 0)
        self.assertTrue(printed.startswith("# Digest of a run\n"))
        self.assertEqual(printed, digest.digest([first, second]) + "\n")

    @staticmethod
    def github() -> mock.Mock:
        """Stands in for `shell.run` as GitHub answers with #7's timeline: approved, and closed an hour later."""
        return mock.Mock(return_value="labeled\tapproved\t2026-11-01T09:00:00Z\nclosed\t\t2026-11-01T10:00:00Z")

    def test_with_an_issue_it_names_the_issue_and_asks_github_for_its_hours(self):
        first = self.record("first", claimed(7))
        with mock.patch.object(shell, "run", self.github()):
            code, printed, _ = self.run_digest(str(first), "--issue", "7")
        self.assertEqual(code, 0)
        self.assertTrue(printed.startswith("# Digest of the run on #7\n"))
        self.assertIn("| #7 | 0 | 0 | 0 | 10 | no | 1.0 |", printed)

    def test_when_github_does_not_answer_it_prints_the_digest_without_the_hours_and_exits_1(self):
        first = self.record("first", claimed(7))
        with mock.patch.object(shell, "run", side_effect=shell.Failed("gh api: exit 1")):
            code, printed, complained = self.run_digest(str(first), "--issue", "7")
        self.assertEqual(code, 1)
        self.assertIn("| #7 | 0 | 0 | 0 | 10 | no | - |", printed)
        self.assertIn("gh api: exit 1", complained)

    def test_a_record_that_is_not_there_is_refused(self):
        code, printed, complained = self.run_digest(str(self.folder / "missing.jsonl"))
        self.assertEqual((code, printed), (1, ""))
        self.assertIn("missing.jsonl", complained)

    def test_the_usage_says_that_the_records_or_this_run_is_given(self):
        with contextlib.redirect_stdout(io.StringIO()) as printed, self.assertRaises(SystemExit):
            digest.main("digest", ["--help"])
        self.assertIn("(--this-run | RECORD [RECORD ...])", " ".join(printed.getvalue().split()))

    def test_the_records_and_this_run_are_not_both_given_and_one_of_them_has_to_be(self):
        first = self.record("first", said("a"))
        for arguments in ([], ["--this-run", str(first)]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as refused:
                digest.main("digest", arguments)
            self.assertEqual(refused.exception.code, 2, arguments)


SESSION = "5e55104d-made-up"
"""The name a made-up session goes by. A real one's is longer, and is never written here."""


class ThisRunsRecords(RecordTest):
    """A made-up folder that is laid out as the one Claude Code keeps its records in: a session's, and beside it the
    record of each fresh agent the session started."""

    def setUp(self):
        super().setUp()
        self.config = self.folder / "kept-by-claude-code"
        self.project = self.config / "projects" / "named-for-a-checkout"
        self.enterContext(
            mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.config), "CLAUDE_CODE_SESSION_ID": SESSION})
        )

    def write(self, path: Path, *lines: dict) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
        return path

    def session(self, *lines: dict) -> Path:
        return self.write(self.project / f"{SESSION}.jsonl", *lines)

    def agent(self, name: str, *lines: dict, started_by: str = "") -> Path:
        """The record of a fresh agent of the session. `started_by` is the call that started it, which the file
        beside its record names."""
        path = self.write(self.project / SESSION / "subagents" / f"agent-{name}.jsonl", *lines)
        if started_by:
            about = {"agentType": "general-purpose", "description": "Words of the run's agent", "toolUseId": started_by}
            path.with_suffix(".meta.json").write_text(json.dumps(about), encoding="utf-8")
        return path


class ThisRun(ThisRunsRecords):
    """A run finds its own records: its session's, and beside it the record of each fresh agent."""

    def test_it_finds_the_sessions_record_and_then_each_agents_record_oldest_first(self):
        session = self.session(said("a"))
        late = self.agent("a-late", said("l", at="2026-11-02T12:00:00.000Z"))
        early = self.agent("z-early", said("e", at="2026-11-02T11:00:00.000Z"))
        self.assertEqual(digest.this_run(), [session, early, late])

    def test_the_folder_is_the_one_that_holds_the_sessions_record_and_no_other_sessions_agent_is_read(self):
        self.write(self.config / "projects" / "another-checkout" / "another-session.jsonl", said("o"))
        self.write(self.project / "another-session.jsonl", said("p"))
        self.write(self.project / "another-session" / "subagents" / "agent-other.jsonl", said("q"))
        session, mine = self.session(said("a")), self.agent("mine", said("m"))
        self.assertEqual(digest.this_run(), [session, mine])

    def test_an_agents_tokens_are_counted_in_the_stage_it_was_started_in(self):
        self.session(
            said("a", tokens=(1, 0, 0, 0)),
            stage("review", tokens=(10, 0, 0, 0)),
            said("b", call("start-1", "Agent", prompt="Review the change."), tokens=(100, 0, 0, 0)),
            stage("ship", tokens=(1000, 0, 0, 0)),
        )
        reviewer = (said("r", call("start-2", "Agent", prompt="Find the page."), tokens=(5, 0, 0, 0)),)
        self.agent("reviewer", *reviewer, started_by="start-1")
        self.agent("helper", said("h", at="2026-11-02T10:30:00.000Z", tokens=(7, 0, 0, 0)), started_by="start-2")
        text = digest.digest(digest.this_run())
        self.assertEqual(
            [[row[0], row[-1]] for row in self.rows(text, "Tokens by stage")],
            [["pick up", "1"], ["review", "122"], ["ship", "1,000"], ["Total", "1,123"]],
        )

    def test_an_agent_that_marks_a_stage_itself_is_counted_in_that_one(self):
        self.session(stage("build"), said("b", call("start-1", "Agent", prompt="Look back.")))
        self.agent("looks-back", said("l"), stage("look back"), started_by="start-1")
        rows = self.rows(digest.digest(digest.this_run()), "Tokens by stage")
        self.assertEqual([[row[0], row[-1]] for row in rows], [["build", "20"], ["look back", "20"], ["Total", "40"]])

    def test_each_fresh_agent_is_listed_by_its_file_with_the_stage_it_began_in_and_its_tokens(self):
        self.session(stage("review"), said("b", call("start-1", "Agent", prompt="Review the change.")))
        self.agent("reviewer", said("r1"), said("r2"), started_by="start-1")
        self.agent("stray", said("s", at="2026-11-02T13:00:00.000Z"))
        text = digest.digest(digest.this_run())
        self.assertEqual(
            self.rows(text, "Fresh agents"), [["agent-reviewer", "review", "20"], ["agent-stray", "agent-stray", "10"]]
        )
        self.assertEqual(self.section(self.digest(said("a")), "Fresh agents"), "None was started.")

    def test_with_this_run_the_command_prints_the_digest_of_the_sessions_own_records(self):
        self.session(stage("build"))
        self.agent("one", said("x"))
        code, printed, _ = self.run_digest("--this-run")
        self.assertEqual(code, 0)
        self.assertIn("Made from 2 records", printed)
        self.assertEqual(printed, digest.digest(digest.this_run()) + "\n")

    def test_the_digest_of_this_run_names_nothing_of_the_folder_its_records_are_kept_in(self):
        self.session(stage("build"), said("b", call("start-1", "Agent", prompt="Help.")))
        self.agent("one", said("x"), started_by="start-1")
        self.agent("two", said("y"))
        _, printed, _ = self.run_digest("--this-run")
        for kept in (self.config.name, self.project.name, SESSION, "Words of the run's agent", self.folder.name):
            self.assertNotIn(kept, printed)

    def test_when_a_variable_is_not_set_it_says_which_in_one_line_and_exits_1(self):
        self.session(said("a"))
        for name in ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_SESSION_ID"):
            with mock.patch.dict(os.environ):
                del os.environ[name]
                code, printed, complained = self.run_digest("--this-run")
            self.assertEqual((code, printed), (1, ""), name)
            self.assertEqual(len(complained.strip().splitlines()), 1, complained)
            self.assertIn(name, complained)

    def test_when_the_sessions_record_is_not_there_it_says_so_in_one_line_and_exits_1(self):
        self.write(self.project / "another-session.jsonl", said("p"))
        code, printed, complained = self.run_digest("--this-run")
        self.assertEqual((code, printed), (1, ""))
        self.assertEqual(len(complained.strip().splitlines()), 1, complained)
        self.assertIn("CLAUDE_CODE_SESSION_ID", complained)
        self.assertNotIn(self.config.name, complained)

    def test_sitework_records_env_lets_other_harnesses_supply_transcripts_for_this_run(self):
        first = self.record("main", stage("build"))
        second = self.record("helper", said("h"))
        with mock.patch.dict(os.environ, {digest.RECORDS_ENV: os.pathsep.join([str(first), str(second)])}):
            self.assertEqual(digest.this_run(), [first, second])
        with mock.patch.dict(os.environ, {digest.RECORDS_ENV: str(self.folder / "missing.jsonl")}):
            with self.assertRaises(digest.NoRecord):
                digest.this_run()


class ARunAmongOthers(ThisRunsRecords):
    """A session that works one idea after another holds every run it made, and a digest is of one of them. The
    digests of the eleven runs of one session each held all the runs before it, up to 436 million tokens (#334)."""

    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(digest, "hours_to_close", return_value=None))

    @staticmethod
    def at(minute: int) -> str:
        return f"2026-11-02T{10 + minute // 60}:{minute % 60:02}:00.000Z"

    def turn(self, name: str, minute: int, tokens: int, command: str = "", printed="", failed=False) -> list[dict]:
        """A message of the session's that runs a command, and the command's result."""
        used = (tokens, 0, 0, 0)
        return [
            said(name, shell_call(name, command or "git status"), at=self.at(minute), tokens=used),
            result(name, at=self.at(minute), printed=printed, failed=failed),
        ]

    def starts(self, agent: str, minute: int) -> list[dict]:
        """The session starts a fresh agent and leaves it to run."""
        words = "Async agent launched successfully. Its end is told later."
        return [
            said(f"start {agent}", call(f"start {agent}", "Agent", prompt="Go."), at=self.at(minute), tokens=(0,) * 4),
            result(f"start {agent}", at=self.at(minute), printed=words),
        ]

    def ends(self, agent: str, minute: int, status: str = "completed") -> dict:
        line = ended(agent, self.at(minute), status)
        line["content"] = line["content"].replace("<status>", f"<tool-use-id>start {agent}</tool-use-id><status>")
        return line

    def looks_back(self, issue: int, minute: int, tokens: int) -> list[dict]:
        """The run's last stage begins, and its digest is made."""
        command = f'python -m sitework stage "look back"; python -m sitework digest --issue {issue} --this-run'
        return self.turn(f"look back at {minute}", minute, tokens, command)

    def first_begins(self) -> list[dict]:
        return [
            *self.turn("claim-7", 1, 10, "python -m sitework pickup --claim", '{\n  "issue": 7,\n  "why": "Named."\n}'),
            *self.turn("build-7", 2, 20, "python -m sitework branch 7 && python -m sitework stage build"),
        ]

    def first_run(self) -> list[dict]:
        """The run on #7: an agent that builds, which starts one of its own, and an agent that looks back."""
        self.agent("maker-7", said("m7", call("start helper-7", "Agent"), tokens=(100, 0, 0, 0)), started_by="start 7a")
        self.agent("helper-7", said("h7", at=self.at(5), tokens=(200, 0, 0, 0)), started_by="start helper-7")
        self.agent("looks-7", said("l7", at=self.at(9), tokens=(400, 0, 0, 0)), started_by="start 7b")
        return [
            *self.first_begins(),
            *self.starts("7a", 3),
            self.ends("7a", 6),
            *self.looks_back(7, 7, 40),
            *self.starts("7b", 8),
            self.ends("7b", 10),
        ]

    def second_run(self) -> list[dict]:
        """The run on #8 after it, whose claim said nothing, since its answer went to a file."""
        self.agent("maker-8", said("m8", at=self.at(33), tokens=(3000, 0, 0, 0)), started_by="start 8a")
        return [
            *self.turn("claim-8", 30, 1000, "python -m sitework pickup --claim --issue 8 > claim.json"),
            *self.turn("build-8", 31, 2000, "python -m sitework branch 8 && python -m sitework stage build"),
            *self.starts("8a", 32),
            self.ends("8a", 34),
        ]

    def counted(self, issue: int) -> tuple[str, dict[str, str], list[str]]:
        """The digest's sentence on what it counted, its tokens by stage, and its fresh agents."""
        text = digest.digest(digest.this_run(), issue)
        tokens = {row[0]: row[-1] for row in self.rows(text, "Tokens by stage")}
        agents = self.section(text, "Fresh agents")
        named = [name for name in ("maker-7", "helper-7", "looks-7", "maker-8", "stray") if f"agent-{name} " in agents]
        return text.splitlines()[3], tokens, named

    def test_of_two_runs_in_one_session_the_second_is_counted_with_its_own_agents_and_nothing_of_the_first(self):
        self.session(*self.first_run(), *self.second_run(), *self.looks_back(8, 40, 4000))
        words, tokens, agents = self.counted(8)
        self.assertEqual(tokens, {"pick up": "1,000", "build": "5,000", "look back": "4,000", "Total": "10,000"})
        self.assertEqual(agents, ["maker-8"])
        self.assertEqual(
            words,
            "It counts the run on #8 alone, from where #8 was taken up, at 2026-11-02 10:30 UTC, to the digest made at "
            "its end.",
        )

    def test_the_first_of_two_runs_is_counted_to_the_end_of_its_look_back_with_the_agents_its_agents_started(self):
        # Between two runs a session mended the site for hours, after a claim that was refused.
        refused = '{\n  "why": "The site eval ended in failure."\n}'
        mended = [
            *self.turn("again", 12, 50000, "python -m sitework pickup --claim && python -m sitework branch 8", refused),
            *self.turn("mend", 20, 60000),
        ]
        self.session(*self.turn("talk", 0, 70000), *self.first_run(), *mended, *self.second_run())
        words, tokens, agents = self.counted(7)
        self.assertEqual(tokens, {"pick up": "10", "build": "320", "look back": "440", "Total": "770"})
        self.assertEqual(agents, ["maker-7", "helper-7", "looks-7"])
        self.assertIn("at 2026-11-02 10:01 UTC, to the end of its look back, at 2026-11-02 10:10 UTC.", words)

    def test_a_run_with_no_look_back_ends_at_the_next_pick_up_whatever_that_answered(self):
        stopped = self.first_run()[:6]
        refused = self.turn("again", 12, 50000, "python -m sitework pickup --claim", '{"why": "A run is at work."}')
        self.session(*stopped, *refused, *self.turn("mend", 20, 60000), *self.second_run())
        words, tokens, _ = self.counted(7)
        self.assertEqual(tokens["Total"], "330")
        self.assertIn("to the next pick up, at 2026-11-02 10:12 UTC.", words)

    def test_what_a_session_did_after_the_run_is_not_counted_in_a_digest_made_later(self):
        # Counted to the end of its session's record, the run on #477 was 315 million tokens, and it took 104 (#334).
        agent = [*self.starts("7c", 91), self.ends("7c", 92)]
        later = [*self.turn("after", 90, 80000), *agent, *self.looks_back(7, 95, 90000)]
        self.session(*self.first_run(), *later)
        self.assertEqual(self.counted(7)[1]["Total"], "770")

    def test_a_look_back_whose_agent_failed_has_not_ended(self):
        lines = self.first_run()
        self.session(*lines[:-1], self.ends("7b", 10, "failed"), *self.turn("after", 90, 80000))
        self.assertIn("The record does not show where the run ended", self.counted(7)[0])

    def test_a_run_whose_session_files_its_record_itself_ends_there(self):
        files = "python -m sitework feedback file --run {} --title T --file w.md --digest d.md"
        for run, total in ((7, "85"), (8, "80,085")):
            with self.subTest(run=run):
                self.session(
                    *self.first_begins(),
                    *self.looks_back(7, 7, 40),
                    *self.turn("files", 9, 15, files.format(run)),
                    *self.turn("after", 90, 80000),
                )
                self.assertEqual(self.counted(7)[1]["Total"], total)

    def test_a_record_that_does_not_show_where_the_run_ended_has_the_digest_say_so(self):
        self.session(*self.first_begins(), *self.turn("after", 90, 80000))
        words, tokens, _ = self.counted(7)
        self.assertIn("**The record does not show where the run ended**", words)
        self.assertEqual(tokens["Total"], "80,030")

    def test_an_issue_taken_up_more_than_once_is_counted_from_the_last_time_and_the_digest_says_so(self):
        again = self.turn("claim-again", 50, 500, "python -m sitework pickup --claim", '{\n  "issue": 7,\n  "why": ""}')
        self.session(*self.first_run(), *again, *self.looks_back(7, 60, 600))
        words, tokens, agents = self.counted(7)
        self.assertEqual((tokens["Total"], agents), ("1,100", []))
        self.assertTrue(words.endswith("#7 was taken up 2 times in this record, and this counts the last alone."))

    def test_a_record_that_does_not_say_where_the_run_begins_gives_no_figure_as_the_runs(self):
        unsaid = self.turn("claim-9", 70, 1, "python -m sitework pickup --claim > claim.json")
        # The branch that a refused claim's command names was never made.
        both = "python -m sitework pickup --claim --issue 6 && python -m sitework branch 6"
        refused = self.turn("claim-6", 70, 1, both, '{"why": "A run is at work."}')
        for issue, more in ((9, []), (8, unsaid), (6, refused)):
            with self.subTest(issue=issue):
                self.session(*self.first_run(), *self.second_run(), *more)
                text = digest.digest(digest.this_run(), issue)
                self.assertIn(f"Where the run on #{issue} begins and ends could not be told", text)
                self.assertIn(f"| #{issue} | - | - | - | - | - | - |", text)

    def test_a_run_carried_on_after_its_look_back_is_counted_to_its_later_one(self):
        # A run whose stop is answered in the session that made it can go on with no new claim.
        self.agent("maker-8", said("m8", at=self.at(22), tokens=(3000, 0, 0, 0)), started_by="start 8a")
        carried = [
            *self.turn("build-again", 20, 500, "python -m sitework stage build"),
            *self.starts("8a", 21),
            self.ends("8a", 23),
        ]
        ended = [*self.starts("8b", 41), self.ends("8b", 42), *self.turn("after", 90, 80000)]
        again = self.looks_back(7, 40, 600)
        for more, total, words in (
            (again, "4,870", "to the digest made at its end."),
            ([*again, *ended], "4,870", "to the end of its look back, at 2026-11-02 10:42 UTC."),
            (self.turn("after", 90, 80000), "84,270", "The record does not show where the run ended"),
        ):
            with self.subTest(words=words):
                self.session(*self.first_run(), *carried, *more)
                counted, tokens, agents = self.counted(7)
                self.assertEqual((tokens["Total"], agents[-1]), (total, "maker-8"))
                self.assertIn(words, counted)

    def test_an_agent_that_nothing_says_who_started_is_left_out_and_told_where_it_could_be_of_another_run(self):
        talk, run = self.turn("talk", 0, 70000), self.first_run()
        claim = "python -m sitework pickup --claim"
        again, other = (self.turn(f"claim-{n}", 50, 500, claim, f'"issue": {n}') for n in (7, 8))
        for name, minute, lines, counted in (
            ("in the only run", 5, [*talk, *run], True),
            ("before its claim", 0, [*talk, *run], False),
            ("after its look back", 60, [*run, *self.turn("after", 90, 80000)], False),
            ("in one of two runs", 5, [*run, *other], False),
            ("in one of two runs on the issue", 55, [*run, *again, *self.looks_back(7, 60, 600)], False),
        ):
            with self.subTest(name):
                self.agent("stray", said("s", at=self.at(minute), tokens=(700000, 0, 0, 0)))
                self.session(*lines)
                words, _, agents = self.counted(7)
                self.assertEqual(("stray" in agents, "which run started them: 1." in words), (counted, not counted))

    def test_a_claim_that_failed_is_not_where_a_branch_made_much_later_begins(self):
        failed = self.turn("claim-7", 1, 10, "python -m sitework pickup --claim", "gh: no network", failed=True)
        branch = self.turn("build-7", 30, 20, "python -m sitework branch 7 && python -m sitework stage build")
        self.session(*failed, *self.turn("talk", 10, 70000), *branch, *self.looks_back(7, 40, 40))
        words, tokens, _ = self.counted(7)
        self.assertEqual(tokens["Total"], "60")
        self.assertIn("at 2026-11-02 10:30 UTC,", words)

    def test_a_claim_that_says_nothing_before_the_runs_own_does_not_hide_where_the_run_begins(self):
        self.session(*self.turn("unsaid", 0, 5, "python -m sitework pickup --claim > claim.json"), *self.first_run())
        self.assertEqual(self.counted(7)[1]["Total"], "770")

    def test_a_run_whose_record_holds_no_claim_begins_at_its_first_stage(self):
        self.session(
            *self.turn("talk", 0, 70000),
            *self.turn("build", 2, 20, "python -m sitework stage build"),
            *self.looks_back(7, 7, 40),
        )
        words, tokens, _ = self.counted(7)
        self.assertEqual(tokens["Total"], "60")
        self.assertIn("from its first stage, at 2026-11-02 10:02 UTC,", words)

    def test_a_message_in_which_the_next_run_begins_is_that_runs_alone(self):
        # A message is several lines of the record, and its call is in the last of them.
        second = self.second_run()
        words = said("claim-8", {"type": "text", "text": "Next."}, at=self.at(29), tokens=(1000, 0, 0, 0))
        self.session(*self.first_begins(), words, *second)
        self.assertEqual(self.counted(7)[1]["Total"], "30")


if __name__ == "__main__":
    unittest.main()
