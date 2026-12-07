"""Macro tendency computation (brief section 10).

- Objective tendencies reuse the patch-aware objective_share and
  first_objective_rate metrics: an objective is only counted on patches whose
  metadata defines it, so a patch that swaps an objective in or out (the
  synthetic S1.3 void_grubs change) never contaminates the numbers.
- Conversion rates answer "when this team secures X, how often do they win?"
  with an explicit denominator of completed matches where they secured X.
- Patch splits give per-patch record and objective shares.
Every block carries the match ids behind it.
"""
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, ConfigDict
from analytics import ANALYTICS_VERSION
from analytics.metrics.compute import compute_team_metrics
from analytics.providers.base import Dataset

MACRO_VERSION = "0.1.0"

_TEAM_STATS_OBJECTIVES = {
    "dragon": ("dragons", "opp_dragons", "first_dragon"),
    "herald": ("heralds", "opp_heralds", "first_herald"),
    "baron": ("barons", "opp_barons", "first_baron"),
    "tower": ("towers", "opp_towers", "first_tower"),
}


def _patch_defines(objectives: set[str], objective: str) -> bool:
    return objective in objectives or (objective == "tower" and "turret" in objectives)


class ObjectiveTendency(BaseModel):
    model_config = ConfigDict(extra="forbid")

    objective: str
    share: Optional[float] = None              # patch-aware objective_share
    first_rate: Optional[float] = None         # patch-aware first_objective_rate
    win_conversion: Optional[float] = None     # wins / completed matches where team took >=1 of this objective
    matches_with_events: int = 0
    patches: list[str] = []                    # patches that define this objective
    evidence_ids: list[str] = []
    match_ids: list[str] = []
    caveats: list[str] = []


class PatchSplit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    patch: str
    games: int = 0
    wins: int = 0
    win_rate: Optional[float] = None
    objective_shares: dict[str, Optional[float]] = {}   # only objectives this patch defines
    evidence_ids: list[str] = []
    match_ids: list[str] = []


class MacroTendencies(BaseModel):
    model_config = ConfigDict(extra="forbid")

    team_id: str
    objective_tendencies: list[ObjectiveTendency] = []
    objective_priority: list[str] = []          # objectives sorted by first_rate (desc), None last
    first_blood_win_conversion: Optional[float] = None
    patch_splits: list[PatchSplit] = []
    blue_win_rate: Optional[float] = None
    red_win_rate: Optional[float] = None
    preferred_side: str = "unknown"             # blue | red | even | unknown
    evidence_ids: list[str] = []
    macro_version: str = MACRO_VERSION
    analytics_version: str = ANALYTICS_VERSION


