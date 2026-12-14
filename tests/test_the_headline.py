"""The line under a row's name: the headline of the repository's summary, in place of its own description, which a
row with no summary still shows, and which a search still finds (#487).

The summaries RisingRepos publishes give each repository a headline, a sentence or two on what it is. The owner chose
it for the line a closed row shows, since it says more than a description an owner wrote years ago, or never wrote.
A search finds a row by either, so that a reader who knows a repository by its own words still finds it.
"""

from helpers import BuildTest, read_json, write_json
from test_progressive_board import NEWEST, TAIL_COUNT, make_rows

from sitebuild import board_day_more_page, board_day_page
from sitework.layout import chrome, published, served

HEADLINES = {2: "A quokka toolkit that third place is known by.", 59: "An axolotl engine for the sixtieth row."}
"""The rows, by their place on the board, that have a summary, and its headline: one among the first 50 rows the page
holds, and one among the rows it fetches later."""

OWN = {2: "Its own words name a narwhal.", 59: "Its own words name an okapi."}
"""Those rows' own descriptions, which their headlines replace on the screen."""

WITHOUT = 3
"""A row with no summary, which shows its own description."""


def line(row) -> str:
    """What a row's line under its name says."""
    (cell,) = [cell for cell in row.all("td") if "de" in cell.classes()]
    return cell.text()


class TheHeadline(BuildTest):
    def setUp(self):
        super().setUp()
        board = read_json(self.board_file())
        self.rows = make_rows(TAIL_COUNT)
        for at, words in OWN.items():
            self.rows[at]["description"] = words
        self.write_board({**board, "rows": self.rows})
        shard_path = self.data / "summaries" / "months" / "2026-11" / "summaries.json"
        shard = read_json(shard_path)
        for at, headline in HEADLINES.items():
            shard["summaries"].append(
                {
                    "github_id": self.rows[at]["github_id"],
                    "board_day": NEWEST,
                    "headline": headline,
                    "what_it_is": "What it is.",
                    "how": "How it works.",
                    "groups": ["none_fit"],
                    "model": "meta/muse-ember",
                    "summarised_at": "2026-11-09T12:00:00Z",
                }
            )
        shard["summaries"].sort(key=lambda item: item["github_id"])
        write_json(shard_path, shard)

    def test_a_row_with_a_summary_shows_its_headline_and_one_without_shows_its_description(self):
        pages = self.build_pages()
        root = [line(row) for row in pages[board_day_page(NEWEST)].rows()]
        self.assertEqual(root[2], HEADLINES[2])
        self.assertEqual(root[WITHOUT], self.rows[WITHOUT]["description"])
        more = [line(row) for row in pages[board_day_more_page(NEWEST)].rows()]
        self.assertEqual(more[59 - 50], HEADLINES[59])

    def test_a_headline_longer_than_a_description_may_be_is_cut_to_350_characters_ending_in_an_ellipsis(self):
        """A description holds 350 characters at most, as daily.schema.json says, and a headline up to 1,000, as
        summaries.schema.json says. The line is cut to a description's most, so that a long headline makes no page
        heavier than a long description made it."""
        long = ("A pangolin library whose headline runs on. " * 24)[:1000]
        shard_path = self.data / "summaries" / "months" / "2026-11" / "summaries.json"
        shard = read_json(shard_path)
        for item in shard["summaries"]:
            if item["github_id"] == self.rows[2]["github_id"]:
                item["headline"] = long
        write_json(shard_path, shard)
        root = [line(row) for row in self.build_pages()[board_day_page(NEWEST)].rows()]
        self.assertEqual(len(root[2]), 350)
        self.assertEqual(root[2], long[:349] + "\N{HORIZONTAL ELLIPSIS}")

    def test_a_tail_rows_line_is_its_headline_and_its_own_description_is_kept_for_the_search(self):
        self.build_pages()
        tail = read_json(self.out / board_day_page(NEWEST).replace("index.html", "more-rows.json"))["rows"]
        self.assertEqual((tail[59 - 50]["d"], tail[59 - 50]["dd"]), (HEADLINES[59], OWN[59]))
        self.assertNotIn("dd", tail[WITHOUT + 50 - 50])

    def test_a_search_finds_a_row_by_its_headline_or_by_its_own_description(self):
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.clock.set_fixed_time(published(self.out))
            page.goto(site)
            shown = page.locator("table.chart > tbody > tr:not([hidden]) .re a")
            for word, at in (("quokka", 2), ("narwhal", 2), ("axolotl", 59), ("okapi", 59)):
                with self.subTest(word):
                    page.get_by_role("searchbox").fill(word)
                    page.locator("table.chart:not([aria-busy]):not([data-more])").wait_for(state="attached")
                    self.assertEqual([name.strip() for name in shown.all_inner_texts()], [self.rows[at]["full_name"]])
