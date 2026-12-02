"""Session-level draft recommendation, shared by the API and the in-browser (Pyodide) engine.
Fearless exclusion is enforced by DraftEngine, not by callers."""
from __future__ import annotations
from analytics.providers.base import Dataset
from analytics.schemas import DraftRecommendation
from analytics.draft import DraftEngine, recommend as _recommend


def recommend_for_session(ds: Dataset, session_id: str, series_id: str, fearless: bool, used: list[str],
                          action: str, k: int) -> list[DraftRecommendation]:
    series = next(s for s in ds.series if s.series_id == series_id)
    eng = DraftEngine(champions={c.champion_id: c for c in ds.champions}, series_id=series_id, session_id=session_id,
                      team_ids=(series.team_a_id, series.team_b_id), fearless=fearless)
    if fearless:
        eng._series_locked |= set(used)
    elif used:
        eng._picks |= set(used)
    if action == "ban":
        return [DraftRecommendation(session_id=session_id, champion_id=c, action="ban", score=0.0, evidence_ids=[],
                caveats=["Ban suggestions are not implemented; this is an availability list, not analysis."])
                for c in eng.available()[:k]]
    recs, _ = _recommend(eng, ds, series.team_a_id, None, k)
    return recs
