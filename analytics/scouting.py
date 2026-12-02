"""Scouting report: combines tactical fingerprint and macro tendencies.
Findings are plain strings (schema contract); each is traceable via evidence_ids.
Heuristic indices are described as such, never as probabilities."""
from __future__ import annotations
from analytics.schemas import ScoutingReport
from analytics.providers.base import Dataset
from analytics.validation import fingerprint as dataset_fingerprint
from analytics import ANALYTICS_VERSION
from analytics.fingerprint.fingerprint import build_fingerprint
from analytics.macro.tendencies import macro_tendencies


def _pct(v) -> str:
    """Rates in finding text read as percents with one decimal, never raw floats."""
    return "n/a" if v is None else f"{v * 100:.1f}%"


def build_report(ds: Dataset, team_id: str) -> ScoutingReport:
    fp = build_fingerprint(ds, team_id)
    mt = macro_tendencies(ds, team_id)
    findings: list[str] = []
    ev: list[str] = []
    src = "SYNTHETIC data" if ds.source_type.value == "synthetic" else ds.source_type.value
    for name, ax in fp.axes.items():
        if ax.value is None:
            findings.append(f"{name}: not computable from this dataset ({'; '.join(ax.caveats) or 'missing inputs'}).")
        else:
            findings.append(f"{name}: heuristic index {ax.value:.2f} over {len(ax.match_ids)} games ({src}). Not a probability.")
        ev += ax.evidence_ids
    if mt.objective_priority:
        findings.append("Objective priority by first-take rate: " + ", ".join(mt.objective_priority) + ".")
    findings.append(f"Preferred side: {mt.preferred_side} (blue {_pct(mt.blue_win_rate)}, red {_pct(mt.red_win_rate)}).")
    ev += mt.evidence_ids
    for t in mt.objective_tendencies:
        ev += t.evidence_ids
    return ScoutingReport(report_id=f"scout-{team_id}-{dataset_fingerprint(ds)[:8]}", target_team_id=team_id,
                          dataset_fingerprint=dataset_fingerprint(ds), analytics_version=ANALYTICS_VERSION,
                          findings=findings, evidence_ids=sorted(set(ev)))
