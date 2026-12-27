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
from urllib.parse import parse_qs, urlsplit

from helpers import BuildTest, read_json, write_json
from repository_mark import MARKED, UNDER

from sitebuild import DAYS, SITE
from sitework.layout import chrome, published, served

NEWEST = "2026-11-09"
OCTOBER = "months/2026-10/index.html"


class MonthTest(BuildTest):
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

    def october_with_a_climber(self) -> None:
        """Three October boards that tell the page's two orders apart. example/z is on two of them and never above
        second, and example/m is on one and first on it, so each order puts another of the two ahead. example/b and
        example/e are on one each, both second, and example/e comes first in the files. example/k is third on one,
        and example/old, first on two of them, was on September's board too."""
        old, e, z, k, m, b = (
            self.row(github_id, f"example/{name}") for github_id, name in enumerate(["old", "e", "z", "k", "m", "b"], 1)
        )
        self.add_board("2026-09-30", [old])
        self.add_board("2026-10-29", [old, e])
        self.add_board("2026-10-30", [old, z, k])
        self.add_board("2026-10-31", [m, b, z])

    def listed(self, section) -> list[str]:
        """The full names of a section's table, in order."""
        return [row.all("a")[0].text() for row in section.all("tbody")[0].all("tr")]

    @staticmethod
    def rows(page) -> list:
        """Every row of every table of a month's page, in order: the leading repositories', the new ones', then each
        language's."""
        return [row for body in page.all("tbody") for row in body.all("tr")]

    @staticmethod
    def best_rank(row):
        """A row's "Best rank", the link in its second cell of figures."""
        return row.all("td")[1].all("a")[0]

    @staticmethod
    def lines_under(days, month: str) -> list:
        """Each line under `month`'s name on History, as 'November 2026': the paragraphs of its section."""
        (section,) = [each for each in days.all("section") if each.all("h2")[0].text() == month]
        return section.all("p")


