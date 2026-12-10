"""Heuristic draft recommender (brief section 17).

Scores are heuristic points on a 0-100 scale built from transparent,
checkable components. They are NOT win probabilities and must never be
presented as such: every recommendation carries
``is_heuristic_not_probability=True`` plus explicit caveats, and every
score links EvidenceReference ids so a coach can see where a signal came
from. Champions that are banned, picked or Fearless-locked are never
recommended.

Score spread and ties: the form component shrinks a champion's recorded
win share toward neutral by FORM_SHRINK_GAMES pseudo-games, so champions
with the same raw win share but different sample sizes get different
scores (a 1/1 record scores below a 4/4 record). Champions that still tie
on the rounded score are ordered deterministically: more recorded games
first, then champion id. Equal displayed scores remain possible; the
ordering, never the score, carries the tie-break.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from analytics.draft.engine import DraftEngine
from analytics.providers.base import Dataset
from analytics.schemas import DraftRecommendation, EvidenceReference, Role

# Score components (heuristic points, summing to 100 at most).
ROLE_FIT_POINTS = 30.0       # champion can play the requested slot
FORM_POINTS = 30.0           # recorded results on the champion (win share)
SYNERGY_POINTS = 20.0        # tag overlap with allies already picked
COUNTER_POINTS = 20.0        # how the opponent has fared against this champion
SMALL_SAMPLE_N = 5           # below this many games the form signal is weak
FORM_SHRINK_GAMES = 2        # pseudo-games shrinking win share toward neutral

NOT_A_PROBABILITY_CAVEAT = (
    "Heuristic score on a 0-100 scale; not a win probability and not a "
    "model output. Components: role fit, recorded results of this champion across ALL teams in the dataset (win share shrunk "
    "toward neutral when few games are recorded; ties broken by games played, "
    "then champion id), tag synergy, and the opponent's own record against this "
    "champion (their win share in games where it was picked against them, "
    "shrunk toward neutral the same way)."
)
SYNTHETIC_CAVEAT = "Signals come from SYNTHETIC fictional data, not real matches."


@dataclass
class ChampionHistory:
    games: int = 0
    wins: int = 0
    match_ids: list[str] = field(default_factory=list)


@dataclass
class OpponentRecord:
    """How one opponent fared in recorded games where this champion was on the other side."""
    games: int = 0
    wins: int = 0
    match_ids: list[str] = field(default_factory=list)


def opponent_records(ds: Dataset, opponent_team_id: Optional[str]) -> dict[str, OpponentRecord]:
    """Per-champion record of ``opponent_team_id`` against that champion.

    Counted only from games the opponent actually played: the champion must have
    been picked by the other team in that game and the game must have a recorded
    winner. Games without a winner contribute nothing rather than being assumed.
    """
    if not opponent_team_id:
        return {}
    winner = {m.match_id: m.winner_team_id for m in ds.matches}
    picks: dict[str, dict[str, list[str]]] = {}
    for d in ds.drafts:
        if d.action != "pick":
            continue
        picks.setdefault(d.match_id, {}).setdefault(d.team_id, []).append(d.champion_id)
    out: dict[str, OpponentRecord] = {}
    for mid, by_team in picks.items():
        if opponent_team_id not in by_team:
            continue
        won = winner.get(mid)
        if won is None:
            continue
        beat_them = won == opponent_team_id
        for team_id, champs in by_team.items():
            if team_id == opponent_team_id:
                continue
            for cid in champs:
                rec = out.setdefault(cid, OpponentRecord())
                rec.games += 1
                if beat_them:
                    rec.wins += 1
                if len(rec.match_ids) < 3:
                    rec.match_ids.append(mid)
    return out


def champion_histories(ds: Dataset) -> dict[str, ChampionHistory]:
    """Per-champion recorded results from PlayerMatchStats + Match winners."""
    winner = {m.match_id: m.winner_team_id for m in ds.matches}
    hist: dict[str, ChampionHistory] = {}
    for s in ds.stats:
        h = hist.setdefault(s.champion_id, ChampionHistory())
        h.games += 1
        if s.match_id not in h.match_ids:
            h.match_ids.append(s.match_id)
        w = winner.get(s.match_id)
        if w is not None and w == s.team_id:
            h.wins += 1
    return hist


def _games_phrase(n: int) -> str:
    """1 recorded game / 2 recorded games - the count is a denominator, so read it plainly."""
    return f"{n} recorded game" if n == 1 else f"{n} recorded games"


def _score_components(
    champ_id: str,
    engine: DraftEngine,
    hist: dict[str, ChampionHistory],
    role: Optional[Role],
    ally_tags: set[str],
    opp: Optional[OpponentRecord] = None,
    opp_label: str = "the opponent",
    has_opponent: bool = False,
) -> tuple[float, list[str], list[str]]:
    """Return (score, caveats, evidence_match_ids) for one champion."""
    c = engine.champions[champ_id]
    caveats: list[str] = []
    h = hist.get(champ_id)

    role_pts = 0.0
    if role is None:
        role_pts = ROLE_FIT_POINTS
    elif role in c.roles:
        role_pts = ROLE_FIT_POINTS

    form_pts = FORM_POINTS / 2.0  # neutral when nothing is recorded
    if h is not None and h.games > 0:
        # shrink toward neutral so identical win shares with different sample
        # sizes spread out instead of piling onto the same score
        form_pts = FORM_POINTS * (h.wins + FORM_SHRINK_GAMES * 0.5) / (h.games + FORM_SHRINK_GAMES)
        if h.games < SMALL_SAMPLE_N:
            caveats.append(f"Only {_games_phrase(h.games)} on this champion; form signal is weak.")
    else:
        caveats.append("No recorded games on this champion; form component is neutral.")

    syn_pts = 0.0
    if c.tags:
        overlap = len(set(c.tags) & ally_tags)
        syn_pts = SYNERGY_POINTS * (overlap / len(c.tags)) if ally_tags else SYNERGY_POINTS / 2.0
    else:
        caveats.append("Champion has no tags; synergy component is zero.")

    # Counter-pick: how this opponent has fared when the champion was picked
    # against them. Shrunk toward neutral the same way form is, so one lucky
    # game cannot read as a counter.
    counter_pts = COUNTER_POINTS / 2.0
    opp_ids: list[str] = []
    if not has_opponent:
        caveats.append("Counter: no opponent in this session, so this component is neutral.")
    elif opp is None or opp.games == 0:
        caveats.append(
            f"Counter: no recorded game of {opp_label} against this champion, so this component is neutral "
            f"(nothing to read, not a zero)."
        )
    else:
        share = (opp.wins + FORM_SHRINK_GAMES * 0.5) / (opp.games + FORM_SHRINK_GAMES)
        counter_pts = COUNTER_POINTS * (1.0 - share)
        caveats.append(
            f"Counter: {opp_label} are {opp.wins}-{opp.games - opp.wins} in {_games_phrase(opp.games)} "
            f"where this champion was picked against them."
        )
        if opp.games < SMALL_SAMPLE_N:
            caveats.append(
                f"Counter: only {_games_phrase(opp.games)} for {opp_label} against this champion; "
                f"the signal is weak."
            )
        opp_ids = list(opp.match_ids)

    return role_pts + form_pts + syn_pts + counter_pts, caveats, ((h.match_ids if h else []) + opp_ids)


def recommend(
    engine: DraftEngine,
    ds: Dataset,
    team_id: str,
    role: Optional[Role] = None,
    top_n: int = 5,
    opponent_team_id: Optional[str] = None,
) -> tuple[list[DraftRecommendation], dict[str, EvidenceReference]]:
    """Score every currently-pickable champion for ``team_id``.

    When ``opponent_team_id`` is given, one component of the score is the
    opponent's own recorded record against that champion, so two opponents can
    produce different lists. Returns (recommendations, evidence).
    Recommendations are sorted by score, deterministic for identical inputs, and
    only ever contain champions the engine reports as available.
    """
    engine._check_team(team_id)
    hist = champion_histories(ds)
    opp_stats = opponent_records(ds, opponent_team_id)
    opp_label = "the opponent"
    if opponent_team_id:
        names = {t.team_id: t.name for t in ds.teams}
        opp_label = names.get(opponent_team_id, opponent_team_id)

    ally_picks = [
        e.champion_id
        for e in engine.events
        if e.action == "pick" and e.team_id == team_id
    ]
    ally_tags = {
        t for cid in ally_picks if cid in engine.champions for t in engine.champions[cid].tags
    }

    recs: list[DraftRecommendation] = []
    evidence: dict[str, EvidenceReference] = {}
    for cid in engine.available(role.value if role else None):
        score, caveats, match_ids = _score_components(
            cid, engine, hist, role, ally_tags,
            opp=opp_stats.get(cid), opp_label=opp_label, has_opponent=bool(opponent_team_id),
        )
        ev_ids: list[str] = []
        for i, mid in enumerate(match_ids[:3]):
            ev_id = f"ev-rec-{engine.session_id}-{cid}-{i}"
            evidence[ev_id] = EvidenceReference(
                evidence_id=ev_id,
                kind="match",
                match_id=mid,
                ref="player_match_stats",
                note=f"{cid} appeared in this recorded game",
            )
            ev_ids.append(ev_id)
        all_caveats = [NOT_A_PROBABILITY_CAVEAT] + caveats
        if ds.source_type.value == "synthetic":
            all_caveats.append(SYNTHETIC_CAVEAT)
        recs.append(
            DraftRecommendation(
                session_id=engine.session_id,
                champion_id=cid,
                action="pick",
                score=round(score, 2),
                is_heuristic_not_probability=True,
                evidence_ids=ev_ids,
                caveats=all_caveats,
            )
        )
    recs.sort(key=lambda r: (-r.score,
                             -(hist[r.champion_id].games if r.champion_id in hist else 0),
                             r.champion_id))
    return recs[:top_n], evidence
