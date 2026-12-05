"""A row whose repository its owner has archived says so beside its name, from the `archived` that the data contract
gives each row since AndrewGodlewsky/RisingRepos#61. A row whose repository is not archived says nothing, and nor
does a row that does not know, as every row from before the new collector does."""

from helpers import BuildTest, read_json

from sitebuild import BOARD


class ArchivedLabel(BuildTest):
    def labels(self) -> list[list[str]]:
        """Each row's labels beside its name, in rank order: the text of each <b> in its repository's cell."""
        page = self.build_pages()[BOARD]
        return [[b.text() for b in row.all("th")[0].all("b")] for row in page.rows()]

    def test_a_row_whose_repository_is_archived_says_archived_beside_its_name(self):
        """The example's newest board gives its first row archived, its third not archived, and the rest null: formula
        3 orders its rows by pace for size (#428)."""
        archived = [row["archived"] for row in read_json(self.board_file())["rows"]]
        self.assertEqual(archived, [True, None, False, None, None])
        labels = self.labels()
        self.assertEqual(["Archived" in each for each in labels], [True, False, False, False, False])

    def test_a_file_from_before_archived_was_given_builds_and_labels_no_row(self):
        """A file a publish wrote before the contract had the field, as site-data/ holds until a publish writes every
        board day again with it."""
        self.drop_row_fields("archived")
        self.assertFalse(any("Archived" in each for each in self.labels()))