class TheMonthPages(MonthTest):
    def test_a_month_has_no_page_until_it_is_over(self):
        self.october()
        pages = self.build_pages()
        self.assertIn(OCTOBER, pages)
        self.assertNotIn("months/2026-11/index.html", pages)

    def test_a_month_has_a_page_once_the_newest_board_day_is_its_last_day(self):
        self.add_board("2026-11-30", [self.row(9, "example/last-day")])
        self.assertIn("months/2026-11/index.html", self.build_pages())

    def test_the_order_is_the_most_boards_first_then_the_best_rank_then_the_name(self):
        self.october_with_a_climber()
        page = self.build_pages()[OCTOBER]
        leading = next(
            section for section in page.all("section") if section.attrs.get("aria-labelledby") == "leading-title"
        )
        self.assertEqual(
            self.listed(leading),
            ["example/old", "example/z", "example/m", "example/b", "example/e", "example/k"],
        )

    def test_each_one_shows_its_count_of_boards_its_best_rank_and_that_board_day_and_its_stars_on_its_last_board(self):
        self.october()
        page = self.build_pages()[OCTOBER]
        first = page.all("tbody")[0].all("tr")[0]
        boards, best, stars = (cell.text() for cell in first.all("td"))
        self.assertEqual(boards, "2")
        self.assertEqual(best, "#1 on 31 October 2026")
        self.assertEqual(urlsplit(self.best_rank(first).attrs["href"]).path, "/days/2026-10-31/")
        self.assertEqual(stars, "1,200")
        self.assertEqual(first.all("a")[0].attrs["href"], "https://github.com/example/c")

    def test_each_best_rank_leads_to_its_board_day_with_the_repositorys_row_named_by_open(self):
        """A best rank invites a look at that board day, and the board opens the row `?open=` names and brings it into
        view, as it does for a search result's board day (#308, #376). The leading table of the made-up October holds
        each of its five repositories, and example/c's best is its second board."""
        self.october()
        page = self.build_pages()[OCTOBER]
        self.assertEqual(
            [self.best_rank(row).attrs["href"] for row in page.all("tbody")[0].all("tr")],
            [
                "/days/2026-10-31/?open=example/c",
                "/days/2026-10-30/?open=example/a",
                "/days/2026-10-31/?open=example/b",
                "/days/2026-10-30/?open=example/e",
                "/days/2026-10-31/?open=example/d",
            ],
        )

    def test_a_repository_renamed_since_its_best_board_day_is_named_in_open_as_that_board_day_lists_it(self):
        """A repository is followed by its GitHub id and named as the last of the month's boards names it, and the
        board day of its best rank lists it by the name it had then, which is the one its row there answers to."""
        self.add_board("2026-10-30", [self.row(7, "example/before")])
        self.add_board("2026-10-31", [self.row(8, "example/other"), self.row(7, "example/after")])
        page = self.build_pages()[OCTOBER]
        (renamed,) = [row for row in page.all("tbody")[0].all("tr") if row.all("a")[0].text() == "example/after"]
        self.assertEqual(self.best_rank(renamed).attrs["href"], "/days/2026-10-30/?open=example/before")

    def test_a_name_is_percent_encoded_in_open_and_reads_back_as_written(self):
        """The data contract holds a name to the characters of a GitHub name, and the schema comes with the data, so
        the page does not lean on it: a name with a character an address sets apart stays the one value of `open`,
        and keeps its "/" (P5, P22)."""
        schema = read_json(self.daily_schema)
        del schema["properties"]["rows"]["items"]["properties"]["full_name"]["pattern"]
        write_json(self.daily_schema, schema)
        name = "example/a&open=b#c d?e%f+g"
        self.add_board("2026-10-31", [self.row(7, name)])
        page = self.build_pages()[OCTOBER]
        address = urlsplit(self.best_rank(page.all("tbody")[0].all("tr")[0]).attrs["href"])
        self.assertEqual((address.path, address.fragment), ("/days/2026-10-31/", ""))
        self.assertEqual(parse_qs(address.query), {"open": [name]})
        self.assertTrue(address.query.startswith("open=example/"), address.query)

    def test_each_name_opens_github_in_a_new_tab_and_is_titled_opens_on_github(self):
        """As a row's name does on the board, so that a reader who follows it leaves the month's page where it was
        (#30, #376)."""
        self.october()
        page = self.build_pages()[OCTOBER]
        names = [row.all("th")[0].all("a")[0] for row in self.rows(page)]
        self.assertEqual(len(names), 13)
        self.assertEqual(
            [(name.attrs.get("target"), name.attrs.get("title")) for name in names],
            [("_blank", "Opens on GitHub")] * 13,
        )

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

    def test_the_month_in_progress_says_under_its_name_when_its_page_comes_and_links_nothing(self):
        """November is the newest month, and its last day, 30 November, has no board yet, so it has no page. Its line
        says when the page comes, in place of the link a month that is over has (#432)."""
        self.october()
        (line,) = self.lines_under(self.build_pages()[DAYS], "November 2026")
        self.assertEqual(
            line.text(), "On the most boards in November 2026 \u00b7 comes with its last board, on 30 November"
        )
        self.assertEqual(line.all("a"), [])

    def test_a_month_that_is_over_keeps_its_line_as_the_link_to_its_page(self):
        """October is over, and its line is the link to its page, and no more, as it was before #432."""
        self.october()
        (line,) = self.lines_under(self.build_pages()[DAYS], "October 2026")
        (link,) = line.all("a")
        self.assertEqual(line.text(), "On the most boards in October 2026")
        self.assertEqual((link.text(), link.attrs["href"]), ("On the most boards in October 2026", "/months/2026-10/"))

    def test_once_its_last_board_day_is_published_a_months_line_is_the_link_and_says_no_more(self):
        """November's last board day, 30 November, is published, so its line is the link to its page, and nothing
        says when the page comes (#432)."""
        self.add_board("2026-11-30", [self.row(9, "example/last-day")])
        (line,) = self.lines_under(self.build_pages()[DAYS], "November 2026")
        (link,) = line.all("a")
        self.assertEqual(line.text(), "On the most boards in November 2026")
        self.assertEqual(link.attrs["href"], "/months/2026-11/")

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


