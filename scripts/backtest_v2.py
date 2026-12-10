"""Candidate replacement score (v2): opponent-adjusted and patch-windowed form, evaluated under the gate.

Gate (set by the project owner): v2 ships only if it beats the shipped score's out-of-sample AUC of
0.5470 with a bootstrap interval that excludes zero, and the improvement does not depend on the
opponent's identity alone (so it must also hold with the opponent held fixed).

Every feature for a match is computed only from matches strictly before that match's date, inside a
window (180 days by default). Nothing about the match being scored enters its own features.

Features
  role      champion can play the slot (catalog roles)
  form      champion win share in the window, shrunk by 2 pseudo-games at 50%
  adjform   champion win share in the window adjusted for the strength of the teams it was picked
            against: mean of (won - expected) over its window games, expected from each team's window
            win rate, shrunk toward 0 by 4 pseudo-games
  matchup   champion's win share in the window in this role against the enemy laner's champion,
            shrunk by 2 pseudo-games (this feature needs the enemy pick to be known)

Usage: python3 backtest_v2.py [cutoff ...]
"""
import bisect
import json
import random
import sys
from collections import defaultdict

DATA = "data/real/c9_2014_2026"
WINDOW_DAYS = 180
SHRINK = 2.0


def load():
    matches = json.load(open(f"{DATA}/matches.json"))
    stats = json.load(open(f"{DATA}/stats.json"))
    champions = {c["champion_id"]: c for c in json.load(open(f"{DATA}/champions.json"))}
    meta = {m["match_id"]: m for m in matches}
    return matches, stats, champions, meta


def picks_of(stats, meta):
    out = []
    for s in stats:
        m = meta.get(s["match_id"])
        if not m or not m.get("winner_team_id"):
            continue
        team = s["team_id"]
        opp = m["red_team_id"] if team == m["blue_team_id"] else m["blue_team_id"]
        out.append({
            "match_id": s["match_id"], "date": m["played_at"], "team": team, "opp": opp,
            "role": s["role"], "champ": s["champion_id"],
            "won": 1 if team == m["winner_team_id"] else 0,
        })
    out.sort(key=lambda p: p["date"])
    return out


def days_between(a, b):
    from datetime import date
    ya, ma, da = map(int, a[:10].split("-"))
    yb, mb, db = map(int, b[:10].split("-"))
    return (date(yb, mb, db) - date(ya, ma, da)).days


def score_all(allp, champions, cutoff, window=WINDOW_DAYS):
    train = [p for p in allp if p["date"] < cutoff]
    test = [p for p in allp if p["date"] >= cutoff]
    dates = [p["date"] for p in train]

    # enemy laner's champion per (match, team, role) -> the other team's champion in the same role
    enemy_champ = {}
    by_match_team = defaultdict(dict)
    for p in allp:
        by_match_team[(p["match_id"], p["team"])][p["role"]] = p["champ"]
    for p in allp:
        other = by_match_team.get((p["match_id"], p["opp"]), {})
        enemy_champ[(p["match_id"], p["team"], p["role"])] = other.get(p["role"])

    for p in test:
        lo = bisect.bisect_left(dates, cutoff)  # not used; window is relative to the match date
        # window slice: train picks in [date - window, date)
        start_date = p["date"][:10]
        i1 = bisect.bisect_left(dates, p["date"])
        # walk back to the window start
        i0 = i1
        while i0 > 0 and days_between(dates[i0 - 1], p["date"]) <= window:
            i0 -= 1
        win = train[i0:i1]
        # champion form
        g = w = 0
        adj_num = adj_den = 0.0
        match_g = match_w = 0
        e = enemy_champ.get((p["match_id"], p["team"], p["role"]))
        tg = defaultdict(int); tw = defaultdict(int)
        for q in win:
            tg[q["team"]] += 1
            tw[q["team"]] += q["won"]
        for q in win:
            if q["champ"] != p["champ"]:
                continue
            g += 1; w += q["won"]
            pg = tg.get(q["team"], 0); pw = tw.get(q["team"], 0)
            og = tg.get(q["opp"], 0); ow = tw.get(q["opp"], 0)
            pr = (pw + 2.0) / (pg + 4.0)
            orr = (ow + 2.0) / (og + 4.0)
            expected = 1.0 / (1.0 + 10 ** (-(pr - orr) * 4.0))
            adj_num += q["won"] - expected
            adj_den += 1.0
            if q["role"] == p["role"] and e and enemy_champ.get((q["match_id"], q["team"], q["role"])) == e:
                match_g += 1; match_w += q["won"]
        form = (w + SHRINK * 0.5) / (g + SHRINK) if g else 0.5
        adj = 0.5 + (adj_num / (adj_den + 4.0)) if adj_den else 0.5
        matchup = (match_w + SHRINK * 0.5) / (match_g + SHRINK) if match_g else 0.5
        c = champions.get(p["champ"], {})
        role_pts = 30.0 if p["role"] in c.get("roles", []) else 0.0
        p["v2"] = role_pts + 30.0 * form + 20.0 * adj + 20.0 * matchup
        p["form"] = form
        p["adjform"] = adj
        p["matchup"] = matchup
        p["v2_no_matchup"] = role_pts + 30.0 * form + 20.0 * adj + 10.0
    return train, test


