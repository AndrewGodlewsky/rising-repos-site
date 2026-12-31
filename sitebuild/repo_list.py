"""The list of every repository that has been on a board, `/repos.tsv`, for the query service (#177), and the
catalogue it searches, `/catalogue/index.json` and its parts (#505, #647).

The service is a Rust Worker in another repository, which fetches these files when it starts and again every few
minutes, so that a new board day reaches its search with no deploy of the Worker (#175). Each format is therefore a
contract between the two repositories: a change to a field, its order, or the opening lines raises its format, and the
Worker reads the new one before the site writes it. The Worker refuses a whole file for one line it cannot read, and
keeps the one it held.
"""

import hashlib
import json
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from itertools import combinations
from random import Random

from sitebuild import game_development
from sitebuild.agent_copy import one_line
from sitebuild.contract import PLUGS_INTO
from sitebuild.history import band_of, bands_of

LIST_FORMAT = 1
"""The version of the list's layout, which its first line states."""

FIELDS = ("full_name", "language", "stars", "last_board_day", "last_rank", "history", "description")
"""The fields of each line, in order: the repository's name, language, and stars on the newest board it was on, that
board day, its rank that day, every board day it was on with its rank there (`2026-11-25:182,2026-11-26:221`), and its
description, last."""


EXTRA = ("github_id", "headline", "topics", "license", "pushed_at", "gained_1_day", "recent_forks", "what_it_is")
"""The extra columns of catalogue.tsv, format 1. An absent figure stays empty (#505, #507)."""

CATALOGUE_FORMAT = 4
"""The version of the catalogue's layout, which its first line states. Format 2 added `DATED`, format 3 the established
repositories and `ENRICHED` (#612, AndrewGodlewsky/rising-repos-api#25), and format 4 the summary's `PLUGS_INTO` fields
(#659, AndrewGodlewsky/rising-repos-api#40)."""

CATALOGUE_DIR = "catalogue"
"""The folder holding the catalogue's manifest and its parts (#647)."""

CATALOGUE_INDEX = f"{CATALOGUE_DIR}/index.json"
"""The manifest naming each part of the catalogue, read first by AndrewGodlewsky/rising-repos-api#34 (#647)."""

CATALOGUE_PART_BYTES = 8 * 1024 * 1024
"""The byte target for each part of the catalogue, well below Cloudflare Pages' 25 MiB per-file limit (#647)."""

CATALOGUE_MAX_PARTS = 20
"""The most parts the manifest contract allows (AndrewGodlewsky/rising-repos-api#34)."""

DATED = ("created_at", "star_band")
"""When the repository was created, and the label of its star band, as a board's filter words it."""

ENRICHED = (
    "source",
    "archived",
    "readme_language",
    "kind",
    "platforms",
    "alternatives_to",
    "search_phrases",
    "how",
)
"""The columns format 3 adds: whether the repository was on a board (`board`) or is there for its stars alone
(`established`), whether it is archived (`1`, `0`, or empty when unknown), the language of its README, and what its
summary gives of its kind, platforms, alternatives, search phrases, and how it works (#612, #613, #614, #616). A list
is a JSON array, and a summary that does not give it leaves it empty."""

CATALOGUE_FIELDS = FIELDS + EXTRA + DATED + ENRICHED + PLUGS_INTO


def starting_subjects(identities: Iterable[int], summaries: dict[int, dict]) -> list[tuple[str, int]]:
    """Search starts with the six most common subjects among the catalogue's distinct repositories (#600).

    Two groups in the same subject still give a reader only one repository to find there.
    """
    counts: Counter[str] = Counter()
    for github_id in identities:
        paths = summaries.get(github_id, {}).get("groups", ())
        counts.update({path.partition(" > ")[0] for path in paths})
    return sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:6]


