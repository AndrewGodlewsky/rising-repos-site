"""`/llms.txt`, and the link to it in the site's bar (#178).

A visiting agent that reaches any page has no other way to learn that the site publishes an agent copy of each board
(#176). The file is documentation of what the site holds, and gives an agent no order (#158). These build the example's
boards and read the file the build wrote.
"""

import json
import re

from helpers import BuildTest
from test_build import site_bar

from sitebuild import FOR_AGENTS, SEARCH, SITE
from sitebuild.agent_copy import OWNER_LINE

NEWEST, OLDER = "2026-11-09", "2026-11-08"
ADDRESS = re.compile(r"https://risingrepos\.com/[^\s),>]*")
API = "/api/"
# The worked examples #180 asks for: the two addresses the query service's launch was checked on
# (AndrewGodlewsky/rising-repos-api#1, Task 7 of its plan).
SEARCH_EXAMPLE = "https://risingrepos.com/api/search?q=pdf"
REPO_EXAMPLE = "https://risingrepos.com/api/repo/pallets/flask"


# The search the foot of every page names (#826).
FOOT_SEARCH = "https://risingrepos.com/api/discover?q=pdf+extraction"
# The search that Search's own text gives a program that runs no scripts (#826).
SEARCH_AS_TEXT = "https://risingrepos.com/api/discover?q=browser+automation"

TASK_LINKS = {
    "https://risingrepos.com/api/discover?q=self-hosted+photo+album&format=html",
    "https://risingrepos.com/api/discover?q=pdf+extraction&lang=Python&format=html",
    "https://risingrepos.com/api/discover?q=improving+Windows+performance&format=html",
}


