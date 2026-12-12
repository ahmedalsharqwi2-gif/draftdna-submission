"""Counterfactual draft analysis (brief section 18).

For champions that cannot be picked right now (banned, already picked,
Fearless-locked), answers the coach's question "what are we missing?":

- the score the champion WOULD have if it were available (same heuristic
  as the recommender, flagged hypothetical);
- the gap to the best actually-available champion;
- the nearest available substitute (same requested role, most tag overlap,
  tie-broken by heuristic score).

Counterfactual scores are hypothetical heuristics, never probabilities,
and never a claim that an unavailable champion can be picked.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from analytics.draft.engine import (
    ALREADY_PICKED,
    FEARLESS_LOCKED,
    PICKED_BANNED,
    DraftEngine,
)
from analytics.draft.recommender import (
    NOT_A_PROBABILITY_CAVEAT,
    _score_components,
    champion_histories,
    recommend,
)
from analytics.providers.base import Dataset
from analytics.window import dataset_as_of
from analytics.schemas import Role

REASON_LABELS = {
    PICKED_BANNED: "banned this game",
    ALREADY_PICKED: "already picked this game",
    FEARLESS_LOCKED: "locked by Fearless rules (picked in an earlier game of this series)",
}

HYPOTHETICAL_CAVEAT = (
    "Hypothetical: this champion cannot be picked in the current draft state."
)


@dataclass
class Counterfactual:
    champion_id: str
    unavailable_reason: str          # stable code from the engine
    reason_label: str                # human-readable explanation
    hypothetical_score: float        # heuristic points if it were available
    best_available_id: Optional[str]
    best_available_score: Optional[float]
    score_gap: Optional[float]       # hypothetical minus best available
    substitute_id: Optional[str]     # nearest available champion
    substitute_score: Optional[float]
    caveats: list[str] = field(default_factory=list)


def _nearest_substitute(
    champ_id: str,
    engine: DraftEngine,
    available_scores: dict[str, float],
    role: Optional[Role],
) -> Optional[str]:
    c = engine.champions[champ_id]
    best, best_key = None, None
    for other_id, score in available_scores.items():
        o = engine.champions[other_id]
        if role is not None and role not in o.roles:
            continue
        overlap = len(set(c.tags) & set(o.tags))
        key = (overlap, score, other_id)
        if best_key is None or key > best_key:
            best, best_key = other_id, key
    return best


def counterfactuals(
    engine: DraftEngine,
    ds: Dataset,
    team_id: str,
    role: Optional[Role] = None,
    top_n: int = 3,
    as_of: Optional[str] = None,
) -> list[Counterfactual]:
    """Rank the most valuable unavailable champions for ``team_id``.

    ``as_of`` cuts the records to games dated strictly before that date, so a counterfactual asked at a
    draft cannot be scored with games played later.
    """
    engine._check_team(team_id)
    ds = dataset_as_of(ds, as_of)
    hist = champion_histories(ds)

    ally_picks = [
        e.champion_id for e in engine.events if e.action == "pick" and e.team_id == team_id
    ]
    ally_tags = {
        t for cid in ally_picks if cid in engine.champions for t in engine.champions[cid].tags
    }

    # Best available baseline from the real recommender.
    recs, _ = recommend(engine, ds, team_id, role=role, top_n=len(engine.champions))
    available_scores = {r.champion_id: r.score for r in recs}
    best_avail = recs[0] if recs else None

    out: list[Counterfactual] = []
    for cid in sorted(engine.champions):
        reason = engine.unavailable_reason(cid)
        if reason is None:
            continue
        if role is not None and role not in engine.champions[cid].roles:
            continue
        hypo, _, _ = _score_components(cid, engine, hist, role, ally_tags)
        hypo = round(hypo, 2)
        sub = _nearest_substitute(cid, engine, available_scores, role)
        out.append(
            Counterfactual(
                champion_id=cid,
                unavailable_reason=reason,
                reason_label=REASON_LABELS.get(reason, reason),
                hypothetical_score=hypo,
                best_available_id=best_avail.champion_id if best_avail else None,
                best_available_score=best_avail.score if best_avail else None,
                score_gap=round(hypo - best_avail.score, 2) if best_avail else None,
                substitute_id=sub,
                substitute_score=available_scores.get(sub) if sub else None,
                caveats=[NOT_A_PROBABILITY_CAVEAT, HYPOTHETICAL_CAVEAT],
            )
        )
    out.sort(key=lambda c: (-c.hypothetical_score, c.champion_id))
    return out[:top_n]
