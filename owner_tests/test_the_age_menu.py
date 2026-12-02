"""The Age menu: the newest board narrowed to the repositories made lately, or long ago. Sentence 53 of the owner's
tests."""

import re
import unittest
from datetime import date

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, board, heading, names, open_rows, rows, the_day

NONE_SHOWN = re.compile(r"No repository on this board matches")
"""What the board says in place of its rows when the filters leave none."""

OFFERED = re.compile(r"^(.+) \((\d+)\)$")
"""An age the menu offers, with its count of the board's repositories: "Under 3 months old (84)"."""


def of_the_age(words: str, created: date, day: date) -> bool:
    """Whether a repository created on `created` is of the age the menu names in `words`, on the board of `day`. Each
    age is counted to the board day in whole days: under 3 months old is 90 days or less, under a year old 365 days or
    less, and 5 years old or more is created on or before the same date five years before."""
    days = (day - created).days
    if words == "Under 3 months old":
        return days <= 90
    if words == "Under a year old":
        return days <= 365
    if words == "5 years old or more":
        five = (
            day.replace(year=day.year - 5, day=28)
            if (day.month, day.day) == (2, 29)
            else day.replace(year=day.year - 5)
        )
        return created <= five
    raise AssertionError(f"the menu offers an age no sentence names: {words}")


class TheAgeMenu(Scenario):
    def test_choosing_an_age_shows_only_the_repositories_of_that_age_as_many_as_the_menu_says(self):
        """Sentence 53. The Age menu at the end of All and New offers Any age and three ages, each with its count. For
        each age, choosing it leaves as many rows as the menu says, and All says that many too. Each row left, once
        opened, gives a Created day of that age, counted to the board's own day, which its heading names. An age that
        none is of leaves no row, and the board says that nothing matches. On the made-up boards, the rows left are
        those of the newest file whose `created_at` is of that age, in rank order."""
        page = self.reader()
        self.visit(page)
        self.given(rows(page).count(), "the newest board lists no repository")
        menu = page.get_by_role("combobox", name="Age", exact=True)
        self.given(menu.count(), "the newest board offers no Age menu, since none of its rows says when it was made")
        day = the_day(heading(page).inner_text())
        offered = [words.strip() for words in menu.get_by_role("option").all_inner_texts()]
        self.assertEqual(offered[0], "Any age")
        ages = [OFFERED.fullmatch(words) for words in offered[1:]]
        self.assertEqual([age[1] for age in ages], ["Under 3 months old", "Under a year old", "5 years old or more"])
        everything = len(names(page))
        for age in ages:
            words, count = age[1], int(age[2])
            with self.subTest(words):
                # Each age from the board as it opens, so that a row opened for one age is not closed for the next.
                self.visit(page)
                menu.select_option(label=age[0])
                expect(rows(page)).to_have_count(count)
                expect(page.get_by_role("button", name=re.compile(r"^All\s*\d+$"))).to_have_text(
                    re.compile(rf"^All\s*{count}$")
                )
                if self.site.boards:
                    newest = self.site.boards[0]
                    expected = [
                        row["full_name"]
                        for row in newest["rows"]
                        if row.get("created_at") and of_the_age(words, date.fromisoformat(row["created_at"][:10]), day)
                    ]
                    self.assertEqual(names(page), expected)
                if not count:
                    expect(page.get_by_text(NONE_SHOWN)).to_be_visible()
                    continue
                open_rows(rows(page))
                # The facts of every row shown, in one reading: a row the filter hides gives none.
                terms = board(page).get_by_role("term").all_inner_texts()
                given = board(page).get_by_role("definition").all_inner_texts()
                created = [the_day(value) for term, value in zip(terms, given, strict=True) if term == "Created"]
                self.assertEqual(len(created), count)
                self.assertTrue(all(of_the_age(words, made, day) for made in created), created)
        menu.select_option(label="Any age")
        expect(rows(page)).to_have_count(everything)


if __name__ == "__main__":
    unittest.main()
