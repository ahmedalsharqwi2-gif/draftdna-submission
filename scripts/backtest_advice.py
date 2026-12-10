"""Out-of-sample backtest of the DraftDNA draft recommendation against two trivial baselines.

Unit of evaluation: one observed champion pick (one match x one team x one role slot).
Label: did the team that made that pick win the match. A pick is a win when its team won the game.
Everything a rule uses is fitted on matches strictly before the cutoff date; it is scored on
matches on or after it. No test match contributes to any statistic a rule uses.

Rules compared:
  app            the shipped recommender's score, reimplemented from analytics/draft/recommender.py:
                 30 role fit (champion plays the slot, per the champion catalog)
               + 30 form (champion win share over all recorded games, shrunk by 2 pseudo-games at 50%)
               + 20 synergy (tag overlap with allies - 0 in the REAL slice, no champion has tags)
               + 20 counter (1 - opponent's win share in games where the champion was picked against them,
                             shrunk the same way; neutral 10 when the opponent has no such game)
  winrate        baseline A: the champion's win share in training data (highest win rate wins).
  winrate_min5   baseline A': same, but champions with fewer than 5 training games score neutral (0.5).
  mostplayed     baseline B: the champion's pick count in training data (most played wins).

Metrics:
  AUC          probability a winning pick scores above a losing pick (0.5 = no signal).
  quintiles    realized win rate of the top and bottom fifth of picks by score, with counts.
  bootstrap    95% interval over 1,000 resamples of MATCHES (picks inside a match are not independent).

Usage: python3 backtest_advice.py [cutoff ...]
"""
import json
import random
import sys
from collections import defaultdict

DATA = "data/real/c9_2014_2026"


def load():
    matches = json.load(open(f"{DATA}/matches.json"))
    stats = json.load(open(f"{DATA}/stats.json"))
    champions = {c["champion_id"]: c for c in json.load(open(f"{DATA}/champions.json"))}
    meta = {m["match_id"]: m for m in matches}
    return matches, stats, champions, meta


def picks_of(stats, meta):
    """One row per pick: match, date, team, role, champion, opponent, won."""
    out = []
    for s in stats:
        m = meta.get(s["match_id"])
        if not m or not m.get("winner_team_id"):
            continue
        team = s["team_id"]
        opp = m["red_team_id"] if team == m["blue_team_id"] else m["blue_team_id"]
        out.append(
            {
                "match_id": s["match_id"],
                "date": m["played_at"],
                "team": team,
                "opp": opp,
                "role": s["role"],
                "champ": s["champion_id"],
                "won": 1 if team == m["winner_team_id"] else 0,
            }
        )
    return out


def fit(train, champions):
    games = defaultdict(int)
    wins = defaultdict(int)
    for p in train:
        games[p["champ"]] += 1
        wins[p["champ"]] += p["won"]
    opp = defaultdict(lambda: [0, 0])  # (team, champ) -> [games, opponent wins]
    for p in train:
        # champion p['champ'] was picked against team p['opp']
        rec = opp[(p["opp"], p["champ"])]
        rec[0] += 1
        rec[1] += 1 - p["won"]  # the OPPONENT's win: the app counts how the opponent fared
    return games, wins, opp


def score_app(p, games, wins, opp, champions):
    c = champions.get(p["champ"], {})
    role_pts = 30.0 if p["role"] in c.get("roles", []) else 0.0
    g, w = games.get(p["champ"], 0), wins.get(p["champ"], 0)
    form = 30.0 * (w + 1.0) / (g + 2.0) if g else 15.0
    syn = 0.0  # no champion in the REAL slice carries tags
    og, ow = opp.get((p["opp"], p["champ"]), (0, 0))
    counter = 20.0 * (1.0 - (ow + 1.0) / (og + 2.0)) if og else 10.0
    return role_pts + form + syn + counter


def score_counter_only(p, opp):
    og, ow = opp.get((p["opp"], p["champ"]), (0, 0))
    return 20.0 * (1.0 - (ow + 1.0) / (og + 2.0)) if og else 10.0


