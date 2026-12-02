"""Weakness detector. Fixed-threshold rules over recorded games; nothing is predicted.

Each rule flags a recorded pattern where the team's own results are clearly worse
than a fixed bar, links the exact matches behind the flag, and reports small
samples as exploratory. Severity is a heuristic gap-size index (0..1), not a
probability. Rules that lack the data to run are listed in `not_computable`
instead of being filled in.
"""
from __future__ import annotations
from collections import defaultdict
from typing import Optional

from analytics import ANALYTICS_VERSION
from analytics.providers.base import Dataset
from analytics.validation import fingerprint as dataset_fingerprint
from analytics.briefing.model import EvidenceItem
from analytics.weakness.model import WeaknessFinding, WeaknessReport, WEAKNESS_VERSION

EXPLORATORY_BELOW = 10      # games; below this a finding is tagged exploratory
SIDE_MIN_GAMES = 4          # per side
SIDE_GAP = 0.25             # win-rate gap between sides
EARLY_MIN_GAMES = 5
EARLY_GOLD_DEFICIT = 500    # mean gold difference at 15:00 at or below -500
FIRST_MIN_GAMES = 5
FIRST_RATE_MAX = 0.35       # first-to-objective rate at or below
CONV_MIN_GAMES = 5
CONV_WIN_MAX = 0.40         # win rate after securing the objective at or below (and below the team's overall rate)
PATCH_MIN_GAMES = 4
PATCH_GAP = 0.25            # win-rate drop vs the team's other patches
CHAMP_MIN_GAMES = 4
CHAMP_WIN_MAX = 0.34

SYN_NOTICE = "SYNTHETIC: all data is fictional demo data, not real matches or teams."
HEUR_NOTICE = ("Findings are heuristic flags from fixed thresholds over recorded games. "
               "They are not predictions and not win probabilities.")
RULE_NAMES = ("side_gap", "early_deficit", "objective_first", "objective_conversion",
              "patch_dip", "champion_record")


def _pct(v: float) -> str:
    return f"{v * 100:.0f}%"


def _clip(x: float) -> float:
    return round(max(0.0, min(1.0, x)), 3)


def _ev(rule: str, team: str, match_id: str, ref: str) -> str:
    return f"weakness:{team}:{match_id}:{rule}.{ref}"


