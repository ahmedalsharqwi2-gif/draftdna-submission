"""Convert the official GRID hackathon LoL data into DraftDNA entity JSONs.

LICENSE BOUNDARY (docs/GRID_DATA.md): the GRID data and everything this script
writes are proprietary derivatives. Output goes to data/local/grid_lol/ which
is git-ignored. Never commit, push, publish or deploy it.

Reads meta/*.csv (teams, players, characters, tournaments, games) plus one
compressed event file per series (draft order, final KDA/gold, objectives).
Streams each file; only the last full state per feed session is kept.

Usage:
  python3 scripts/import_grid.py [--data-dir PATH] [--out PATH]
          [--only-team NAME] [--offset N] [--limit N]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import zstandard  # pip install zstandard

ROOT = Path(__file__).resolve().parents[1]


def _repo_commit() -> str | None:
    """The commit of this repository the run started from, for the provenance stamp."""
    try:
        done = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                              capture_output=True, text=True, timeout=5, check=True)
    except Exception:
        return None
    return done.stdout.strip() or None


def _repo_dirty() -> bool | None:
    """Whether the working tree carried uncommitted changes when the run started. A stamp
    that names a commit but not this would claim the committed code made the output."""
    try:
        done = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"],
                              capture_output=True, text=True, timeout=5, check=True)
    except Exception:
        return None
    return bool(done.stdout.strip())
DRAKE = {"slayCloudDrake", "slayInfernalDrake", "slayMountainDrake", "slayOceanDrake",
         "slayHextechDrake", "slayChemtechDrake", "slayElderDragon"}


def _rows(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _dur_s(iso: str | None) -> int | None:
    if not iso:
        return None
    m = re.match(r"PT(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?", iso)
    if not m:
        return None
    secs = int((int(m.group(1) or 0) * 60) + float(m.group(2) or 0))
    return secs if secs > 0 else None  # 0-length games (remakes) -> no duration


OBJ_MAP = {"slayBaron": "baron", "slayRiftHerald": "herald", "destroyTower": "turret",
           "destroyTurret": "turret", "slayElderDragon": "dragon"}


def convert_series(path: Path, player_team: dict | None = None) -> dict | None:
    """Stream one series file. Drafts, stats, team stats and durations come from
    the last full state of each feed session; objective events come from the
    event stream, timed against each game's startedAt."""
    sessions: list[dict] = []
    obj_events: list[dict] = []
    seen_obj: set[tuple] = set()  # feed rollback replays events; dedupe on identity
    game_start: dict[str, str] = {}  # game id -> startedAt (from started-game events)
    current_game = ""
    first_blood_done: set[str] = set()
    with zstandard.open(path, "rt") as f:
        for line in f:
            try:
                env = json.loads(line)
            except json.JSONDecodeError:
                continue
            for e in env.get("events", []):
                et = e.get("type", "")
                if et == "series-started-game":  # also has includesFullState=True - check first
                    for gd in ((e.get("actor") or {}).get("stateDelta") or {}).get("games", []) or []:
                        gid = str(gd.get("id", ""))
                        if gid:
                            current_game = gid
                            if gd.get("startedAt"):
                                game_start[gid] = gd["startedAt"]
                if e.get("includesFullState") and isinstance(e.get("seriesState"), dict):
                    sessions.append(e["seriesState"])
                elif et == "series-started-game":
                    pass  # handled above
                elif et.startswith("player-completed-slay") or et.startswith("player-destroyed-t") \
                        or et.startswith("player-completed-destroyT") or et == "player-killed-player":
                    key = et.replace("player-completed-", "").replace("player-destroyed-", "")
                    if et == "player-killed-player":
                        if current_game in first_blood_done:
                            continue
                        first_blood_done.add(current_game)
                        key = "first_blood"
                    obj = OBJ_MAP.get(key, "dragon" if "Drake" in key else key)
                    if obj in ("baron", "herald", "turret", "dragon", "first_blood"):
                        pid = str((e.get("actor") or {}).get("id", ""))
                        ident = (current_game, env.get("occurredAt", ""), pid, obj)
                        if ident in seen_obj:
                            continue
                        seen_obj.add(ident)
                        obj_events.append({"game_id": current_game, "t": env.get("occurredAt", ""),
                                           "team_id": (player_team or {}).get(pid, ""),
                                           "objective": obj})
    if not sessions:
        return None
    games: dict[int, dict] = {}
    for ss in sessions:  # later sessions win (AGENTS.md: 3 files have 2 sessions)
        for g in ss.get("games", []):
            games[int(g["sequenceNumber"])] = g
    out = {"drafts": [], "stats": [], "teamstats": [], "durations": {}, "objectives": []}
    for seq, g in sorted(games.items()):
        if not g.get("finished"):
            continue
        out["durations"][seq] = _dur_s(g.get("duration"))
        for da in g.get("draftActions", []) or []:
            out["drafts"].append({
                "game": seq, "order": int(da["sequenceNumber"]),
                "team_id": str(da["drafter"]["id"]), "action": da["type"],
                "champion_id": str(da["draftable"]["id"])})
        for t in g.get("teams", []) or []:
            obj = {o["type"]: o for o in (t.get("objectives") or [])}
            def cnt(name): return obj.get(name, {}).get("completionCount", 0)
            def first(name): return bool(obj.get(name, {}).get("completedFirst", False))
            dragons = sum(cnt(d) for d in DRAKE)
            towers = cnt("destroyTower") + cnt("destroyTurret")
            out["teamstats"].append({
                "game": seq, "team_id": str(t["id"]),
                "first_blood": bool(t.get("firstKill")),
                "first_dragon": any(first(d) for d in DRAKE),
                "first_herald": first("slayRiftHerald"),
                "first_baron": first("slayBaron"),
                "first_tower": first("destroyTower") or first("destroyTurret"),
                "dragons": dragons, "heralds": cnt("slayRiftHerald"),
                "barons": cnt("slayBaron"), "towers": towers})
            for p in t.get("players", []) or []:
                ch = p.get("character") or {}
                def i(v):
                    return int(round(v)) if isinstance(v, (int, float)) else None
                out["stats"].append({
                    "game": seq, "player_id": str(p["id"]), "team_id": str(t["id"]),
                    "champion_id": str(ch.get("id", "")),
                    "kills": i(p.get("kills")), "deaths": i(p.get("deaths")),
                    "assists": i(p.get("killAssistsGiven")),
                    "gold": i(p.get("totalMoneyEarned")),
                    "damage_to_champions": i(p.get("damageDealt")),
                    "vision_score": i(p.get("visionScore"))})
    # objective events: match to games via the full-state game ids, timed vs startedAt
    gid_to_start = {str(g["id"]): g.get("startedAt") for g in games.values()}
    gid_to_start.update({k: v for k, v in game_start.items() if k})
    from datetime import datetime

    def _ts(a_iso: str, b_iso: str) -> int | None:
        try:
            pa = datetime.fromisoformat(a_iso.replace("Z", "+00:00"))
            pb = datetime.fromisoformat(b_iso.replace("Z", "+00:00"))
            return max(int((pa - pb).total_seconds()), 0)
        except (ValueError, AttributeError):
            return None

    def _ts_ms(a_iso: str, b_iso: str) -> int | None:
        """Same offset in milliseconds. Two distinct objective events can fall in the same
        whole second (GRID timestamps carry milliseconds), so the millisecond value is what
        tells them apart; t_s alone makes them look like duplicates."""
        try:
            pa = datetime.fromisoformat(a_iso.replace("Z", "+00:00"))
            pb = datetime.fromisoformat(b_iso.replace("Z", "+00:00"))
            return max(int(round((pa - pb).total_seconds() * 1000)), 0)
        except (ValueError, AttributeError):
            return None

    for oe in obj_events:
        st = gid_to_start.get(oe["game_id"])
        if st and oe["team_id"]:
            t_s = _ts(oe["t"], st)
            if t_s is not None:
                out["objectives"].append({"game_id": oe["game_id"], "t_s": t_s,
                                          "t_ms": _ts_ms(oe["t"], st),
                                          "team_id": oe["team_id"], "objective": oe["objective"]})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=str(ROOT.parent / "stl-hackathon-2026-grid-starter"))
    ap.add_argument("--out", default=str(ROOT / "data" / "local" / "grid_lol"))
    ap.add_argument("--only-team", default=None, help="only series whose teams field contains this name")
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()
    src, out = Path(args.data_dir), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    lol_series = [r for r in _rows(src / "lol" / "series.csv")]
    if args.only_team:
        lol_series = [r for r in lol_series if args.only_team.lower() in r["teams"].lower()]
    lol_series = lol_series[args.offset: (None if args.limit is None else args.offset + args.limit)]
    wanted = {r["series_id"] for r in lol_series}

    games = [r for r in _rows(src / "meta" / "games.csv")
             if r["title"] == "lol" and r["series_id"] in wanted]
    valid_ids = {r["game_id"] for r in games if r["session_valid"] == "True" and r["finished"] == "True"}
    games = [r for r in games if r["game_id"] in valid_ids]

    teams = {r["team_id"]: r for r in _rows(src / "meta" / "teams.csv") if r["title"] == "lol"}
    players = {r["player_id"]: r for r in _rows(src / "meta" / "players.csv") if r["title"] == "lol"}
    chars = {r["character_id"]: r for r in _rows(src / "meta" / "characters.csv") if r["title"] == "lol"}
    tournaments = {r["tournament_id"]: r for r in _rows(src / "meta" / "tournaments.csv") if r["title"] == "lol"}
    series_by_id = {r["series_id"]: r for r in lol_series}

    # tournament per series: match event+stage to tournaments.csv
    t_by_event_stage = {(t["event"], t["stage"]): tid for tid, t in tournaments.items()}

    entity = {k: [] for k in ("tournaments", "series", "teams", "players", "champions",
                              "matches", "drafts", "teamstats", "stats", "objectives")}
    rosters = [r for r in _rows(src / "meta" / "rosters.csv")
               if r["title"] == "lol" and r["series_id"] in wanted]
    # Roster membership is PER SERIES: a transferred player must resolve to the
    # team they played for in that series, never a global last-seen team.
    player_team_by_series: dict[str, dict] = {}
    for r in rosters:
        player_team_by_series.setdefault(r["series_id"], {})[r["player_id"]] = r["team_id"]
    seen_teams, seen_players = set(), set()

    n_ok = 0
    for i, srow in enumerate(lol_series):
        sid = srow["series_id"]
        f = src / srow["file"]
        if not f.exists():
            print(f"SKIP (file not checked out): {sid}", file=sys.stderr)
            continue
        conv = convert_series(f, player_team_by_series.get(sid))
        if conv is None:
            print(f"SKIP (no full state): {sid}", file=sys.stderr)
            continue
        sgames = [g for g in games if g["series_id"] == sid]
        if not sgames:
            continue
        n_ok += 1
        tid = t_by_event_stage.get((srow["event"], srow["stage"]))
        gnums = [int(g["game_number"]) for g in sgames]
        t1, t2 = sgames[0]["team1_id"], sgames[0]["team2_id"]
        # GRID publishes no series-format metadata: best_of here is GAMES PLAYED
        # (a lower bound on the format, e.g. a 2-0 Bo3 shows 2), and Fearless is
        # unknown - no repeated picks does not prove Fearless, especially in Bo1.
        # Documented in docs/GRID_DATA.md; never claim format from these values.
        entity["series"].append({"series_id": f"GRID-{sid}", "tournament_id": f"GRID-T-{tid or 'X'}",
                                 "team_a_id": f"GRID-{t1}", "team_b_id": f"GRID-{t2}",
                                 "best_of": max(gnums), "fearless": None})
        if tid and not any(t["tournament_id"] == f"GRID-T-{tid}" for t in entity["tournaments"]):
            entity["tournaments"].append({"tournament_id": f"GRID-T-{tid}",
                                          "name": tournaments[tid]["tournament_name"],
                                          "source_type": "public_dataset"})
        for t_id in (t1, t2):
            if t_id not in seen_teams and t_id in teams:
                seen_teams.add(t_id)
                entity["teams"].append({"team_id": f"GRID-{t_id}", "name": teams[t_id]["name"],
                                        "is_synthetic": False})
        seq_to_gid = {int(g["game_number"]): g for g in sgames}
        for g in sgames:
            gn = int(g["game_number"])
            mid = f"GRID-G-{g['game_id']}"
            blue = g["team1_id"] if g["team1_side"] == "blue" else g["team2_id"]
            red = g["team2_id"] if g["team1_side"] == "blue" else g["team1_id"]
            entity["matches"].append({
                "match_id": mid, "series_id": f"GRID-{sid}", "game_number": gn,
                "patch": g["patch"], "played_at": g["started_at"],
                "duration_s": conv["durations"].get(gn),
                "blue_team_id": f"GRID-{blue}", "red_team_id": f"GRID-{red}",
                "winner_team_id": f"GRID-{g['winner_team_id']}" if g["winner_team_id"] else None,
                "source_type": "public_dataset"})
        for d in conv["drafts"]:
            if d["game"] in seq_to_gid:
                entity["drafts"].append({**d, "match_id": f"GRID-G-{seq_to_gid[d['game']]['game_id']}",
                                         "team_id": f"GRID-{d['team_id']}", "game": None})
        for ts in conv["teamstats"]:
            if ts["game"] in seq_to_gid:
                opp = {t["team_id"] for t in conv["teamstats"] if t["game"] == ts["game"]} - {ts["team_id"]}
                opps = next((t for t in conv["teamstats"] if t["game"] == ts["game"] and t["team_id"] != ts["team_id"]), {})
                entity["teamstats"].append({
                    "match_id": f"GRID-G-{seq_to_gid[ts['game']]['game_id']}",
                    "team_id": f"GRID-{ts['team_id']}",
                    "first_blood": ts["first_blood"], "first_dragon": ts["first_dragon"],
                    "first_herald": ts["first_herald"], "first_baron": ts["first_baron"],
                    "first_tower": ts["first_tower"], "gold_diff_10": None,
                    "dragons": ts["dragons"], "opp_dragons": opps.get("dragons"),
                    "heralds": ts["heralds"], "opp_heralds": opps.get("heralds"),
                    "barons": ts["barons"], "opp_barons": opps.get("barons"),
                    "towers": ts["towers"], "opp_towers": opps.get("towers")})
        valid_gids = {g["game_id"] for g in sgames}
        for oe in conv["objectives"]:
            if oe["game_id"] not in valid_gids:  # only valid finished games (games.csv)
                continue
            entity["objectives"].append({
                "match_id": f"GRID-G-{oe['game_id']}", "t_s": oe["t_s"],
                "t_ms": oe.get("t_ms"),
                "team_id": f"GRID-{oe['team_id']}", "objective": oe["objective"]})
        for ps in conv["stats"]:
            if ps["game"] in seq_to_gid and ps["champion_id"]:
                pid = ps["player_id"]
                if pid not in seen_players and pid in players:
                    seen_players.add(pid)
                    entity["players"].append({"player_id": f"GRID-{pid}", "handle": players[pid]["name"],
                                              "team_id": f"GRID-{ps['team_id']}", "primary_role": "unknown"})
                entity["stats"].append({
                    "match_id": f"GRID-G-{seq_to_gid[ps['game']]['game_id']}",
                    "player_id": f"GRID-{pid}", "team_id": f"GRID-{ps['team_id']}",
                    "role": "unknown", "champion_id": f"GRID-C-{ps['champion_id']}",
                    "kills": ps["kills"], "deaths": ps["deaths"], "assists": ps["assists"],
                    "gold": ps["gold"], "damage_to_champions": ps["damage_to_champions"],
                    "vision_score": ps["vision_score"]})
        if (i + 1) % 25 == 0:
            print(f"  {i + 1}/{len(lol_series)} series...", file=sys.stderr)

    for cid, c in chars.items():
        entity["champions"].append({"champion_id": f"GRID-C-{cid}", "name": c["name"],
                                    "roles": [], "tags": []})
    # Champions referenced by drafts/stats but missing from meta/characters.csv
    # (rare meta gaps) get an honestly-labelled placeholder, never a guessed name.
    known = set(chars)
    referenced = {d["champion_id"] for d in entity["drafts"]} | \
        {st["champion_id"].removeprefix("GRID-C-") for st in entity["stats"]}
    for cid in sorted(referenced - known):
        entity["champions"].append({"champion_id": f"GRID-C-{cid}",
                                    "name": f"Unknown champion ({cid[:8]})", "roles": [], "tags": []})
    # drafts reference champion ids without prefix so far; normalize them
    for d in entity["drafts"]:
        d.pop("game", None)
        d["champion_id"] = f"GRID-C-{d['champion_id']}"

    # Patch metadata: the engine's patch-aware metrics only count matches whose
    # patch defines the objective. One row per distinct patch in the slice.
    patch_set = sorted({m["patch"] for m in entity["matches"]})

    def _patch_objectives(p: str) -> list[str]:
        # Atakhan exists only from season 2025 (patch 15.1) onward; listing it
        # on older patches would let patch-aware metrics credit an objective
        # that did not exist. Season start dates per patch are not in GRID, so
        # the major-version gate is the documented approximation (GRID_DATA.md).
        objs = ["first_blood", "turret", "dragon", "herald", "baron"]
        try:
            major = int(str(p).split(".")[0])
        except (ValueError, IndexError):
            major = 0
        if major >= 15:
            objs.insert(4, "atakhan")
        return objs

    (out / "patches.json").write_text(json.dumps([
        {"patch": p, "objectives": _patch_objectives(p), "released": None} for p in patch_set]))
    for k, rows in entity.items():
        (out / f"{k}.json").write_text(json.dumps(rows))
    # Provenance stamp: ties this local output to the exact commit of this repository it was
    # produced from, so a derived artifact can be checked against the code that made it.
    # The output directory is local-only and git-ignored (docs/GRID_DATA.md).
    prov = {
        "tool": "scripts/import_grid.py",
        "repo_commit": _repo_commit(),
        "repo_dirty": _repo_dirty(),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_data_dir": str(src),
        "series_converted": f"{n_ok}/{len(lol_series)}",
        "counts": {k: len(v) for k, v in entity.items()},
        "license": ("GRID data is proprietary and licensed for this hackathon project only: no "
                    "redistribution, no commercial use, and nothing trained on it may outlive the "
                    "hackathon (DATA_LICENSES.md, docs/GRID_DATA.md). This directory is local-only and "
                    "git-ignored; never commit, push or deploy it."),
    }
    (out / "_provenance.json").write_text(json.dumps(prov, indent=2) + "\n")
    print(f"converted {n_ok}/{len(lol_series)} series -> {out}")
    print(f"  provenance: _provenance.json (repo commit {prov['repo_commit'] or 'unknown'})")
    for k, rows in entity.items():
        print(f"  {k}: {len(rows)}")


if __name__ == "__main__":
    main()
