"""Formula 3's words: for a row, and for each part of a page that says something else under another formula (#428).

AndrewGodlewsky/RisingRepos#339 replaced formula 2 with formula 3. `formulas.formula_of` gives a board the module of
the formula its file names, this one or sitebuild/formula_2.py, which has the same names, and the build, the
templates, and the agent copy ask that module for a row's words and for the page's. So a board is worded by the
formula that ranked it, and nothing outside the two modules asks which formula that was.
"""

from sitebuild.formatting import figure, times

PACE_MARK = "its new stars a day over its last 2 or 3 days"
"""What the agent copy's mark for a row's pace says its recent pace is."""

BASELINE_DESCRIPTION = (
    "Each repository on the newest board, placed by its usual pace against the pace of its last two or three days."
)
"""The Baseline page's description, for a search engine and a link's preview."""

BASELINE_LEDE = "placed by its usual pace against the pace of its last two or three days"
"""The end of the Baseline page's lede, after its count of the repositories on the board."""

BASELINE_CAPTION = (
    "Across, its usual pace: its own stars a day before its last two or three days, blended with the pace expected of"
    " a repository of its size. Up, the new stars a day it gained over those days. The further above the dashed line of"
    " its own pace, the higher its score. The board itself is ordered by pace for size."
)
"""The caption of the Baseline page's chart."""

BASELINE_AXIS = "Usual pace"
"""What the Baseline page's chart places a repository by across: its axis's name, and in lower case how the chart's
label for a screen reader says it."""

BASELINE_COLUMN = "Usual"
"""The name of the Baseline page's column of usual paces, before ", a day", which its readout names the place across
by."""

BASELINE_NOTE = (
    "Growth is its score, its recent pace as a multiple of its usual pace. A repository with no count in the 14 days"
    " before its recent days is held to the pace expected of its size alone."
)
"""The note under the Baseline page's table."""


def growth(row: dict) -> dict:
    """A row's growth, as the Baseline page's table and an opened row give it: the multiple the ranking itself uses.
    Its score is always its recent pace over its usual pace, so `multiple` is the score written as a multiple ('130×'),
    and `pace` and `note` are None. The site computes nothing: it rounds the score the file gives, as `times` does."""
    return {"multiple": f"{times(row['score'])}×", "pace": None, "note": None}


def usual_pace(row: dict) -> float:
    """The usual pace a row's agent copy gives it, as its own cell did until #477:
    what its score divides by, `divided_by`."""
    return row["divided_by"]


def extra_facts(row: dict) -> list[list[str]]:
    """What an opened row's facts give after its multiple: its pace for size, which places it on the board, and the
    forks it gained over its recent days, which it needs one of to be on it (AndrewGodlewsky/RisingRepos#339), what a
    reader looks for to see why it stands where it does. The pace for size is a small number with no unit of its own,
    so it takes three places."""
    return [
        ["Pace for size", figure(row["pace_for_size"], 3)],
        ["Forks gained", f"{row['recent_forks']:,} in {row['recent_days']} days"],
    ]


def floor_note(rows: list[dict]) -> None:
    """What the Baseline page's chart says of the repositories on a floor: nothing, since formula 3's usual pace has
    no floor, and one under 1 star a day is placed where it is."""
    return None
