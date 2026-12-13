"""Raw-export arm: the same ten questions answered straight from the flat files.

Each query reads only data/demo/*.json - the shape a coach has after exporting
from a stats site. Timed with perf_counter around the whole query, including
file loading. Lines counted are non-blank lines of the query body.
"""
import json, time
from pathlib import Path
from statistics import mean

D = Path(__file__).resolve().parents[2] / "data" / "demo"

def load(*names):
    return [json.loads((D / f"{n}.json").read_text()) for n in names]

def q1_win_rate():
    (matches,) = load("matches")
    out = {}
    for m in matches:
        for t in (m["blue_team_id"], m["red_team_id"]):
            w, g = out.get(t, (0, 0))
            out[t] = (w + (1 if m["winner_team_id"] == t else 0), g + 1)
    return {t: (w / g, g) for t, (w, g) in out.items()}

def q2_game1_picks():
    matches, drafts = load("matches", "drafts")
    g1 = {m["match_id"] for m in matches if m["game_number"] == 1}
    first = {}
    for d in drafts:
        if d["match_id"] in g1 and d["action"] == "pick":
            k = (d["team_id"], d["match_id"])
            if k not in first or d["order"] < first[k]["order"]:
                first[k] = d
    counts = {}
    for d in first.values():
        counts[(d["team_id"], d["champion_id"])] = counts.get((d["team_id"], d["champion_id"]), 0) + 1
    return counts

def q3_ban_answer():
    matches, drafts = load("matches", "drafts")
    by = {}
    for d in drafts:
        by.setdefault(d["match_id"], []).append(d)
    pairs, turns = {}, 0
    for mid, acts in by.items():
        acts.sort(key=lambda a: a["order"])
        for i, a in enumerate(acts):
            if a["action"] != "pick" or i == 0:
                continue
            prev = acts[i - 1]
            if prev["action"] != "ban" or prev["team_id"] == a["team_id"]:
                continue
            turns += 1
            k = (a["team_id"], prev["champion_id"], a["champion_id"])
            pairs[k] = pairs.get(k, 0) + 1
    return turns, {k: v for k, v in pairs.items() if v >= 2}

def q4_side():
    (matches,) = load("matches")
    out = {}
    for m in matches:
        for side, t in (("blue", m["blue_team_id"]), ("red", m["red_team_id"])):
            k = (t, side)
            w, g = out.get(k, (0, 0))
            out[k] = (w + (1 if m["winner_team_id"] == t else 0), g + 1)
    return {k: (w / g, g) for k, (w, g) in out.items()}

def q5_game_length():
    (matches,) = load("matches")
    out = {}
    for m in matches:
        for t in (m["blue_team_id"], m["red_team_id"]):
            out.setdefault(t, []).append(m["duration_s"])
    return {t: (mean(v), len(v)) for t, v in out.items()}

def q6_game3_at_two_nil():
    matches, drafts = load("matches", "drafts")
    by_match = {}
    for d in drafts:
        if d["action"] == "pick":
            by_match.setdefault(d["match_id"], []).append(d["champion_id"])
    by_series = {}
    for m in matches:
        by_series.setdefault(m["series_id"], []).append(m)
    out = {}
    for sid, ms in by_series.items():
        ms.sort(key=lambda m: m["game_number"])
        first_two = [m for m in ms if m["game_number"] <= 2]
        third = [m for m in ms if m["game_number"] == 3]
        if len(first_two) < 2 or not third:
            continue
        for t in (first_two[0]["blue_team_id"], first_two[0]["red_team_id"]):
            if all(m["winner_team_id"] == t for m in first_two):
                out[(t, sid)] = by_match.get(third[0]["match_id"], [])
    return out

def q7_first_objective():
    matches, objectives = load("matches", "objectives")
    first = {}
    for o in objectives:
        k = (o["match_id"], o.get("objective"))
        if k not in first or o.get("ts_s", 0) < first[k].get("ts_s", 0):
            first[k] = o
    counts = {}
    for o in first.values():
        t = o.get("team_id")
        if t:
            counts[(t, o.get("objective"))] = counts.get((t, o.get("objective")), 0) + 1
    return counts

def q8_vision():
    stats, players = load("stats", "players")
    name = {p["player_id"]: p["handle"] for p in players}
    acc = {}
    for s in stats:
        v = s.get("vision_score", s.get("vision"))
        if v is None:
            continue
        acc.setdefault(s["player_id"], []).append(v)
    return sorted(((name.get(p, p), mean(v), len(v)) for p, v in acc.items()), key=lambda r: -r[1])

def q9_gold_diff():
    matches, golds = load("matches", "golds")
    blue = {m["match_id"]: m["blue_team_id"] for m in matches}
    mid = "M0001"
    by_t = {}
    for g in golds:
        if g["match_id"] == mid:
            by_t.setdefault(g["t_s"], {})[g["team_id"]] = g["gold"]
    out = []
    for t_s, sides in sorted(by_t.items()):
        b = sides.get(blue[mid])
        other = [v for k, v in sides.items() if k != blue[mid]]
        if b is not None and other:
            out.append((t_s, b - other[0]))
    return out

def q10_champion_pool():
    stats, players, champs = load("stats", "players", "champions")
    pn = {p["player_id"]: p["handle"] for p in players}
    cn = {c["champion_id"]: c["name"] for c in champs}
    pool = {}
    for s in stats:
        k = (pn.get(s["player_id"], s["player_id"]), cn.get(s.get("champion_id"), s.get("champion_id")))
        pool[k] = pool.get(k, 0) + 1
    return pool

QUERIES = [q1_win_rate, q2_game1_picks, q3_ban_answer, q4_side, q5_game_length,
           q6_game3_at_two_nil, q7_first_objective, q8_vision, q9_gold_diff, q10_champion_pool]

import inspect
rows = []
for fn in QUERIES:
    times = []
    val = None
    for _ in range(3):
        t0 = time.perf_counter()
        val = fn()
        times.append((time.perf_counter() - t0) * 1000)
    body = inspect.getsource(fn).split("\n")
    code_lines = [l for l in body[1:] if l.strip() and not l.strip().startswith(('"""', "#"))]
    size = len(val) if hasattr(val, "__len__") else 1
    times.sort()
    rows.append({"q": fn.__name__[:2].rstrip("_"), "median_ms": round(times[1], 1),
                 "lines": len(code_lines), "result_items": size})
    print(f"{fn.__name__:<22} median {times[1]:7.1f} ms   lines {len(code_lines):3d}   items {size}")
print("TOTAL median ms:", round(sum(r["median_ms"] for r in rows), 1), "lines:", sum(r["lines"] for r in rows))
json.dump(rows, open("/tmp/measure_raw.json", "w"), indent=1)
print("rows written to /tmp/measure_raw.json")
