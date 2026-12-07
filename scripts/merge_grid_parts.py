"""Merge partial GRID conversion outputs (from --offset/--limit runs) into one
slice directory. Dedupes on each entity's natural key. Local tooling only;
outputs stay git-ignored like any converted GRID data."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

KEYS = {
    "tournaments": lambda r: r["tournament_id"],
    "series": lambda r: r["series_id"],
    "teams": lambda r: r["team_id"],
    "players": lambda r: r["player_id"],
    "champions": lambda r: r["champion_id"],
    "matches": lambda r: r["match_id"],
    "drafts": lambda r: (r["match_id"], r["order"]),
    "teamstats": lambda r: (r["match_id"], r["team_id"]),
    "stats": lambda r: (r["match_id"], r["player_id"]),
    "objectives": lambda r: (r["match_id"], r["t_s"], r["team_id"], r["objective"]),
    "patches": lambda r: r["patch"],
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("parts", nargs="+")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for k, key in KEYS.items():
        seen: dict = {}
        for part in args.parts:
            f = Path(part) / f"{k}.json"
            if f.exists():
                for row in json.loads(f.read_text()):
                    seen[key(row)] = row
        rows = list(seen.values())
        (out / f"{k}.json").write_text(json.dumps(rows))
        print(f"  {k}: {len(rows)}")


if __name__ == "__main__":
    main()