def detect_weaknesses(ds: Dataset, team_id: str) -> WeaknessReport:
    names = {t.team_id: t.name for t in ds.teams}
    if team_id not in names:
        raise KeyError(f"unknown team {team_id}")
    syn = ds.source_type.value == "synthetic"
    games = [m for m in ds.matches if team_id in (m.blue_team_id, m.red_team_id)]
    done = [m for m in games if m.winner_team_id is not None]
    won = lambda m: m.winner_team_id == team_id  # noqa: E731
    patch_objs = {p.patch: set(p.objectives) for p in ds.patches}
    objs_by_match: dict[str, list] = defaultdict(list)
    for e in ds.objectives:
        objs_by_match[e.match_id].append(e)
    for v in objs_by_match.values():
        v.sort(key=lambda e: (e.t_s, e.team_id, e.objective))

    overall = (sum(map(won, done)) / len(done)) if done else 0.0
    findings: list[WeaknessFinding] = []
    nc: list[str] = []
    evidence: dict[str, EvidenceItem] = {}

    def add(rule: str, subject: str, title: str, text: str, severity: float, bad: list, n: int,
            metrics: dict, threshold: str, caveats: list[str]) -> None:
        """`bad` = the recorded matches that make up the flag (the games that went badly)."""
        mids = sorted({m.match_id for m in bad})
        eids = []
        for m in sorted(bad, key=lambda x: x.match_id):
            eid = _ev(rule, team_id, m.match_id, subject or "record")
            evidence[eid] = EvidenceItem(evidence_id=eid, match_id=m.match_id, kind="match",
                                         note=f"{rule}: {title}")
            eids.append(eid)
        findings.append(WeaknessFinding(
            finding_id=f"W-{team_id}-{rule}" + (f"-{subject}" if subject else ""),
            team_id=team_id, rule=rule, title=title, text=text, severity=_clip(severity),
            sample_size=n, exploratory=n < EXPLORATORY_BELOW, metrics=metrics, threshold=threshold,
            evidence_ids=eids, match_ids=mids,
            caveats=caveats + ([f"Exploratory: only {n} games."] if n < EXPLORATORY_BELOW else [])))

    # 1. side gap
    side: dict[str, list] = {"blue": [], "red": []}
    for m in done:
        side["blue" if m.blue_team_id == team_id else "red"].append(m)
    if min(len(side["blue"]), len(side["red"])) >= SIDE_MIN_GAMES:
        wr = {s: sum(won(m) for m in ms) / len(ms) for s, ms in side.items()}
        weak = min(wr, key=lambda s: (wr[s], s))
        other = "red" if weak == "blue" else "blue"
        gap = wr[other] - wr[weak]
        if gap >= SIDE_GAP:
            add("side_gap", weak, f"Weaker on {weak} side",
                f"Won {_pct(wr[weak])} of {len(side[weak])} games on {weak} side versus "
                f"{_pct(wr[other])} of {len(side[other])} on {other} side.",
                gap, [m for m in side[weak] if not won(m)], len(side[weak]) + len(side[other]),
                {f"{weak}_win_rate": wr[weak], f"{other}_win_rate": wr[other], "gap": gap},
                f"win-rate gap between sides >= {_pct(SIDE_GAP)}, at least {SIDE_MIN_GAMES} games per side",
                ["Side is partly set by series draft order, so this may not be a team trait."])
    else:
        nc.append(f"side_gap: fewer than {SIDE_MIN_GAMES} completed games on one side.")

    # 2. early deficit (gold at 15:00)
    gold = {(g.match_id, g.team_id): g.gold for g in ds.golds if g.t_s == 900}
    diffs = []
    for m in games:
        opp = m.red_team_id if m.blue_team_id == team_id else m.blue_team_id
        if (m.match_id, team_id) in gold and (m.match_id, opp) in gold:
            diffs.append((m, gold[(m.match_id, team_id)] - gold[(m.match_id, opp)]))
    if len(diffs) >= EARLY_MIN_GAMES:
        mean = sum(d for _, d in diffs) / len(diffs)
        if mean <= -EARLY_GOLD_DEFICIT:
            behind = [m for m, d in diffs if d < 0]
            lost_behind = [m for m in behind if m.winner_team_id is not None and not won(m)]
            add("early_deficit", "", "Behind in gold at 15:00",
                f"Mean gold difference at 15:00 is {mean:.0f} over {len(diffs)} games; behind at 15:00 in "
                f"{len(behind)} of them, {len(lost_behind)} of which were lost.",
                min(1.0, -mean / 3000), behind, len(diffs),
                {"mean_gold_diff_15": mean, "games_behind_at_15": float(len(behind))},
                f"mean gold difference at 15:00 <= -{EARLY_GOLD_DEFICIT}, at least {EARLY_MIN_GAMES} games with snapshots",
                ["Evidence lists every game the team was behind at 15:00, wins included."])
    else:
        nc.append(f"early_deficit: fewer than {EARLY_MIN_GAMES} games with both 15:00 gold snapshots.")

    # 3 and 4. objectives (patch-aware: only patches that define the objective)
    all_objs = sorted({e.objective for e in ds.objectives})
    for obj in all_objs:
        elig = [m for m in games if obj in patch_objs.get(m.patch, set())]
        first_n, mine_first, opp_first, took = 0, 0, [], []
        for m in elig:
            evs = [e for e in objs_by_match.get(m.match_id, []) if e.objective == obj]
            if not evs:
                continue
            first_n += 1
            mine = [e.t_s for e in evs if e.team_id == team_id]
            theirs = [e.t_s for e in evs if e.team_id != team_id]
            if mine:
                took.append(m)
            # strictly earlier counts; identical timestamps count for neither side
            if mine and (not theirs or min(mine) < min(theirs)):
                mine_first += 1
            elif theirs and (not mine or min(theirs) < min(mine)):
                opp_first.append(m)
        if first_n >= FIRST_MIN_GAMES:
            rate = mine_first / first_n
            if rate <= FIRST_RATE_MAX:
                add("objective_first", obj, f"Rarely first to {obj}",
                    f"First to {obj} in {mine_first} of {first_n} games where it was taken ({_pct(rate)}).",
                    (0.5 - rate) / 0.5, opp_first, first_n,
                    {"first_rate": rate}, f"first-to-objective rate <= {_pct(FIRST_RATE_MAX)}, at least {FIRST_MIN_GAMES} games with the objective taken",
                    ["Evidence lists games where the opponent took it first."])
        elif elig:
            nc.append(f"objective_first:{obj}: fewer than {FIRST_MIN_GAMES} games with the objective taken.")
        took_done = [m for m in took if m.winner_team_id is not None]
        if len(took_done) >= CONV_MIN_GAMES:
            w = sum(won(m) for m in took_done) / len(took_done)
            if w <= CONV_WIN_MAX and w < overall:
                add("objective_conversion", obj, f"Few wins after taking {obj}",
                    f"Won {_pct(w)} of {len(took_done)} completed games in which the team took {obj}.",
                    (overall - w) / max(overall, 0.01), [m for m in took_done if not won(m)], len(took_done),
                    {"win_rate_after_taking": w, "overall_win_rate": overall},
                    f"win rate <= {_pct(CONV_WIN_MAX)} and below the team's overall win rate in games where the team took the objective, at least {CONV_MIN_GAMES} such games",
                    ["Taking an objective and winning can share a cause; this is a record, not a cause."])
    if not all_objs:
        nc.append("objective_first, objective_conversion: no objective events in dataset.")

    # 5. patch dip
    by_patch: dict[str, list] = defaultdict(list)
    for m in done:
        by_patch[m.patch].append(m)
    for patch in sorted(by_patch):
        ms = by_patch[patch]
        rest = [m for p, x in by_patch.items() if p != patch for m in x]
        if len(ms) < PATCH_MIN_GAMES or len(rest) < PATCH_MIN_GAMES:
            continue
        w, wr_rest = sum(map(won, ms)) / len(ms), sum(map(won, rest)) / len(rest)
        if wr_rest - w >= PATCH_GAP:
            add("patch_dip", patch, f"Results dip on patch {patch}",
                f"Won {_pct(w)} of {len(ms)} games on {patch} versus {_pct(wr_rest)} of {len(rest)} on other patches.",
                (wr_rest - w), [m for m in ms if not won(m)], len(ms),
                {"patch_win_rate": w, "other_patches_win_rate": wr_rest},
                f"patch win rate at least {_pct(PATCH_GAP)} below the team's other patches, at least {PATCH_MIN_GAMES} games on each side",
                ["Patch splits are small; roster and opponent mix also change between patches."])
    if len(by_patch) < 2:
        nc.append("patch_dip: needs games on at least two patches.")

    # 6. champion record
    result = {m.match_id: m for m in done}
    played: dict[str, list] = defaultdict(list)
    for s in ds.stats:
        if s.team_id == team_id and s.match_id in result:
            played[s.champion_id].append(result[s.match_id])
    cname = {c.champion_id: c.name for c in ds.champions}
    for cid in sorted(played):
        ms = sorted({m.match_id: m for m in played[cid]}.values(), key=lambda m: m.match_id)
        if len(ms) < CHAMP_MIN_GAMES:
            continue
        w = sum(map(won, ms)) / len(ms)
        if w <= CHAMP_WIN_MAX:
            add("champion_record", cid, f"Losing record on {cname.get(cid, cid)}",
                f"Won {_pct(w)} of {len(ms)} completed games with {cname.get(cid, cid)} on the team's roster.",
                (0.5 - w) / 0.5, [m for m in ms if not won(m)], len(ms),
                {"win_rate": w}, f"win rate <= {_pct(CHAMP_WIN_MAX)} with a champion, at least {CHAMP_MIN_GAMES} games",
                ["Counts any player on the team using the champion; player skill and opponent are not separated."])

    findings.sort(key=lambda f: (-f.severity, f.finding_id))
    fp = dataset_fingerprint(ds)
    notices = ([SYN_NOTICE] if syn else []) + [HEUR_NOTICE]
    return WeaknessReport(
        report_id=f"weak-{team_id}-{fp[:8]}", team_id=team_id, team_name=names[team_id],
        source_type=ds.source_type.value, synthetic=syn, dataset_fingerprint=fp,
        analytics_version=ANALYTICS_VERSION, findings=findings, not_computable=nc,
        evidence=evidence, notices=notices)
