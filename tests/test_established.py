"""The established repositories in the data contract: every repository with at least the list's `least_stars`, whether
or not it was ever on a board, and the summaries of those that have no summary of a board (#612,
AndrewGodlewsky/RisingRepos#503).

The folder is optional, and a data folder without it builds as before (P18). Once it is there, each file is checked
against its shipped schema, and held to what a schema cannot say, before any page is written (P19). Only the
catalogue reads it, so a build with it writes every other file as a build without it (C20), and
`test_catalogue.py` holds what the catalogue writes of it.
"""

import shutil
import tempfile
from pathlib import Path

from helpers import BuildTest, every_file, read_json, write_json

import sitebuild
from sitebuild.contract import DataError, established, summaries

SPOON = 1300192
"""octocat/Spoon-Knife's id, a row of the example with a summary of a board."""
LIBRARY, LIST = 900000101, 900000102
"""Two established repositories that were never on a board of the example."""


def repository(github_id: int, full_name: str, stars: int, **fields) -> dict:
    return {
        "github_id": github_id,
        "full_name": full_name,
        "language": "Python",
        "stars": stars,
        "description": "A repository with <b>markup</b> in its description.",
        "license": "MIT",
        "pushed_at": "2026-12-20T08:01:02Z",
        "created_at": "2014-03-04T05:06:07Z",
        "archived": False,
        "observed_at": "2026-12-21T00:30:00Z",
        **fields,
    }


def summary(github_id: int, groups: list[str], **fields) -> dict:
    return {
        "github_id": github_id,
        "headline": f"Headline of {github_id}.",
        "what_it_is": f"What {github_id} is.",
        "how": "The README does not explain how it works.",
        "groups": groups,
        "model": "meta/muse-ember",
        "summarised_at": "2026-12-21T00:40:00Z",
        **fields,
    }


