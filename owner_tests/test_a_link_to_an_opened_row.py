"""A link to an opened row, copied, and where it leads. Sentence 60 of the owner's tests."""

import unittest
from urllib.parse import urlsplit

from playwright.sync_api import expect

from owner_tests.scenario import Scenario, heading, names, open_row, opened_rows, rows, the_day

KEEPS_WHAT_IS_COPIED = (
    "Object.defineProperty(navigator, 'clipboard', {value: {writeText: async (value) => { window.copied = value; }}})"
)
"""A clipboard that keeps what the page writes to it where the scenario can read it, and touches no other."""


class TheLinkToARow(Scenario):
    def test_copy_link_to_this_row_copies_an_address_that_opens_the_same_board_with_the_row_opened(self):
        """Sentence 60. A reader 1440 pixels wide, whose clipboard keeps what the page writes to it, opens the first
        row of the root, which shows the newest board, and presses "Copy link to this row". The address copied is on
        risingrepos.com, at the board day's own address, the day the root's heading names, and not at the root's. A
        new reader who opens its path and its query on the site being read comes to that board day's board, with one
        row opened, of the same repository."""
        page = self.reader()
        page.add_init_script(KEEPS_WHAT_IS_COPIED)
        self.visit(page)
        self.given(rows(page).count(), "the newest board lists no repository")
        name = names(page)[0]
        day = the_day(heading(page).inner_text())
        row = rows(page).first
        open_row(row)
        row.get_by_role("button", name="Copy link to this row", exact=True).click()
        page.wait_for_function("() => window.copied !== undefined")
        copied = urlsplit(page.evaluate("window.copied"))
        self.assertEqual(
            (copied.scheme, copied.netloc, copied.path), ("https", "risingrepos.com", f"/days/{day.isoformat()}/")
        )
        shared = self.reader()
        self.visit(shared, f"{copied.path}?{copied.query}")
        self.assertEqual(the_day(heading(shared).inner_text()), day)
        opened = opened_rows(shared)
        expect(opened).to_have_count(1)
        expect(opened.get_by_role("rowheader").first).to_contain_text(name)


if __name__ == "__main__":
    unittest.main()
