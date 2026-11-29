"""The numbers that judge the pages and the live site, from limits.json, which the keeper holds (#261).

One file holds every size, speed, and contrast number, so that a ruling changes one place. On 27 November 2026 a
page's limit was written in eight, and the owner's answer changed only one (#189). Each entry gives its `limit`,
its `bound`, which says whether the limit is the most or the least a measure may be, its `tier`, which says who may
move it, its `reason`, and its `rulings`, oldest first. The tiers are the owner's of 28 November 2026: the keeper
decides a number of tier `keeper` and tells the owner after, may make a `floor` stricter and never looser, and only
advises on a number of tier `owner`, which the owner moves.
"""

import json

from sitework import shell

FILE = "limits.json"
PATH = shell.ROOT / FILE
TIERS = ("keeper", "floor", "owner")
BOUNDS = ("at most", "at least")


def flatten(tree: dict, under: str = "") -> dict[str, dict]:
    """Every entry by its key. A dict that holds `limit` is an entry, and any other dict is a level of names, so
    the eval's numbers are named by profile and measure, as `eval.phone.performance`."""
    found = {}
    for name, value in tree.items():
        key = f"{under}.{name}" if under else name
        found.update({key: value} if "limit" in value else flatten(value, key))
    return found


def read() -> dict[str, dict]:
    """Every entry of the checkout's limits.json, by its key."""
    return flatten(json.loads(PATH.read_text(encoding="utf-8")))


def limit(key: str) -> int | float:
    """The number of one entry, which is what a check holds the pages to."""
    return read()[key]["limit"]


def at(commit: str) -> dict[str, dict]:
    """Every entry of limits.json as a commit holds it. The merge reads main's copy for each number's tier, so that
    a branch cannot change a tier to pass. A commit with no such file raises `shell.Failed`."""
    return flatten(json.loads(shell.git("show", f"{commit}:{FILE}")))


def looser(entry: dict, new: int | float) -> bool:
    """Whether `new` lets through more than the entry's limit does: more, for the most a measure may be, and less,
    for the least."""
    return new > entry["limit"] if entry["bound"] == "at most" else new < entry["limit"]