class TheNewOfAMonth(MonthTest):
    """The repositories on a board for the first time in a month, listed after those on the most of its boards (#636).
    A repository is followed by its GitHub id, so one renamed since an earlier month is not among them."""

    def build_october(self):
        return self.build_pages()[OCTOBER]

    @staticmethod
    def the_new(page):
        """The section of the month's new repositories, by the id of its heading."""
        (section,) = [each for each in page.all("section") if each.attrs.get("aria-labelledby") == "new-title"]
        return section

    def test_the_new_come_right_after_the_most_boards_counted_as_the_opening_counts_them(self):
        self.october()
        page = self.build_october()
        headings = [heading.text() for heading in page.one("main").all("h2")]
        self.assertEqual(
            headings[:3],
            [
                "The 5 on the most boards",
                "New in October: the 4 that reached a board for the first time, highest first",
                "Python: 2 repositories",
            ],
        )
        self.assertIn("4 of them reached a board for the first time that month.", page.one("main").all("p")[1].text())

    def test_the_new_were_on_no_board_before_the_month_by_best_rank_then_most_boards_then_name(self):
        self.october_with_a_climber()
        self.assertEqual(
            self.listed(self.the_new(self.build_october())),
            ["example/m", "example/z", "example/b", "example/e", "example/k"],
        )

    def test_at_most_25_of_the_new_are_listed_and_the_note_says_so_only_when_there_are_more(self):
        for count, listed, said in ((25, 25, False), (26, 25, True)):
            with self.subTest(count):
                self.add_board("2026-10-31", [self.row(at, f"example/r-{at}") for at in range(1, count + 1)])
                self.out = self.out.with_name(f"site-{count}")
                section = self.the_new(self.build_october())
                self.assertIn(f"the {count} that reached", section.all("h2")[0].text())
                self.assertEqual(self.listed(section), [f"example/r-{at}" for at in range(1, listed + 1)])
                self.assertEqual("The first 25 are listed." in section.all("p")[-1].text(), said)

    def test_a_new_ones_best_rank_gives_its_day_and_leads_to_its_row_there_before_its_boards_and_stars(self):
        """example/c had its best rank on 30 October, and was renamed by the board after, in the same month."""
        self.add_board("2026-10-29", [self.row(8, "example/other"), self.row(3, "example/c")])
        self.add_board("2026-10-30", [self.row(3, "example/c")])
        self.add_board("2026-10-31", [self.row(9, "example/more"), self.row(3, "example/c-two", stars=1200)])
        section = self.the_new(self.build_october())
        self.assertEqual(
            [heading.text() for heading in section.all("thead")[0].all("th")],
            ["Repository", "Best rank", "Boards", "Stars"],
        )
        (row,) = [row for row in section.all("tbody")[0].all("tr") if row.all("a")[0].text() == "example/c-two"]
        self.assertEqual([cell.text() for cell in row.all("td")], ["#1 on 30 October", "3", "1,200"])
        self.assertEqual(row.all("td")[0].all("a")[0].attrs["href"], "/days/2026-10-30/?open=example/c")

    def test_a_repository_renamed_since_an_earlier_month_is_not_among_the_new(self):
        self.add_board("2026-09-30", [self.row(7, "example/before")])
        self.add_board("2026-10-31", [self.row(7, "example/after"), self.row(8, "example/other")])
        section = self.the_new(self.build_october())
        self.assertEqual(self.listed(section), ["example/other"])
        self.assertEqual(section.all("h2")[0].text(), "New in October: the 1 that reached a board for the first time")

    def test_the_first_month_says_above_its_table_that_no_board_came_before_it(self):
        """Every repository of the site's first month was on no board before it, since there was none, so the page
        says that before it lists them (B3). A later month has boards before it, and says from which day."""
        self.october()
        pages = self.build_pages()
        first, later = (self.the_new(pages[page]) for page in ("months/2026-09/index.html", OCTOBER))
        said = "The boards began on 30 September 2026, so every repository on this month's boards counts as new."
        self.assertEqual(first.all("p")[0].text(), said)
        self.assertLess(first.text().index(said), first.text().index("Best rank"))
        self.assertNotIn("The boards began", later.text())
        self.assertIn("back to the first on 30 September 2026", later.all("p")[-1].text())

    def test_a_month_with_none_new_says_so_and_holds_no_table_of_them(self):
        self.add_board("2026-09-30", [self.row(7, "example/kept")])
        self.add_board("2026-10-31", [self.row(7, "example/kept")])
        section = self.the_new(self.build_october())
        self.assertEqual(section.all("h2")[0].text(), "New in October")
        self.assertEqual(
            [each.text() for each in section.all("p")], ["No repository reached a board for the first time this month."]
        )
        self.assertEqual(section.all("table"), [])

    def test_the_months_text_and_json_list_the_new_in_the_pages_order(self):
        self.october()
        self.build_pages()
        order = ["example/c", "example/b", "example/e", "example/d"]
        folder = self.out / "months" / "2026-10"
        text = (folder / "month.md").read_text(encoding="utf-8")
        _, _, after = text.partition(
            "## New in October: the 4 that reached a board for the first time, highest first\n\n"
        )
        lines = after.partition("\n\n")[0].splitlines()
        self.assertEqual([line.split(" | ")[0] for line in lines], [f"- {name}" for name in order])
        copy = json.loads((folder / "month.json").read_text(encoding="utf-8"))
        self.assertEqual([kept["full_name"] for kept in copy["new"]], order)

    def test_llms_txt_and_for_agents_say_a_months_copy_lists_the_repositories_new_that_month(self):
        self.october()
        page = self.build_pages()["for-agents/index.html"]
        said = "with the first 25 of the repositories new that month and its five leading languages"
        self.assertIn(said, (self.out / "llms.txt").read_text(encoding="utf-8"))
        self.assertIn(said, page.one("main").text())


