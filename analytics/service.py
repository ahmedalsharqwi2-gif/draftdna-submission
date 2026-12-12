"""Session-level draft recommendation, shared by the API and the in-browser (Pyodide) engine.
Fearless exclusion is enforced by DraftEngine, not by callers.

Every score here is computed from a dataset window that ends where the decision is: by default the
games dated strictly before the series' own first game. Nothing from the series itself or from later
games reaches the score. `as_of=None` asks for the whole imported dataset explicitly, and the returned
caveats say so, because that view is not a pre-match view."""
from __future__ import annotations
from collections import Counter, defaultdict
from analytics.providers.base import Dataset
from analytics.window import (
    AS_OF_AUTO,
    dataset_as_of,
    history_window_note,
    resolve_as_of,
    series_first_game_date,
)
from analytics.schemas import DraftRecommendation
from analytics.draft import DraftEngine, recommend as _recommend
from analytics.draft.opponent_prep import (
    build_opponent_profile,
    opponent_state,
    prep_signals,
)


def ban_frequency(ds: Dataset) -> tuple[Counter, dict[str, list[str]], int]:
    """How often each champion was banned, counted from the recorded bans in this dataset.

    Returns (bans per champion, up to five match ids per champion, number of games).
    This is a count of what teams actually banned, not a model of what they should ban.
    """
    games = {m.match_id for m in ds.matches}
    counts: Counter = Counter()
    evidence: dict[str, list[str]] = defaultdict(list)
    for d in ds.drafts:
        if d.action != "ban":
            continue
        counts[d.champion_id] += 1
        if len(evidence[d.champion_id]) < 5:
            evidence[d.champion_id].append(d.match_id)
    return counts, evidence, len(games)


def recommend_for_session(ds: Dataset, session_id: str, series_id: str, fearless: bool, used: list[str],
                          action: str, k: int, as_of: str | None = AS_OF_AUTO) -> list[DraftRecommendation]:
    series = next(s for s in ds.series if s.series_id == series_id)
    resolved = resolve_as_of(ds, series_id, as_of)
    window = dataset_as_of(ds, resolved)
    note = history_window_note(resolved, len(window.matches))
    eng = DraftEngine(champions={c.champion_id: c for c in ds.champions}, series_id=series_id, session_id=session_id,
                      team_ids=(series.team_a_id, series.team_b_id), fearless=fearless)
    if fearless:
        eng._series_locked |= set(used)
    elif used:
        eng._picks |= set(used)
    if action == "ban":
        counts, evidence, games = ban_frequency(window)
        if not games:
            return []
        ranked = sorted((c for c in eng.available() if counts.get(c)), key=lambda c: (-counts[c], c))[:k]
        return [DraftRecommendation(
            session_id=session_id, champion_id=c, action="ban",
            score=round(100.0 * counts[c] / games, 1), evidence_ids=evidence[c],
            caveats=[f"Ban frequency, not a forecast: banned in {counts[c]} of {games} recorded games "
                     f"({100.0 * counts[c] / games:.1f}%). The score is that percentage, ranked over "
                     f"champions still legal in this session.", note])
            for c in ranked]
    recs, _ = _recommend(eng, window, series.team_a_id, None, k, opponent_team_id=series.team_b_id)
    for r in recs:
        r.caveats.append(note)
    return recs


