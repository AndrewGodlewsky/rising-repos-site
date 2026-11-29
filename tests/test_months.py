"""A page for each month that is over, of the repositories on the most of its boards (#320).

The owner decided on 29 November 2026 that the order, by how many of the month's boards a repository was on, then by
its best rank there, then by its name, is a sort by a fact the files give and not a rank the site makes (B1), and that a
month has no page until it is over. These build the example's two November boards with boards of their own written
before them, so that October is over and November is not.
"""

import json
import re
import xml.etree.ElementTree as ET
from datetime import date, timedelta

from helpers import BuildTest, read_json, write_json

from sitebuild import DAYS, SITE

NEWEST = "2026-11-09"
OCTOBER = "months/2026-10/index.html"


class TheMonthPages(BuildTest):
    def add_board(self, day: str, rows: list[dict]) -> None:
        """Write a board day `day`, in the index, with `rows` for its rows in their order, ranked from 1, made from the
        newest board's file, and published the day after it."""
        following = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
        ranked = [{**row, "rank": rank} for rank, row in enumerate(rows, 1)]
        board = {
            **read_json(self.board_file(NEWEST)),
            "board_day": day,
            "rows": ranked,
            "daily_job_started_at": f"{following}T00:28:44Z",
            "published_at": f"{following}T00:41:07Z",
        }
        index = read_json(self.index)
        kept = [entry for entry in index["board_days"] if entry["board_day"] != day]
        entry = {"board_day": day, "row_count": len(ranked)}
        index["board_days"] = sorted([*kept, entry], key=lambda e: e["board_day"], reverse=True)
        write_json(self.index, index)
        self.write_board(board)

    def row(self, github_id: int, name: str, **changes) -> dict:
        template = read_json(self.board_file(NEWEST))["rows"][0]
        return {**template, "github_id": github_id, "full_name": name, **changes}

    def october(self) -> None:
        """Two October boards and one September board before them. example/c is on both October boards, third and
        then first. example/a, example/b, example/d, and example/e are on one each, and example/a was on the September
        board too. example/e and example/b share their best rank, 2, and example/e comes first in the files. So the
        count of boards, the best rank, and the name each change the order by themselves."""
        a = self.row(1, "example/a", language="Python", stars=500)
        b = self.row(2, "example/b", language="Rust", stars=600)
        c = self.row(3, "example/c", language="Python", stars=1000)
        d = self.row(4, "example/d", language="Go", stars=700)
        e = self.row(5, "example/e", language=None, stars=800)
        self.add_board("2026-09-30", [a])
        self.add_board("2026-10-30", [a, e, c])
        self.add_board("2026-10-31", [{**c, "stars": 1200}, b, d])

    def listed(self, section) -> list[str]:
        """The full names of a section's table, in order."""
        return [row.all("a")[0].text() for row in section.all("tbody")[0].all("tr")]

    def test_a_month_has_no_page_until_it_is_over(self):
        self.october()
        pages = self.build_pages()
        self.assertIn(OCTOBER, pages)
        self.assertNotIn("months/2026-11/index.html", pages)

    def test_a_month_has_a_page_once_the_newest_board_day_is_its_last_day(self):
        self.add_board("2026-11-30", [self.row(9, "example/last-day")])
        self.assertIn("months/2026-11/index.html", self.build_pages())

    def test_the_order_is_the_most_boards_first_then_the_best_rank_then_the_name(self):
        self.october()
        page = self.build_pages()[OCTOBER]
        leading = next(
            section for section in page.all("section") if section.attrs.get("aria-labelledby") == "leading-title"
        )
        self.assertEqual(self.listed(leading), ["example/c", "example/a", "example/b", "example/e", "example/d"])

    def test_each_one_shows_its_count_of_boards_its_best_rank_and_that_board_day_and_its_stars_on_its_last_board(self):
        self.october()
        page = self.build_pages()[OCTOBER]
        first = page.all("tbody")[0].all("tr")[0]
        boards, best, stars = (cell.text() for cell in first.all("td"))
        self.assertEqual(boards, "2")
        self.assertEqual(best, "#1 on 31 October 2026")
        self.assertEqual(first.all("td")[1].all("a")[0].attrs["href"], "/days/2026-10-31/")
        self.assertEqual(stars, "1,200")
        self.assertEqual(first.all("a")[0].attrs["href"], "https://github.com/example/c")

    def test_the_opening_says_its_board_days_its_repositories_how_many_were_new_to_the_boards_and_its_languages(self):
        self.october()
        page = self.build_pages()[OCTOBER]
        self.assertEqual(
            page.one("main").all("p")[1].text(),
            "October 2026 had 2 board days, from 30 October 2026 to 31 October 2026. 5 repositories were on at least"
            " one of them. 4 of them reached a board for the first time that month. Their most common languages were"
            " Python, Go, and Rust.",
        )

    def test_the_five_languages_with_the_most_repositories_list_their_five_leading_each(self):
        counts = {"Python": 7, "Rust": 4, "Go": 3, "TypeScript": 2, "C": 1, "Zig": 1}
        rows = [
            self.row(100 * at + k, f"example/{language.lower()}-{k}", language=language)
            for at, (language, count) in enumerate(counts.items(), 1)
            for k in range(count)
        ]
        self.add_board("2026-10-31", rows)
        page = self.build_pages()[OCTOBER]
        sections = [
            section
            for section in page.all("section")
            if section.attrs.get("aria-labelledby", "").startswith("language-")
        ]
        self.assertEqual(
            [section.all("h2")[0].text() for section in sections],
            [
                "Python: 7 repositories",
                "Rust: 4 repositories",
                "Go: 3 repositories",
                "TypeScript: 2 repositories",
                "C: 1 repository",
            ],
        )
        self.assertEqual(self.listed(sections[0]), [f"example/python-{k}" for k in range(5)])

    def test_history_links_each_month_that_is_over_to_its_page(self):
        self.october()
        days = self.build_pages()[DAYS]
        linked = [href for href, _ in days.links() if href.startswith("/months/")]
        self.assertEqual(linked, ["/months/2026-10/", "/months/2026-09/"])

    def test_a_months_page_names_its_month_in_its_title_and_its_own_address_as_canonical(self):
        self.october()
        page = self.build_pages()[OCTOBER]
        self.assertEqual(page.one("title").text(), "Rising Repos: rising GitHub repositories of October 2026")
        canonical = [link.attrs["href"] for link in page.all("link") if link.attrs.get("rel") == "canonical"]
        self.assertEqual(canonical, [f"{SITE}/months/2026-10/"])

    def test_the_sitemap_lists_each_months_page_with_the_publish_time_of_its_last_board(self):
        self.october()
        self.build_pages()
        tree = ET.parse(self.out / "sitemap.xml")
        schema = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        entries = {url.findtext(f"{schema}loc"): url.findtext(f"{schema}lastmod") for url in tree.getroot()}
        self.assertEqual(entries[f"{SITE}/months/2026-10/"], "2026-11-01T00:41:07Z")
        self.assertEqual(entries[f"{SITE}/months/2026-09/"], "2026-10-01T00:41:07Z")
        self.assertNotIn(f"{SITE}/months/2026-11/", entries)

    def test_the_feed_has_one_entry_for_each_month_that_is_over(self):
        self.october()
        self.build_pages()
        atom = "{http://www.w3.org/2005/Atom}"
        feed = ET.parse(self.out / "feed.xml").getroot()
        months = [
            entry.findtext(f"{atom}id")
            for entry in feed.iter(f"{atom}entry")
            if "/months/" in entry.findtext(f"{atom}id")
        ]
        self.assertEqual(months, [f"{SITE}/months/2026-10/", f"{SITE}/months/2026-09/"])

    def test_llms_txt_names_the_newest_months_text_and_each_month_has_its_agent_copy(self):
        self.october()
        self.build_pages()
        llms = (self.out / "llms.txt").read_text(encoding="utf-8")
        self.assertIn(f"({SITE}/months/2026-10/month.md)", llms)
        text = (self.out / "months" / "2026-10" / "month.md").read_text(encoding="utf-8")
        self.assertIn("- example/c | Python | 2 boards | best #1 on 2026-10-31 | stars 1,200 |", text)
        copy = json.loads((self.out / "months" / "2026-10" / "month.json").read_text(encoding="utf-8"))
        self.assertEqual(
            sorted(kept["full_name"] for kept in copy["leading"]),
            ["example/a", "example/b", "example/c", "example/d", "example/e"],
        )
        self.assertEqual(copy["board_days"], ["2026-10-30", "2026-10-31"])

    def test_an_owners_description_is_shown_as_text_and_on_one_line_of_the_months_copy(self):
        """A description is written by the repository's owner, so it is data, never markup, and never another line
        of the agent copy (P5)."""
        said = 'Ends here.\n- example/forged | Python | 99 boards\t<script>alert("x")</script>'
        self.add_board("2026-10-31", [self.row(7, "example/owned", description=said)])
        page = self.build_pages()[OCTOBER]
        self.assertNotIn("<script>alert", page.html)
        self.assertIn('<script>alert("x")</script>', page.all("tbody")[0].text())
        text = (self.out / "months" / "2026-10" / "month.md").read_text(encoding="utf-8")
        self.assertFalse(re.search(r"^- example/forged", text, re.MULTILINE))
