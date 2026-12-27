"""The two sections beside a board: Climbing steadily and Just launched (AndrewGodlewsky/RisingRepos#505, #619).

A board day's file lists them beside its rows, as repositories the board does not rank, each for a reason of its own.
The example's board day of 2026-11-09 lists one item in each, and that of 2026-11-08 none.
"""

import shutil
import unittest
from dataclasses import replace
from unittest import mock

from helpers import BuildTest, read_json

from sitebuild import board_day_page, sections
from sitebuild.formatting import hours_old


def only(element, tag: str, kind: str | None = None):
    """The one element with the tag `tag` inside `element`, or the one of them of the class `kind`."""
    (found,) = [found for found in element.all(tag) if kind is None or kind in found.classes()]
    return found


class TheSections(BuildTest):
    def sections(self, page) -> dict[str, dict]:
        """Each section by its heading, with the reason for the list and each repository in the file's order."""
        shown = {}
        for beside in [element for element in page.all("div") if "beside" in element.classes()]:
            for section in beside.all("section"):
                heading = only(section, "h2")
                shown[heading.children[0].strip()] = {
                    "why": only(section, "p", "why").text(),
                    "items": [(only(item, "a").attrs["href"], item.text()) for item in only(section, "ol").all("li")],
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

    def test_the_day_bar_opens_each_section_by_name_and_count_with_just_launched_immediately_before_search(self):
        """The buttons and the links for a reader with scripts off lead to the same lists. No repository name or
        explanation takes up room above the board while the lists are closed."""
        board = read_json(self.board_file())
        second = {**board["climbing"][0], "github_id": 900000099, "full_name": "someone/another-climber"}
        self.write_board({**board, "climbing": [*board["climbing"], second]})
        pages = self.build_pages()
        for path in ("index.html", board_day_page("2026-11-09")):
            with self.subTest(path):
                bar = only(pages[path], "div", "strip")
                wrap = only(bar, "div", "wrap")
                nav, buttons, search = [part for part in wrap.all() if part.parent is wrap]
                self.assertEqual(nav.attrs["aria-label"], "Board days")
                self.assertEqual(search.attrs["role"], "search")
                self.assertEqual(only(search, "input").attrs["id"], "day-q")
                self.assertEqual(
                    [button.heard() for button in buttons.all("button")],
                    ["Climbing steadily 2 listed", "Just launched 1 listed"],
                )
                lists = only(pages[path], "div", "beside")
                self.assertEqual(lists.text(), " ".join(section.text() for section in lists.all("section")))
                for button, link, section in zip(
                    buttons.all("button"), buttons.all("a"), lists.all("section"), strict=True
                ):
                    heading = only(section, "h2")
                    self.assertEqual(button.heard(), heading.text() + " listed")
                    self.assertEqual(button.attrs["popovertarget"], section.attrs["id"])
                    self.assertEqual(link.attrs["href"], "#" + section.attrs["id"])
                    self.assertEqual(link.heard(), button.heard())
                    self.assertEqual(section.attrs["popover"], "auto")
                    self.assertEqual(section.attrs["aria-labelledby"], heading.attrs["id"])
                    close = only(section, "button")
                    self.assertEqual(close.attrs["popovertarget"], section.attrs["id"])
                    self.assertEqual(close.attrs["popovertargetaction"], "hide")
                    self.assertEqual(only(only(section, "p", "note"), "a").attrs["href"], "/how-it-works/#beside")

    def test_a_section_its_file_gives_empty_shows_nothing_and_a_board_day_with_both_empty_shows_neither(self):
        board = read_json(self.board_file())
        self.write_board({**board, "climbing": []})
        pages = self.build_pages()
        self.assertEqual(list(self.sections(pages[board_day_page("2026-11-09")])), ["Just launched"])
        buttons = only(pages["index.html"], "div", "section-links")
        self.assertEqual(only(buttons, "button").heard(), "Just launched 1 listed")
        self.assertEqual(only(buttons, "a").heard(), "Just launched 1 listed")
        self.assertNotIn("Climbing steadily", pages[board_day_page("2026-11-09")].body_text())
        empty = pages[board_day_page("2026-11-08")]
        self.assertEqual(self.sections(empty), {})
        self.assertFalse([element for element in empty.all() if "beside" in element.classes()])
        self.assertFalse([button for button in empty.all("button") if "popovertarget" in button.attrs])
        self.assertNotIn("Just launched", empty.body_text())

    def test_a_board_day_says_the_same_of_its_sections_after_a_rule_that_chose_them_changes(self):
        """#626: every deploy writes every board day's page again, so a page that worded today's rules would state a
        figure its repositories were not chosen by once a rule changed."""
        page = board_day_page("2026-11-09")
        before = self.sections(self.build_pages()[page])
        shutil.rmtree(self.out)
        climbing = replace(sections.CLIMBING, start_stars=20_000, days=3, gained=5_000, forks=40)
        launched = replace(sections.LAUNCHED, hours=72, stars=900, forks=25)
        with mock.patch.multiple(sections, CLIMBING=climbing, LAUNCHED=launched):
            after = self.sections(self.build_pages()[page])
        self.assertEqual(len(before), 2)
        self.assertEqual(after, before)

    def test_the_reason_a_section_gives_on_a_board_day_states_no_figure(self):
        """#626: the reasons are fixed when sitebuild/sections.py is read, so a figure written into one there, by hand
        or from the rules, is not one the test above can change."""
        shown = self.sections(self.build_pages()[board_day_page("2026-11-09")])
        self.assertEqual(len(shown), 2)
        for heading, section in shown.items():
            with self.subTest(heading):
                self.assertNotRegex(section["why"], r"\d")


class TheHoursOld(unittest.TestCase):
    def test_a_launch_is_as_many_hours_old_as_whole_hours_from_its_creation_to_its_reading_rounded_half_up(self):
        """P12: a number is rounded half up, as a reader rounds it. At 42.5 hours half up gives 43, where rounding half
        to even, as Python's `round` does, gives 42, and cutting the fraction off gives 42 too."""
        created = "2026-11-08T03:00:00Z"
        for fetched, hours in (("2026-11-09T21:29:59Z", 42), ("2026-11-09T21:30:00Z", 43)):
            with self.subTest(fetched):
                self.assertEqual(hours_old({"created_at": created, "fetched_at": fetched}), hours)
