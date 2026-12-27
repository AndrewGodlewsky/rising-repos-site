"""The new repositories of each board day, on History. Sentence 76 of the owner's tests."""

import re
import unittest

from playwright.sync_api import Locator, Page, expect

from owner_tests.scenario import PHONE, Scenario, heading, number

COUNTED = re.compile(r": ([\d,]+) repositor(?:y|ies)(?: ?([\d,]+) new)?")
"""What a day's link on History gives a screen reader: its count of repositories, and how many were new where that
can be told."""

FILL = "link => getComputedStyle(link).backgroundColor"
"""The colour a day's cell paints over the page."""

SEEN = """link => {
  const walk = document.createTreeWalker(link, NodeFilter.SHOW_TEXT), range = document.createRange(), seen = [];
  while (walk.nextNode()) {
    range.selectNodeContents(walk.currentNode);
    let box = range.getBoundingClientRect(), clipped = !box.width;
    for (let part = walk.currentNode.parentElement; part !== link; part = part.parentElement) {
      const room = part.getBoundingClientRect();
      if (getComputedStyle(part).overflow === 'hidden' && room.width <= 1) clipped = true;
    }
    if (!clipped) seen.push(walk.currentNode.data.trim());
  }
  return seen.filter(Boolean);
}"""
"""The words on the screen in a day's cell, without those that only a screen reader is given."""


def step_of(count: int, legend: list[str]) -> int:
    """Which of the legend's four steps, "under 60", "60–79", "80–99", and "100 or more", holds a count."""
    least = [int(re.match(r"\d+", words)[0]) for words in legend[1:]]
    return sum(count >= first for first in least)


class TheNewOnHistory(Scenario):
    def steps(self, page: Page) -> list[str]:
        """The four steps of the legend that show on the screen."""
        said = page.get_by_role("main").get_by_text(re.compile(r"^(under \d+|\d+–\d+|\d+ or more)$"))
        return [part.inner_text() for part in said.all() if part.is_visible()]

    def days(self, page: Page) -> Locator:
        return page.get_by_role("main").get_by_role("link").filter(has_text=COUNTED)

    def assertDaysShow(self, page: Page, which: int):
        """Each day that has the count shows it, the total being the first a screen reader hears and the new ones the
        second, and two days are of one shade just when the legend puts their counts in one step."""
        legend, fills = self.steps(page), {}
        self.assertEqual(len(legend), 4, legend)
        for link in self.days(page).all():
            said = COUNTED.search(" ".join(link.text_content().split()))
            if not said[which] or not number(said[1]):
                continue
            self.assertIn(said[which], link.evaluate(SEEN), said[0])
            fills.setdefault(step_of(number(said[which]), legend), set()).add(link.evaluate(FILL))
        self.given(fills, "no day of History has the count")
        self.assertTrue(all(len(fill) == 1 for fill in fills.values()), fills)
        self.assertEqual(len(set.union(*fills.values())), len(fills), fills)

    def test_on_a_phone_new_on_history_shows_and_shades_each_days_count_of_new_and_back_brings_the_total_back(self):
        """Sentence 76. On a phone, History is reached from the site's bar. Each day shows its count of repositories
        and is shaded by it, in the legend's steps. New is pressed: each day whose new repositories can be told shows
        how many there were, shaded by that in the legend's new steps. Back shows the total again."""
        page = self.reader(width=PHONE)
        self.visit(page)
        page.get_by_role("banner").get_by_role("link", name="History").click()
        expect(heading(page)).to_have_text("History")
        total = self.steps(page)
        self.assertDaysShow(page, 1)
        new = page.get_by_role("button", name="New", exact=True)
        new.click()
        expect(new).to_have_attribute("aria-pressed", "true")
        self.assertNotEqual(self.steps(page), total)
        self.assertDaysShow(page, 2)
        page.go_back()
        expect(page.get_by_role("button", name="Total", exact=True)).to_have_attribute("aria-pressed", "true")
        self.assertEqual(self.steps(page), total)
        self.assertDaysShow(page, 1)


if __name__ == "__main__":
    unittest.main()
