"""An agent with a fixed client can ask the public GitHub snapshot directly (#503)."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile


class ArchiveReader(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.snapshot = Path(folder.name) / "board.zip"
        self.root = "rising-repos-site-main/site-data/"
        old = {"github_id": 42, "full_name": "old/tool", "description": "", "language": "Go", "rank": 1, "stars": 92}
        renamed = {**old, "rank": 2, "full_name": "new/tool", "stars": 101}
        other = {**old, "github_id": 43, "full_name": "old/tool", "language": "Python", "description": "Device report"}
        summary = {"github_id": 42, "headline": "Windows utility", "what_it_is": "Removes clutter", "groups": ["pc/os"]}
        with ZipFile(self.snapshot, "w") as archive:
            archive.comment = b"a" * 40
            days = []
            older = [{**old, "github_id": n, "rank": n, "full_name": f"example/repo{n}"} for n in range(2, 21)]
            for day, rows in [("2026-11-02", [other, renamed]), ("2026-11-01", [old, *older])]:
                days.append({"board_day": day, "row_count": len(rows)})
                archive.writestr(
                    self.root + f"boards/days/{day}/daily.json", json.dumps({"board_day": day, "rows": rows})
                )
            archive.writestr(self.root + "boards/index.json", json.dumps({"board_days": days}))
            groups = [{"id": "pc/os", "path": "Desktop > Cleanup"}]
            archive.writestr(self.root + "summaries/taxonomy.json", json.dumps({"groups": groups}))
            archive.writestr(
                self.root + "summaries/months/2026-11/summaries.json", json.dumps({"summaries": [summary]})
            )

    def ask(self, *args):
        command = [sys.executable, "-I", "docs/search_archive.py", "--archive", str(self.snapshot), *args]
        return subprocess.run(command, capture_output=True, text=True, timeout=10)

    def test_a_rename_keeps_its_history_and_the_reused_name_does_not_inherit_it(self):
        answer = json.loads(self.ask("--repo", "NEW/tool").stdout)
        self.assertEqual(answer["total"], 1)
        repo = answer["results"][0]
        self.assertEqual(repo["best_rank"], 1)
        self.assertEqual(repo["best_day"], "2026-11-01")
        self.assertEqual(repo["history"], {"2026-11-01": 1, "2026-11-02": 2})
        self.assertIn("/" + "a" * 40 + "/site-data/boards/days/2026-11-02/daily.json", repo["source"])

    def test_the_words_can_match_different_summary_fields_and_a_topic(self):
        answer = json.loads(self.ask("windows", "clutter", "missing|cleanup").stdout)
        self.assertEqual([repo["full_name"] for repo in answer["results"]], ["new/tool"])
        self.assertEqual(json.loads(self.ask("windows", "unrelated").stdout)["total"], 0)

    def test_the_newest_board_still_finds_a_project_with_no_summary(self):
        answer = json.loads(self.ask("--latest", "--lang", "python", "report").stdout)
        self.assertEqual([repo["github_id"] for repo in answer["results"]], [43])

    def test_the_second_page_continues_after_twenty_distinct_ids_in_board_order(self):
        first = json.loads(self.ask().stdout)
        self.assertEqual(first["next_page"], 2)
        self.assertEqual([r["github_id"] for r in first["results"]], [43, 42, *range(2, 20)])
        second = json.loads(self.ask("--page", "2").stdout)
        self.assertIsNone(second["next_page"])
        self.assertEqual([r["github_id"] for r in second["results"]], [20])
        self.assertEqual(json.loads(self.ask("--latest").stdout)["total"], 2)

    def test_an_incomplete_download_is_an_error_instead_of_an_empty_result(self):
        self.snapshot.write_bytes(b"download interrupted")
        answer = self.ask("report")
        self.assertNotEqual(answer.returncode, 0)
        self.assertIn("Cannot read the archive", answer.stderr)
        self.assertEqual(answer.stdout, "")
