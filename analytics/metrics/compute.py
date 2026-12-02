"""Metric computation over a Dataset. Pure functions, no I/O.

Conventions:
- A result's evidence lists one EvidenceReference per contributing match, so
  every number links back to match ids.
- scope is "all" for full-dataset results or a patch string (e.g. "S1.2")
  when the caller restricts to one patch.
- Patch-aware metrics (objective_share, first_objective_rate) only count
  matches whose PatchMetadata defines the objective type.
"""
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, ConfigDict
from analytics import ANALYTICS_VERSION
from analytics.metrics.definitions import METRICS_VERSION
from analytics.providers.base import Dataset
from analytics.schemas import EvidenceReference, Side


class MetricResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metric_id: str
    subject_type: str            # team | player
    subject_id: str
    scope: str = "all"           # "all", a patch, or "<patch>" restricted set
    value: Optional[float] = None
    numerator: Optional[float] = None
    denominator: Optional[float] = None
    sample_size: int = 0         # matches (or stat lines) that fed the number
    evidence: list[EvidenceReference] = []
    caveats: list[str] = []
    metrics_version: str = METRICS_VERSION
    analytics_version: str = ANALYTICS_VERSION

    @property
    def evidence_ids(self) -> list[str]:
        return [e.evidence_id for e in self.evidence]

    @property
    def match_ids(self) -> list[str]:
        return [e.match_id for e in self.evidence]


def _ev(metric_id: str, subject_id: str, match_id: str, ref: str, note: str = "") -> EvidenceReference:
    return EvidenceReference(evidence_id=f"{metric_id}:{subject_id}:{match_id}:{ref}",
                             kind="match", match_id=match_id, ref=ref, note=note)


def _team_games(ds: Dataset, team_id: str, patch: Optional[str]):
    return [m for m in ds.matches
            if team_id in (m.blue_team_id, m.red_team_id) and (patch is None or m.patch == patch)]


def _patch_objectives(ds: Dataset) -> dict[str, set[str]]:
    return {p.patch: set(p.objectives) for p in ds.patches}


def _objectives_by_match(ds: Dataset) -> dict[str, list]:
    out: dict[str, list] = {}
    for e in ds.objectives:
        out.setdefault(e.match_id, []).append(e)
    for evs in out.values():
        evs.sort(key=lambda e: e.t_s)
    return out


def _result(metric_id: str, subject_type: str, subject_id: str, scope: str,
            numerator: Optional[float], denominator: Optional[float],
            evidence: list[EvidenceReference], caveats: list[str],
            value: Optional[float], sample_size: int) -> MetricResult:
    return MetricResult(metric_id=metric_id, subject_type=subject_type, subject_id=subject_id,
                        scope=scope, value=value, numerator=numerator, denominator=denominator,
                        sample_size=sample_size, evidence=evidence, caveats=caveats)


