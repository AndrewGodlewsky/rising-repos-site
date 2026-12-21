"""The two sections beside a board: Climbing steadily and Just launched (AndrewGodlewsky/RisingRepos#505, #619).

A board day's file lists them beside its rows, as repositories the board does not rank, each for a reason of its own.
The example's board day of 2026-11-09 lists one item in each, and that of 2026-11-08 none.
"""

import unittest

from helpers import BuildTest, read_json

from sitebuild import board_day_page
from sitebuild.formatting import hours_old


def only(element, tag: str, kind: str | None = None):
    """The one element with the tag `tag` inside `element`, or the one of them of the class `kind`."""
    (found,) = [found for found in element.all(tag) if kind is None or kind in found.classes()]
    return found


class TheSections(BuildTest):
    def sections(self, page) -> dict[str, dict]:
        """Each section a board day's page shows beside its board, by the name its heading gives it: its summary as
        a screen reader hears it, whether it opens closed, what its summary shows, the sentence on why a repository
        is there, and each of its repositories as its link and all its text, in order."""
        shown = {}
        for beside in [element for element in page.all("div") if "beside" in element.classes()]:
            for section in beside.all("section"):
                details = only(section, "details")
                summary = only(details, "summary")
                heading = only(summary, "h2")
                shown[heading.children[0].strip()] = {
                    "heard": summary.heard(),
                    "closed": "open" not in details.attrs,
                    "shown": summary.text(),
                    "why": only(details, "p", "why").text(),
                    "items": [(only(item, "a").attrs["href"], item.text()) for item in only(details, "ol").all("li")],
                }
        return shown

    def test_a_board_day_shows_each_section_under_its_own_heading_before_its_board_and_none_of_them_as_a_row(self):
        """Each item carries what its section shows of why it is listed: what a repository climbing steadily gained over
        the 2 days and the forks it gained over them, and how many hours old a launch was when it was read, from
        `created_at` to `fetched_at`, as the issue asks a page to say. Neither shows a rank or a score of the board:
        an item's text is its name, its language and description, and its figures, and nothing else."""
        page = self.build_pages()[board_day_page("2026-11-09")]
        sections = self.sections(page)
        self.assertEqual(list(sections), ["Climbing steadily", "Just launched"])
        self.assertEqual(
            sections["Climbing steadily"]["items"],
            [
                (
                    "https://github.com/rising-repos-example/steady-climber",
                    "rising-repos-example/steady-climber Rust · A made-up library that has gained about the same stars"
                    " every day for months. +2,200 stars in 2 days · +24 forks · 74,000 stars",
                )
            ],
        )
        # Created at 03:12:45 on 8 November and read at 21:40:02 on 9 November: 42 hours and 27 minutes.
        self.assertEqual(
            sections["Just launched"]["items"],
            [
                (
                    "https://github.com/rising-repos-example/fresh-launch",
                    "rising-repos-example/fresh-launch TypeScript · A made-up tool, released the day before the board"
                    " day. 42 hours old · 31 forks · 640 stars",
                )
            ],
        )
        for name, section in sections.items():
            with self.subTest(name):
                self.assertTrue(section["why"].endswith("."), section["why"])
        board_names = [row.all("a")[0].attrs["href"] for row in page.rows()]
        self.assertEqual(len(board_names), len(read_json(self.board_file())["rows"]))
        self.assertFalse({href for section in sections.values() for href, _ in section["items"]} & set(board_names))
        order = [element for element in page.one("main").all() if element.tag in ("h2", "table")]
        board = next(place for place, element in enumerate(order) if "chart" in element.classes())
        headings = [place for place, element in enumerate(order) if element.children[0].strip() in sections]
        self.assertEqual(len(headings), 2)
        self.assertLess(max(headings), board, "each section comes before the board")

    def test_each_section_opens_closed_on_a_line_with_its_name_its_count_and_its_repositories_names(self):
        """So that the sections take a line or two above the board and little of the first screen from it: each is a
        disclosure that opens with no script, closed, and its summary says what it is, how many it lists, and their
        names, which a screen reader does not hear twice, since the list holds them."""
        board = read_json(self.board_file())
        second = {**board["climbing"][0], "github_id": 900000099, "full_name": "someone/another-climber"}
        self.write_board({**board, "climbing": [*board["climbing"], second]})
        sections = self.sections(self.build_pages()[board_day_page("2026-11-09")])
        self.assertEqual(
            {name: (section["closed"], section["shown"], section["heard"]) for name, section in sections.items()},
            {
                "Climbing steadily": (
                    True,
                    "Climbing steadily 2 listed steady-climber, another-climber",
                    "Climbing steadily 2 listed",
                ),
                "Just launched": (True, "Just launched 1 listed fresh-launch", "Just launched 1 listed"),
            },
        )

    def test_a_section_its_file_gives_empty_shows_nothing_and_a_board_day_with_both_empty_shows_neither(self):
        board = read_json(self.board_file())
        self.write_board({**board, "climbing": []})
        pages = self.build_pages()
        self.assertEqual(list(self.sections(pages[board_day_page("2026-11-09")])), ["Just launched"])
        self.assertNotIn("Climbing steadily", pages[board_day_page("2026-11-09")].body_text())
        empty = pages[board_day_page("2026-11-08")]
        self.assertEqual(self.sections(empty), {})
        self.assertFalse([element for element in empty.all() if "beside" in element.classes()])
        self.assertNotIn("Just launched", empty.body_text())


class TheHoursOld(unittest.TestCase):
    def test_a_launch_is_as_many_hours_old_as_whole_hours_from_its_creation_to_its_reading_rounded_half_up(self):
        """P12: a number is rounded half up, as a reader rounds it. At 42.5 hours half up gives 43, where rounding half
        to even, as Python's `round` does, gives 42, and cutting the fraction off gives 42 too."""
        created = "2026-11-08T03:00:00Z"
        for fetched, hours in (("2026-11-09T21:29:59Z", 42), ("2026-11-09T21:30:00Z", 43)):
            with self.subTest(fetched):
                self.assertEqual(hours_old({"created_at": created, "fetched_at": fetched}), hours)
