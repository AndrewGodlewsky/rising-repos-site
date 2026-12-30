"""What the tests share: running the generator as deploy.yml's build job runs it, a copy of the contract's
example to change, a reading of a built page, and a reading of a workflow file."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Callable
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path

import yaml

from sitebuild import INITIAL_ROWS, environment
from sitebuild import build as run_build

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "tests" / "fixtures" / "contract-example"
"""The data contract's example and schemas, laid out as site-data/ is. A test of one case builds from this copy,
so that the day's data does not change what it checks. Three build from site-data/: the one that shows that the build
reads it when no folder is given, tests/test_published_boards.py, whose checks any row passes whatever its data, and
the order of the board of 8 December 2026 in tests/test_the_most_forks_order.py, which the issue gave (#458)."""

FORMULA_2 = ROOT / "tests" / "fixtures" / "formula-2" / "daily.json"
"""The example's newest board day, 2026-11-09, as the data contract gave it while formula 2 ranked the boards: its
five rows with formula 2's numbers and the star histories those numbers came from. site-data/ holds formula 2's files
until RisingRepos publishes every board day again with formula 3 (AndrewGodlewsky/RisingRepos#339), so a test of how
a formula 2 row is worded builds from it (#428)."""

FORMULA_3_FIELDS = ("pace_for_size", "recent_forks")
"""The fields of a row that AndrewGodlewsky/RisingRepos#339 added with formula 3, which formula 2's files lack."""

ACTIVITY_FIELDS = ("activity",)
"""The field of a row that AndrewGodlewsky/RisingRepos#405 added after formula 3, which formula 2's files lack too."""

OWNER_AND_CONTRIBUTORS_FIELDS = ("owned_by_organisation", "contributors")
"""The fields of a row that AndrewGodlewsky/RisingRepos#426 added after its activity, its owner's kind and its count
of contributors, which formula 2's files lack too."""

AGENT_SIGNED_FIELDS = ("agent_signed",)
"""The field of a row that AndrewGodlewsky/RisingRepos#427 added after its owner and contributors, how many of its last
commits an AI agent signed, which formula 2's files lack too."""

SECTION_FIELDS = ("climbing", "launches")
"""The two sections beside a board that AndrewGodlewsky/RisingRepos#505 added to a board day's file, Climbing steadily
and Just launched, which formula 2's files lack too (#619)."""

GITHUB = "https://github.com/"
"""Where a row's name leads, with the name after it: the one address off the site that a page links to."""

WORKFLOWS = ROOT / ".github" / "workflows"
FULL_SHA = re.compile(r"^[\w.-]+/[\w.-]+@[0-9a-f]{40}$")
SECRET = re.compile(r"\bsecrets\b")
"""A reference to the repository's secrets, anywhere in a workflow."""


def window(newest: str, count: int, without: tuple[str, ...] = ()) -> list[str]:
    """The `count` calendar days that end on `newest`, newest first, less each day of `without` on which no board
    was made: the board days of a window, as the index lists them. Each test that drew a strip or a month of board
    days counted them out by hand in its own way (#452)."""
    days = [(date.fromisoformat(newest) - timedelta(days=offset)).isoformat() for offset in range(count)]
    return [day for day in days if day not in without]


def load_workflow(name: str) -> dict:
    """The workflow `.github/workflows/<name>`, as YAML reads it."""
    workflow = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    workflow["on"] = workflow.pop(True)  # YAML 1.1 reads the key `on` as true
    return workflow


def step_using(job: dict, action: str) -> dict:
    (step,) = [step for step in job["steps"] if step.get("uses", "").startswith(action + "@")]
    return step


def step_named(job: dict, name: str) -> dict:
    (step,) = [step for step in job["steps"] if step.get("name") == name]
    return step


def build(out: Path, *options: str) -> subprocess.CompletedProcess:
    """Run `python -m sitebuild <out> <options>` from the repository, as deploy.yml's build job does."""
    return subprocess.run(
        [sys.executable, "-m", "sitebuild", str(out), *options],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )


def shipped(name: str) -> str:
    """A part of the page's script, templates/`name`, as the build writes it into a page: without its Jinja comments,
    which hold its notes."""
    return environment().get_template(name).render()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def every_file(out: Path) -> dict[str, bytes]:
    """Every file a build wrote into `out`, by its path in the site: what C20 compares, byte for byte."""
    return {path.relative_to(out).as_posix(): path.read_bytes() for path in sorted(out.rglob("*")) if path.is_file()}


def links_off_the_site(board: dict) -> list[tuple[str, str]]:
    """The links off the site that the page of `board` holds, in order, each as its address and its text: the
    repositories of the two sections beside the board, Climbing steadily and then Just launched, each in its file's
    order, and then the board's first rows, as board.html writes them (#619). A row after those is on the board's
    continuation page. The test of owner-written text and the test of every published board both hold a board's page
    to this, so that a change to where the sections or the rows stand is made here once: when the sections moved above
    the board, only one of them was changed, and the other failed the next board day that listed a section (#645)."""
    return [
        (GITHUB + item["full_name"], item["full_name"])
        for item in board["climbing"] + board["launches"] + board["rows"][:INITIAL_ROWS]
    ]


class BuildTest(unittest.TestCase):
    """A test with a temporary folder, a copy of the example in it to change, and a folder to build into."""

    def setUp(self):
        temporary = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.data = temporary / "site-data"
        shutil.copytree(EXAMPLE, self.data)
        self.out = temporary / "dist"

    @property
    def index(self) -> Path:
        return self.data / "boards" / "index.json"

    @property
    def daily_schema(self) -> Path:
        return self.data / "contract" / "daily.schema.json"

    @property
    def index_schema(self) -> Path:
        return self.data / "contract" / "index.schema.json"

    def board_file(self, day: str = "2026-11-09") -> Path:
        return self.data / "boards" / "days" / day / "daily.json"

    def write_board(self, board: dict) -> None:
        """Write `board` as its board day's file, and give its entry in the index the rows it now holds, as a
        publish does: the build checks the index's `row_count` against the file (RisingRepos#115)."""
        write_json(self.board_file(board["board_day"]), board)
        index = read_json(self.index)
        entries = [
            {**entry, "row_count": len(board["rows"])} if entry["board_day"] == board["board_day"] else entry
            for entry in index["board_days"]
        ]
        write_json(self.index, {**index, "board_days": entries})

    def write_window(self, days: list[str], rows: Callable[[int, str], list[dict]]) -> None:
        """Write a window of board days, `days` newest first, as `window` gives them, and make the index list them
        alone. The newest stays as the copy has it. Each other is made from the newest's file, holds
        `rows(place, day)` for its rows, where `place` counts back from the newest at 0, and was published the day
        after it, so that a test writes only the rows its window is about (#452)."""
        newest = read_json(self.board_file(days[0]))
        counts = {days[0]: len(newest["rows"])}
        for place, day in enumerate(days[1:], 1):
            following = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
            held = rows(place, day)
            board = {
                **newest,
                "board_day": day,
                "rows": held,
                "daily_job_started_at": f"{following}T00:28:44Z",
                "published_at": f"{following}T00:41:07Z",
            }
            write_json(self.board_file(day), board)
            counts[day] = len(held)
        entries = [{"board_day": day, "row_count": counts[day]} for day in days]
        write_json(self.index, {**read_json(self.index), "board_days": entries})

    def drop_fields(self, *names: str) -> None:
        """Make the copy as a publish before the contract had `names` made it: the daily schema without them, and
        each board day's file without them, as site-data/ holds its files until a publish writes every board day
        again with a new field."""
        schema = read_json(self.daily_schema)
        for name in names:
            del schema["properties"][name]
            schema["required"].remove(name)
        write_json(self.daily_schema, schema)
        for path in (self.data / "boards" / "days").glob("*/daily.json"):
            write_json(path, {key: value for key, value in read_json(path).items() if key not in names})

    def drop_row_fields(self, *names: str) -> None:
        """As `drop_fields`, for fields of a row: the daily schema's row without them, and each row of every board
        day's file without them."""
        schema = read_json(self.daily_schema)
        row = schema["properties"]["rows"]["items"]
        for name in names:
            del row["properties"][name]
            row["required"].remove(name)
        write_json(self.daily_schema, schema)
        for path in (self.data / "boards" / "days").glob("*/daily.json"):
            board = read_json(path)
            rows = [{key: value for key, value in row.items() if key not in names} for row in board["rows"]]
            write_json(path, {**board, "rows": rows})

    def as_formula_2(self) -> None:
        """Make the copy's board days ones that formula 2 ranked, as site-data/ holds them until every board day is
        published again with formula 3: the daily schema without formula 3's fields, each board day's file naming
        formula 2, and `FORMULA_2` as the newest board day's file."""
        self.formula_2_boards()
        shutil.copyfile(FORMULA_2, self.board_file())

    def formula_2_boards(self) -> None:
        """Make the copy's board days ones that formula 2 ranked, for a test that writes formula 2's rows into them:
        the daily schema without formula 3's fields, and each board day's file naming formula 2. The rows of a board
        day that site-data/ holds until it is published again with formula 3 are such rows (#428). Its schema and its
        files lack the sections beside the board too, which came later (#619)."""
        self.drop_row_fields(*FORMULA_3_FIELDS, *ACTIVITY_FIELDS, *OWNER_AND_CONTRIBUTORS_FIELDS, *AGENT_SIGNED_FIELDS)
        self.drop_fields(*SECTION_FIELDS)
        for path in (self.data / "boards" / "days").glob("*/daily.json"):
            write_json(path, {**read_json(path), "formula_version": 2})

    def build_data(self, *options: str) -> subprocess.CompletedProcess:
        return build(self.out, "--data", str(self.data), *options)

    def build_pages(self, *options: str) -> dict[str, Page]:
        """Build from the copy, expect success, and read every page the build wrote, by its path in the site.

        Runs `sitebuild.build` in-process for standard build options so the test suite avoids spawning hundreds of
        Python subprocesses (#253); `build()`, `build_data()`, and `assertBuildFails()` still exercise the CLI
        subprocess directly.
        """
        if set(options) <= {"--noindex", "--no-share-images"}:
            run_build(
                self.out,
                data=self.data,
                noindex="--noindex" in options,
                share_images="--no-share-images" not in options,
            )
        else:
            result = self.build_data(*options)
            self.assertEqual(result.returncode, 0, result.stderr)
        return {
            path.relative_to(self.out).as_posix(): Page(path.read_text(encoding="utf-8"))
            for path in sorted(self.out.rglob("*.html"))
        }

    def assertBuildFails(self, *names: str) -> str:
        """Expect the build to fail, write nothing, and name each of `names` in its message."""
        result = self.build_data()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        for name in names:
            self.assertIn(name, result.stderr)
        self.assertFalse(self.out.exists() and any(self.out.iterdir()), "a failed build wrote pages")
        return result.stderr


VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
BLOCK = {
    "address",
    "article",
    "aside",
    "blockquote",
    "br",
    "dd",
    "div",
    "dl",
    "dt",
    "footer",
    "h1",
    "h2",
    "h3",
    "h4",
    "header",
    "hr",
    "li",
    "main",
    "nav",
    "ol",
    "p",
    "section",
    "table",
    "td",
    "th",
    "tr",
    "ul",
}


class Element:
    def __init__(self, tag: str, attrs: dict[str, str | None], parent: Element | None):
        self.tag, self.attrs, self.parent = tag, attrs, parent
        self.children: list[Element | str] = []

    def elements(self):
        """This element and every element inside it, in document order."""
        yield self
        for child in self.children:
            if isinstance(child, Element):
                yield from child.elements()

    def all(self, tag: str | None = None) -> list[Element]:
        """Every element inside this one, or every one with the tag `tag`, in document order."""
        return [element for element in self.elements() if element is not self and tag in (None, element.tag)]

    def text(self) -> str:
        """The text inside the element as a reader sees it: entities decoded, a block set apart from what is
        around it, runs of white space made one space, and the code of a script inside it left out. The space at
        the edge of an inline element stays, as in "All<span> board</span> days"."""
        return " ".join(self._text().split())

    def heard(self) -> str:
        """The text as a screen reader reads it: as `text`, without what aria-hidden hides, such as a calendar
        day's number beside the date the screen reader is given in words."""
        return " ".join(self._text(hidden=False).split())

    def _text(self, hidden: bool = True) -> str:
        parts = []
        for child in self.children:
            if isinstance(child, str):
                parts.append(child)
            elif child.tag == "script" or (not hidden and child.attrs.get("aria-hidden") == "true"):
                continue  # a script's text is code, which no reader sees
            else:
                text = child._text(hidden)
                parts.append(f" {text} " if child.tag in BLOCK else text)
        return "".join(parts)

    def classes(self) -> list[str]:
        return (self.attrs.get("class") or "").split()


class _TreeBuilder(HTMLParser):
    """Reads HTML into a tree of elements. An end tag closes every element left open inside its own."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.document = self._open = Element("#document", {}, None)

    def handle_starttag(self, tag, attrs):
        element = Element(tag, dict(attrs), self._open)
        self._open.children.append(element)
        if tag not in VOID:
            self._open = element

    def handle_startendtag(self, tag, attrs):
        self._open.children.append(Element(tag, dict(attrs), self._open))

    def handle_endtag(self, tag):
        element = self._open
        while element is not self.document and element.tag != tag:
            element = element.parent
        if element is not self.document:
            self._open = element.parent

    def handle_data(self, data):
        self._open.children.append(data)


class Page:
    """A built page, read into a tree of elements."""

    def __init__(self, html: str):
        self.html = html
        builder = _TreeBuilder()
        builder.feed(html)
        builder.close()
        self.document = builder.document

    def all(self, tag: str | None = None) -> list[Element]:
        return self.document.all(tag)

    def one(self, tag: str) -> Element:
        (element,) = self.all(tag)
        return element

    def meta(self, name: str) -> list[str]:
        """The content of each <meta name="<name>">."""
        return [element.attrs.get("content") for element in self.all("meta") if element.attrs.get("name") == name]

    def policy(self) -> str:
        """The page's Content-Security-Policy: the content of its one <meta http-equiv>."""
        (policy,) = [
            element.attrs["content"]
            for element in self.all("meta")
            if element.attrs.get("http-equiv") == "Content-Security-Policy"
        ]
        return policy

    def directives(self) -> dict[str, list[str]]:
        """The page's policy, each directive by name, in order, with its sources. A directive named twice fails, since
        a browser keeps the first and ignores the second."""
        parts = [part.split() for part in self.policy().split(";") if part.strip()]
        directives = {name: sources for name, *sources in parts}
        if len(directives) != len(parts):
            raise AssertionError(f"a directive is named twice: {self.policy()}")
        return directives

    def links(self) -> list[tuple[str, str]]:
        """Each link on the page, in order: its address and its text."""
        return [(element.attrs.get("href"), element.text()) for element in self.all("a")]

    def rows(self) -> list[Element]:
        """The board's rows, in order: each row in the body of the chart, the one table on a board's page. A page
        with no board, or a board with no rows, has none."""
        return [row for table in self.all("table") for body in table.all("tbody") for row in body.all("tr")]

    def body_text(self) -> str:
        return self.one("body").text()
