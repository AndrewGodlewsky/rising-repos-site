"""`weigh`: say what a change adds to the pages, in bytes, before it and after it.

A page has little room left: `tests/test_page_weight.py` holds a page to PAGE_LIMIT bytes and the root of a long
board to WIRE_BUDGET gzipped, the first within about a tenth of its limit and the second within about a third.
So a feature measures what it adds, for its plan's budget and for its pull request. Each stage of the runs on #27,
#28, and #29 wrote a script of its own for that, and the figures in a plan came from a script nobody else could run
again (#80). This is that script, once: it builds the site before the change and after it, with the same data, and
prints the heaviest page of each kind and the root as it travels.

It measures the boards the site has, and builds the site before the change and after it on the two boards
`tests/test_page_weight.py` makes up, since those are what a change has to fit: a board as long as the largest
published, its rows and its sections at their longest, for a page's limit, and the 713-row board, whose root is the
one the wire budget binds. In #33 the Build agent wrote a script and a second worktree of its own to weigh that board
before and after, and Shape's plan could only work it out from README.md (#120). Each side's own size test makes the
713-row board, so that a change to it shows up here as it does in the test. The keeper and the run that
asks it measure with this command, so that they measure what the merge is held to (#261). It gives the root's
script and the largest `history.json` too, which README.md's size paragraph gives and an opened row's words fill, so
that every figure there comes from one run (#329, #423). It weighs each page as the size tests do, with the files on
this site that it makes the browser fetch, and builds the largest made-up board with the summaries the size test gives
its rows, so that the room it gives is the room the tests leave. It weighed a page's HTML alone, and README.md gave
the heaviest made-up page's room from it, more than the test leaves by the bytes of its icons and manifest (#625).

It says how long the build of `site-data/` took on each side, since the tests that build it have a minute for it and
a change that drew more in every row was first seen to slow it when a runner went past that (#482). And it says which
of its figures README.md does not give, since a feature that found one out of date paid to find that out (#567). It
informs and judges nothing: the tests are what a change has to pass.
"""

import argparse
import contextlib
import gzip
import json
import re
import shutil
import sys
import tempfile
import zlib
from pathlib import Path

from sitework import guard, layout, limits, shell

PAGE_LIMIT = limits.limit("page_bytes")
WIRE_BUDGET = limits.limit("root_gzipped_bytes")
"""The two limits `tests/test_page_weight.py` holds the pages to, read from limits.json as that file reads them
(#261): the most bytes a page may take, and the most the root of a long board may take gzipped."""

FILE_LIMIT = 20_000
"""Cloudflare Pages's file count cap for a single deployment, tracked here as the archive grows (#246)."""

EXAMPLE = shell.ROOT / "tests" / "fixtures" / "contract-example"
NEWEST = "2026-11-09"
"""The data contract's example, which the size tests copy, and its newest board day, which they fill with the boards
they make up, so that it is the root."""

ROOT_PAGE = "index.html"
SCRIPT = re.compile(r"<script>(.*?)</script>", re.DOTALL)
"""A page's one script, which is written in it with no attribute, as `tests/test_page_weight.py` holds."""
HISTORIES = "days/*/history.json"
GZIP_LEVEL = 6
"""The level the size test packs the root at. A server packs a little tighter."""

LONG_ROOT = """
import shutil, sys
sys.path.insert(0, "tests")
import helpers, test_page_weight
case = helpers.BuildTest()
case.setUp()
try:
    board = helpers.read_json(case.board_file())
    case.write_board(test_page_weight.long_board(board))
    case.build_pages()
    shutil.copyfile(case.out / "index.html", sys.argv[1])
finally:
    case.doCleanups()
"""
"""Build the root of a long board as `test_a_long_boards_root_stays_within_its_transfer_budget_once_gzipped` builds
it, with the helpers and the board of the tree it runs in, and copy it to the file it is given."""


def inventory(site: Path) -> tuple[int, int]:
    """The total count of files in a built site and their combined size in bytes (#246)."""
    files = [path for path in site.rglob("*") if path.is_file()]
    return len(files), sum(path.stat().st_size for path in files)