def fit_prep(train, drafts, meta):
    """Training-only inputs for the opponent-preparation rules.

    Everything here is counted from matches strictly before the cutoff: the opponent's win
    record, how often it picks and bans each champion, how it has fared when a champion was
    picked against it, and how it has fared on its own picks.
    """
    train_matches = {p["match_id"] for p in train}
    team_games, team_wins = defaultdict(int), defaultdict(int)
    for mid in train_matches:
        m = meta[mid]
        team_games[m["blue_team_id"]] += 1
        team_games[m["red_team_id"]] += 1
        team_wins[m["winner_team_id"]] += 1
    faced = defaultdict(lambda: [0, 0])   # (opponent, champion) -> [games, opponent wins]
    for p in train:
        r = faced[(p["opp"], p["champ"])]
        r[0] += 1
        r[1] += 1 - p["won"]
    picks, bans = defaultdict(int), defaultdict(int)
    for d in drafts:
        if d["match_id"] not in train_matches:
            continue
        key = (d["team_id"], d["champion_id"])
        if d["action"] == "pick":
            picks[key] += 1
        elif d["action"] == "ban":
            bans[key] += 1
    own = defaultdict(lambda: [0, 0])     # (team, champion) -> [games, wins]
    for p in train:
        r = own[(p["team"], p["champ"])]
        r[0] += 1
        r[1] += p["won"]
    return team_games, team_wins, faced, picks, bans, own


def score_prep(p, prof):
    """The shipped opponent-preparation index, reimplemented from analytics/draft/opponent_prep.py.

    50 exploit (the opponent's win share when this champion was picked against them, shrunk by
    two pseudo-games at 50%), 30 contest (how often the opponent picks or bans this champion),
    20 comfort (how the opponent's own results on this champion have gone).
    """
    team_games, _team_wins, faced, picks, bans, own = prof
    o, c = p["opp"], p["champ"]
    fg, fw = faced.get((o, c), (0, 0))
    exploit = 50.0 * (1.0 - (fw + 1.0) / (fg + 2.0))
    g = max(1, team_games.get(o, 0))
    contest = 30.0 * (1.0 - min(1.0, (picks.get((o, c), 0) + bans.get((o, c), 0)) / g))
    og, ow = own.get((o, c), (0, 0))
    comfort = 20.0 * (1.0 - (ow + 1.0) / (og + 2.0))
    return exploit + contest + comfort


def score_opp_strength(p, prof):
    """How beatable the opponent has looked in training: 1 minus its shrunk win share."""
    team_games, team_wins, *_ = prof
    g = team_games.get(p["opp"], 0)
    return (1.0 - (team_wins.get(p["opp"], 0) + 1.0) / (g + 2.0)) if g else 0.5


def score_prep_full(p, prof):
    """The panel's prep priority: half opponent strength, half champion-level prep. 0-100."""
    return 0.5 * 100.0 * score_opp_strength(p, prof) + 0.5 * score_prep(p, prof)


def auc(rows, key):
    """Rank-based AUC of key for predicting won=1."""
    pairs = [(r[key], r["won"]) for r in rows]
    pos = [s for s, y in pairs if y == 1]
    neg = [s for s, y in pairs if y == 0]
    if not pos or not neg:
        return None
    # average ranks with ties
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
    rank_sum_pos = sum(ranks[i] for i in range(len(pairs)) if pairs[i][1] == 1)
    n1, n0 = len(pos), len(neg)
    return (rank_sum_pos - n1 * (n1 + 1) / 2.0) / (n1 * n0)


def quintiles(rows, key):
    vals = sorted(r[key] for r in rows)
    if not vals:
        return None
    lo = vals[int(0.2 * (len(vals) - 1))]
    hi = vals[int(0.8 * (len(vals) - 1))]
    bot = [r for r in rows if r[key] <= lo]
    top = [r for r in rows if r[key] >= hi]
    def wr(g):
        return (sum(r["won"] for r in g), len(g), 100.0 * sum(r["won"] for r in g) / len(g)) if g else (0, 0, None)
    return wr(bot), wr(top)


