"""Tactical fingerprint computation.

Axes (each 0-1 unless noted):
- early_aggression: 0.5 * first_blood_rate + 0.5 * min-max-normalized gold_diff_15,
  falling back to team-level gold_diff_10 when no 15-minute data is available.
  If one component is missing the other carries the axis and a caveat says so.
- objective_control: mean of the team's patch-aware objective_share values.
- tempo: 1 - min-max-normalized avg_duration_s (shorter games, higher tempo).
- pick_style: raw share of each champion tag across the team's picks (not normalized).
- side_bias: side_win_rate:blue minus side_win_rate:red, range -1..1.

- side_bias: side_win_rate:blue minus side_win_rate:red, range -1..1.
- form: min-max-normalized win_rate across the teams in the dataset.
- first_move: mean of the team's patch-aware first_objective_rate values
  (how often the team is first to an objective), raw 0..1.
- conversion: mean win-conversion across objectives (from
  analytics.macro.tendencies): when the team secures an objective, how often
  it won that game, raw 0..1. Observed record, not a prediction.

Min-max normalization is across the teams present in the dataset; teams whose
metric value is None stay out of the normalization range and get axis None.
"""
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, ConfigDict
from analytics import ANALYTICS_VERSION
from analytics.metrics.compute import MetricResult, compute_team_metrics
from analytics.macro.tendencies import macro_tendencies
from analytics.providers.base import Dataset
from analytics.validation import fingerprint as dataset_fingerprint

FINGERPRINT_VERSION = "0.2.0"


class FingerprintAxis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    axis: str
    value: Optional[float] = None
    components: dict[str, Optional[float]] = {}   # the metric values combined into the axis
    evidence_ids: list[str] = []
    match_ids: list[str] = []
    caveats: list[str] = []


class TacticalFingerprint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    team_id: str
    scope: str = "all"
    axes: dict[str, FingerprintAxis] = {}
    pick_style: dict[str, float] = {}             # tag -> share of the team's picks
    pick_style_evidence_ids: list[str] = []
    summary: str = ""
    dataset_fingerprint: str = ""
    is_synthetic: bool = True
    fingerprint_version: str = FINGERPRINT_VERSION
    analytics_version: str = ANALYTICS_VERSION


def _index(results: list[MetricResult]) -> dict[str, MetricResult]:
    return {r.metric_id + "|" + r.scope: r for r in results}


def _minmax(values: dict[str, Optional[float]]) -> dict[str, Optional[float]]:
    present = [v for v in values.values() if v is not None]
    if not present:
        return {k: None for k in values}
    lo, hi = min(present), max(present)
    if hi == lo:
        return {k: (0.5 if v is not None else None) for k, v in values.items()}
    return {k: ((v - lo) / (hi - lo) if v is not None else None) for k, v in values.items()}


def _axis(axis: str, value: Optional[float], components: dict[str, Optional[float]],
          used: list[Optional[MetricResult]], caveats: list[str]) -> FingerprintAxis:
    ev, mids = [], []
    for r in used:
        if r is not None:
            ev.extend(r.evidence_ids)
            mids.extend(r.match_ids)
    return FingerprintAxis(axis=axis, value=value, components=components,
                           evidence_ids=ev, match_ids=sorted(set(mids)), caveats=caveats)