def size_test():
    """tests/test_page_weight.py, imported so that the tests stay the one place that makes the made-up rows and weighs
    a page."""
    tests = str(shell.ROOT / "tests")
    if tests not in sys.path:
        sys.path.insert(0, tests)
    import test_page_weight

    return test_page_weight


def weight(site: Path, page: str) -> int:
    """The bytes of the page at `page` in a built site as the size tests weigh it: its own, and those of each file on
    this site that it makes the browser fetch, its icons and its manifest (#625)."""
    from helpers import Page

    return size_test().page_weight(site, page, Page((site / page).read_text(encoding="utf-8")))


def heaviest(site: Path) -> dict[str, tuple[str, int]]:
    """The heaviest page of each kind in a built site, as the size tests weigh it: its path and its bytes."""
    found: dict[str, tuple[str, int]] = {}
    for page in layout.pages(site):
        kind, size = layout.kind_of(page), weight(site, page)
        if size > found.get(kind, ("", -1))[1]:
            found[kind] = (page, size)
    return found


def packed(site: Path) -> int | None:
    """The root's bytes once gzipped, or None for a site with no root."""
    root = site / ROOT_PAGE
    return len(gzip.compress(root.read_bytes(), compresslevel=GZIP_LEVEL, mtime=0)) if root.is_file() else None


def script(site: Path) -> int | None:
    """The bytes of the root's script, which on a site whose newest board has rows is the board's, or None for a root
    with no script."""
    root = site / ROOT_PAGE
    found = SCRIPT.search(root.read_text(encoding="utf-8")) if root.is_file() else None
    return len(found[1].encode("utf-8")) if found else None


def largest_history(site: Path) -> tuple[str, int] | None:
    """The largest `history.json` of a built site, by its path and its bytes, or None for a site with none."""
    sizes = [(path.stat().st_size, path.relative_to(site).as_posix()) for path in site.glob(HISTORIES)]
    return max(sizes)[::-1] if sizes else None


def largest() -> dict:
    """A board as long as the largest published, each row and each item of its sections as long as it can be, on which
    the size test holds a page to its limit (#622)."""
    board = EXAMPLE / "boards" / "days" / NEWEST / "daily.json"
    return size_test().largest_board(json.loads(board.read_text(encoding="utf-8")))


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def made_up_data(folder: Path, board: dict) -> Path:
    """A copy of the example whose newest board is `board`, with its count of rows in the index, as a publish writes
    it: the build refuses an index whose count differs from its board day's file (P19). Each row has a summary whose
    headline is the longest the contract allows, as the size test gives its rows one, since a summarised row carries
    its headline as well as its description (#625)."""
    shutil.copytree(EXAMPLE, folder)
    size_test().summarise_at_length(folder, board["rows"])
    index = folder / "boards" / "index.json"
    write_json(folder / "boards" / "days" / NEWEST / "daily.json", board)
    listed = json.loads(index.read_text(encoding="utf-8"))
    days = [
        {**day, "row_count": len(board["rows"])} if day["board_day"] == NEWEST else day for day in listed["board_days"]
    ]
    write_json(index, {**listed, "board_days": days})
    return folder


def long_root(which: str, commit: str | None, out: Path) -> int:
    """The root of the size test's 713-row board, built from `commit`, or from this checkout as it stands when no
    commit is named, and gzipped as the test packs it."""
    with shell.worktree(commit) if commit else contextlib.nullcontext(shell.ROOT) as code:
        try:
            shell.run(sys.executable, "-c", LONG_ROOT, str(out / ROOT_PAGE), cwd=code)
        except shell.Failed as error:
            raise shell.Failed(f"the 713-row root of the {which} failed to build.\n{error}") from error
    return packed(out)


def made_up(base: str, head: str | None, folder: Path) -> dict[str, tuple[int | None, int]]:
    """Each made-up board's figure before the change and after it: the heaviest page of the largest board, built by
    each side's code from the same data, and the root of the 713-row board gzipped, built by each side's own size
    test (#120)."""
    data = made_up_data(folder / "page-data", largest())
    sizes = []
    for side, commit in (("base", base), ("head", head)):
        out = folder / f"page-{side}"
        layout.build(f"{side} on the largest made-up board", commit, out, data)
        sizes.append(max(size for _, size in heaviest(out).values()))
    long = folder / "long"
    long.mkdir()
    was = long_root("base", base, long)
    return {"page": (sizes[0], sizes[1]), "root": (was, long_root("head", head, long))}