def compute_team_metrics(ds: Dataset, team_id: str, patch: Optional[str] = None) -> list[MetricResult]:
    scope = patch or "all"
    games = _team_games(ds, team_id, patch)
    objs_by_match = _objectives_by_match(ds)
    patch_objs = _patch_objectives(ds)
    out: list[MetricResult] = []

    # games_played (count; evidence = every match)
    ev = [_ev("games_played", team_id, m.match_id, "participation") for m in games]
    out.append(_result("games_played", "team", team_id, scope, len(games), None, ev, [],
                       float(len(games)), len(games)))

    # win_rate
    completed = [m for m in games if m.winner_team_id is not None]
    wins = [m for m in completed if m.winner_team_id == team_id]
    ev = [_ev("win_rate", team_id, m.match_id, "outcome",
              "win" if m.winner_team_id == team_id else "loss") for m in completed]
    caveats = [] if completed else ["no_completed_matches"]
    out.append(_result("win_rate", "team", team_id, scope, len(wins), len(completed), ev, caveats,
                       (len(wins) / len(completed)) if completed else None, len(completed)))

    # first_blood_rate (patch-aware on "first_blood")
    fb_games, fb_won = [], []
    for m in games:
        if "first_blood" not in patch_objs.get(m.patch, set()):
            continue
        fbs = [e for e in objs_by_match.get(m.match_id, []) if e.objective == "first_blood"]
        if not fbs:
            continue
        fb_games.append(m)
        if any(e.team_id == team_id for e in fbs):
            fb_won.append(m)
    ev = [_ev("first_blood_rate", team_id, m.match_id, "objective:first_blood",
              "secured" if m in fb_won else "conceded") for m in fb_games]
    caveats = [] if fb_games else ["no_first_blood_events"]
    out.append(_result("first_blood_rate", "team", team_id, scope, len(fb_won), len(fb_games), ev, caveats,
                       (len(fb_won) / len(fb_games)) if fb_games else None, len(fb_games)))

    # gold_diff_15
    snaps: dict[str, dict[str, int]] = {}
    for g in ds.golds:
        if g.t_s == 900:
            snaps.setdefault(g.match_id, {})[g.team_id] = g.gold
    diffs, ev = [], []
    for m in games:
        sides = snaps.get(m.match_id, {})
        opp = m.red_team_id if m.blue_team_id == team_id else m.blue_team_id
        if team_id in sides and opp in sides:
            d = sides[team_id] - sides[opp]
            diffs.append(d)
            ev.append(_ev("gold_diff_15", team_id, m.match_id, "gold_snapshot:900", f"diff={d}"))
    caveats = [] if diffs else ["no_gold_snapshots_at_900"]
    out.append(_result("gold_diff_15", "team", team_id, scope,
                       sum(diffs) if diffs else None, len(diffs) or None, ev, caveats,
                       (sum(diffs) / len(diffs)) if diffs else None, len(diffs)))

    # objective_share + first_objective_rate per objective type (patch-aware)
    obj_types = sorted({e.objective for e in ds.objectives})
    for obj in obj_types:
        elig = [m for m in games if obj in patch_objs.get(m.patch, set())]
        team_n, total_n, first_n, with_ev = 0, 0, 0, 0
        ev_share, ev_first = [], []
        for m in elig:
            evs = [e for e in objs_by_match.get(m.match_id, []) if e.objective == obj]
            if not evs:
                continue
            with_ev += 1
            mine = [e for e in evs if e.team_id == team_id]
            team_n += len(mine)
            total_n += len(evs)
            ev_share.append(_ev("objective_share", team_id, m.match_id, f"objective:{obj}",
                                f"{len(mine)}/{len(evs)}"))
            my_first = min((e.t_s for e in mine), default=None)
            opp_first = min((e.t_s for e in evs if e.team_id != team_id), default=None)
            if my_first is not None and (opp_first is None or my_first < opp_first):
                first_n += 1
            ev_first.append(_ev("first_objective_rate", team_id, m.match_id, f"objective:{obj}",
                                f"team_first_t={my_first},opp_first_t={opp_first}"))
        caveats = [] if total_n else ["no_events_for_objective"]
        out.append(_result("objective_share", "team", team_id, f"{scope}:{obj}",
                           team_n, total_n or None, ev_share, caveats,
                           (team_n / total_n) if total_n else None, with_ev))
        out.append(_result("first_objective_rate", "team", team_id, f"{scope}:{obj}",
                           first_n, with_ev or None, ev_first, caveats,
                           (first_n / with_ev) if with_ev else None, with_ev))

    # avg_duration_s
    durs = [(m.match_id, m.duration_s) for m in games if m.duration_s is not None]
    ev = [_ev("avg_duration_s", team_id, mid, "duration", f"{d}s") for mid, d in durs]
    caveats = [] if durs else ["no_durations"]
    out.append(_result("avg_duration_s", "team", team_id, scope,
                       sum(d for _, d in durs) if durs else None, len(durs) or None, ev, caveats,
                       (sum(d for _, d in durs) / len(durs)) if durs else None, len(durs)))

    # side_win_rate (blue / red)
    for side in (Side.BLUE, Side.RED):
        on_side = [m for m in games
                   if (m.blue_team_id == team_id) == (side == Side.BLUE) and m.winner_team_id is not None]
        s_wins = [m for m in on_side if m.winner_team_id == team_id]
        ev = [_ev("side_win_rate", team_id, m.match_id, f"side:{side.value}",
                  "win" if m.winner_team_id == team_id else "loss") for m in on_side]
        caveats = [] if on_side else ["no_games_on_side"]
        out.append(_result("side_win_rate", "team", team_id, f"{scope}:{side.value}",
                           len(s_wins), len(on_side) or None, ev, caveats,
                           (len(s_wins) / len(on_side)) if on_side else None, len(on_side)))
    return out