def search_opening(boards: list[dict], catalogue: dict[int, dict]) -> dict:
    """Serve the first page of the archive without asking the query service on a blank visit (#828).

    Use the latest row under each id and break a tie at the best rank by the earliest day. The first
    branches of the explorer count a repository only once per topic, as the query service does.
    """
    seen = on_boards(boards)
    groups = Counter(path for key in seen for path in set(catalogue.get(key, {}).get("groups", ())))
    children = {}
    for subject, _ in starting_subjects(seen, catalogue) + [(game_development.NAME, 0)]:
        branch = [path for path in groups if path.startswith(subject + " > ")]
        children[subject] = sorted(((path, groups[path]) for path in branch), key=lambda x: (-x[1], x[0]))[:3]

    # A full search page holds ten rows. The first Next must pick up where this page leaves off (#836).
    page_size = 10
    results = []
    ordered = sorted(seen, key=lambda key: (-seen[key]["row"]["stars"], seen[key]["row"]["full_name"].lower()))
    for key in ordered[:page_size]:
        entry = seen[key]
        row = entry["row"]
        first, best = min((pair.split(":") for pair in entry["days"]), key=lambda pair: int(pair[1]))
        summary = catalogue.get(key, {})
        description = row.get("description") or ""
        results.append(
            {
                "repository": row["full_name"],
                "github_id": key,
                "language": row["language"] or "",
                "stars": row["stars"],
                "board_count": len(entry["days"]),
                "best_rank": int(best),
                "first_best_day": first,
                "last_board_day": entry["board"]["board_day"],
                "last_rank": row["rank"],
                "generated_headline": summary.get("headline") or description,
                "generated_summary": summary.get("what_it_is") or description,
                "generated_how": summary.get("how") or "",
                "license": row.get("license") or "",
                "topics": summary.get("groups", [])[:3],
            }
        )
    return {
        "results": results,
        "total": len(seen),
        "page_size": page_size,
        "children": children,
        "uncategorised": sum(not catalogue.get(key, {}).get("groups") for key in seen),
    }


def topic_ids(
    identities: Iterable[int], summaries: dict[int, dict], paths: dict[str, str]
) -> dict[str, tuple[str, list[str | tuple[str, str]], int, list[int]]]:
    """Give Search just the groups the catalogue uses, with their subject's id and name once per subject (#601).

    A shared address keeps the taxonomy's id even when a label changes. Most groups have a label like
    "Table Extraction" for "table-extraction", so Search can read it from the id alone. Keep every exception
    beside its id, since the query service takes the exact path.
    """
    # Keep the counts beside the ids in the same order. Two topics under one subject still give
    # the directory just one repository for that subject (#840).
    used: Counter[str] = Counter()
    totals: Counter[str] = Counter()
    for github_id in identities:
        assigned = set(summaries.get(github_id, {}).get("groups", ()))
        used.update(assigned)
        totals.update({path.partition(" > ")[0] for path in assigned})
    subjects: dict[str, tuple[str, list[str | tuple[str, str]], int, list[int]]] = {}
    for key, path in paths.items():
        if path in used:
            domain, _, group = key.partition("/")
            subject, _, label = path.partition(" > ")
            _, groups, _, counts = subjects.setdefault(domain, (subject, [], totals[subject], []))
            counts.append(used[path])
            regular = " ".join(word.capitalize() for word in group.split("-"))
            groups.append(group if regular == label else (group, label))
    return subjects


def topic_pairs(
    days: Iterable[dict[int, dict]], summaries: dict[int, dict], paths: dict[str, str]
) -> dict[str, list[tuple[str, str]]]:
    """Give Surprise me up to twelve pairs per board window, each witnessed by a repository on a board (#605).

    Count back through boards with rows, keeping the newest appearance of each pair. Take a repeatable sample
    across each window so that the page stays small and two builds of the same boards agree.
    """
    ids = {path: key for key, path in paths.items()}
    newest = {}
    for day, rows in enumerate(filter(None, days), 1):
        for github_id in rows:
            groups = summaries.get(github_id, {}).get("groups", ())
            for left, right in combinations(sorted(ids[path] for path in groups), 2):
                if left.partition("/")[0] != right.partition("/")[0]:
                    newest.setdefault((left, right), day)
    pairs = {}
    for window in (7, 30, 90, None):
        eligible = [pair for pair, day in newest.items() if window is None or day <= window]
        pairs[str(window or "")] = Random(605).sample(eligible, min(12, len(eligible)))
    return pairs


