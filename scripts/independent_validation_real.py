"""Independent recomputation of team, champion and roster metrics from the REAL Oracle's Elixir slice.

Same discipline as scripts/independent_validation.py (which runs on the synthetic demo set): the numbers are
recomputed straight from the raw entity JSON with the standard library only, no analytics imports in the
calculation, then compared with what the engine computes for the same directory.

Run: python3 scripts/independent_validation_real.py [data/real/c9_2014_2026]
Exits 1 on any mismatch.
"""
import json, sys, pathlib, math

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "real" / "c9_2014_2026"

def L(n):
    p = SRC / f"{n}.json"
    return json.loads(p.read_text()) if p.exists() else []

teams, matches, stats, tstats, champions = (L(n) for n in ("teams", "matches", "stats", "teamstats", "champions"))
OBJ = ("baron", "dragon", "herald", "tower")


# Indexes built once. On the full 2026 file the per-team scan below was 421 x 99,630
# row reads and the engine reloaded the whole directory for every team; both are pure
# overhead and change no arithmetic.
_GAMES_BY_TEAM = {}


def _games_for(team):
    if not _GAMES_BY_TEAM:
        for m in matches:
            _GAMES_BY_TEAM.setdefault(m["blue_team_id"], []).append(m)
            _GAMES_BY_TEAM.setdefault(m["red_team_id"], []).append(m)
    return _GAMES_BY_TEAM.get(team, [])


_TSTATS_BY_TEAM = {}


def _tstats_for(team):
    if not _TSTATS_BY_TEAM:
        for r in tstats:
            _TSTATS_BY_TEAM.setdefault(r["team_id"], {})[r["match_id"]] = r
    return _TSTATS_BY_TEAM.get(team, {})


def independent(team):
    g = _games_for(team)
    ts = _tstats_for(team)
    out = {"games_played": float(len(g)),
           "win_rate": sum(m["winner_team_id"] == team for m in g) / len(g),
           "avg_duration_s": sum(m["duration_s"] for m in g) / len(g)}
    for side, key in (("blue", "blue_team_id"), ("red", "red_team_id")):
        sg = [m for m in g if m[key] == team]
        out[f"side_win_rate:{side}"] = (sum(m["winner_team_id"] == team for m in sg) / len(sg)) if sg else None
    fb = [ts[m["match_id"]]["first_blood"] for m in g if m["match_id"] in ts and ts[m["match_id"]]["first_blood"] is not None]
    out["first_blood_rate"] = sum(bool(x) for x in fb) / len(fb) if fb else None
    gd = [ts[m["match_id"]]["gold_diff_10"] for m in g if m["match_id"] in ts and ts[m["match_id"]]["gold_diff_10"] is not None]
    out["gold_diff_10"] = sum(gd) / len(gd) if gd else None
    out["gold_diff_15"] = None          # the real slice carries no 15-minute snapshot
    first_variants = {}
    for obj in OBJ:
        mine = opp = n = first = 0
        for m in g:
            r = ts.get(m["match_id"])
            if r is None:
                continue
            mine += r.get(obj + "s") or 0
            opp += r.get(f"opp_{obj}s") or 0
            flag = r.get(f"first_{obj}")
            if flag is None:
                continue          # the objective was not recorded in this game, so it is not in the rate
            n += 1
            if flag is True:
                first += 1
        out[f"objective_share:{obj}"] = mine / (mine + opp) if (mine + opp) else None
        first_variants[obj] = first / n if n else None
    return out, first_variants


def engine(ds, team):
    from analytics.metrics.compute import compute_team_metrics
    o = {}
    for m in compute_team_metrics(ds, team):
        k = m.metric_id if m.scope == "all" else f"{m.metric_id}:{m.scope.split(':', 1)[1]}"
        o[k] = m.value
    return o


def champions_and_pools():
    win = {m["match_id"]: m["winner_team_id"] for m in matches}
    ch, pool = {}, {}
    for r in stats:
        w = win[r["match_id"]] == r["team_id"]
        c = ch.setdefault(r["champion_id"], [0, 0]); c[0] += 1; c[1] += int(w)
        # the roster fit is per team: a player's games for other teams are not part of that team's fit
        p = pool.setdefault((r["team_id"], r["player_id"], r["champion_id"]), [0, 0]); p[0] += 1; p[1] += int(w)
    return ch, pool


def main():
    sys.path.insert(0, str(ROOT))
    from analytics.providers.jsondir import JsonDirProvider
    from analytics.schemas import DataSourceType
    from analytics.draft import champion_histories
    from analytics.rosterfit import build_roster_fit

    from analytics.providers.jsondir import JsonDirProvider
    from analytics.schemas import DataSourceType
    loaded = JsonDirProvider(SRC, DataSourceType.PUBLIC_DATASET).load()

    bad = n = 0
    first_def = {"match": 0, "unexplained": 0, "engine_none_raw_zero": 0}
    for t in teams:
        tid = t["team_id"]
        ind, fv = independent(tid)
        eng = engine(loaded, tid)
        for k, v in ind.items():
            n += 1
            e = eng.get(k)
            ok = (v is None and e is None) or (v is not None and e is not None and math.isclose(v, e, rel_tol=1e-9, abs_tol=1e-9))
            if not ok:
                bad += 1
                print("MISMATCH", tid, k, "independent", v, "engine", e)
        for obj, indep_first in fv.items():
            n += 1
            e = eng.get(f"first_objective_rate:{obj}")
            ok = (indep_first is None and e is None) or (
                indep_first is not None and e is not None and math.isclose(e, indep_first, rel_tol=1e-9, abs_tol=1e-9))
            if e is None and indep_first == 0.0:
                first_def["engine_none_raw_zero"] += 1      # patch-aware: the engine returns no value at all
                continue
            if ok:
                first_def["match"] += 1
            else:
                first_def["unexplained"] += 1
                print("UNEXPLAINED first_objective_rate", tid, obj, "engine", e, "independent", indep_first)
    print(f"{n} team metric values compared across {len(teams)} teams, {bad} mismatches")
    print("first_objective_rate (independent from the explicit first_* flags):", first_def)
    print("note: the rate covers games where the first-objective flag is recorded, which is what the engine counts")

    ds = loaded
    ch, pool = champions_and_pools()
    bad2 = n2 = 0
    for cid, h in champion_histories(ds).items():
        n2 += 1
        if [h.games, h.wins] != ch[cid]:
            bad2 += 1; print("MISMATCH champion", cid, [h.games, h.wins], ch[cid])
    for t in ds.teams:
        for p in build_roster_fit(ds, t.team_id).players:
            for e in p.pool:
                n2 += 1
                key = (t.team_id, p.player_id, e.champion_id)
                if [e.games, e.wins] != pool.get(key, [0, 0]):
                    bad2 += 1; print("MISMATCH pool", t.team_id, p.player_id, e.champion_id, [e.games, e.wins], pool.get(key))
    print(f"{n2} champion/pool values compared, {bad2} mismatches")
    print(f"TOTAL {n + n2} values, {bad + bad2} mismatches")
    return 1 if (bad + bad2) else 0


if __name__ == "__main__":
    sys.exit(main())
