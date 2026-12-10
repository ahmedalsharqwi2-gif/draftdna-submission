"""Opponent-aware counter-pick component.

The draft review asked for a counter-pick signal built from the opponent's own
recorded history, labelled like the ban list: heuristic, with counts and
evidence, and an explicit "nothing to read here" where the opponent's sample is
too thin. These tests pin the counting rule, the scoring rule and the honesty
rule (no silent guessing, no invented numbers).
"""
from __future__ import annotations

import pytest

from analytics.draft import DraftEngine
from analytics.draft.recommender import (
    COUNTER_POINTS,
    FORM_POINTS,
    ROLE_FIT_POINTS,
    SYNERGY_POINTS,
    OpponentRecord,
    _score_components,
    champion_histories,
    opponent_records,
    recommend,
)
from analytics.providers.base import Dataset
from analytics.providers.synthetic import SyntheticProvider
from analytics.schemas import (
    Champion,
    DataSourceType,
    DraftEvent,
    Match,
    Role,
    Series,
    Team,
)


def _champ(cid: str, tags: list[str] | None = None) -> Champion:
    return Champion(champion_id=cid, name=cid, roles=[Role.MID], tags=tags or [])


def _tiny_dataset(matches: list[Match], drafts: list[DraftEvent], champs: list[Champion]) -> Dataset:
    teams = [Team(team_id=t, name=t) for t in ("A", "B", "C")]
    series = [Series(series_id="S", tournament_id="T", team_a_id="A", team_b_id="B", best_of=3, fearless=False)]
    return Dataset(
        source_type=DataSourceType.SYNTHETIC,
        teams=teams,
        champions=champs,
        series=series,
        matches=matches,
        drafts=drafts,
    )


def _match(mid: str, winner: str | None) -> Match:
    return Match(
        match_id=mid,
        series_id="S",
        game_number=1,
        patch="1.0",
        played_at="2026-01-01",
        blue_team_id="A",
        red_team_id="B",
        winner_team_id=winner,
        source_type=DataSourceType.SYNTHETIC,
    )


def _pick(mid: str, team: str, champ: str, order: int = 1) -> DraftEvent:
    return DraftEvent(match_id=mid, order=order, team_id=team, action="pick", champion_id=champ)


# ---------------------------------------------------------------- counting rule

def test_opponent_record_counts_only_games_where_the_champion_was_picked_against_them():
    ds = _tiny_dataset(
        matches=[_match("m1", "B"), _match("m2", "A"), _match("m3", None)],
        drafts=[
            _pick("m1", "A", "C1"), _pick("m1", "B", "C2", 2),
            _pick("m2", "A", "C1"), _pick("m2", "B", "C3", 2),
            _pick("m3", "A", "C1"), _pick("m3", "B", "C3", 2),
        ],
        champs=[_champ("C1"), _champ("C2"), _champ("C3")],
    )
    recs = opponent_records(ds, "B")
    # Two decided games where C1 was on the enemy side: B won one, lost one.
    assert recs["C1"].games == 2
    assert recs["C1"].wins == 1
    # m3 has no recorded winner: it must not be counted either way.
    assert "m3" not in recs["C1"].match_ids
    # Champions B picked themselves are not "against them".
    assert "C2" not in recs


def test_opponent_records_empty_without_an_opponent():
    ds = _tiny_dataset(
        matches=[_match("m1", "B")],
        drafts=[_pick("m1", "A", "C1"), _pick("m1", "B", "C2", 2)],
        champs=[_champ("C1"), _champ("C2")],
    )
    assert opponent_records(ds, None) == {}
    assert opponent_records(ds, "TEAM-NOT-IN-DATA") == {}


# ---------------------------------------------------------------- scoring rule

def _score(opp: OpponentRecord | None, has_opponent: bool) -> float:
    engine = DraftEngine(
        champions={"C1": _champ("C1")}, series_id="S", session_id="t",
        team_ids=("A", "B"), fearless=False,
    )
    hist = {"C1": type("H", (), {"games": 10, "wins": 5, "match_ids": ["m1"]})()}
    score, _caveats, _ids = _score_components(
        "C1", engine, hist, None, set(),
        opp=opp, opp_label="Opponent FC", has_opponent=has_opponent,
    )
    return score


def test_counter_component_rewards_champions_the_opponent_loses_to():
    never_faced = _score(None, True)
    lost_every = _score(OpponentRecord(games=5, wins=0, match_ids=["a"]), True)
    split = _score(OpponentRecord(games=10, wins=5, match_ids=["a"]), True)
    won_every = _score(OpponentRecord(games=5, wins=5, match_ids=["a"]), True)
    assert lost_every > split > won_every
    # A champion the opponent has never faced scores exactly the neutral midpoint.
    assert split == pytest.approx(never_faced)
    # Bounded by the component's own budget.
    assert lost_every - won_every <= COUNTER_POINTS
    assert never_faced - won_every <= COUNTER_POINTS