def on_boards(boards: list[dict]) -> dict[int, dict]:
    """Each GitHub id on any of `boards`, newest first, which a rename or a transfer keeps: the row of the newest board
    that listed it, that board, and every board day it was on with its rank there, oldest first. Walking oldest first,
    the last board a repository is on is the one whose row is kept, and its history is already in order."""
    found: dict[int, dict] = {}
    for board in reversed(boards):
        for row in board["rows"]:
            found.setdefault(row["github_id"], {"days": []})["days"].append(f"{board['board_day']}:{row['rank']}")
            found[row["github_id"]].update(row=row, board=board)
    return found


def line(fields: Iterable[object]) -> str:
    """One line of either file: each field made text, with a tab or a line break in it made a space (P5), and None
    left empty."""
    return "\t".join(one_line(str(field)) if field is not None else "" for field in fields)


def repo_list(boards: list[dict]) -> str:
    """The list's text for `boards`, newest first: its format line, its field line, and one line for each GitHub id on
    any board, under the name, language, and stars of the newest board that listed it."""
    lines = [f"# rising-repos list, format {LIST_FORMAT}", "\t".join(FIELDS)]
    for seen in on_boards(boards).values():
        lines.append(line(board_fields(seen)))
    return "\n".join(lines) + "\n"


def board_fields(seen: dict) -> tuple:
    """The fields of `/repos.tsv` for a repository on a board, as `on_boards` found it, which the catalogue's line
    also opens with."""
    row = seen["row"]
    days = ",".join(seen["days"])
    return (
        row["full_name"],
        row["language"],
        row["stars"],
        seen["board"]["board_day"],
        row["rank"],
        days,
        row["description"],
    )


def as_json(values: list[str] | dict[str, list[str]]) -> str:
    """A list, or the two lists of `modalities`, as the catalogue writes it: one line of JSON, with each character as it
    is."""
    return json.dumps(values, ensure_ascii=False, separators=(",", ":"))


def catalogue_header() -> str:
    """The two opening lines of every format 4 catalogue part."""
    return f"# rising-repos catalogue, format {CATALOGUE_FORMAT}\n" + "\t".join(CATALOGUE_FIELDS) + "\n"


def catalogue_rows(
    boards: list[dict],
    summaries: Mapping[int, dict],
    described: Mapping[int, dict],
    established: Sequence[dict] = (),
) -> list[str]:
    """Every data line of the format 4 catalogue: each repository on any of `boards`, as `/repos.tsv` gives it and
    with its summary, and then each repository of `established` that no board listed (#612).

    A repository on a board keeps the figures of the newest board that listed it, its band among that board's star
    bands, and its history, and takes only `archived` from the established list, which no board gives (P20). One
    that was never on a board leaves every board field empty: its board day, rank, history, gain, and forks. Its band
    is the newest board's band for its stars, as the board gives the bands and keeps no limits of its own (B1).
    `summaries` and `described` give each repository's summary and the summary's `DESCRIBED` fields by its id, a
    board's or an established one's. A data folder without the established list, or with summaries from before a
    field, writes the field empty (P18).
    """
    archived = {repository["github_id"]: repository["archived"] for repository in established}
    newest_bands = bands_of(boards[0]) if boards else []
    lines = []
    found = on_boards(boards)
    bands = {}
    for github_id, seen in found.items():
        row, board = seen["row"], seen["board"]
        if board["board_day"] not in bands:
            bands[board["board_day"]] = bands_of(board)
        lines.append(
            line(
                (
                    *board_fields(seen),
                    *described_fields(
                        github_id,
                        summaries,
                        (row.get("license"), row.get("pushed_at"), row.get("gained_1_day"), row.get("recent_forks")),
                    ),
                    row.get("created_at"),
                    band_label(bands[board["board_day"]], row["stars"]),
                    "board",
                    flag(archived.get(github_id)),
                    *enriched_fields(github_id, summaries, described),
                )
            )
        )
    for repository in established:
        github_id = repository["github_id"]
        if github_id in found:
            continue
        lines.append(
            line(
                (
                    repository["full_name"],
                    repository["language"],
                    repository["stars"],
                    "",
                    "",
                    "",
                    repository["description"],
                    *described_fields(github_id, summaries, (repository["license"], repository["pushed_at"], "", "")),
                    repository["created_at"],
                    band_label(newest_bands, repository["stars"]),
                    "established",
                    flag(repository["archived"]),
                    *enriched_fields(github_id, summaries, described),
                )
            )
        )
    return lines