def run(cutoff):
    matches, stats, champions, meta = load()
    allp = picks_of(stats, meta)
    train = [p for p in allp if p["date"] < cutoff]
    test = [p for p in allp if p["date"] >= cutoff]
    games, wins, opp = fit(train, champions)
    prep_prof = fit_prep(train, json.load(open(f"{DATA}/drafts.json")), meta)
    for p in test:
        p["app"] = score_app(p, games, wins, opp, champions)
        p["counter_only"] = score_counter_only(p, opp)
        g, w = games.get(p["champ"], 0), wins.get(p["champ"], 0)
        p["winrate"] = (w / g) if g else 0.5
        p["winrate_min5"] = (w / g) if g >= 5 else 0.5
        p["mostplayed"] = games.get(p["champ"], 0)
        p["has_counter"] = 1 if opp.get((p["opp"], p["champ"]), (0, 0))[0] else 0
        p["prep"] = score_prep(p, prep_prof)
        p["opp_strength"] = score_opp_strength(p, prep_prof)
        p["prep_full"] = score_prep_full(p, prep_prof)

    keys = ["app", "winrate", "winrate_min5", "mostplayed",
            "prep", "opp_strength", "prep_full"]
    print(f"\n===== cutoff {cutoff} =====")
    print(f"train picks {len(train)} over {len({p['match_id'] for p in train})} matches; "
          f"test picks {len(test)} over {len({p['match_id'] for p in test})} matches")
    print(f"test win rate {100.0*sum(p['won'] for p in test)/len(test):.1f}%")
    print(f"champions with >=5 training games: {sum(1 for c in games if games[c]>=5)} of {len(games)}")
    print(f"median training games per champion: {sorted(games.values())[len(games)//2]}")
    print(f"test picks where the opponent-specific counter record exists: "
          f"{sum(p['has_counter'] for p in test)} of {len(test)} "
          f"({100.0*sum(p['has_counter'] for p in test)/len(test):.1f}%)")

    print("\n-- AUC (probability a winning pick scores above a losing pick) --")
    base = {}
    for k in keys:
        base[k] = auc(test, k)
        print(f"  {k:14s} {base[k]:.4f}")
    print("\n-- quintile realized win rates --")
    for k in keys:
        bot, top = quintiles(test, k)
        print(f"  {k:14s} bottom fifth {bot[0]}/{bot[1]} = {bot[2]:.1f}%   "
              f"top fifth {top[0]}/{top[1]} = {top[2]:.1f}%   spread {top[2]-bot[2]:+.1f} pp")

    # bootstrap over matches
    by_match = defaultdict(list)
    for p in test:
        by_match[p["match_id"]].append(p)
    mids = list(by_match)
    rng = random.Random(20261210)
    diffs = defaultdict(list)
    for _ in range(1000):
        sample = []
        for _ in range(len(mids)):
            sample.extend(by_match[rng.choice(mids)])
        a = {k: auc(sample, k) for k in keys}
        for k in keys:
            if a[k] is not None and base[k] is not None:
                diffs[k].append(a[k])
    print("\n-- 95% interval of each AUC over 1,000 match-level bootstrap resamples --")
    for k in keys:
        v = sorted(diffs[k])
        if v:
            print(f"  {k:14s} {base[k]:.4f}  [{v[24]:.4f}, {v[974]:.4f}]")

    # paired difference app - baseline, on the same resamples
    print("\n-- paired AUC difference (app minus baseline) over the same resamples --")
    rng = random.Random(99)
    paired = defaultdict(list)
    for _ in range(1000):
        sample = []
        for _ in range(len(mids)):
            sample.extend(by_match[rng.choice(mids)])
        a = auc(sample, "app")
        if a is None:
            continue
        for k in keys:
            if k == "app":
                continue
            b = auc(sample, k)
            if b is not None:
                paired[k].append(a - b)
    for k, v in paired.items():
        v.sort()
        print(f"  app - {k:14s} {base['app']-base[k]:+.4f}  [{v[24]:+.4f}, {v[974]:+.4f}]")

    # paired difference prep_full - opp_strength: does the champion-level half add anything
    # once the opponent's own record is already in the score?
    print("\n-- paired AUC difference (prep_full minus opp_strength) over the same resamples --")
    rng = random.Random(7)
    extra = []
    for _ in range(1000):
        sample = []
        for _ in range(len(mids)):
            sample.extend(by_match[rng.choice(mids)])
        a, b = auc(sample, "prep_full"), auc(sample, "opp_strength")
        if a is not None and b is not None:
            extra.append(a - b)
    extra.sort()
    print(f"  prep_full - opp_strength {base['prep_full']-base['opp_strength']:+.4f}  "
          f"[{extra[24]:+.4f}, {extra[974]:+.4f}]")

    # within-opponent: hold the opponent fixed and ask whether the champion-level prep
    # ordering beats chance inside one opponent's own picks.
    print("\n-- within-opponent AUC of the champion-level prep score (opponent held fixed) --")
    for o in sorted({p["opp"] for p in test}):
        rows = [p for p in test if p["opp"] == o]
        a = auc(rows, "prep")
        if a is not None:
            print(f"  {o:6s} {a:.4f} over {len(rows)} picks")

    # decision-level: what each rule would actually recommend, and do they differ
    role_eligible = defaultdict(set)
    for p in train:
        role_eligible[p["role"]].add(p["champ"])
    decisions = defaultdict(list)
    for p in test:
        decisions[(p["match_id"], p["team"], p["role"])].append(p)
    taken = defaultdict(set)  # match -> champions picked or banned
    drafts = json.load(open(f"{DATA}/drafts.json"))
    for d in drafts:
        if d["action"] in ("pick", "ban"):
            taken[d["match_id"]].add(d["champion_id"])

    def top1(pool, scoref):
        return max(pool, key=lambda c: (scoref(c), games.get(c, 0), c))

    agree = {"A": 0, "B": 0, "AB": 0, "all": 0}
    n = 0
    for (mid, team, role), _rows in decisions.items():
        pool = [c for c in role_eligible.get(role, ()) if c not in taken.get(mid, ())]
        if not pool:
            continue
        n += 1
        app_top = top1(pool, lambda c: score_app(
            {"champ": c, "role": role, "opp": _rows[0]["opp"]}, games, wins, opp, champions))
        a_top = top1(pool, lambda c: (wins.get(c, 0) / games[c]) if games.get(c) else 0.5)
        b_top = top1(pool, lambda c: games.get(c, 0))
        agree["A"] += app_top == a_top
        agree["B"] += app_top == b_top
        agree["AB"] += a_top == b_top
        agree["all"] += app_top == a_top == b_top
    print(f"\n-- what each rule would recommend (test decisions with an available pool: {n}) --")
    print(f"  app's top pick equals the highest-win-rate pick:  {100.0*agree['A']/n:.1f}%")
    print(f"  app's top pick equals the most-played pick:       {100.0*agree['B']/n:.1f}%")
    print(f"  highest-win-rate pick equals most-played pick:    {100.0*agree['AB']/n:.1f}%")
    print(f"  all three the same champion:                      {100.0*agree['all']/n:.1f}%")