def compute_player_metrics(ds: Dataset, player_id: str, patch: Optional[str] = None) -> list[MetricResult]:
    scope = patch or "all"
    patch_of = {m.match_id: m.patch for m in ds.matches}
    dur_of = {m.match_id: m.duration_s for m in ds.matches}
    rows = [s for s in ds.stats if s.player_id == player_id
            and (patch is None or patch_of.get(s.match_id) == patch)]
    out: list[MetricResult] = []

    def evs_for(metric_id: str, sel, ref: str, note=lambda s: "") -> list[EvidenceReference]:
        return [_ev(metric_id, player_id, s.match_id, ref, note(s)) for s in sel]

    # kda
    kd = [s for s in rows if s.kills is not None and s.deaths is not None and s.assists is not None]
    ka = sum(s.kills + s.assists for s in kd)
    deaths = sum(s.deaths for s in kd)
    caveats = ["deaths_clamped"] if kd and deaths == 0 else []
    if not kd:
        caveats = ["no_valid_matches"]
    denom = max(deaths, 1) if kd else None
    out.append(_result("kda", "player", player_id, scope, ka if kd else None, denom,
                       evs_for("kda", kd, "statline", lambda s: f"{s.kills}/{s.deaths}/{s.assists}"),
                       caveats, (ka / max(deaths, 1)) if kd else None, len(kd)))

    # kill_participation
    team_kills: dict[str, Optional[int]] = {}
    by_match_team: dict[tuple[str, str], list] = {}
    for s in ds.stats:
        by_match_team.setdefault((s.match_id, s.team_id), []).append(s)
    for (mid, tid), sel in by_match_team.items():
        if any(s.kills is None for s in sel):
            team_kills[(mid, tid)] = None
        else:
            team_kills[(mid, tid)] = sum(s.kills for s in sel)
    kp_vals, kp_rows = [], []
    for s in kd:
        tk = team_kills.get((s.match_id, s.team_id))
        if tk:
            kp_vals.append((s.kills + s.assists) / tk)
            kp_rows.append(s)
    caveats = [] if kp_vals else ["no_valid_matches"]
    out.append(_result("kill_participation", "player", player_id, scope,
                       sum(kp_vals) if kp_vals else None, len(kp_vals) or None,
                       evs_for("kill_participation", kp_rows, "statline"),
                       caveats, (sum(kp_vals) / len(kp_vals)) if kp_vals else None, len(kp_vals)))

    # damage_per_gold
    dg = [s for s in rows if s.damage_to_champions is not None and s.gold is not None]
    dmg = sum(s.damage_to_champions for s in dg)
    gold = sum(s.gold for s in dg)
    caveats = [] if dg and gold else (["no_gold"] if dg else ["no_valid_matches"])
    out.append(_result("damage_per_gold", "player", player_id, scope,
                       dmg if dg else None, gold or None,
                       evs_for("damage_per_gold", dg, "statline"),
                       caveats, (dmg / gold) if gold else None, len(dg)))

    # vision_per_min
    vs = [s for s in rows if s.vision_score is not None and dur_of.get(s.match_id)]
    minutes = sum(dur_of[s.match_id] for s in vs) / 60.0
    vsum = sum(s.vision_score for s in vs)
    caveats = [] if vs else ["no_valid_matches"]
    out.append(_result("vision_per_min", "player", player_id, scope,
                       vsum if vs else None, round(minutes, 3) if vs else None,
                       evs_for("vision_per_min", vs, "statline"),
                       caveats, (vsum / minutes) if vs else None, len(vs)))
    return out


def compute_all(ds: Dataset) -> dict[str, list[MetricResult]]:
    """Every team and player metric over the whole dataset."""
    return {
        "teams": {t.team_id: compute_team_metrics(ds, t.team_id) for t in ds.teams},
        "players": {p.player_id: compute_player_metrics(ds, p.player_id) for p in ds.players},
    }