class TheLineUnderAName(MonthTest):
    """The line under a repository's name on a month's page. A section headed with one language does not say it again
    under each name, and the two lists that mix languages say each repository's (#720). Every row's repository is new
    that month, so each of the lists holds all of them."""

    def lines(self, labelled: str) -> dict[str, list[str]]:
        """What stands under each name in the section headed by the element `labelled`, by the name: the text of each
        paragraph, so that an empty one shows as an empty text."""
        self.add_board(
            "2026-10-31",
            [
                self.row(1, "example/said", language="Python", description="Reads logs."),
                self.row(2, "example/bare", language="Python", description=None),
            ],
        )
        page = self.build_pages()[OCTOBER]
        (section,) = [each for each in page.all("section") if each.attrs.get("aria-labelledby") == labelled]
        names = [row.all("th")[0] for row in section.all("tbody")[0].all("tr")]
        return {name.all("a")[0].text(): [line.text() for line in name.all("p")] for name in names}

    def test_in_a_languages_section_the_line_is_the_description_without_the_language(self):
        self.assertEqual(self.lines("language-1")["example/said"], ["Reads logs."])

    def test_in_a_languages_section_a_repository_with_no_description_has_no_line(self):
        self.assertEqual(self.lines("language-1")["example/bare"], [])

    def test_in_the_two_lists_that_mix_languages_the_line_still_starts_with_the_language(self):
        for labelled in ("leading-title", "new-title"):
            with self.subTest(labelled):
                self.out = self.out.with_name(f"site-{labelled}")
                self.assertEqual(
                    self.lines(labelled), {"example/said": ["Python \u00b7 Reads logs."], "example/bare": ["Python"]}
                )


