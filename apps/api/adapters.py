"""Adapters to stream 2 (scouting) and stream 3 (draft) analytics.
Real modules are used if they exist; otherwise clearly labelled mocks (is_mock=True).
Expected real interfaces (assumption, to confirm with integrator):
  analytics.scouting.build_report(ds, team_id) -> ScoutingReport
  analytics.draft.recommend(ds, session, action, k) -> list[DraftRecommendation]
"""
from __future__ import annotations
import importlib
from analytics.schemas import ScoutingReport, DraftRecommendation, DraftSession
from analytics.validation import fingerprint
from analytics import ANALYTICS_VERSION


def _try(name):
    try:
        return importlib.import_module(name)
    except ImportError:
        return None


def scouting_is_mock() -> bool:
    m = _try("analytics.scouting")
    return not (m and hasattr(m, "build_report"))


def draft_is_mock() -> bool:
    m = _try("analytics.service")
    return m is None


def build_report(ds, team_id: str) -> ScoutingReport:
    m = _try("analytics.scouting")
    if m and hasattr(m, "build_report"):
        return m.build_report(ds, team_id)
    ev = [f"mock-ev-{mt.match_id}" for mt in ds.matches if team_id in (mt.blue_team_id, mt.red_team_id)][:5]
    return ScoutingReport(report_id=f"mock-{team_id}", target_team_id=team_id,
                          dataset_fingerprint=fingerprint(ds), analytics_version=ANALYTICS_VERSION,
                          findings=["MOCK: scouting module not yet integrated"], evidence_ids=ev)


def recommend(ds, session: DraftSession, action: str, k: int) -> list[DraftRecommendation]:
    """Real engine path (analytics.service). Fearless exclusion is enforced by DraftEngine."""
    m = _try("analytics.service")
    if not m:
        return _mock_recommend(ds, session, action, k)
    return m.recommend_for_session(ds, session.session_id, session.series_id, session.fearless,
                                   list(session.used_champions), action, k)


def prep(ds, session: DraftSession, k: int = 5, role: str | None = None) -> dict:
    """Opponent preparation for the session's series: the prep index plus the champion score as tie-break."""
    m = _try("analytics.service")
    if not m or not hasattr(m, "prep_for_session"):
        return {"signals": [], "tie_break": {}, "evidence": {}, "opponent": {"games": 0, "wins": 0, "win_rate": None, "state": "unavailable"},
                "pick_counts": {}, "ban_counts": {},
                "caveats": ["MOCK: the prep module is not available in this build, so there is nothing to show."]}
    return m.prep_for_session(ds, session.session_id, session.series_id, session.fearless,
                              list(session.used_champions or []), role=role, k=k)


def _mock_recommend(ds, session, action, k):
    used = set(session.used_champions)
    out = []
    for c in sorted(ds.champions, key=lambda c: c.champion_id):
        if session.fearless and c.champion_id in used:
            continue
        out.append(DraftRecommendation(
            session_id=session.session_id, champion_id=c.champion_id, action=action,
            score=round(1.0 / (1 + len(out)), 3), evidence_ids=[],
            caveats=["MOCK recommendation: draft module not available; not real analysis"]))
        if len(out) >= k:
            break
    return out