def check_pick(ds: Dataset, session_id: str, series_id: str, fearless: bool, used: list[str], champion_id: str,
               alternatives: int = 3, as_of: str | None = AS_OF_AUTO) -> dict:
    """Would picking this champion be legal now? Uses the engine's own availability rule and reason code.
    A blocked champion returns the reason plus the engine's top legal alternatives (heuristic, not probabilities)."""
    series = next(s for s in ds.series if s.series_id == series_id)
    resolved = resolve_as_of(ds, series_id, as_of)
    window = dataset_as_of(ds, resolved)
    note = history_window_note(resolved, len(window.matches))
    eng = DraftEngine(champions={c.champion_id: c for c in ds.champions}, series_id=series_id, session_id=session_id,
                      team_ids=(series.team_a_id, series.team_b_id), fearless=fearless)
    if fearless:
        eng._series_locked |= set(used)
    elif used:
        eng._picks |= set(used)
    reason = eng.unavailable_reason(champion_id)
    out = {"champion_id": champion_id, "allowed": reason is None, "reason": reason, "alternatives": [],
           "rule": "DraftDNA's simplified Fearless model: a champion used earlier in the series is locked for both teams.",
           "caveats": ["Alternatives are ranked by a heuristic score, not a win probability.", note]}
    if reason is not None:
        recs, _ = _recommend(eng, window, series.team_a_id, None, alternatives, opponent_team_id=series.team_b_id)
        out["alternatives"] = [{"champion_id": r.champion_id, "score": r.score, "evidence_ids": list(r.evidence_ids)} for r in recs]
    return out


def prep_for_session(ds: Dataset, session_id: str, series_id: str, fearless: bool, used: list[str],
                     role=None, k: int = 5, as_of: str | None = AS_OF_AUTO) -> dict:
    """Opponent preparation as the headline of the Draft Lab, with the champion score as tie-break.

    The prep signals come from the opponent's own recorded behaviour (their record when a champion
    was picked against them, how often they pick or ban it, how their own picks have gone). The
    shipped champion score is returned alongside, not instead, and is used only to break ties.
    Every rate travels with its denominator; nothing here is a win probability.
    """
    series = next(s for s in ds.series if s.series_id == series_id)
    resolved = resolve_as_of(ds, series_id, as_of)
    window = dataset_as_of(ds, resolved)
    note = history_window_note(resolved, len(window.matches))
    eng = DraftEngine(champions={c.champion_id: c for c in ds.champions}, series_id=series_id, session_id=session_id,
                      team_ids=(series.team_a_id, series.team_b_id), fearless=fearless)
    if fearless:
        eng._series_locked |= set(used)
    elif used:
        eng._picks |= set(used)
    opponent_id = series.team_b_id
    profile = build_opponent_profile(window, opponent_id)
    state = opponent_state(window, opponent_id)
    signals, refs = prep_signals(window, eng, opponent_id, role=role, top_n=k)
    recs, _ = _recommend(eng, window, series.team_a_id, role, len(ds.champions), opponent_team_id=opponent_id)
    tie_break = {r.champion_id: r.score for r in recs}

    def top(counts: dict) -> dict:
        return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:10])

    caveats = [
        "The prep index is a preparation priority built from the opponent's recorded draft behaviour, "
        "not a win probability and not a model output.",
        "The champion score (role fit, recorded results, tag synergy, the opponent's record against the "
        "champion) is shown as a tie-break only.",
        "Every rate here is printed with the number of recorded games behind it.",
        note,
    ]
    if state == "no_recorded_games":
        caveats.append("This opponent has no recorded games in the dataset, so there is nothing to prepare from.")
    return {
        "session_id": session_id,
        "series_id": series_id,
        "opponent_team_id": opponent_id,
        "opponent_name": profile.name,
        "opponent": {"games": profile.games, "wins": profile.wins,
                     "win_rate": profile.win_rate(), "state": state},
        "pick_counts": top(profile.pick_counts),
        "ban_counts": top(profile.ban_counts),
        "signals": [
            {
                "champion_id": sig.champion_id,
                "score": round(sig.score, 2),
                "components": {ck: round(cv, 2) for ck, cv in sig.components.items()},
                "notes": list(sig.notes),
                "evidence_ids": [eid for eid in refs
                                 if eid.startswith(f"ev-prep-{session_id}-{sig.champion_id}-")],
                "tie_break_score": tie_break.get(sig.champion_id),
            }
            for sig in signals
        ],
        "tie_break": {sig.champion_id: tie_break.get(sig.champion_id) for sig in signals},
        "evidence": {eid: (ref.model_dump() if hasattr(ref, "model_dump") else dict(ref))
                     for eid, ref in refs.items()},
        "caveats": caveats,
    }