def run_controls(cutoff):
    """Is the apparent edge champion advice, or just 'the opponent was weak in training'?"""
    matches, stats, champions, meta = load()
    allp = picks_of(stats, meta)
    train = [p for p in allp if p["date"] < cutoff]
    test = [p for p in allp if p["date"] >= cutoff]
    games, wins, opp = fit(train, champions)
    tg = defaultdict(int); tw = defaultdict(int)
    for p in train:
        tg[p["team"]] += 1
        tw[p["team"]] += p["won"]
    for p in test:
        og, ow = opp.get((p["opp"], p["champ"]), (0, 0))
        c = champions.get(p["champ"], {})
        role_pts = 30.0 if p["role"] in c.get("roles", []) else 0.0
        g, w = games.get(p["champ"], 0), wins.get(p["champ"], 0)
        form = 30.0 * (w + 1.0) / (g + 2.0) if g else 15.0
        counter = 20.0 * (1.0 - (ow + 1.0) / (og + 2.0)) if og else 10.0
        p["app"] = role_pts + form + counter
        p["no_counter"] = role_pts + form + 10.0
        p["counter_only"] = counter
        # how weak was this opponent in training, independent of any champion
        o_g, o_w = tg.get(p["opp"], 0), tw.get(p["opp"], 0)
        p["opp_weak"] = 1.0 - (o_w + 1.0) / (o_g + 2.0)
        p["has_counter"] = 1 if og else 0
    print(f"\n===== controls: cutoff {cutoff}, test picks {len(test)} =====")
    for k in ["app", "no_counter", "counter_only", "opp_weak"]:
        a = auc(test, k)
        print(f"  AUC {k:12s} {a:.4f}" if a is not None else f"  AUC {k:12s} n/a")
    # within-opponent: does the counter still rank picks when the opponent is held fixed?
    print("  within-opponent AUC of the counter component (opponents with >=100 test picks):")
    bo = defaultdict(list)
    for p in test:
        bo[p["opp"]].append(p)
    for team, g in sorted(bo.items(), key=lambda kv: -len(kv[1])):
        if len(g) < 100:
            continue
        a = auc(g, "counter_only")
        a2 = auc(g, "app")
        print(f"     {team:22s} {len(g):4d} picks  counter AUC {a:.4f}  app AUC {a2:.4f}")
    # residual counter: counter minus what the opponent's overall weakness predicts
    print("  AUC of counter component net of opponent strength: ", end="")
    lo = min(p["opp_weak"] for p in test); hi = max(p["opp_weak"] for p in test)
    for p in test:
        p["counter_resid"] = p["counter_only"] - (10.0 + 20.0 * (0.5 - p["opp_weak"]))
    print(f"{auc(test, 'counter_resid'):.4f}")
    print("  paired bootstrap (app minus the same score with a neutral counter):")
    bm = defaultdict(list)
    for p in test:
        bm[p["match_id"]].append(p)
    mids = list(bm); rng = random.Random(7); d = []
    for _ in range(1000):
        samp = []
        for _ in range(len(mids)):
            samp.extend(bm[rng.choice(mids)])
        a, b = auc(samp, "app"), auc(samp, "no_counter")
        if a is not None and b is not None:
            d.append(a - b)
    d.sort()
    print(f"     {auc(test,'app')-auc(test,'no_counter'):+.4f}  [{d[24]:+.4f}, {d[974]:+.4f}]")


