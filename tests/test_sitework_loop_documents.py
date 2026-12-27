"""The feedback loop's documents say only what its scripts do.

A run of the loop follows docs/feedback-loop/README.md and the briefs beside it, with nobody watching. A command
those documents name that the scripts do not have, or a word of the verdicts that the brief spells otherwise than
`sitework loop verdicts` reads it, would stop a run or let a wrong verdict through.
"""

import contextlib
import io
import re
import unittest

from helpers import ROOT

from sitework import check, loop, rules
from sitework.__main__ import COMMANDS

LOOP_DOCS = ROOT / "docs" / "feedback-loop"

AGENTS = ROOT / ".claude" / "agents"
"""Where the types of agent a run of the loop starts are defined."""

NAMED = re.compile(r"(?:python -m sitework|`sitework) ([a-z][a-z-]*)(?: ([a-z][a-z-]*))?")
"""A command as a document names it, with the word after it, which for `loop` is the step."""


class TheLoopsDocuments(unittest.TestCase):
    def test_the_assess_brief_names_every_word_the_verdicts_check_reads(self):
        text = (LOOP_DOCS / "assess.md").read_text(encoding="utf-8")
        for word in (*rules.VERDICTS, *rules.GRADES, *rules.STILL_TRUE, "needs_owner", "why_grouped", "lead"):
            with self.subTest(word=word):
                self.assertIn(f"`{word}`", text)

    def test_the_loop_s_readme_names_every_step_s_command(self):
        named = set(NAMED.findall((LOOP_DOCS / "README.md").read_text(encoding="utf-8")))
        for step in ("start", "verdicts", "record", "post", "land", "follow", "close", "end"):
            with self.subTest(step=step):
                self.assertIn(("loop", step), named)

    def test_each_agent_a_run_starts_is_one_of_the_loop_s_own_types_with_its_tools_named(self):
        # An agent of the default type reads every tool's instructions on every turn: on 28 November 2026 one began
        # at 48,061 tokens, and one of the loop's own at 18,300. A type with no tools line is given every tool again.
        named = set(re.findall(r"`(loop-[a-z]+)`", (LOOP_DOCS / "README.md").read_text(encoding="utf-8")))
        self.assertEqual(named, {"loop-grader", "loop-implementer", "loop-reviewer"})
        for name in sorted(named):
            with self.subTest(agent=name):
                text = (AGENTS / f"{name}.md").read_text(encoding="utf-8")
                self.assertRegex(text, rf"(?m)^name: {name}$")
                self.assertRegex(text, r"(?m)^tools: \S")

    def test_the_review_brief_has_the_two_lines_land_reads(self):
        form = (LOOP_DOCS / "review.md").read_text(encoding="utf-8")
        self.assertRegex(form, r"(?m)^Verdict: pass$")
        self.assertRegex(form, r"(?m)^Commit: ")

    def test_the_implementer_is_told_the_loop_s_check(self):
        self.assertIn("sitework check --loop", (LOOP_DOCS / "implement.md").read_text(encoding="utf-8"))

    def test_the_implementer_is_told_of_every_step_of_the_loop_s_check(self):
        # The step that reads the prose was added to the check and not to the brief (#303).
        text = " ".join((LOOP_DOCS / "implement.md").read_text(encoding="utf-8").split())
        steps = check.steps(None, False, [], touched=["tests/test_a.py", "owner_tests/test_a.py"], loop=189)
        for name, _ in steps:
            with self.subTest(step=name):
                self.assertIn(name, text)

    def test_the_implementer_writes_the_refs_line_land_reads_a_group_s_lead_from(self):
        # `sitework loop land` takes the first number of each commit's `Refs` line as its group's lead, and wants a
        # passing review on each.
        self.assertIn("Refs #<lead>, #<member>", (LOOP_DOCS / "implement.md").read_text(encoding="utf-8"))

    def test_every_command_a_loop_document_names_is_one_the_scripts_have(self):
        for document in sorted(LOOP_DOCS.glob("*.md")):
            for command, step in NAMED.findall(document.read_text(encoding="utf-8")):
                with self.subTest(document=document.name, command=command, step=step):
                    self.assertIn(command, COMMANDS)
                    if command == "loop":
                        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as ended:
                            loop.main("loop", [step, "--help"])
                        self.assertEqual(ended.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
