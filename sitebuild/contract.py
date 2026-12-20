"""Reading the data files that RisingRepos publishes into site-data/, as its data contract defines them.

The contract is RisingRepos's src/risingrepos/publishing/contract/README.md. Each file is checked against the
schema that is shipped with it, in site-data/contract/, before anything is built from it.
"""

import json
from collections.abc import Callable, Iterator
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import NoReturn

import fastjsonschema

SCHEMA_VERSION_NEEDED = 1
"""The lowest `schema_version` the pages need. A file below it fails the build."""


class DataError(Exception):
    """A data file or a schema the pages cannot be built from. The message names the file."""


def boards(data: Path) -> list[dict]:
    """The daily board of every board day in the index, newest first, each read and checked with the index.

    The index names every board day a single time, newest first, and the pages rely on that order: the latest
    page shows the first, and each board day's page links to the board days beside it. Each entry's `row_count`
    must be the number of rows in its board day's file (RisingRepos#115). The pages count a board's rows from the
    file, which they read anyway, so the check is what holds the index's count true for whatever else reads it.
    """
    path = data / "boards" / "index.json"
    index = _read(path, _validator(data / "contract" / "index.schema.json"))
    # The index as a whole first, its dates and their order, so that a fault in it is named before any board day's
    # file is read; then each board day's file, with its count.
    days = [entry["board_day"] for entry in index["board_days"]]
    for day in days:
        try:
            date.fromisoformat(day)
        except ValueError:
            raise DataError(f"{path} lists {day!r}, which is not a date") from None
    for newer, older in zip(days, days[1:], strict=False):
        if newer <= older:
            raise DataError(f"{path} lists {newer} before {older}: it must list each board day once, newest first")
    validate = _validator(data / "contract" / "daily.schema.json")
    read = []
    for entry in index["board_days"]:
        if "row_count" not in entry:  # only where the schema shipped with the index does not require it
            raise DataError(f"{path} lists {entry['board_day']} without its row_count")
        board = _board(data, entry["board_day"], validate)
        if entry["row_count"] != len(board["rows"]):
            raise DataError(
                f"{path} gives {entry['board_day']} {entry['row_count']} rows, and its file holds {len(board['rows'])}"
            )
        read.append(board)
    return read


def latest_board(data: Path) -> dict:
    """The daily board of the newest board day, the one the site's root shows. It is the first of `boards`, so it
    fails wherever the build would. The site eval reads it to know which board day the site should state."""
    return boards(data)[0]


NONE_FIT = "none_fit"
"""Sentinel group identifier used alone in a summary when no canonical taxonomy group fits."""


def summaries(data: Path) -> dict[int, dict]:
    """Every repository summary under `data/summaries/`, keyed by `github_id`, with each canonical group id resolved
    to its human-readable path from `data/summaries/taxonomy.json` (AndrewGodlewsky/RisingRepos#374)."""
    return summaries_with_paths(data)[0]


def summaries_with_paths(data: Path) -> tuple[dict[int, dict], dict[str, str]]:
    """Read the summaries and keep the checked mapping of group ids to paths for shared Search addresses (#601).

    Sites and older data folders without `summaries/` return an empty mapping so older data continues to build
    unchanged (STANDARDS.md P18). Once `summaries/` is present, `taxonomy.json` and every monthly shard under
    `summaries/months/*/summaries.json` are checked against their shipped schemas and cross-field contract rules
    before any page is written (STANDARDS.md P19).
    """
    folder = data / "summaries"
    if not folder.exists():
        return {}, {}
    taxonomy_path = folder / "taxonomy.json"
    months_dir = folder / "months"
    shard_paths = sorted(months_dir.glob("*/summaries.json")) if months_dir.is_dir() else []
    if not taxonomy_path.exists() and not shard_paths:
        return {}, {}

    taxonomy = _read(taxonomy_path, _validator(data / "contract" / "taxonomy.schema.json"))
    group_paths = _check_taxonomy(taxonomy_path, taxonomy)

    summaries_schema = data / "contract" / "summaries.schema.json"
    if not shard_paths:
        if summaries_schema.exists():
            _validator(summaries_schema)
        return {}, {}
    validate_shard = _validator(summaries_schema)
    found: dict[int, dict] = {}
    for shard_path in shard_paths:
        shard = _read(shard_path, validate_shard)
        _check_shard(shard_path, shard, group_paths, found)
    return found, group_paths


