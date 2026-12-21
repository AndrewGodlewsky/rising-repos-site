"""The list of every repository that has been on a board, `/repos.tsv`, for the query service (#177).

The service is a Rust Worker in another repository, which fetches this file when it starts and again every few minutes,
so that a new board day reaches its search with no deploy of the Worker (#175). The format is therefore a contract
between the two repositories: a change to a field, its order, or the opening lines raises `LIST_FORMAT`, and the Worker
is changed with it.
"""

import json
from collections import Counter
from collections.abc import Iterable

from sitebuild.agent_copy import one_line

LIST_FORMAT = 1
"""The version of the list's layout, which its first line states."""

FIELDS = ("full_name", "language", "stars", "last_board_day", "last_rank", "history", "description")
"""The fields of each line, in order: the repository's name, language, and stars on the newest board it was on, that
board day, its rank that day, every board day it was on with its rank there (`2026-11-25:182,2026-11-26:221`), and its
description, last."""


EXTRA = ("github_id", "headline", "topics", "license", "pushed_at", "gained_1_day", "recent_forks", "what_it_is")
"""The extra columns of catalogue.tsv, format 1. An absent figure stays empty (#505, #507)."""


def starting_subjects(identities: Iterable[int], summaries: dict[int, dict]) -> list[tuple[str, int]]:
    """Search starts with the six most common subjects among the catalogue's distinct repositories (#600).

    Two groups in the same subject still give a reader only one repository to find there.
    """
    counts: Counter[str] = Counter()
    for github_id in identities:
        paths = summaries.get(github_id, {}).get("groups", ())
        counts.update({path.partition(" > ")[0] for path in paths})
    return sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:6]


def topic_ids(
    identities: Iterable[int], summaries: dict[int, dict], paths: dict[str, str]
) -> dict[str, tuple[str, list[str | tuple[str, str]]]]:
    """Give Search just the groups the catalogue uses, with their subject's id and name once per subject (#601).

    A shared address keeps the taxonomy's id even when a label changes. Most groups have a label like
    "Table Extraction" for "table-extraction", so Search can read it from the id alone. Keep every exception
    beside its id, since the query service takes the exact path.
    """
    used = {path for github_id in identities for path in summaries.get(github_id, {}).get("groups", ())}
    subjects: dict[str, tuple[str, list[str | tuple[str, str]]]] = {}
    for key, path in paths.items():
        if path in used:
            domain, _, group = key.partition("/")
            subject, _, label = path.partition(" > ")
            groups = subjects.setdefault(domain, (subject, []))[1]
            regular = " ".join(word.capitalize() for word in group.split("-"))
            groups.append(group if regular == label else (group, label))
    return subjects


def repo_list(boards: list[dict], *, summaries: dict[int, dict] | None = None) -> str:
    """The list's text for `boards`, newest first: its format line, its field line, and one line for each GitHub id on
    any board, which a rename or a transfer keeps, under the name, language, and stars of the newest board that listed
    it. A tab or a line break in a name, a language, or a description is made a space (P5). Walking oldest first, the
    last board a repository is on is the one whose figures are kept, and its history is already in order."""
    found: dict[int, dict] = {}
    for board in reversed(boards):
        for row in board["rows"]:
            found.setdefault(row["github_id"], {"days": []})["days"].append(f"{board['board_day']}:{row['rank']}")
            found[row["github_id"]].update(row=row, day=board["board_day"])
    lines = (
        [f"# rising-repos list, format {LIST_FORMAT}", "\t".join(FIELDS)]
        if summaries is None
        else ["# rising-repos catalogue, format 1", "\t".join(FIELDS + EXTRA)]
    )
    for seen in found.values():
        row = seen["row"]
        extra = ()
        if summaries is not None:
            summary = summaries.get(row["github_id"], {})
            extra = (
                row["github_id"],
                summary.get("headline", ""),
                json.dumps(summary.get("groups", []), ensure_ascii=False, separators=(",", ":")),
                *(row.get(key) for key in ("license", "pushed_at", "gained_1_day", "recent_forks")),
                summary.get("what_it_is", ""),
            )
        lines.append(
            "\t".join(
                one_line(str(field)) if field is not None else ""
                for field in (
                    row["full_name"],
                    row["language"] or "",
                    row["stars"],
                    seen["day"],
                    row["rank"],
                    ",".join(seen["days"]),
                    row["description"] or "",
                    *extra,
                )
            )
        )
    return "\n".join(lines) + "\n"
