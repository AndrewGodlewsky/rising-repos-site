"""`weigh` says what a change adds to the pages, in bytes: `python -m sitework weigh` (#80).

No test builds the site. Two folders of made-up pages stand in for the site before a change and after it.
"""

import gzip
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


class TheWeights(unittest.TestCase):
    def report(self, base: dict[str, str], head: dict[str, str], long_root: tuple[int, int] | None = None) -> str:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        return weigh.report(write(folder / "base", base), write(folder / "head", head), long_root)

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
                ["The root", "`/`", "100", "100", "the same", "549,900"],
                ["A board day", "`/days/2026-11-22/`", "300", "340", "+40", "549,660"],
            ],
        )

    def test_a_page_the_base_does_not_have_is_said_to_be_new(self):
        rows = self.rows(self.report({"index.html": "r"}, {"index.html": "r", "baseline/index.html": "b" * 50}))
        self.assertEqual(rows[1], ["Baseline", "`/baseline/`", "-", "50", "new", "549,950"])

    def test_the_root_is_given_gzipped_as_the_size_test_packs_it(self):
        before, after = "<p>row</p>" * 40, "<p>row</p>" * 40 + "<a>Latest</a>"
        was = len(gzip.compress(before.encode(), compresslevel=6, mtime=0))
        now = len(gzip.compress(after.encode(), compresslevel=6, mtime=0))
        report = self.report({"index.html": before}, {"index.html": after})
        self.assertIn(f"The root gzipped at level 6: {was:,} before, {now:,} after ({now - was:+,}).", report)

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

    def test_the_report_gives_the_713_row_root_gzipped_before_and_after_against_the_wire_budget(self):
        """#120: the figure the wire budget binds is the root of the 713-row board the size test makes up."""
        report = self.report({"index.html": "r"}, {"index.html": "r"}, (150_100, 150_400))
        self.assertIn(
            "The root of a 713-row board, its rows made up as `tests/test_page_weight.py` makes them, gzipped at "
            f"level 6: 150,100 before, 150,400 after (+300), {weigh.WIRE_BUDGET - 150_400:,} under the "
            f"{weigh.WIRE_BUDGET:,} budget.",
            report,
        )

    def test_the_report_names_the_zlib_that_packed_its_figures(self):
        """#120: a figure from a zlib other than the workflow's 1.3.1 reads about 2% low."""
        report = self.report({"index.html": "r"}, {"index.html": "r"})
        self.assertIn(f"zlib {zlib.ZLIB_RUNTIME_VERSION}", report)


if __name__ == "__main__":
    unittest.main()