def _check_shard(path: Path, shard: dict, group_paths: dict[str, str], found: dict[int, dict]) -> None:
    """Verify cross-field invariants on one monthly summary shard and store history-ready entries into `found`."""
    month = path.parent.name
    if shard["month"] != month:
        raise DataError(f"{path} holds month {shard['month']}, and its folder is {month}")
    previous_id: int | None = None
    for item in shard["summaries"]:
        github_id = item["github_id"]
        if previous_id is not None and github_id <= previous_id:
            raise DataError(f"{path} lists github_id {github_id} after {previous_id}: must ascend")
        previous_id = github_id
        if github_id in found:
            raise DataError(f"{path} lists github_id {github_id} more than once across monthly shards")
        try:
            date.fromisoformat(item["board_day"])
        except ValueError:
            raise DataError(f"{path} gives {item['board_day']!r}, which is not a date") from None
        if item["board_day"][:7] != month:
            raise DataError(f"{path} gives board_day {item['board_day']}, outside month {month}")
        try:
            datetime.fromisoformat(item["summarised_at"])
        except ValueError:
            raise DataError(f"{path} gives {item['summarised_at']!r}, which is not a timestamp") from None
        raw_groups = item["groups"]
        if raw_groups == [NONE_FIT]:
            resolved: list[str] = []
        elif NONE_FIT in raw_groups:
            raise DataError(f"{path} mixes none_fit with other groups for github_id {github_id}")
        else:
            unknown = [gid for gid in raw_groups if gid not in group_paths]
            if unknown:
                raise DataError(f"{path} names unknown group {unknown[0]!r} for github_id {github_id}")
            resolved = [group_paths[gid] for gid in raw_groups]
        entry: dict[str, object] = {
            "headline": item["headline"],
            "what_it_is": item["what_it_is"],
            "how": item["how"],
        }
        if resolved:
            entry["groups"] = resolved
        # The language the README is written in, which an opened row's facts give after its language. It is optional
        # and may be null, so that RisingRepos can publish it after the site takes it (#487, RisingRepos#416); only a
        # given one is kept.
        if item.get("readme_language"):
            entry["readme_language"] = item["readme_language"]
        found[github_id] = entry


def _check_taxonomy(path: Path, taxonomy: dict) -> dict[str, str]:
    """Verify cross-field taxonomy invariants and return `{group_id: path}`."""
    domain_ids: list[str] = []
    seen_domains: set[str] = set()
    for domain in taxonomy["domains"]:
        dom_id = domain["id"]
        if dom_id in seen_domains:
            raise DataError(f"{path} lists domain {dom_id!r} more than once")
        seen_domains.add(dom_id)
        domain_ids.append(dom_id)
    if domain_ids != sorted(domain_ids):
        raise DataError(f"{path} must list domains sorted by id ascending")

    group_ids: list[str] = []
    group_paths: dict[str, str] = {}
    for group in taxonomy["groups"]:
        gid, dom_id = group["id"], group["domain"]
        if gid in group_paths:
            raise DataError(f"{path} lists group {gid!r} more than once")
        if dom_id not in seen_domains:
            raise DataError(f"{path} lists group {gid!r} under unknown domain {dom_id!r}")
        if not gid.startswith(f"{dom_id}/"):
            raise DataError(f"{path} gives group {gid!r} outside its domain prefix {dom_id}/")
        group_ids.append(gid)
        group_paths[gid] = group["path"]
    if group_ids != sorted(group_ids):
        raise DataError(f"{path} must list groups sorted by id ascending")
    return group_paths


