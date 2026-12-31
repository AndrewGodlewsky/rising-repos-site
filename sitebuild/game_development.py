"""A Search preset for making games, across all the boards (#823)."""

import re
from collections import Counter

SUBJECT = "game-development"
NAME = "Game Development"
LABELS = {"ai-skills": "AI Skills for Games", "engines": "Engines", "tools": "Development Tools"}
PATHS = {f"{SUBJECT}/{key}": f"{NAME} > {label}" for key, label in LABELS.items()}

# Game Ecosystem includes tools for players. Even Game Build Tools means character builds (#823).
TOOLS = {
    "ai-agents/npc-agents",
    "game-ecosystem/game-publishing",
    "game-ecosystem/mod-creation-tools",
    "game-ecosystem/multiplayer-frameworks",
    "mcp-tools/game-engine-tools",
    "mcp-tools/pixel-art-tools",
}
ENGINES = {
    "game-engines/full-engines",
    "game-engines/custom-engine-frameworks",
    "game-engines/engine-replacements",
    "game-engines/narrative-engines",
    "game-engines/turn-based-game-engines",
}
SKILLS = {"agent-skills/game-development-skills", "curated-lists/game-agent-skills"}

# Some engine skills are filed only under AI Coding, and some rows have no summary yet (#823).
DEVELOPMENT = re.compile(
    r"\b(?:game ?dev(?:elopment)?|game (?:engines?|design|audio|sprites?|skills?|vfx)|"
    r"unreal engine|godot (?:plugin|addon|extension)|gdscript|unity (?:editor|plugin)|"
    r"playtests? (?:web )?games|(?:building|making|creating) (?:\w+ ){0,3}games|"
    r"(?:generat\w*|rigged|creat\w*) (?:\w+ ){0,3}game assets?)\b",
    re.I,
)


def category(row: dict, summary: dict, details: dict, ids: dict[str, str]) -> str | None:
    """Find one place for a repository, giving a skill for an engine precedence over the engine (#823)."""
    groups = {ids[path] for path in summary.get("groups", ())}
    if groups & SKILLS:
        return "ai-skills"
    text = summary.get("headline") or row.get("description") or ""
    if re.search(
        r"\b(?:mod manager|trainer menu|game bots|recompilations?|source port|demo|asset packs?|asset collection)\b",
        text,
        re.I,
    ):
        return None
    words = re.sub("[-_/]", " ", row["full_name"].partition("/")[2] + " " + text)
    engine = any(key.startswith("game-engines/") for key in groups)
    sprites = any(key.endswith("/sprite-generators") for key in groups) and re.search("sprite|pixel", text, re.I)
    skill = details.get("ai_addon") in ("agent-skill", "skill-hub") or re.search(r"\bskills?\b", words, re.I)
    if skill and "game-ecosystem/game-assets" in groups:
        return "ai-skills"
    if not engine and not groups & TOOLS:
        if any(
            key.startswith(("open-games/", "curated-lists/", "emulation/", "xr-and-spatial/vr-game-mods"))
            for key in groups
        ):
            return None
        if not sprites and not DEVELOPMENT.search(words):
            return None
    if skill:
        return "ai-skills"
    if groups & ENGINES or (not groups and re.search(r"\bgame engine\b", words, re.I)):
        return "engines"
    return "tools"


def add_topics(
    days: list[dict[int, dict]], catalogue: dict[int, dict], described: dict[int, dict], paths: dict[str, str]
) -> Counter[str]:
    """Add one topic to the catalogue alone, so one subject finds all three groups before paging (#823).

    Each GitHub id counts once under its newest name. The board's summary keeps its original groups.
    """
    ids = {path: key for key, path in paths.items()}
    counts: Counter[str] = Counter()
    latest = {github_id: row for day in reversed(days) for github_id, row in day.items()}
    for github_id, row in latest.items():
        summary = catalogue.get(github_id, {})
        key = category(row, summary, described.get(github_id, {}), ids)
        if key:
            topic = PATHS[f"{SUBJECT}/{key}"]
            catalogue[github_id] = {**summary, "groups": [*summary.get("groups", ()), topic]}
            counts[key] += 1
    return counts
