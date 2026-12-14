"""Formula 2's words: for a row, and for each part of a page that says something else under another formula, kept while
site-data/ holds board days that formula 2 ranked, and after that while the owner's tests build the site from made-up
boards that name formula 2 (#428).

AndrewGodlewsky/RisingRepos#339 replaced formula 2 with formula 3, and RisingRepos then publishes every board day
again, ranked by formula 3, in one commit. Until that commit lands, a board day's file names formula 2, and
`formulas.formula_of` gives its board this module, whose names are sitebuild/formula_3.py's: its rows and its pages
are worded here exactly as the site worded them before formula 3.

That commit does not free this module. The boards that owner_tests/made_up.py makes up name formula 2, and their rows
have neither `pace_for_size` nor `recent_forks`, which formula 3's words read, so without this module the owner's
tests have no site to build. It goes only once no file in site-data/ names formula 2 and the owner has made those
boards formula 3's. With it goes what is formula 2's alone outside it: its fixture, tests/fixtures/formula-2/, the
helpers of tests/helpers.py that build from it, and the tests that build from it or ask this module; its lines in
sitebuild/formulas.py. Its reason line and its drawing of an opened row went before it, with the redesign of the
row in #487. In the owner's tests, which change only by the owner's leave, two things change at that same
time: the rows that owner_tests/made_up.py makes up, and owner_tests/contract/, the two schemas those rows are checked
against.

Four more places serve only a row with no multiple or a chart with a floor, which formula 3 never gives, and go
then too, so that `growth` is left a plain multiple: the words after `grew["multiple"] or` in sitebuild/history.py;
in templates/baseline.html, the `or "—"` of the table's Growth cell and the caption that `floor_note` fills, with
sitebuild/formula_3.py's `floor_note`, which is there only to leave it empty; and the `if pace.multiple` of
templates/board_parts.html, with the stylesheet's note at `td.mo[data-m]` that a row with no multiple keeps its
figure.
"""

from sitebuild.formatting import figure, times

VERSION = 2
"""The formula these words are for. A board day's history.json names it, so that its script draws each opened row as
this formula's drawing (templates/js/opened-row.js)."""

PACE_MARK = "its stars a day over the last 2 days"
"""What the agent copy's mark for a row's pace says its recent pace is."""

BASELINE_DESCRIPTION = (
    "Each repository on the newest board, placed by the pace it usually keeps against the pace of its last two days."
)
"""The Baseline page's description, for a search engine and a link's preview."""

BASELINE_LEDE = "placed by the pace it usually keeps, its baseline, against the pace of its last two days"
"""The end of the Baseline page's lede, after its count of the repositories on the board."""

BASELINE_CAPTION = (
    "Across, its baseline: the stars a day it gained over the twelve days before. Up, the stars a day it gained over"
    " its last two. The further above the dashed line of its own pace, the higher it ranks."
)
"""The caption of the Baseline page's chart."""

BASELINE_AXIS = "Baseline"
"""What the Baseline page's chart places a repository by across: its axis's name, and in lower case how the chart's
label for a screen reader says it."""

BASELINE_COLUMN = "Baseline"
"""The name of the Baseline page's column of baselines, before ", a day", which its readout names the place across
by."""

BASELINE_NOTE = (
    "Growth is the ranking's own multiple, the recent pace over the baseline. A repository whose baseline was under 1"
    " star a day, or falling, has none: the ranking divides its recent pace by the floor of 1 instead."
)
"""The note under the Baseline page's table."""


def growth(row: dict) -> dict:
    """A formula 2 row's growth, as the Baseline page's table and an opened row give it: the multiple the ranking
    itself uses, its recent pace over its baseline, in the file's own numbers, or, where the file gives no honest
    multiple, what it does give. `multiple` is the score written as a multiple ('130×') when the repository's baseline
    was at least the floor it was divided by; otherwise None, and `pace` is its score, its recent stars a day, since a
    baseline under the floor counts as the floor of 1, with `note` saying why. The site computes nothing: it rounds the
    score the file gives, as `times` and `figure` do."""
    score, baseline, divisor = row["score"], row["baseline"], row["divided_by"]
    if baseline >= divisor:
        return {"multiple": f"{times(score)}×", "pace": None, "note": None}
    return {
        "multiple": None,
        "pace": f"{figure(score, 1)} a day",
        "note": "baseline under 1 a day" if baseline >= 0 else "it had been losing stars",
    }


def usual_pace(row: dict) -> float:
    """The usual pace a row's agent copy gives it, as its own cell did until #477:
    its baseline, which can be under the floor its score was divided by, or falling."""
    return row["baseline"]


def extra_facts(row: dict) -> list[list[str]]:
    """What an opened row's facts give after its multiple: nothing, since a formula 2 file carries no pace for size
    and no forks."""
    return []


def floor_note(rows: list[dict]) -> str | None:
    """What the Baseline page's chart says of the repositories whose baseline was under 1 star a day, which the
    ranking divided by the floor of 1 and the chart places on its left edge; None where there are none."""
    count = sum(1 for row in rows if row["divided_by"] == 1)
    if not count:
        return None
    return f"The {count} on the left edge had a baseline under 1 star a day, which the ranking counts as 1."