def test_weights_still_sum_to_a_hundred():
    assert ROLE_FIT_POINTS + FORM_POINTS + SYNERGY_POINTS + COUNTER_POINTS == 100.0


# ---------------------------------------------------------------- honesty rule

def test_rows_state_the_opponent_sample_or_say_they_have_nothing():
    ds = SyntheticProvider().load()
    series = next(s for s in ds.series if s.team_a_id == "TM5" and s.team_b_id == "TM2")
    engine = DraftEngine(
        champions={c.champion_id: c for c in ds.champions}, series_id=series.series_id,
        session_id="t", team_ids=(series.team_a_id, series.team_b_id), fearless=False,
    )
    recs, _ = recommend(engine, ds, "TM5", None, 10, opponent_team_id="TM2")
    assert recs
    for r in recs:
        counter_lines = [c for c in r.caveats if c.startswith("Counter:")]
        assert counter_lines, f"{r.champion_id} carries no counter-pick statement"
        joined = " ".join(counter_lines)
        # Either a count with its denominator, or an explicit "nothing recorded".
        assert ("recorded game(s)" in joined) or ("no recorded game of" in joined)


def test_no_opponent_is_labelled_neutral_and_scores_the_same_as_an_unknown_opponent():
    ds = SyntheticProvider().load()
    series = next(s for s in ds.series if s.team_a_id == "TM5" and s.team_b_id == "TM2")

    def run(opp: str | None):
        engine = DraftEngine(
            champions={c.champion_id: c for c in ds.champions}, series_id=series.series_id,
            session_id="t", team_ids=(series.team_a_id, series.team_b_id), fearless=False,
        )
        return recommend(engine, ds, "TM5", None, 5, opponent_team_id=opp)[0]

    none_recs = run(None)
    unknown_recs = run("TEAM-NOT-IN-DATA")
    assert [r.champion_id for r in none_recs] == [r.champion_id for r in unknown_recs]
    assert [r.score for r in none_recs] == [r.score for r in unknown_recs]
    assert any("no opponent in this session" in c for c in none_recs[0].caveats)


def test_two_opponents_give_two_different_lists():
    ds = SyntheticProvider().load()
    opponents = sorted({s.team_b_id for s in ds.series if s.team_a_id == "TM5"})
    assert len(opponents) >= 2

    def top(opp: str) -> list[tuple[str, float]]:
        series = next(s for s in ds.series if s.team_a_id == "TM5" and s.team_b_id == opp)
        engine = DraftEngine(
            champions={c.champion_id: c for c in ds.champions}, series_id=series.series_id,
            session_id="t", team_ids=(series.team_a_id, series.team_b_id), fearless=False,
        )
        return [(r.champion_id, r.score) for r in recommend(engine, ds, "TM5", None, 5, opponent_team_id=opp)[0]]

    lists = [top(o) for o in opponents[:3]]
    assert any(lists[0] != other for other in lists[1:]), f"opponent-blind output: {lists}"


def test_counter_evidence_ids_point_at_real_recorded_matches():
    ds = SyntheticProvider().load()
    series = next(s for s in ds.series if s.team_a_id == "TM5" and s.team_b_id == "TM2")
    engine = DraftEngine(
        champions={c.champion_id: c for c in ds.champions}, series_id=series.series_id,
        session_id="t", team_ids=(series.team_a_id, series.team_b_id), fearless=False,
    )
    recs, evidence = recommend(engine, ds, "TM5", None, 3, opponent_team_id="TM2")
    match_ids = {m.match_id for m in ds.matches}
    assert recs
    for r in recs:
        assert r.evidence_ids, f"{r.champion_id} has no evidence ids"
        for ev_id in r.evidence_ids:
            assert evidence[ev_id].match_id in match_ids


def test_champion_histories_are_unaffected_by_the_opponent_parameter():
    """The dataset-wide form signal must stay dataset-wide: the opponent only adds a component."""
    ds = SyntheticProvider().load()
    series = next(s for s in ds.series if s.team_a_id == "TM5" and s.team_b_id == "TM2")
    engine = DraftEngine(
        champions={c.champion_id: c for c in ds.champions}, series_id=series.series_id,
        session_id="t", team_ids=(series.team_a_id, series.team_b_id), fearless=False,
    )
    before = champion_histories(ds)
    recommend(engine, ds, "TM5", None, 5, opponent_team_id="TM2")
    after = champion_histories(ds)
    assert {k: (v.games, v.wins) for k, v in before.items()} == {k: (v.games, v.wins) for k, v in after.items()}