def auc(rows, key):
    pairs = [(r[key], r["won"]) for r in rows]
    pos = [s for s, y in pairs if y == 1]
    neg = [s for s, y in pairs if y == 0]
    if not pos or not neg:
        return None
    order = sorted(range(len(pairs)), key=lambda i: pairs[i][0])
    ranks = [0.0] * len(pairs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and pairs[order[j + 1]][0] == pairs[order[i]][0]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    rank_sum = sum(ranks[i] for i in range(len(pairs)) if pairs[i][1] == 1)
    n1, n0 = len(pos), len(neg)
    return (rank_sum - n1 * (n1 + 1) / 2.0) / (n1 * n0)


def boot(rows, key, reps=1000, seed=11):
    bm = defaultdict(list)
    for p in rows:
        bm[p["match_id"]].append(p)
    mids = list(bm)
    rng = random.Random(seed)
    out = []
    for _ in range(reps):
        s = []
        for _ in range(len(mids)):
            s.extend(bm[rng.choice(mids)])
        a = auc(s, key)
        if a is not None:
            out.append(a)
    out.sort()
    return out


def main(cutoffs):
    matches, stats, champions, meta = load()
    allp = picks_of(stats, meta)
    # shipped score for comparison: all-time form + opponent counter, fitted before the cutoff
    sys.path.insert(0, "scripts")
    import backtest_advice as ba
    for cutoff in cutoffs:
        train, test = score_all(allp, champions, cutoff)
        games, wins, opp = ba.fit(train, champions)
        for p in test:
            p["app"] = ba.score_app(p, games, wins, opp, champions)
        print(f"\n===== cutoff {cutoff}: train {len(train)} picks, test {len(test)} picks =====")
        for k in ["app", "v2", "v2_no_matchup", "form", "adjform", "matchup"]:
            a = auc(test, k)
            print(f"  AUC {k:14s} {a:.4f}" if a is not None else f"  AUC {k:14s} n/a")
        d2 = boot(test, "v2"); da = boot(test, "app")
        print(f"  v2  95% interval [{d2[24]:.4f}, {d2[974]:.4f}]")
        # paired v2 - app on the same resamples
        bm = defaultdict(list)
        for p in test:
            bm[p["match_id"]].append(p)
        mids = list(bm); rng = random.Random(5); diffs = []
        for _ in range(1000):
            s = []
            for _ in range(len(mids)):
                s.extend(bm[rng.choice(mids)])
            a, b = auc(s, "v2"), auc(s, "app")
            if a is not None and b is not None:
                diffs.append(a - b)
        diffs.sort()
        print(f"  paired v2 minus app {auc(test,'v2')-auc(test,'app'):+.4f}  [{diffs[24]:+.4f}, {diffs[974]:+.4f}]")
        # the gate: does the improvement survive holding the opponent fixed?
        for team, g in sorted(((t, [p for p in test if p["opp"] == t]) for t in {p["opp"] for p in test}),
                              key=lambda kv: -len(kv[1]))[:3]:
            if len(g) < 100:
                continue
            print(f"    within opponent {team:6s} {len(g):4d} picks: v2 AUC {auc(g,'v2'):.4f}  app AUC {auc(g,'app'):.4f}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["2025-01-01"])
