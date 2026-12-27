"""A line of prose a change adds keeps its paragraph's wrap, and writes a size as `N px`: `python -m sitework prose`.

The review of #34 found a line its change added that ran past its paragraph's wrap, and sizes written as "768px"
where the design note writes "768 px" (#131). Each test commits a change to a git repository of its own, in a
temporary folder, and reads what the command names.
"""

from unittest import mock

from test_sitework_guard import RepositoryTest, said

from sitework import prose, shell

DOC = "docs/a.md"
NONE = "no line of prose the change adds, committed or not, breaks its wrap or writes a size without its space"


def line(width: int, start: str = "A line") -> str:
    """A line of words exactly `width` characters long."""
    return (start + " of words" * width)[: width - 1] + "."


def wrapped(width: int) -> str:
    """The message for a line of `width` characters in a paragraph wrapped at 80."""
    return f"{width} characters, where its paragraph is wrapped at 80"


class TheProse(RepositoryTest):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(shell, "ROOT", self.root))

    def prose(self, before: str, after: str) -> tuple[int, list[str]]:
        """What the command says of a change that turns the document from `before` into `after`."""
        self.on_main({DOC: before})
        self.commit({DOC: after})
        return said(prose.main, "prose")

    def test_an_added_line_longer_than_its_paragraph_s_unchanged_lines_is_named(self):
        # A paragraph wrapped at 90 is held to its own width, and not to 80.
        older = [line(90, "First"), line(60, "Second")]
        for width, named in ((90, []), (91, [f"{DOC}:2: 91 characters, where its paragraph is wrapped at 90"])):
            with self.subTest(width=width):
                before = "\n".join(older) + "\n"
                after = "\n".join([older[0], line(width), older[1]]) + "\n"
                self.assertEqual(self.prose(before, after), (1 if named else 0, named or [NONE]))

    def test_an_added_line_is_named_past_80_characters_and_not_at_80_though_its_older_lines_are_shorter(self):
        # A paragraph the change wrote whole has no older line, and is held to 80. A paragraph's older lines end
        # where a word does, so a short one among them does not narrow its wrap either.
        added = [line(80, "One"), line(81, "Two")]
        for older in ([], [line(40)]):
            with self.subTest(older=older):
                before = "\n".join(["Before.", "", *older]) + "\n"
                after = "\n".join(["Before.", "", *added, *older]) + "\n"
                self.assertEqual(self.prose(before, after), (1, [f"{DOC}:4: {wrapped(81)}"]))

    def test_a_table_row_a_heading_a_fenced_block_s_line_and_a_line_with_a_word_past_80_are_not_named(self):
        long = " ".join(["words"] * 20)
        word = "x" * 81
        after = "\n".join(
            [
                "Before.",
                "",
                f"| a | {long} |",
                f"## A heading {long}",
                "",
                "```",
                f"a code line {long}",
                "```",
                "",
                f"  [{word}](https://example.com/{word})",
                "",
                "Held by",
                f"and `tests/{word}.py`.",
                "",
            ]
        )
        self.assertEqual(self.prose("Before.\n", after), (0, [NONE]))

    def test_a_line_that_was_too_long_and_that_the_change_only_shortened_is_not_named(self):
        # Taking one word out of a line another change had left at 90 characters failed the check (#571).
        words = " ".join(["words"] * 15)
        for after, named in ((f"{words[:-6]}", 0), (f"{words} more", 1), (" ".join(["other"] * 14), 1)):
            with self.subTest(after=after):
                self.assertEqual(self.prose(f"Before.\n\n{words}\n", f"Before.\n\n{after}\n")[0], named)

    def test_a_long_line_taken_out_excuses_one_new_line_and_none_when_no_wrap_held_it(self):
        long, row = " ".join(["words"] * 15), "| " + " ".join(["words"] * 15) + " |"
        for before, after, named in ((long, f"{long[:-6]}\n{long[:-6]}", 1), (row, long, 1)):
            with self.subTest(before=before):
                lines = self.prose(f"Before.\n\n{before}\n", f"Before.\n\n{after}\n")[1]
                self.assertEqual(len([line for line in lines if "characters" in line]), named)

    def test_12px_in_an_added_line_of_prose_is_named_and_12px_in_inline_code_and_12_px_are_not(self):
        after = "Before.\n\nA gap of 12px here.\n\nCSS writes `gap: 12px` and the note 12 px.\n"
        named = [f"{DOC}:3: writes 12px, where the design note writes 12 px"]
        self.assertEqual(self.prose("Before.\n", after), (1, named))

    def test_a_line_the_change_did_not_add_is_never_named_though_it_breaks_both(self):
        broken = line(95) + " At 12px."
        after = broken + "\nAn added line.\n"
        self.assertEqual(self.prose(broken + "\n", after), (0, [NONE]))

    def test_prose_reads_a_line_not_yet_committed(self):
        # Run before the first commit, the check read only what was committed, and said all was well of a
        # document whose new lines were not (#362).
        self.on_main({DOC: "Before.\n"})
        (self.root / DOC).write_text("Before.\n\nA gap of 12px here.\n", encoding="utf-8", newline="\n")
        named = [f"{DOC}:3: writes 12px, where the design note writes 12 px"]
        self.assertEqual(said(prose.main, "prose"), (1, named))