class TheEstablishedRepositories(BuildTest):
    @property
    def listed(self) -> Path:
        return self.data / "established" / "repositories.json"

    @property
    def december(self) -> Path:
        return self.data / "established" / "summaries" / "2026-12.json"

    def write_established(self) -> None:
        """The list holds a repository that was on a board and two that never were, one of them archived with every
        nullable field null, and the summaries give the two that were never on a board."""
        write_json(
            self.listed,
            {
                "schema_version": 1,
                "least_stars": 10000,
                "repositories": [
                    repository(SPOON, "octocat/Spoon-Knife", 13000),
                    repository(LIBRARY, "established-example/library", 10000),
                    repository(
                        LIST,
                        "established-example/awesome-list",
                        250000,
                        language=None,
                        description=None,
                        license=None,
                        pushed_at=None,
                        created_at=None,
                        archived=True,
                    ),
                ],
            },
        )
        write_json(
            self.december,
            {
                "schema_version": 1,
                "month": "2026-12",
                "summaries": [
                    summary(
                        LIBRARY,
                        ["api-tools/api-clients"],
                        readme_language="English",
                        kind="library",
                        platforms=["python-pkg"],
                        alternatives_to=["Postman"],
                        search_phrases=["call an HTTP API from Python"],
                    ),
                    summary(LIST, ["none_fit"], kind="curated-list"),
                ],
            },
        )

    def assertRefused(self, path: Path, *words: str) -> None:
        """The build fails, names the file at `path` and each of `words`, and writes nothing."""
        out = Path(self.enterContext(tempfile.TemporaryDirectory())) / "dist"
        with self.assertRaises(DataError) as refused:
            sitebuild.build(out, data=self.data, noindex=False, share_images=False)
        for word in (str(path), *words):
            self.assertIn(word, str(refused.exception))
        self.assertFalse(out.exists() and any(out.iterdir()), "a failed build wrote files")

    def test_a_site_with_established_repositories_reads_them_and_writes_every_file_but_the_catalogue_as_without_them(
        self,
    ):
        """#612: the list and the summaries are read as RisingRepos is to publish them, with each summary's groups
        resolved to their paths and its language kept. A build without the folder is the build as it was (P18), and
        one with it writes every file but the catalogue the same, byte for byte, since only the catalogue reads it
        (C20): the pages, `/repos.tsv`, `history.json`, and the summary buckets stay board-only."""
        self.build_pages("--no-share-images")
        without = every_file(self.out)
        shutil.rmtree(self.out)
        self.write_established()
        listed, found, _ = established(self.data, summaries(self.data))
        self.assertEqual([item["github_id"] for item in listed], [SPOON, LIBRARY, LIST])
        self.assertIs(listed[2]["archived"], True)
        self.assertEqual(
            found,
            {
                LIBRARY: {
                    "headline": f"Headline of {LIBRARY}.",
                    "what_it_is": f"What {LIBRARY} is.",
                    "how": "The README does not explain how it works.",
                    "groups": ["API Tools > API Clients"],
                    "readme_language": "English",
                },
                LIST: {
                    "headline": f"Headline of {LIST}.",
                    "what_it_is": f"What {LIST} is.",
                    "how": "The README does not explain how it works.",
                },
            },
        )
        self.build_pages("--no-share-images")
        written = every_file(self.out)
        written_catalogue = {k: written.pop(k) for k in list(written) if k.startswith("catalogue/")}
        without_catalogue = {k: without.pop(k) for k in list(without) if k.startswith("catalogue/")}
        self.assertNotEqual(written_catalogue, without_catalogue)
        self.assertEqual(written, without)

    def test_a_wrong_established_file_fails_the_build_and_names_it(self):
        """P19: a file that does not match its schema, or breaks a promise a schema cannot hold, fails the build
        with a message that names it, and nothing is written."""
        self.write_established()

        def entry(index: int, **fields):
            def change(value: dict) -> None:
                value["repositories" if "repositories" in value else "summaries"][index].update(fields)

            return change

        cases = [
            ("a field the schema does not name", self.listed, entry(1, topics=["http"]), ()),
            ("a repository without observed_at", self.listed, lambda v: v["repositories"][1].pop("observed_at"), ()),
            ("observed_at not in UTC", self.listed, entry(1, observed_at="2026-12-21T00:30:00+01:00"), ()),
            ("observed_at in month 13", self.listed, entry(1, observed_at="2026-13-21T00:30:00Z"), ("timestamp",)),
            ("archived as a word", self.listed, entry(1, archived="no"), ()),
            ("fewer stars than least_stars", self.listed, entry(1, stars=9999), ("least_stars",)),
            ("ids out of order", self.listed, lambda v: v["repositories"].reverse(), ("ascend",)),
            ("an id twice", self.listed, entry(2, github_id=LIBRARY), ("ascend",)),
            ("a summary with a board day", self.december, entry(0, board_day="2026-12-20"), ()),
            ("a summary of an unknown kind", self.december, entry(0, kind="app"), ()),
            ("a summary of an unknown group", self.december, entry(0, groups=["api-tools/none"]), ("unknown group",)),
            ("a summary outside its month", self.december, entry(0, summarised_at="2026-11-30T23:59:59Z"), ("month",)),
            ("a month not its name", self.december, lambda v: v.update(month="2026-11"), ("its name",)),
            ("summaries out of order", self.december, lambda v: v["summaries"].reverse(), ("ascend",)),
            ("a summary of a board's repository", self.december, entry(0, github_id=SPOON), ("one summary",)),
        ]
        for label, path, change, words in cases:
            with self.subTest(label):
                original = path.read_bytes()
                value = read_json(path)
                change(value)
                write_json(path, value)
                try:
                    self.assertRefused(path, *words)
                finally:
                    path.write_bytes(original)

        with self.subTest("a repository in two months' summaries"):
            november = self.december.with_name("2026-11.json")
            again = summary(LIBRARY, ["none_fit"], summarised_at="2026-11-30T23:59:59Z")
            write_json(november, {"schema_version": 1, "month": "2026-11", "summaries": [again]})
            try:
                self.assertRefused(self.december, "more than once")
            finally:
                november.unlink()

        with self.subTest("summaries without the taxonomy their groups name"):
            shutil.rmtree(self.data / "summaries")
            self.assertRefused(self.data / "summaries" / "taxonomy.json")

        with self.subTest("summaries without the list"):
            self.listed.unlink()
            self.assertRefused(self.listed)