TURNED = "matrix(0.707107, 0.707107, -0.707107, 0.707107, 0, 0)"
"""A turn of 45 degrees clockwise, as a browser computes `rotate(45deg)`: the upwards arrow then points up and right."""

WRAPPING = [
    "antigravity-cn-community/Antigravity-Chinese-Localization",
    "Agenta-AI/awesome-ai-agent-platforms",
    "spiritLHLS/Oracle-server-keep-alive-script",
    "exacity/deeplearningbook-chinese",
    "wideeyededi/uncensored-nsfw-ai-video-api",
    "DresdenGman/EPSILON-trading-simulator",
    "ZeKaiNie/universal-examprep-skill",
    "Lawyer-ray/FachuanHybridSystem",
    "heygen-com/hyperframes-launches",
    "SagarBiswas-MultiHAT/The-BlackHAT-roadmap",
    "Rhine-Music-Database/Rhine-Music-Database",
]
"""Names of real boards whose mark began a line of its own at some width, on a board or a month's page (#384)."""


class TheLinksInABrowser(MonthTest):
    """A month's page in the Chrome the machine already has, through Playwright, as tests/test_repository_link.py
    opens a board. GitHub answers with a stand-in, so that nothing leaves the machine."""

    @classmethod
    def setUpClass(cls):
        """One build, served once and opened in one Chrome by every test. October has one board, the last of its
        days, with 30 rows, so that the 25th, the last its leading table lists, lies far below the top of its board
        day's page."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        cls.names = [f"example/r-{rank}" for rank in range(1, 31)]
        shared.add_board("2026-10-31", [shared.row(rank, name) for rank, name in enumerate(cls.names, 1)])
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def month(self, width: int = 1440, scripts: bool = True):
        """October's page on a screen `width` pixels wide, with its scripts on or off and its type in place, in a
        browser of its own that closes when the test ends."""
        context = self.browser.new_context(viewport={"width": width, "height": 900}, java_script_enabled=scripts)
        self.addCleanup(context.close)
        context.route("https://github.com/**", lambda route: route.fulfill(content_type="text/html", body="stand-in"))
        page = context.new_page()
        page.set_default_timeout(10_000)
        if scripts:
            page.clock.set_fixed_time(published(self.built))
        page.goto(f"{self.site}/{OCTOBER.removesuffix('index.html')}", wait_until="load")
        if scripts:
            page.evaluate("document.fonts.ready.then(() => true)")
        return page

    def test_following_a_best_rank_opens_that_repositorys_row_on_its_board_day_and_brings_it_into_view(self):
        """The leading table's last row, example/r-25, was 25th on October's one board."""
        page = self.month()
        page.locator("table.standings").first.locator("tbody tr").nth(24).locator("td a").click()
        page.wait_for_url("**/days/2026-10-31/?open=example/r-25")
        row = page.locator("table.chart > tbody > tr").filter(has=page.get_by_role("link", name="example/r-25"))
        page.wait_for_function("(row) => row.querySelector('td.wy details').open", arg=row.element_handle())
        opened = page.evaluate(
            "() => [...document.querySelectorAll('table.chart > tbody > tr td.wy details')].filter((d) => d.open)"
            ".map((d) => d.closest('tr').querySelector('th a').textContent)"
        )
        self.assertEqual(opened, ["example/r-25"])
        self.assertTrue(row.evaluate("(row) => row.getBoundingClientRect().top > 0"))
        self.assertTrue(row.evaluate("(row) => row.getBoundingClientRect().top < innerHeight"))
        self.assertGreater(page.evaluate("() => scrollY"), 0)

    def test_each_name_is_followed_by_the_mark_that_it_leaves_the_site_with_scripts_on_or_off(self):
        """The board's own mark (#30): drawn after the name, inside the link, in the link's colour, and no part of the
        link's text."""
        for width in (390, 1440):
            for scripts in (True, False):
                with self.subTest(width=width, scripts=scripts):
                    page = self.month(width, scripts)
                    links = page.locator("table.standings tbody th > a")
                    seen = links.evaluate_all(
                        f"""(links) => links.map((link) => {{
                          const after = getComputedStyle(({MARKED})(link), "::after");
                          const same = after.color === getComputedStyle(link).color;
                          return [after.content, after.display, after.transform, same, link.textContent];
                        }})"""
                    )
                    self.assertEqual(len(seen), 55)
                    for content, display, transform, same_colour, text in seen:
                        self.assertEqual(content.split('"')[1] if content.count('"') >= 2 else "", "\N{UPWARDS ARROW}")
                        self.assertEqual((display, transform, same_colour), ("inline-block", TURNED, True), text)
                        self.assertIn(text, self.names)

    def test_a_screen_reader_hears_a_best_rank_and_a_name_as_it_did(self):
        """A best rank is heard with its board day, from the text the page keeps for a screen reader, and a name as
        owner/name alone, with nothing of the mark after it. Chrome's own tree is asked, through its DevTools."""
        page = self.month()
        tree = page.context.new_cdp_session(page)
        document = tree.send("DOM.getDocument")["root"]["nodeId"]
        heard = []
        for selector in ("table.standings tbody th > a", "table.standings tbody td a"):
            found = tree.send("DOM.querySelectorAll", {"nodeId": document, "selector": selector})["nodeIds"]
            heard.append(
                [
                    tree.send("Accessibility.getPartialAXTree", {"nodeId": node, "fetchRelatives": False})["nodes"][0][
                        "name"
                    ]["value"]
                    for node in found[:25]
                ]
            )
        self.assertEqual(heard[0], self.names[:25])
        self.assertEqual(heard[1], [f"#{rank} on 31 October 2026" for rank in range(1, 26)])

    def test_at_390_and_1440_px_the_table_of_the_new_fits_and_each_best_rank_shows_its_day(self):
        """The table of the new gives each best rank its day in words, where the other tables keep it for a screen
        reader, so its columns are the widest a month's page has (#636). On a phone the day goes under the rank, so
        that the name keeps its width, and the rank stays on the line of the row's other figures."""
        for width, stacked in ((390, True), (1440, False)):
            with self.subTest(width):
                page = self.month(width)
                self.assertLessEqual(page.evaluate("() => document.documentElement.scrollWidth"), width)
                links = page.locator('section[aria-labelledby="new-title"] tbody td a')
                seen = links.evaluate_all(
                    """(links) => links.map((link) => {
                      const box = (held) => {
                        const range = document.createRange();
                        range.selectNodeContents(held);
                        return range.getBoundingClientRect();
                      };
                      const [under, over] = [box(link.lastElementChild), box(link.firstChild)];
                      const beside = box(link.closest("td").nextElementSibling);
                      const level = under.width > 40 && Math.abs(over.top - beside.top) < 2;
                      return [link.innerText.split(/\\s+/).join(" "), level, under.top >= over.bottom - 2,
                              link.closest("tr").querySelector("th").getBoundingClientRect().width > 120];
                    })"""
                )
                self.assertEqual(seen, [[f"#{rank} on 31 October", True, stacked, True] for rank in range(1, 26)])