if __name__ == "__main__":
    cutoffs = sys.argv[1:] or ["2025-01-01"]
    for c in cutoffs:
        run(c)


def run_extra(cutoff):
    """Component decomposition, per-year robustness, and a recent-form sensitivity check."""
    matches, stats, champions, meta = load()
    allp = picks_of(stats, meta)
    train = [p for p in allp if p["date"] < cutoff]
    test = [p for p in allp if p["date"] >= cutoff]
    games, wins, opp = fit(train, champions)
    # recent form: training games in the 365 days before the cutoff
    cut_year = int(cutoff[:4])
    recent_from = f"{cut_year-1}{cutoff[4:]}"
    rg = defaultdict(int)
    rw = defaultdict(int)
    for p in train:
        if p["date"] >= recent_from:
            rg[p["champ"]] += 1
            rw[p["champ"]] += p["won"]
    for p in test:
        g, w = games.get(p["champ"], 0), wins.get(p["champ"], 0)
        c = champions.get(p["champ"], {})
        role_pts = 30.0 if p["role"] in c.get("roles", []) else 0.0
        form_all = 30.0 * (w + 1.0) / (g + 2.0) if g else 15.0
        g2, w2 = rg.get(p["champ"], 0), rw.get(p["champ"], 0)
        form_recent = 30.0 * (w2 + 1.0) / (g2 + 2.0) if g2 else form_all
        og, ow = opp.get((p["opp"], p["champ"]), (0, 0))
        counter = 20.0 * (1.0 - (ow + 1.0) / (og + 2.0)) if og else 10.0
        p["role_only"] = role_pts
        p["form_only"] = form_all
        p["counter_only"] = counter
        p["app"] = role_pts + form_all + counter
        p["app_recent"] = role_pts + form_recent + counter
        p["has_counter"] = 1 if og else 0
    print(f"\n===== extra: cutoff {cutoff} (test picks {len(test)}) =====")
    for k in ["app", "app_recent", "form_only", "counter_only", "role_only"]:
        a = auc(test, k)
        print(f"  AUC {k:12s} {a:.4f}" if a is not None else f"  AUC {k:12s} n/a")
    print("  -- AUC of the app score, by test year and by counter availability --")
    by_year = defaultdict(list)
    for p in test:
        by_year[p["date"][:4]].append(p)
    for y in sorted(by_year):
        g = by_year[y]
        a = auc(g, "app")
        print(f"     {y}: {len(g)} picks, AUC {a:.4f}" if a else f"     {y}: {len(g)} picks, n/a")
    for flag, label in [(1, "counter record exists"), (0, "no counter record")]:
        g = [p for p in test if p["has_counter"] == flag]
        a = auc(g, "app") if g else None
        print(f"     {label}: {len(g)} picks, AUC {a:.4f}" if a else f"     {label}: {len(g)} picks, n/a")