README_SIZES = re.compile(r"^- \*\*Its size\.\*\*.*?(?=^#)", re.DOTALL | re.MULTILINE)
"""The part of README.md that gives the pages' weights: "Its size", and "The root on the wire" after it."""


def figures(head: Path, made_up: dict[str, tuple[int | None, int]] | None) -> dict[str, int]:
    """Each figure of the site after the change that README.md's paragraphs on size give, by what it weighs."""
    found = {f"{kind}, `{layout.address(page)}`": size for kind, (page, size) in heaviest(head).items()}
    history = largest_history(head)
    more = {
        "the root gzipped": packed(head),
        "the root's script": script(head),
        "the largest history.json": history[1] if history else None,
        "the largest made-up board's heaviest page": made_up["page"][1] if made_up and "page" in made_up else None,
        "the 713-row root gzipped": made_up["root"][1] if made_up and "root" in made_up else None,
    }
    return found | {name: size for name, size in more.items() if size is not None}


def not_in_readme(measured: dict[str, int], readme: str) -> list[str]:
    """The lines that say which of the figures README.md's paragraphs on size do not hold. A board day published
    since they were measured moves some of them with no change to the code, so nothing fails on it."""
    said = README_SIZES.search(readme)
    text = said[0] if said else ""
    missing = [
        f"{name}: {size:,}"
        for name, size in measured.items()
        if not re.search(rf"(?<!\d)(?<!\d,){size:,}(?!,?\d)", text)
    ]
    where = 'README.md, "Its size" and "The root on the wire"'
    if not missing:
        return [f"{where}, give every figure of this run."]
    return [
        f"{where}, do not give these {len(missing)} figures of this run. A change that alters a page's weight replaces "
        "them all, and a board day published since they were measured moves some of them too:",
        "",
        *(f"- {line}" for line in missing),
    ]


def seconds(took: dict[str, float]) -> str:
    """How long the build of `site-data/` took on each side."""
    return (
        f"The build of `site-data/`, without the share images: {took['base']:.1f} s before, {took['head']:.1f} s "
        "after, one build of each on this machine, whose other work can move either by some seconds. The tests' own "
        "build of it, which draws the share images too, has 60 s on GitHub's runner (`build` in tests/helpers.py)."
    )


def change(before: int | None, after: int) -> str:
    """How a weight moved, with its sign, or that the page is new."""
    return "new" if before is None else "the same" if after == before else f"{after - before:+,}"


