"""`weigh` says what a change adds to the pages, in bytes: `python -m sitework weigh` (#80).

No test builds the site. Two folders of made-up pages stand in for the site before a change and after it.
"""

import gzip
import json
import tempfile
import unittest
import zlib
from pathlib import Path

import test_page_weight

from sitework import weigh


def write(folder: Path, files: dict[str, str]) -> Path:
    for path, text in files.items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(text, encoding="utf-8", newline="\n")
    return folder


def three_rows() -> dict:
    """The example's newest board with three of the size test's longest rows in place of its own."""
    return {**weigh.largest(), "rows": test_page_weight.made_up_rows(3)}


class TheWeights(unittest.TestCase):
    def report(self, base: dict[str, str], head: dict[str, str], made_up: dict | None = None) -> str:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        return weigh.report(write(folder / "base", base), write(folder / "head", head), made_up)

    def rows(self, report: str) -> list[list[str]]:
        table = [line for line in report.splitlines() if line.startswith("|")]
        return [[cell.strip() for cell in line.strip("|").split("|")] for line in table[2:]]

    def test_each_kind_gives_its_heaviest_page_before_and_after_the_change_and_what_was_added(self):
        base = {
            "index.html": "r" * 100,
            "days/2026-11-22/index.html": "d" * 300,
            "days/2026-11-23/index.html": "d" * 200,
        }
        head = {
            "index.html": "r" * 100,
            "days/2026-11-22/index.html": "d" * 340,
            "days/2026-11-23/index.html": "d" * 240,
        }
        self.assertEqual(
            self.rows(self.report(base, head)),
            [
                ["The root", "`/`", "100", "100", "the same", f"{weigh.PAGE_LIMIT - 100:,}"],
                ["A board day", "`/days/2026-11-22/`", "300", "340", "+40", f"{weigh.PAGE_LIMIT - 340:,}"],
            ],
        )

    def test_a_page_the_base_does_not_have_is_said_to_be_new(self):
        rows = self.rows(self.report({"index.html": "r"}, {"index.html": "r", "baseline/index.html": "b" * 50}))
        self.assertEqual(rows[1], ["Baseline", "`/baseline/`", "-", "50", "new", f"{weigh.PAGE_LIMIT - 50:,}"])

    def test_a_page_is_weighed_as_the_size_tests_weigh_it_with_each_file_on_this_site_it_makes_the_browser_fetch(self):
        """#625: the size tests weigh a page with its icons and its manifest, so a figure of its HTML alone gave more
        room than the tests leave."""
        page = '<link rel="icon" href="/icon.svg"><link rel="manifest" href="/site.webmanifest">'
        site = {"index.html": page, "icon.svg": "i" * 30, "site.webmanifest": "m" * 20}
        size = len(page) + 30 + 20
        self.assertEqual(
            self.rows(self.report(site, site)),
            [["The root", "`/`", f"{size:,}", f"{size:,}", "the same", f"{weigh.PAGE_LIMIT - size:,}"]],
        )

    def test_the_root_is_given_gzipped_as_the_size_test_packs_it(self):
        before, after = "<p>row</p>" * 40, "<p>row</p>" * 40 + "<a>Latest</a>"
        was = len(gzip.compress(before.encode(), compresslevel=6, mtime=0))
        now = len(gzip.compress(after.encode(), compresslevel=6, mtime=0))
        report = self.report({"index.html": before}, {"index.html": after})
        self.assertIn(f"The root gzipped at level 6: {was:,} before, {now:,} after ({now - was:+,}).", report)

    def test_weigh_prints_the_boards_script_and_the_largest_history_json(self):
        """#329, #423: README.md's size paragraph gives both, and no command measured them, so a run measured them by
        hand or left them stale."""
        base = {
            "index.html": "<p>row</p><script>let a = 1;</script>",
            "days/2026-11-22/history.json": "h" * 300,
            "days/2026-11-23/history.json": "h" * 200,
        }
        head = {
            "index.html": "<p>row</p><script>let a = 1; let b = 2;</script>",
            "days/2026-11-22/history.json": "h" * 340,
            "days/2026-11-23/history.json": "h" * 200,
        }
        report = self.report(base, head)
        self.assertIn("The root's script: 10 bytes before, 21 after (+11).", report)
        self.assertIn(
            "The largest history.json, `/days/2026-11-22/history.json`: 300 bytes before, 340 after (+40).", report
        )

    def test_the_two_limits_it_names_are_the_size_tests_own(self):
        self.assertEqual(
            (weigh.PAGE_LIMIT, weigh.WIRE_BUDGET), (test_page_weight.SIZE_LIMIT, test_page_weight.WIRE_BUDGET)
        )

    def test_the_report_counts_built_files_against_the_deployment_cap_and_total_bytes(self):
        """#246: weigh reports total built file count against Cloudflare Pages's 20,000-file cap and total bytes."""
        base = {"index.html": "a" * 100, "sitemap.xml": "b" * 50}
        head = {"index.html": "a" * 120, "sitemap.xml": "b" * 50, "feed.xml": "c" * 80}
        report = self.report(base, head)
        self.assertIn(
            f"Built files: 2 before, 3 after (+1; {weigh.FILE_LIMIT - 3:,} below the {weigh.FILE_LIMIT:,}-file "
            "deployment cap); total size 250 bytes (+100).",
            report,
        )

    def test_the_largest_made_up_board_s_heaviest_page_is_given_before_and_after_with_the_room_it_leaves(self):
        """#120: the size tests judge a page on a board they make up, its rows at their longest, so a figure of the
        real boards alone can show a page under its limit that the test holds over it (#261)."""
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        base, head = write(folder / "base", {"index.html": "r"}), write(folder / "head", {"index.html": "r"})
        report = weigh.report(base, head, {"page": (480_000, 481_000)})
        table = report[report.index("## On the boards the size tests make up") :]
        self.assertIn(f"| 480,000 | 481,000 | +1,000 | {weigh.PAGE_LIMIT - 481_000:,} |", table)

    def test_a_made_up_site_holds_on_its_newest_board_and_in_its_index_as_many_rows_as_it_was_given(self):
        """The build refuses an index whose count of rows differs from its board day's file (P19), so a made-up site
        that left the count as the example has it would build nothing."""
        data = weigh.made_up_data(Path(self.enterContext(tempfile.TemporaryDirectory())) / "data", three_rows())
        index = json.loads((data / "boards" / "index.json").read_text(encoding="utf-8"))
        board = json.loads((data / "boards" / "days" / "2026-11-09" / "daily.json").read_text(encoding="utf-8"))
        self.assertEqual(len(board["rows"]), 3)
        self.assertEqual([e["row_count"] for e in index["board_days"] if e["board_day"] == "2026-11-09"], [3])

    def test_a_made_up_site_gives_each_of_its_rows_a_summary_with_the_longest_headline_as_the_size_test_does(self):
        """#625: the size test weighs the largest board with a summary for every row, whose headline is the longest the
        contract allows, 1,000 characters."""
        board = three_rows()
        data = weigh.made_up_data(Path(self.enterContext(tempfile.TemporaryDirectory())) / "data", board)
        shard = json.loads((data / "summaries" / "months" / "2026-11" / "summaries.json").read_text(encoding="utf-8"))
        headlines = {item["github_id"]: len(item["headline"]) for item in shard["summaries"]}
        self.assertEqual([headlines.get(row["github_id"]) for row in board["rows"]], [1000] * 3)

    def test_the_report_gives_the_713_row_root_gzipped_before_and_after_against_the_wire_budget(self):
        """#120: the figure the wire budget binds is the root of the 713-row board the size test makes up."""
        report = self.report({"index.html": "r"}, {"index.html": "r"}, {"root": (150_100, 150_400)})
        self.assertIn(
            "| The root of the 713-row board, gzipped at level 6 | 150,100 | 150,400 | +300 | "
            f"{weigh.WIRE_BUDGET - 150_400:,} |",
            report,
        )

    def test_each_figure_that_readme_s_paragraphs_on_size_do_not_give_is_named(self):
        # A feature that found a figure there out of date paid to find that out (#567).
        readme = (
            "- **Its size.** The root 1,234, no more.\n- **The root on the wire.** 567.\n\n### Next\n\nBaseline 89."
        )
        lines = weigh.not_in_readme({"The root": 1234, "gzipped": 567, "Baseline": 89, "Search": 234}, readme)
        self.assertEqual(lines[2:], ["- Baseline: 89", "- Search: 234"])

    def test_the_report_names_the_zlib_that_packed_its_figures(self):
        """#120: a figure from a zlib other than the workflow's 1.3.1 reads about 2% low."""
        report = self.report({"index.html": "r"}, {"index.html": "r"})
        self.assertIn(f"zlib {zlib.ZLIB_RUNTIME_VERSION}", report)


if __name__ == "__main__":
    unittest.main()
