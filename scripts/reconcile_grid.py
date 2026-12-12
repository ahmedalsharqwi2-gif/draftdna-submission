"""Local reconciliation report for a converted GRID slice (no GRID data committed).

Checks referential and statistical invariants over the converted entity JSONs
and prints a report. Exit code 1 on any failed invariant, so it can run in CI
against a FABRICATED fixture slice and locally against the real local slice.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ENTITY_KEYS = {
    "tournaments": "tournament_id", "series": "series_id", "teams": "team_id",
    "players": "player_id", "champions": "champion_id", "matches": "match_id",
    "drafts": None, "teamstats": None, "stats": None, "objectives": None,
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    args = ap.parse_args()
    d = Path(args.dir)
    data = {k: json.loads((d / f"{k}.json").read_text()) for k in ENTITY_KEYS if (d / f"{k}.json").exists()}

    failures: list[str] = []
    matches = {m["match_id"] for m in data.get("matches", [])}
    champs = {c["champion_id"] for c in data.get("champions", [])}

    # referential integrity: every fact row points at a real converted match
    for k in ("drafts", "teamstats", "stats", "objectives"):
        orphans = [r for r in data.get(k, []) if r["match_id"] not in matches]
        if orphans:
            failures.append(f"{k}: {len(orphans)} rows reference unknown match_id "
                            f"(e.g. {orphans[0]['match_id']})")

    # champion referential integrity (drafts + stats)
    ref = {r["champion_id"] for r in data.get("drafts", [])} | \
          {r["champion_id"] for r in data.get("stats", [])}
    missing = ref - champs
    if missing:
        failures.append(f"champions: {len(missing)} referenced ids missing from champions.json")

    # duplicates
    dup_drafts = [k for k, n in Counter((r["match_id"], r["order"]) for r in data.get("drafts", [])).items() if n > 1]
    if dup_drafts:
        failures.append(f"drafts: {len(dup_drafts)} duplicate (match_id, order) rows")
    # millisecond precision when the row carries it: two distinct objective events can share a
    # whole second, and an integer-second key reports them as duplicates
    dup_obj = [k for k, n in Counter((r["match_id"], r.get("t_ms", r["t_s"]), r["team_id"], r["objective"])
                                     for r in data.get("objectives", [])).items() if n > 1]
    if dup_obj:
        failures.append(f"objectives: {len(dup_obj)} duplicate rows (feed rollback leak?)")

    # per-game draft sanity: a complete LoL draft has 20 actions (10 bans + 10 picks)
    per_game = Counter(r["match_id"] for r in data.get("drafts", []))
    bad = {m: n for m, n in per_game.items() if n != 20}
    print(f"reconciliation report for {d}")
    for k in ENTITY_KEYS:
        print(f"  {k}: {len(data.get(k, []))}")
    print(f"  games with non-20-action drafts: {len(bad)} (may be legitimate: paused/remade drafts)")
    missing_dur = [m["match_id"] for m in data.get("matches", []) if m.get("duration_s") is None]
    print(f"  matches missing duration (remakes per GRID): {len(missing_dur)}")

    if failures:
        for f in failures:
            print(f"FAIL: {f}", file=sys.stderr)
        return 1
    print("all invariants hold")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