def _board(data: Path, day: str, validate: Callable[[object], object]) -> dict:
    """A board day's file, once it matches its schema, sits in its own day's folder, and, where it gives one, gives a
    start of the daily job no later than its publish time. The contract's description of `daily_job_started_at`
    says the start is at or before `published_at`, counted to the second as both are written, which a schema cannot
    say of two fields, so the build holds the file to it here (AndrewGodlewsky/RisingRepos#133)."""
    path = data / "boards" / "days" / day / "daily.json"
    board = _read(path, validate)
    if board["board_day"] != day:
        raise DataError(f"{path} holds the board day {board['board_day']}, and its folder is {day}")
    started = board.get("daily_job_started_at")
    if started and datetime.fromisoformat(started) > datetime.fromisoformat(board["published_at"]):
        raise DataError(
            f"{path} says the daily job started at {started}, after its published_at, {board['published_at']}: "
            "the contract gives a start no later than the publish"
        )
    return board


def _read(path: Path, validate: Callable[[object], object]) -> dict:
    """The data file at `path`, once it matches its schema and is in a version the pages read."""
    value = _load(path)
    try:
        validate(value)
    except fastjsonschema.JsonSchemaValueException as error:
        raise DataError(f"{path} does not match its schema: {error.message}") from error
    version = value.get("schema_version") if isinstance(value, dict) else None
    if not isinstance(version, int) or version < SCHEMA_VERSION_NEEDED:
        raise DataError(
            f"{path} is in version {version} of the data contract, "
            f"and the pages need version {SCHEMA_VERSION_NEEDED} or later"
        )
    return value


@lru_cache(maxsize=16)
def _compile_schema(raw: str) -> Callable[[object], object]:
    """Compile a validated schema's JSON text once per distinct schema text (#253)."""
    return fastjsonschema.compile(json.loads(raw), handlers=_NO_REMOTE_DOCUMENTS)


def _validator(path: Path) -> Callable[[object], object]:
    """Compile the schema at `path`, which may refer only within itself.

    fastjsonschema turns a schema into Python and fetches any remote document a `$ref` resolves to. The
    schema arrives with the data, so a `$ref` that does not start with '#' is refused before compiling, and
    the compiler is given a handler for every kind of address that refuses to fetch it: a reference that
    starts with '#' still resolves to a remote document under some `$id`s.
    """
    try:
        raw = path.read_text(encoding="utf-8")
        schema = json.loads(raw)
    except (OSError, ValueError) as error:
        raise DataError(f"{path} cannot be read as JSON: {error}") from error
    outside = [ref for ref in _refs(schema) if not (isinstance(ref, str) and ref.startswith("#"))]
    if outside:
        raise DataError(f"{path} refers to {outside[0]!r}, outside itself. A schema may refer only within itself")
    try:
        return _compile_schema(raw)
    except fastjsonschema.JsonSchemaDefinitionException as error:
        raise DataError(f"{path} is not a schema the build can use: {error}") from error


def _refs(node: object) -> Iterator[object]:
    """Every `$ref` in a schema, wherever it is."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$ref":
                yield value
            yield from _refs(value)
    elif isinstance(node, list):
        for item in node:
            yield from _refs(item)


def _refuse(address: str) -> NoReturn:
    raise fastjsonschema.JsonSchemaDefinitionException(f"it refers to {address}, which is outside itself")


class _EveryScheme(dict):
    """fastjsonschema's `handlers`: it asks `scheme in handlers`, then calls `handlers[scheme](address)`, and
    fetches with urllib when no handler is given. This holds every scheme, and each one refuses."""

    def __contains__(self, scheme):
        return True

    def __getitem__(self, scheme):
        return _refuse


_NO_REMOTE_DOCUMENTS = _EveryScheme()


def _load(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise DataError(f"{path} cannot be read as JSON: {error}") from error
