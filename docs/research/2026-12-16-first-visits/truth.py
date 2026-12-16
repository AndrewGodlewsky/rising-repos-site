"""Check first-visit answers against board files through the day a visitor saw (#521)."""

import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path


def answers(day, names):
    days = Path("site-data/boards/days")
    newest = json.loads((days / day / "daily.json").read_bytes())
    assert newest["board_day"] == day
    rust = [r for r in newest["rows"] if r.get("language") == "Rust"]
    print(day, len(newest["rows"]), "rows")
    for row in sorted(rust, key=lambda r: r["rank"])[:5]:
        print(row["rank"], row["full_name"], row["stars"])
    history = defaultdict(list)
    ids = defaultdict(set)
    for path in sorted(days.glob("*/daily.json")):
        if path.parent.name > day:
            continue
        board = json.loads(path.read_bytes())
        for row in board["rows"]:
            key = row["github_id"]
            ids[row["full_name"].casefold()].add(key)
            history[key].append((board["board_day"], row))
    for name in names:
        keys = ids[name.casefold()]
        if not keys:
            print(name, "no matching name through", day)
        for key in sorted(keys):
            entries = history[key]
            first, best = min(entries, key=lambda pair: (pair[1]["rank"], pair[0]))
            print(name, key, "first best", best["rank"], first)
            for when, row in entries:
                rank = row["rank"]
                page = "more/" if rank > 50 else ""
                print(
                    when,
                    row["full_name"],
                    rank,
                    row.get("language"),
                    row["stars"],
                    "one day",
                    row.get("gained_1_day"),
                    "30 days",
                    row.get("gained_30_days"),
                    f"https://risingrepos.com/days/{when}/{page}",
                )


if __name__ == "__main__":
    answers(date.fromisoformat(sys.argv[1]).isoformat(), sys.argv[2:])