class TheMonthInProgressInABrowser(MonthTest):
    """History in the Chrome the machine already has, with November in progress beside October, which is over, as
    the two newest months sit two by two at a desktop's width (#432)."""

    @classmethod
    def setUpClass(cls):
        """One build, served once and opened in one Chrome by every test."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        shared.october()
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    def history(self):
        """History on a screen 1440 pixels wide, with its type in place, in a browser of its own that closes when the
        test ends."""
        context = self.browser.new_context(viewport={"width": 1440, "height": 900})
        self.addCleanup(context.close)
        page = context.new_page()
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(published(self.built))
        page.goto(f"{self.site}/{DAYS.removesuffix('index.html')}", wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        return page

    def test_at_1440_px_the_first_two_calendars_weekday_rows_sit_at_the_same_height(self):
        """November, in progress, and October, which is over, sit side by side, and their weekday rows start at one
        height, so that the two calendars line up."""
        months = self.history().locator("section.month")
        self.assertEqual(months.nth(0).locator("h2").inner_text(), "November 2026")
        tops = [months.nth(at).locator("thead").bounding_box()["y"] for at in (0, 1)]
        self.assertEqual(tops[0], tops[1])


LINES = """line => {
    const range = document.createRange();
    range.selectNodeContents(line);
    return new Set([...range.getClientRects()].filter(r => r.width > 0).map(r => Math.round(r.top))).size;
}"""
"""How many lines a paragraph's text takes in the browser: the count of the heights its pieces of text start at."""


