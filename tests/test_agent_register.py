"""The register that keeps the agent route in step with the pages (#179).

What a reader sees, a visiting agent can get too, or the register says why it cannot. These build the example's boards
and read what the build wrote, and hold the register to it.
"""

import json
import re
import shutil

from helpers import BuildTest, read_json

from sitebuild import LANGUAGES, PAGES
from sitebuild.agent_register import REGISTER

COUNTERPART = re.compile(r"(agent copy|query service|llms\.txt): (\S.*)|none: (\S.*)")
OWNER_WRITTEN = ("full_name", "language", "description")


def controls(page) -> set[str]:
    """The `id` of each control of a page: a menu, a field, or a group of buttons."""
    return {
        element.attrs["id"]
        for element in page.all()
        if "id" in element.attrs and (element.tag in ("select", "input") or "segments" in element.classes())
    }


class TheRegister(BuildTest):
    def seen(self) -> dict[str, set[str]]:
        """What the example's pages show a reader, as it builds with the day's gain and the reasons, and then without
        each, since a board's columns differ with what its file gives. A file without the day's gain is one that
        formula 2 ranked, whose columns are worded by formula 2: formula 3's files have always carried a row's star
        history (#428)."""
        columns, filters = set(), set()
        for dropped in ((), ("gained_1_day", "gained_7_days", "gained_30_days", "star_history"), ("score",)):
            if "star_history" in dropped:
                self.as_formula_2()
            if dropped:
                self.drop_fields(row_fields=dropped)
            for page in self.build_pages().values():
                columns |= {th.text() for th in page.all("th") if th.attrs.get("scope") == "col"}
                filters |= controls(page)
            shutil.rmtree(self.out)
        return {"column": columns, "filter": filters}

    def test_every_column_filter_and_page_the_build_writes_is_in_the_register(self):
        seen = self.seen() | {"page": set(PAGES)}
        missing = [
            f"{kind} {name!r}" for kind, names in seen.items() for name in sorted(names) if name not in REGISTER[kind]
        ]
        self.assertEqual(missing, [], f"not in sitebuild/agent_register.py, for a visiting agent: {missing}")

    def test_the_controls_languages_offers_past_ten_languages_are_in_the_register(self):
        """#652: the example's boards name four languages, and Languages offers its filter and "Show all" only past
        ten, so the test above never sees them. Here the newest board names eleven, each on a row of its own, and the
        board before it a twelfth, so that "On the newest board" is offered too (#770)."""
        board = read_json(self.board_file())
        row = board["rows"][-1]
        board["rows"] = [
            {**row, "rank": rank, "github_id": rank, "full_name": f"example/r{rank}", "language": f"Language {rank}"}
            for rank in range(1, 12)
        ]
        self.write_board(board)
        earlier = read_json(self.board_file("2026-11-08"))
        self.write_board({**earlier, "state": "rows", "rows": [{**row, "rank": 1, "language": "Language 12"}]})
        offered = controls(self.build_pages()[LANGUAGES])
        self.assertEqual(offered, {"languages-find", "languages-all", "languages-newest"})
        self.assertLessEqual(offered, set(REGISTER["filter"]))

    def test_every_section_a_board_shows_beside_it_is_in_the_register_and_the_agent_copy_lists_its_repositories(self):
        """#621: a section the page shows and the agent copy lacks fails here, whether the register does not name it or
        names a list the board's JSON does not hold. Each repository is told in the page's order and figures."""
        board = read_json(self.board_file())
        for key in ("climbing", "launches"):
            again = {**board[key][0], "github_id": 990_000_000, "full_name": f"someone/second-{key}", "stars": 1_234}
            board[key].append(again)
        self.write_board(board)
        page = self.build_pages()["index.html"]
        copy = json.loads((self.out / "latest.json").read_text(encoding="utf-8"))
        shown = [section for section in page.all("section") if "popover" in section.attrs]
        self.assertEqual(len(shown), 2)
        for section in shown:
            heading = section.all("h2")[0].children[0].strip()
            with self.subTest(heading):
                self.assertIn(heading, REGISTER["section"], "not in sitebuild/agent_register.py, for a visiting agent")
                listed = copy.get(REGISTER["section"][heading].removeprefix("agent copy: "), [])
                items = section.all("li")
                self.assertEqual([item["full_name"] for item in listed], [item.all("a")[0].text() for item in items])
                for item, said in zip(items, listed, strict=True):
                    (figures,) = [p.text() for p in item.all("p") if "fig" in p.classes()]
                    told = [value for name, value in said.items() if name not in OWNER_WRITTEN]
                    for figure, value in zip(figures.split(" · "), told, strict=True):
                        self.assertTrue(figure.startswith(value + " "), f"{value!r} is not {figure!r}")

    def test_each_agent_copy_field_the_register_names_is_in_the_agent_copy(self):
        self.build_pages()
        copy = json.loads((self.out / "latest.json").read_text(encoding="utf-8"))
        fields = set(copy["rows"][0])
        llms = (self.out / "llms.txt").read_text(encoding="utf-8")
        sections = set(re.findall(r"^## (.+)$", llms, re.MULTILINE))
        # The query service answers from its own repository, so its parameters are those /llms.txt documents (#180):
        # the register can name no parameter that a visiting agent is not told of.
        search = llms.split("## Search every repository\n", 1)[1].split("\n## ", 1)[0]
        parameters = set(re.findall(r"\b([a-z]+)=", search))
        known = {"agent copy": fields, "llms.txt": sections, "query service": parameters}
        for kind, entries in REGISTER.items():
            for name, counterpart in entries.items():
                found = COUNTERPART.fullmatch(counterpart)
                if found and found.group(1):
                    if kind == "section":
                        continue  # A list of the copy and not a field of its rows, which the test above holds.
                    with self.subTest(f"{kind} {name}"):
                        for named in found.group(2).split(", "):
                            self.assertIn(named, known[found.group(1)], counterpart)

    def test_the_boards_search_and_language_and_baselines_find_have_their_counterparts_in_the_query_service(self):
        # #180 moved them there once the service was live: it searches every repository ever on a board.
        filters = REGISTER["filter"]
        self.assertEqual(
            (filters["q"], filters["language"], filters["find"]),
            ("query service: q", "query service: lang", "query service: q"),
        )

    def test_every_register_entry_names_a_counterpart_or_a_reason(self):
        self.assertEqual(list(REGISTER), ["column", "filter", "section", "page"])
        for kind, entries in REGISTER.items():
            for name, counterpart in entries.items():
                with self.subTest(f"{kind} {name}"):
                    self.assertRegex(counterpart, COUNTERPART)