def build_fingerprints(ds: Dataset) -> dict[str, TacticalFingerprint]:
    team_ids = [t.team_id for t in ds.teams]
    metrics = {tid: _index(compute_team_metrics(ds, tid)) for tid in team_ids}
    champ_tags = {c.champion_id: c.tags for c in ds.champions}
    dfp = dataset_fingerprint(ds)
    syn = ds.source_type.value == "synthetic"

    use_gold_15 = any(metrics[tid]["gold_diff_15|all"].value is not None for tid in team_ids)
    gold_metric = "gold_diff_15" if use_gold_15 else "gold_diff_10"
    gold_component = f"{gold_metric}_norm"
    gold_norm = _minmax({tid: metrics[tid][f"{gold_metric}|all"].value for tid in team_ids})
    dur_norm = _minmax({tid: metrics[tid]["avg_duration_s|all"].value for tid in team_ids})
    win_norm = _minmax({tid: metrics[tid]["win_rate|all"].value for tid in team_ids})

    out: dict[str, TacticalFingerprint] = {}
    for tid in team_ids:
        m = metrics[tid]
        fb, gd = m["first_blood_rate|all"], m[f"{gold_metric}|all"]
        dur = m["avg_duration_s|all"]

        # early_aggression
        comps: dict[str, Optional[float]] = {"first_blood_rate": fb.value,
                                             gold_component: gold_norm[tid]}
        caveats = [c for c, v in (("no_first_blood_data", fb.value), ("no_gold_data", gold_norm[tid])) if v is None]
        if not use_gold_15 and gold_norm[tid] is not None:
            caveats.append("gold_diff_at_10")
        present = [v for v in comps.values() if v is not None]
        early = (sum(present) / len(present)) if present else None
        axes = {"early_aggression": _axis("early_aggression", early, comps, [fb, gd], caveats)}

        # objective_control
        shares = [r for k, r in m.items() if k.startswith("objective_share|") and r.value is not None]
        oc = (sum(r.value for r in shares) / len(shares)) if shares else None
        axes["objective_control"] = _axis(
            "objective_control", oc,
            {r.scope.split(":")[-1]: r.value for r in shares}, shares,
            [] if shares else ["no_objective_data"])

        # tempo
        tempo = (1.0 - dur_norm[tid]) if dur_norm[tid] is not None else None
        axes["tempo"] = _axis("tempo", tempo, {"avg_duration_s_norm": dur_norm[tid]}, [dur],
                              [] if dur_norm[tid] is not None else ["no_duration_data"])

        # side_bias
        blue, red = m["side_win_rate|all:blue"], m["side_win_rate|all:red"]
        bias = (blue.value - red.value) if (blue.value is not None and red.value is not None) else None
        axes["side_bias"] = _axis("side_bias", bias,
                                  {"blue_win_rate": blue.value, "red_win_rate": red.value},
                                  [blue, red], [] if bias is not None else ["incomplete_side_data"])

        # form: where the team's win rate sits inside this dataset
        wr = m["win_rate|all"]
        axes["form"] = _axis("form", win_norm[tid],
                             {"win_rate": wr.value, "win_rate_norm": win_norm[tid]}, [wr],
                             [] if win_norm[tid] is not None else ["no_completed_matches"])

        # first_move: mean patch-aware first-to-objective rate
        firsts = [r for k, r in m.items() if k.startswith("first_objective_rate|") and r.value is not None]
        fm = (sum(r.value for r in firsts) / len(firsts)) if firsts else None
        axes["first_move"] = _axis(
            "first_move", fm,
            {r.scope.split(":")[-1]: r.value for r in firsts}, firsts,
            [] if firsts else ["no_objective_data"])

        # conversion: mean observed win-conversion after securing an objective
        mt = macro_tendencies(ds, tid)
        convs = [t for t in mt.objective_tendencies if t.win_conversion is not None]
        cv = (sum(t.win_conversion for t in convs) / len(convs)) if convs else None
        axes["conversion"] = FingerprintAxis(
            axis="conversion", value=cv,
            components={t.objective: t.win_conversion for t in convs},
            evidence_ids=[e for t in convs for e in t.evidence_ids],
            match_ids=sorted({mm for t in convs for mm in t.match_ids}),
            caveats=[] if convs else ["no_conversion_data"])

        # pick_style (champion tag shares over the team's picks)
        picks = [e for e in ds.drafts if e.team_id == tid and e.action == "pick"]
        tag_counts: dict[str, int] = {}
        for e in picks:
            for tag in champ_tags.get(e.champion_id, []):
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        total = sum(tag_counts.values())
        pick_style = {t: c / total for t, c in sorted(tag_counts.items())} if total else {}
        pick_ev = sorted({_ev_id(tid, e.match_id) for e in picks})

        axes_list = [(a.axis, a.value) for a in axes.values() if a.value is not None]
        strongest = max(axes_list, key=lambda kv: abs(kv[1]))[0] if axes_list else "unknown"
        top_tags = ", ".join(list(pick_style)[:2]) if pick_style else "no tag data"
        out[tid] = TacticalFingerprint(
            team_id=tid, axes=axes, pick_style=pick_style, pick_style_evidence_ids=pick_ev,
            summary=f"Strongest axis: {strongest}. Pick style leans: {top_tags}.",
            dataset_fingerprint=dfp, is_synthetic=syn)
    return out


def _ev_id(team_id: str, match_id: str) -> str:
    return f"pick_style:{team_id}:{match_id}:draft"


def build_fingerprint(ds: Dataset, team_id: str) -> TacticalFingerprint:
    fps = build_fingerprints(ds)
    if team_id not in fps:
        raise KeyError(f"unknown team {team_id}")
    return fps[team_id]
