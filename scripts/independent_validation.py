"""Independent recomputation of the headline team metrics from the RAW data files.
Uses only the standard library and data/demo/*.json (no analytics imports for the calculation), written from the
metric definitions, then compares with analytics.metrics.compute_team_metrics. Prints a table and exits 1 on any mismatch."""
import json, sys, pathlib, math
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "data" / "demo"
L = lambda n: json.load(open(D / f"{n}.json"))
teams, matches, objs, golds, patches, stats = (L(n) for n in ("teams", "matches", "objectives", "golds", "patches", "stats"))
patch_objs = {p["patch"]: set(p["objectives"]) for p in patches}


def independent(team):
    g = [m for m in matches if team in (m["blue_team_id"], m["red_team_id"])]
    out = {"games_played": len(g), "win_rate": sum(m["winner_team_id"] == team for m in g) / len(g)}
    # first blood: games on patches that track it and where an event exists
    fb = [(m, [o for o in objs if o["match_id"] == m["match_id"] and o["objective"] == "first_blood"]) for m in g if "first_blood" in patch_objs[m["patch"]]]
    fb = [(m, e) for m, e in fb if e]
    out["first_blood_rate"] = sum(any(o["team_id"] == team for o in e) for m, e in fb) / len(fb)
    diffs = []
    for m in g:
        s = {x["team_id"]: x["gold"] for x in golds if x["match_id"] == m["match_id"] and x["t_s"] == 900}
        opp = m["red_team_id"] if m["blue_team_id"] == team else m["blue_team_id"]
        if team in s and opp in s:
            diffs.append(s[team] - s[opp])
    out["gold_diff_15"] = sum(diffs) / len(diffs)
    out["avg_duration_s"] = sum(m["duration_s"] for m in g) / len(g)
    for side, key in (("blue", "blue_team_id"), ("red", "red_team_id")):
        sg = [m for m in g if m[key] == team]
        out[f"side_win_rate:{side}"] = sum(m["winner_team_id"] == team for m in sg) / len(sg)
    for obj in sorted({o["objective"] for o in objs}):
        mine = total = first = withev = 0
        for m in g:
            if obj not in patch_objs[m["patch"]]:
                continue
            ev = [o for o in objs if o["match_id"] == m["match_id"] and o["objective"] == obj]
            if not ev:
                continue
            withev += 1; total += len(ev)
            t_mine = [o["t_s"] for o in ev if o["team_id"] == team]
            t_opp = [o["t_s"] for o in ev if o["team_id"] != team]
            mine += len(t_mine)
            if t_mine and (not t_opp or min(t_mine) < min(t_opp)):
                first += 1
        out[f"objective_share:{obj}"] = mine / total if total else None
        out[f"first_objective_rate:{obj}"] = first / withev if withev else None
    return out


def engine(team):
    sys.path.insert(0, str(ROOT))
    from analytics.providers.synthetic import SyntheticProvider
    from analytics.metrics.compute import compute_team_metrics
    ds = SyntheticProvider().load()
    o = {}
    for m in compute_team_metrics(ds, team):
        k = m.metric_id if m.scope == "all" else f"{m.metric_id}:{m.scope.split(':', 1)[1]}"
        o[k] = m.value
    return o


def champions_and_pools():
    """Champion games/wins (all teams) and each player's champion pool, from raw stats + match winners."""
    win = {m["match_id"]: m["winner_team_id"] for m in matches}
    ch, pool = {}, {}
    for r in stats:
        w = win[r["match_id"]] == r["team_id"]
        c = ch.setdefault(r["champion_id"], [0, 0]); c[0] += 1; c[1] += int(w)
        p = pool.setdefault((r["player_id"], r["champion_id"]), [0, 0]); p[0] += 1; p[1] += int(w)
    return ch, pool


def check_champions_and_pools():
    sys.path.insert(0, str(ROOT))
    from analytics.providers.synthetic import SyntheticProvider
    from analytics.draft import champion_histories
    from analytics.rosterfit import build_roster_fit
    ds = SyntheticProvider().load()
    ch, pool = champions_and_pools()
    bad = n = 0
    for cid, h in champion_histories(ds).items():
        n += 1
        if [h.games, h.wins] != ch[cid]:
            bad += 1; print("MISMATCH champion", cid, [h.games, h.wins], ch[cid])
    for t in ds.teams:
        for p in build_roster_fit(ds, t.team_id).players:
            for e in p.pool:
                n += 1
                if [e.games, e.wins] != pool[(p.player_id, e.champion_id)]:
                    bad += 1; print("MISMATCH pool", p.player_id, e.champion_id)
    print(f"{n} champion/pool values compared, {bad} mismatches")
    return bad


def main():
    bad = n = 0
    for t in teams:
        ind, eng = independent(t["team_id"]), engine(t["team_id"])
        for k, v in ind.items():
            n += 1
            e = eng.get(k)
            ok = (v is None and e is None) or (v is not None and e is not None and math.isclose(v, e, rel_tol=1e-9, abs_tol=1e-9))
            if not ok:
                bad += 1
                print("MISMATCH", t["team_id"], k, "independent", v, "engine", e)
    print(f"{n} values compared across {len(teams)} teams, {bad} mismatches")
    bad += check_champions_and_pools()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