def report(base: Path, head: Path, made_up: dict[str, tuple[int | None, int]] | None = None) -> str:
    """What the change added to the pages, from the site built before it and the site built after it. Each kind's
    page is the heaviest the head has, weighed in the base at the same address. `made_up` gives the figures of the
    boards the size tests make up, before and after: the heaviest page of the largest, and the 713-row root gzipped,
    which have a table of their own."""
    after = heaviest(head)
    kinds = [*layout.ORDER, *sorted(kind for kind in after if kind not in layout.ORDER)]
    lines = [
        "# The pages' weight",
        "",
        "The heaviest page of each kind, in bytes, before the change and after it, weighed as the size tests weigh "
        "it: the page and the files on this site that it makes the browser fetch.",
        "",
        "| Kind | Page | Before | After | Change | Room left |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for kind in kinds:
        if kind not in after:
            continue
        page, size = after[kind]
        was = weight(base, page) if (base / page).is_file() else None
        before = "-" if was is None else f"{was:,}"
        lines.append(
            f"| {kind} | `{layout.address(page)}` | {before} | {size:,} | {change(was, size)} | {PAGE_LIMIT - size:,} |"
        )
    was, now = packed(base), packed(head)
    if now is not None:
        before = "-" if was is None else f"{was:,}"
        lines += [
            "",
            f"The root gzipped at level {GZIP_LEVEL}: {before} before, {now:,} after ({change(was, now)}).",
        ]
    was, now = script(base), script(head)
    if now is not None:
        before = "-" if was is None else f"{was:,}"
        lines += ["", f"The root's script: {before} bytes before, {now:,} after ({change(was, now)})."]
    history = largest_history(head)
    if history is not None:
        path, now = history
        was = (base / path).stat().st_size if (base / path).is_file() else None
        before = "-" if was is None else f"{was:,}"
        lines += [
            "",
            f"The largest history.json, `/{path}`: {before} bytes before, {now:,} after ({change(was, now)}).",
        ]
    base_files, base_bytes = inventory(base)
    head_files, head_bytes = inventory(head)
    lines += [
        "",
        f"Built files: {base_files:,} before, {head_files:,} after ({change(base_files, head_files)}; "
        f"{FILE_LIMIT - head_files:,} below the {FILE_LIMIT:,}-file deployment cap); "
        f"total size {head_bytes:,} bytes ({change(base_bytes, head_bytes)}).",
    ]
    lines += [
        "",
        f"Each gzipped figure was packed by zlib {zlib.ZLIB_RUNTIME_VERSION}. The workflow's Python packs with zlib "
        "1.3.1, and a figure from another zlib, such as the zlib-ng of Python 3.14 on Windows, reads about 2% low.",
        "",
        f"A page may take {PAGE_LIMIT:,} bytes, and the root of a 713-row board {WIRE_BUDGET:,} gzipped. "
        "`tests/test_published_boards.py` holds every published page to the page limit, and "
        "`tests/test_page_weight.py` holds the pages of a board as long as the largest published, its rows and its "
        "sections at their longest, to the same limit, and the 713-row root to the wire budget. The table below gives "
        "those two figures, which are the ones the limits bind. Markup added to a row is added once for every row.",
    ]
    if made_up:
        lines += [
            "",
            "## On the boards the size tests make up",
            "",
            "What `tests/test_page_weight.py` judges a change by, before the change and after it: the heaviest page "
            "of a site whose newest board holds the largest board's rows at their longest, each with a summary at its "
            "longest, and its sections at theirs, and the root of the "
            "713-row board, gzipped, made by each side's own size test. The room left here is the room a "
            "change has.",
            "",
            "| Board | Before | After | Change | Room left |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
        for which, name, limit in (
            ("page", "The heaviest page, on the largest board", PAGE_LIMIT),
            ("root", f"The root of the 713-row board, gzipped at level {GZIP_LEVEL}", WIRE_BUDGET),
        ):
            if which in made_up:
                was, now = made_up[which]
                before = "-" if was is None else f"{was:,}"
                lines.append(f"| {name} | {before} | {now:,} | {change(was, now)} | {limit - now:,} |")
    return "\n".join(lines)


def main(command: str, arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog=f"python -m sitework {command}",
        description="Build the site before a change and after it, and print the heaviest page of each kind, "
        "the root's gzipped weight, the root's script, and the largest history.json, and, on the boards the size "
        "tests make up, the heaviest page of the largest and the 713-row root gzipped, in bytes. It says how long "
        "each build took, and which of its figures README.md does not give. It informs: it exits 1 only when a build "
        "fails.",
    )
    parser.add_argument(
        "--base", metavar="REF", help="the commit before the change (default: the merge base of origin/main and HEAD)"
    )
    parser.add_argument(
        "--head",
        metavar="REF",
        help="the commit with the change (default: this checkout as it stands: HEAD, and what is not yet committed)",
    )
    options = parser.parse_args(arguments)
    try:
        with tempfile.TemporaryDirectory() as folder:
            base, head = Path(folder) / "base", Path(folder) / "head"
            before = options.base or shell.git("merge-base", "origin/main", "HEAD")
            took: dict[str, float] = {}
            layout.build("base", before, base, took=took)
            layout.build("head", options.head, head, took=took)
            boards = made_up(before, options.head, Path(folder))
            readme = (
                guard.read(options.head, "README.md")
                if options.head
                else (shell.ROOT / "README.md").read_text(encoding="utf-8")
            )
            lines = [report(base, head, boards), "", seconds(took), "", *not_in_readme(figures(head, boards), readme)]
    except shell.Failed as error:
        print(f"{command}: {error}", file=sys.stderr)
        return 1
    print("\n".join(lines))
    return 0
