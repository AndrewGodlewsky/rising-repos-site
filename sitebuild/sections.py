"""The two sections beside a board, Climbing steadily and Just launched, and the rules by which RisingRepos lists a
repository in each (AndrewGodlewsky/RisingRepos#505, #619).

`BESIDE` names the sections and says why each lists what it does, for a board's page and its agent copy alike (#621).

A board day's file brings each section's items and none of these rules, so they are written here by hand from
RisingRepos's src/risingrepos/scoring.py and src/risingrepos/boards.py, as How it works' checks are. They are not the
formula's, so RisingRepos can change them with no new formula version, and no notice shows. This is the one place that
holds them, and How it works' answer on the two sections is written from it (STANDARDS.md C17). A board day's page
states none of them, since every deploy writes every board day's page again and these are only today's (#626). Whoever
hears of a change to them changes it here.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ClimbingSteadily:
    """An established repository gaining many stars day after day, which the board leaves off because it keeps to its
    own usual pace."""

    age_days: int
    """How many days old it is at least, before the board day."""
    start_stars: int
    """The stars it had at least at the start of `days`."""
    days: int
    """The days its gain is counted over, which end on the board day."""
    gained: int
    """The new stars it gained at least over `days`, counted above its highest count of the `earlier_days` before."""
    earlier_days: int
    """The days before `days` whose highest count its new stars are counted above."""
    share_percent: float
    """The least its new stars are as a share of `start_stars`, in per cent."""
    step: str
    """How much of its net gain over `days` each of them brought at least, in words."""
    forks: int
    """The forks it gained at least over `days`."""
    pause: int
    """The board days after one it is listed on that it is not listed again."""


@dataclass(frozen=True)
class JustLaunched:
    """A repository already popular soon after it was created, before the board can judge it."""

    hours: int
    """How many hours old it is at most when RisingRepos reads it."""
    stars: int
    """The stars it has at least in all."""
    forks: int
    """The forks it has at least in all."""


CLIMBING = ClimbingSteadily(
    age_days=90,
    start_stars=10_000,
    days=2,
    gained=1_000,
    earlier_days=14,
    share_percent=0.5,
    step="a fifth",
    forks=10,
    pause=7,
)
LAUNCHED = JustLaunched(hours=48, stars=500, forks=10)


@dataclass(frozen=True)
class Section:
    """One section as a board day's page and its agent copy both give it (#621)."""

    key: str
    """Its field in a board day's file, which is its `id` on the page and its key in `board.json`."""
    title: str
    why: str
    """Why a repository is in it, in one sentence with no figure of its rule (#626)."""


BESIDE = (
    Section(
        "climbing",
        "Climbing steadily",
        "Established repositories gaining many stars day after day, which the board leaves off because it measures each"
        " one against its own usual pace.",
    ),
    Section(
        "launches",
        "Just launched",
        "Repositories newly created that already have many stars, too new for the board to judge.",
    ),
)
"""The sections beside a board, in the order they are shown."""


def beside(board: dict) -> list[tuple[Section, list[dict]]]:
    """Each section `board`'s file lists a repository in, with its items in the file's order. A file from before the
    sections lists nothing beside its rows (P18)."""
    return [(section, board[section.key]) for section in BESIDE if board.get(section.key)]