def catalogue(
    boards: list[dict],
    summaries: Mapping[int, dict],
    described: Mapping[int, dict],
    established: Sequence[dict] = (),
) -> str:
    """The whole catalogue as one format 4 text."""
    rows = catalogue_rows(boards, summaries, described, established)
    return catalogue_header() + ("\n".join(rows) + "\n" if rows else "")


def catalogue_parts(
    boards: list[dict],
    summaries: Mapping[int, dict],
    described: Mapping[int, dict],
    established: Sequence[dict] = (),
    *,
    part_bytes: int | None = None,
) -> dict[str, str]:
    """The catalogue split into bounded format 4 parts under `catalogue/`, with `catalogue/index.json` naming each one
    in order (#647).

    Each part carries the full two-line format 4 header so it parses on its own, stays within `part_bytes` UTF-8 bytes
    (unless one row alone exceeds it), and takes a content-hashed filename (`part-01-<sha256[:8]>.tsv`) so an edge
    cache cannot pair a fresh manifest with an older part (AndrewGodlewsky/rising-repos-api#34). An empty catalogue
    still writes one header-only part so the manifest always holds at least one entry.
    """
    limit = CATALOGUE_PART_BYTES if part_bytes is None else part_bytes
    header = catalogue_header()
    header_size = len(header.encode("utf-8"))
    chunks: list[list[str]] = []
    current: list[str] = []
    size = header_size
    for row in catalogue_rows(boards, summaries, described, established):
        row_size = len(row.encode("utf-8")) + 1
        if current and size + row_size > limit:
            chunks.append(current)
            current = []
            size = header_size
        current.append(row)
        size += row_size
    if current or not chunks:
        chunks.append(current)
    if len(chunks) > CATALOGUE_MAX_PARTS:
        raise ValueError(f"catalogue needs {len(chunks)} parts, over the manifest limit of {CATALOGUE_MAX_PARTS}")
    files: dict[str, str] = {}
    listed: list[str] = []
    for index, chunk in enumerate(chunks, 1):
        text = header + ("\n".join(chunk) + "\n" if chunk else "")
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]
        path = f"{CATALOGUE_DIR}/part-{index:02d}-{digest}.tsv"
        files[path] = text
        listed.append(f"/{path}")
    files[CATALOGUE_INDEX] = json.dumps({"format": CATALOGUE_FORMAT, "parts": listed}, separators=(",", ":")) + "\n"
    return files


def described_fields(github_id: int, summaries: Mapping[int, dict], figures: tuple) -> tuple:
    """Format 1's `EXTRA` fields: the id, the summary's headline and topics, the four `figures` of the row, and the
    summary's account of what the project is."""
    summary = summaries.get(github_id, {})
    return (github_id, summary.get("headline"), as_json(summary.get("groups", [])), *figures, summary.get("what_it_is"))


def enriched_fields(github_id: int, summaries: Mapping[int, dict], described: Mapping[int, dict]) -> tuple:
    """Format 3's `ENRICHED` fields after `source` and `archived`, and then format 4's `PLUGS_INTO`, from the summary
    and its `DESCRIBED` fields. A field the summary leaves out is None, and an empty list is still written, since an
    empty `requirements` says that the README names none (#659)."""
    summary = summaries.get(github_id, {})
    given = {
        field: value if isinstance(value, str) else as_json(value)
        for field, value in described.get(github_id, {}).items()
    }
    return (
        summary.get("readme_language"),
        *(given.get(field) for field in ("kind", "platforms", "alternatives_to", "search_phrases")),
        summary.get("how"),
        *(given.get(field) for field in PLUGS_INTO),
    )


def band_label(bands: list, stars: int) -> str:
    """The label of the band among `bands` that `stars` falls in, as a board's filter words it, or empty for a board
    from a data folder whose contract had no `star_bands` yet, which gives no bands (P18)."""
    return band_of(bands, stars).label if bands else ""


def flag(value: bool | None) -> str:
    """`1` or `0` for a known yes or no, and empty for one not known."""
    return "" if value is None else str(int(value))