class TheLongestMonthInProgressInABrowser(MonthTest):
    """History in the Chrome the machine already has, with September in progress and alone: its name is the longest
    of the twelve, so its line under the name is the longest a month in progress has (#439)."""

    @classmethod
    def setUpClass(cls):
        """One build, served once and opened in one Chrome. Its one board day is 15 September, so that September
        is the newest month and is not over."""
        shared = cls()
        shared.setUp()
        cls.addClassCleanup(shared.doCleanups)
        board = {**read_json(shared.board_file(NEWEST)), "board_day": "2026-09-15"}
        board.update(daily_job_started_at="2026-09-16T00:28:44Z", published_at="2026-09-16T00:41:07Z")
        write_json(shared.board_file("2026-09-15"), board)
        index = read_json(shared.index)
        entry = {"board_day": "2026-09-15", "row_count": len(board["rows"])}
        write_json(shared.index, {**index, "board_days": [entry]})
        shared.build_pages()
        cls.built = shared.out
        cls.site = cls.enterClassContext(served(cls.built))
        cls.browser = cls.enterClassContext(chrome())

    history = TheMonthInProgressInABrowser.history

    def test_at_1440_px_the_line_under_september_in_progress_stays_on_one_line(self):
        """September's line, the longest a month in progress has, fits its column on one line at 1440 px, as
        November's does (#439)."""
        line = self.history().locator("section.month").nth(0).locator("p.month-page")
        self.assertEqual(
            line.inner_text(), "On the most boards in September 2026 · comes with its last board, on 30 September"
        )
        self.assertEqual(line.evaluate(LINES), 1)


class TheMarkAtEveryWidth(MonthTest):
    def test_no_names_mark_begins_a_line_without_its_last_letters_at_any_width(self):
        """October's one board lists names of real boards whose mark dropped onto a line of its own, since a line may
        break before a part that is turned (#384). The page is read at every second pixel from 320 to 1440 px, since
        where a name ends against the edge of its column changes with the width."""
        self.add_board("2026-10-31", [self.row(rank, name) for rank, name in enumerate(WRAPPING, 1)])
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.set_default_timeout(10_000)
            page.clock.set_fixed_time(published(self.out))
            page.goto(f"{site}/{OCTOBER.removesuffix('index.html')}", wait_until="load")
            page.evaluate("document.fonts.ready.then(() => true)")
            links = page.locator("table.standings tbody th > a")
            alone = []
            for width in range(320, 1441, 2):
                page.set_viewport_size({"width": width, "height": 900})
                below = links.evaluate_all(f"(links) => links.map({UNDER})")
                texts = links.all_text_contents()
                alone += [(width, name) for name, by in zip(texts, below, strict=True) if by > 4]
        self.assertEqual(alone, [])