class TheLlmsTxt(BuildTest):
    def test_the_guide_for_agents_and_llms_txt_lead_with_discovery_and_the_guide_examples(self):
        """The board itself no longer links to discovery, at the owner's word (#623), so the guides carry it."""
        pages = self.build_pages()
        target = f"{SITE}/api/discover?format=html"
        self.assertEqual(pages[FOR_AGENTS].one("article").all("a")[0].attrs["href"], target)
        text = (self.out / "llms.txt").read_text(encoding="utf-8")
        self.assertIn(f"{SITE}/api/discover?q=", text.split("A row of a board")[0])
        for url in TASK_LINKS:
            self.assertIn(f"]({url.removesuffix('&format=html')})", text)
            for page in (SEARCH, FOR_AGENTS):
                self.assertIn(url, [href for href, label in pages[page].links() if label.strip()])
        for guide in (text, pages[FOR_AGENTS].one("article").text()):
            for field in ("profile_url", "last_rank", "best_rank", "first_best_day", "best_board_url", "last_30_days"):
                self.assertIn(field, guide)
            # Whether a result was on a board or is established, and how to ask for either or both (#612, #616).
            for field in ("source", "on_board", "scope=established", "view=tracks", "kind=", "detail=full", "caveats"):
                self.assertIn(field, guide)
            # What a project plugs into, what it needs, and what stage it is at (#659).
            for field in ("ai_addon=", "ai_clients=", "requirements=none", "data_locality=", "maturity="):
                self.assertIn(field, guide)

    def test_every_page_names_the_repository_search_and_the_guide_in_its_text_and_in_its_head(self):
        """An agent may land on any page, read only its text or only its head, and never ask for /llms.txt (#826)."""
        for path, page in self.build_pages().items():
            with self.subTest(path):
                (footer,) = [element for element in page.all("footer") if "colophon" in element.classes()]
                self.assertIn(FOOT_SEARCH, footer.text())
                self.assertIn(f"{SITE}/llms.txt", footer.text())
                self.assertEqual(
                    [link.attrs["href"] for link in footer.all("a")], ["/about/", FOOT_SEARCH, "/llms.txt"]
                )
                head = {tag.attrs["name"]: tag.attrs["content"] for tag in page.all("meta") if "name" in tag.attrs}
                self.assertEqual(head["agent:endpoint"], f"{SITE}/api/discover?q={{query}}")
                self.assertEqual(head["agent:documentation"], f"{SITE}/llms.txt")

    def test_both_guides_lead_from_a_search_to_the_profile_that_says_how_each_project_works(self):
        """An agent that misses the way reads each README on GitHub instead. In llms.txt it stands before the filters,
        which take most of the file's opening (#832)."""
        page = self.build_pages()[FOR_AGENTS].one("article").text()
        text = (self.out / "llms.txt").read_text(encoding="utf-8")
        for guide in (page, text.split("kind=")[0]):
            self.assertRegex(
                guide, r"open each one's profile_url\. The profile says what the project does and how it works"
            )

    def test_search_says_where_a_program_that_runs_no_scripts_gets_a_search_as_text(self):
        """A shared search's results are drawn by the script, so without it the address shows none (#826)."""
        page = self.build_pages()[SEARCH]
        self.assertIn(SEARCH_AS_TEXT, page.one("main").text())

    def text(self) -> str:
        self.build_pages()
        return (self.out / "llms.txt").read_text(encoding="utf-8")

    def test_llms_txt_holds_its_title_summary_and_sections(self):
        lines = self.text().split("\n")
        self.assertEqual(lines[0], "# Rising Repos")
        self.assertEqual(
            lines[2],
            "> GitHub repositories gaining stars faster than their own usual pace, ranked on a new board each day.",
        )
        self.assertEqual(
            [line for line in lines if line.startswith("## ")],
            ["## Start with a question", "## Boards as text", "## Search every repository", "## More"],
        )

    def test_llms_txt_holds_prose_only_before_its_first_section_and_only_links_after_it(self):
        before, after = self.text().split("\n## ", 1)
        self.assertIn(OWNER_LINE, before)
        self.assertIn("- rank:", before)
        for line in after.split("\n"):
            if (
                line
                and not line.startswith("## ")
                and line not in ("Start with a question", "Boards as text", "Search every repository", "More")
            ):
                with self.subTest(line):
                    self.assertRegex(line, r"^- \[[^\]]+\]\(https://risingrepos\.com/[^)\s]*\)(: .+)?$")

    def test_every_address_llms_txt_names_is_a_file_the_build_wrote(self):
        # An address under /api/ is the query service's, which answers from its own repository and is no file here.
        named = [
            address for address in ADDRESS.findall(self.text().replace("<board day>", NEWEST)) if API not in address
        ]
        self.assertIn(f"{SITE}/days/{OLDER}/board.md", named)
        self.assertIn(f"{SITE}/latest.md", named)
        self.assertIn(f"{SITE}/repos.tsv", named)
        for address in named:
            # A link to one part of a page names the page's file, whose part the next test finds (#315).
            path = address.removeprefix(SITE).lstrip("/").split("#")[0]
            built = self.out / path
            with self.subTest(address):
                self.assertTrue(built.is_file() or (built / "index.html").is_file(), address)

    def test_each_part_of_a_page_llms_txt_links_to_is_an_id_on_that_page(self):
        """The answer to what Rising Repos is has a link of its own, which is worth its line only while the page holds
        the part it names (#315). The pages' own links to a part are held by `test_published_boards.py`."""
        pages = self.build_pages()
        named = [
            address
            for address in ADDRESS.findall((self.out / "llms.txt").read_text(encoding="utf-8"))
            if "#" in address
        ]
        self.assertEqual(len(named), 1, named)
        for address in named:
            path, part = address.removeprefix(SITE).lstrip("/").split("#")
            with self.subTest(address):
                ids = [element.attrs["id"] for element in pages[path + "index.html"].all() if element.attrs.get("id")]
                self.assertIn(part, ids)

    def test_llms_txt_names_both_addresses_of_the_query_service_with_a_worked_example_of_each(self):
        section = self.text().split("## Search every repository\n", 1)[1].split("\n## ", 1)[0]
        self.assertEqual(ADDRESS.findall(section), [SEARCH_EXAMPLE, REPO_EXAMPLE])
        self.assertIn("/api/repo/<owner>/<name>", section)
        self.assertIn("format=json", section)
        self.assertIn("20 to a page", section)

    def test_llms_txt_says_a_search_names_the_words_past_the_eighth_that_it_left_out(self):
        # The query service names them since AndrewGodlewsky/rising-repos-api#38 (#690).
        section = self.text().split("## Search every repository\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("words past the eighth are not searched", section)
        self.assertIn("left_out", section)

    def test_llms_txt_says_how_to_connect_to_the_mcp_server_before_it_describes_a_board(self):
        """An agent new to the site learns early that the server is there, and has what it takes to add it (#511)."""
        opening = self.text().split("A row of a board")[0]
        self.assertIn(f"claude mcp add --transport http rising-repos {SITE}/api/mcp\n", opening)
        (entry,) = re.findall(r'\{"mcpServers".*', opening)
        server = json.loads(entry)["mcpServers"]["rising-repos"]
        self.assertEqual(server, {"type": "http", "url": f"{SITE}/api/mcp"})

    def test_llms_txt_tells_an_agent_nothing_it_must_do(self):
        self.assertNotRegex(self.text().lower(), r"\bmust\b|\bshould\b|you need to")

    def test_llms_txt_gives_the_marks_and_the_owner_line_in_the_agent_copys_words(self):
        text = self.text()
        header = (self.out / "latest.md").read_text(encoding="utf-8")
        marks = header.split("## What the marks mean\n")[1].split("\n\n")[0]
        self.assertIn(marks, text)
        self.assertIn(OWNER_LINE, text)

    def test_llms_txt_names_the_newest_boards_day_and_size(self):
        text = self.text()
        self.assertIn("9 November 2026", text)
        self.assertIn("which lists 5 repositories", text)

    def test_llms_txt_is_plain_text_with_no_html_entity_in_it(self):
        text = self.text()
        self.assertIn("after the day's stars are counted", text)
        self.assertNotIn("&#", text)
        self.assertNotIn("&amp;", text)

    def test_the_for_agents_page_shows_an_apostrophe_as_a_reader_expects(self):
        self.assertIn("after the day's stars are counted", self.build_pages()[FOR_AGENTS].one("article").text())

    def test_every_pages_bar_links_for_agents_to_its_page_after_how_it_works(self):
        for path, page in self.build_pages().items():
            with self.subTest(path):
                links = site_bar(page).all("a")
                self.assertEqual((links[-1].attrs["href"], links[-1].text()), ("/for-agents/", "For agents"))
                self.assertEqual(links[-2].text(), "How it works")

    def test_the_for_agents_page_is_marked_in_the_bar_and_no_other_page_marks_it(self):
        for path, page in self.build_pages().items():
            with self.subTest(path):
                marked = [link.text() for link in site_bar(page).all("a") if link.attrs.get("aria-current") == "page"]
                self.assertEqual("For agents" in marked, path == FOR_AGENTS)

    def test_the_for_agents_page_links_to_llms_txt_and_every_address_it_names(self):
        page = self.build_pages()[FOR_AGENTS]
        hrefs = [link.attrs["href"] for link in page.one("article").all("a")]
        for wanted in ("/llms.txt", "/latest.md", "/latest.json", "/days/"):
            self.assertIn(wanted, hrefs)
        # A browser downloads a tab-separated file, so its address is given as text and not as a link.
        self.assertIn(f"{SITE}/repos.tsv", page.one("article").text())

    def test_the_agent_guide_links_to_working_examples_without_a_script(self):
        article = self.build_pages()[FOR_AGENTS].one("article")
        guide = (self.out / "llms.txt").read_text(encoding="utf-8")
        hrefs = [link.attrs["href"] for link in article.all("a")]
        for example in (SEARCH_EXAMPLE, REPO_EXAMPLE, "https://risingrepos.com/api/search?q=windows+debloat"):
            with self.subTest(example):
                self.assertIn(example, hrefs)
                self.assertIn(example, guide)
        self.assertIn("403", article.text())
        for path in ("", "openapi.json", "discover?q=improving+Windows+performance", "topics", "profile/pallets/flask"):
            url = f"{SITE}/api/{path}"
            with self.subTest(url):
                self.assertIn(url, guide)
                self.assertTrue(any(href.split("&format=")[0].removesuffix("?format=html") == url for href in hrefs))
        for copy in (guide, article.text()):
            self.assertIn(f"{SITE}/api/mcp", copy)
            self.assertIn("Streamable HTTP", copy)

    def test_the_for_agents_page_tells_an_agent_nothing_it_must_do(self):
        text = self.build_pages()[FOR_AGENTS].one("article").text().lower()
        self.assertNotRegex(text, r"\bmust\b|\bshould\b|you need to")

    def test_the_for_agents_page_gives_the_marks_and_the_owner_line_in_the_words_of_llms_txt(self):
        page = self.build_pages()[FOR_AGENTS].one("article").text()
        text = (self.out / "llms.txt").read_text(encoding="utf-8")
        marks = text.split("with the marks below.\n\n")[1].split("\n\n")[0].split("\n")
        self.assertTrue(marks)
        for mark in marks:
            self.assertIn(mark.removeprefix("- "), page)
        self.assertIn(OWNER_LINE, page)