def macro_tendencies(ds: Dataset, team_id: str) -> MacroTendencies:
    results = compute_team_metrics(ds, team_id)
    idx = {r.metric_id + "|" + r.scope: r for r in results}
    patch_objs = {p.patch: set(p.objectives) for p in ds.patches}
    objs_by_match: dict[str, list] = {}
    for e in ds.objectives:
        objs_by_match.setdefault(e.match_id, []).append(e)
    teamstats = {(s.match_id, s.team_id): s for s in ds.teamstats}
    games = [m for m in ds.matches if team_id in (m.blue_team_id, m.red_team_id)]
    completed = {m.match_id: m for m in games if m.winner_team_id is not None}

    all_ev: list[str] = []
    tendencies: list[ObjectiveTendency] = []
    obj_types = {e.objective for e in ds.objectives}
    for stats in ds.teamstats:
        for obj, fields in _TEAM_STATS_OBJECTIVES.items():
            if any(getattr(stats, field) is not None for field in fields):
                obj_types.add(obj)
    for obj in sorted(obj_types):
        share_r = idx.get(f"objective_share|all:{obj}")
        first_r = idx.get(f"first_objective_rate|all:{obj}")
        patches = sorted(p for p, objs in patch_objs.items() if _patch_defines(objs, obj))
        # win conversion: completed matches where the team took at least one
        conv_den, conv_num, conv_ev, conv_mids = 0, 0, [], []
        for m in games:
            if not _patch_defines(patch_objs.get(m.patch, set()), obj) or m.winner_team_id is None:
                continue
            obj_events = [e for e in objs_by_match.get(m.match_id, []) if e.objective == obj]
            if obj_events:
                if not any(e.team_id == team_id for e in obj_events):
                    continue
                conv_den += 1
                conv_mids.append(m.match_id)
                if m.winner_team_id == team_id:
                    conv_num += 1
                conv_ev.append(f"win_conversion:{team_id}:{m.match_id}:{obj}")
                continue
            fields = _TEAM_STATS_OBJECTIVES.get(obj)
            stats = teamstats.get((m.match_id, team_id))
            if fields is not None and stats is not None and getattr(stats, fields[2]) is True:
                conv_den += 1
                conv_mids.append(m.match_id)
                if m.winner_team_id == team_id:
                    conv_num += 1
                conv_ev.append(f"win_conversion:{team_id}:{m.match_id}:team_stats:first_{obj}")
        caveats = [] if conv_den else ["never_secured_on_defined_patches"]
        used = [r for r in (share_r, first_r) if r is not None]
        ev = [e for r in used for e in r.evidence_ids] + conv_ev
        mids = sorted({m for r in used for m in r.match_ids} | set(conv_mids))
        all_ev.extend(ev)
        tendencies.append(ObjectiveTendency(
            objective=obj, share=share_r.value if share_r else None,
            first_rate=first_r.value if first_r else None,
            win_conversion=(conv_num / conv_den) if conv_den else None,
            matches_with_events=conv_den, patches=patches,
            evidence_ids=ev, match_ids=mids, caveats=caveats))

    priority = sorted(tendencies, key=lambda t: (t.first_rate is None, -(t.first_rate or 0), t.objective))

    fb_r = idx.get("first_blood_rate|all")
    fb_conv = next((t.win_conversion for t in tendencies if t.objective == "first_blood"), None)

    splits: list[PatchSplit] = []
    for patch in sorted({m.patch for m in games} | set(patch_objs)):
        p_games = [m for m in games if m.patch == patch]
        p_done = [m for m in p_games if m.winner_team_id is not None]
        p_wins = [m for m in p_done if m.winner_team_id == team_id]
        shares: dict[str, Optional[float]] = {}
        ev: list[str] = [f"patch_split:{team_id}:{m.match_id}:record" for m in p_games]
        objs_here = sorted(patch_objs.get(patch, set()))
        # per-patch shares: one scoped metrics pass per patch (was one per objective);
        # a patch where the team played no games yields value None, same as before
        sub_idx: dict = {}
        if p_games:
            sub = compute_team_metrics(ds, team_id, patch=patch)
            sub_idx = {x.metric_id + "|" + x.scope: x for x in sub}
        for obj in objs_here:
            r = idx.get(f"objective_share|all:{obj}")
            if r is None:
                continue
            sr = sub_idx.get(f"objective_share|{patch}:{obj}") if p_games else None
            if sr is not None:
                shares[obj] = sr.value
                ev.extend(sr.evidence_ids)
            elif not p_games:
                shares[obj] = None
        splits.append(PatchSplit(
            patch=patch, games=len(p_games), wins=len(p_wins),
            win_rate=(len(p_wins) / len(p_done)) if p_done else None,
            objective_shares=shares, evidence_ids=ev,
            match_ids=[m.match_id for m in p_games]))
        all_ev.extend(ev)

    blue = idx.get("side_win_rate|all:blue")
    red = idx.get("side_win_rate|all:red")
    for r in (blue, red, fb_r):
        if r is not None:
            all_ev.extend(r.evidence_ids)
    if blue is not None and red is not None and blue.value is not None and red.value is not None:
        preferred = "even" if blue.value == red.value else ("blue" if blue.value > red.value else "red")
    else:
        preferred = "unknown"

    return MacroTendencies(
        team_id=team_id, objective_tendencies=tendencies,
        objective_priority=[t.objective for t in priority],
        first_blood_win_conversion=fb_conv, patch_splits=splits,
        blue_win_rate=blue.value if blue else None, red_win_rate=red.value if red else None,
        preferred_side=preferred, evidence_ids=sorted(set(all_ev)))
