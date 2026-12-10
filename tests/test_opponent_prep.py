"""Opponent preparation uses only recorded opponent games and draft events."""
from __future__ import annotations

import pytest

from analytics.draft.engine import DraftEngine
from analytics.draft.opponent_prep import (
    COMFORT_POINTS,
    CONTEST_POINTS,
    EXPLOIT_POINTS,
    build_opponent_profile,
    opponent_state,
    prep_signals,
)
from analytics.providers.base import Dataset
from analytics.schemas import Champion, DataSourceType, DraftEvent, Match, Role, Team


def _match(mid: str, winner: str | None, blue: str = "A", red: str = "B") -> Match:
    return Match(
        match_id=mid, series_id="S", game_number=1, patch="1.0",
        played_at="2026-01-01", blue_team_id=blue, red_team_id=red,
        winner_team_id=winner, source_type=DataSourceType.SYNTHETIC,
    )


def _event(mid: str, team: str, action: str, champ: str, order: int = 1) -> DraftEvent:
    return DraftEvent(match_id=mid, order=order, team_id=team, action=action, champion_id=champ)


@pytest.fixture
def sample() -> tuple[Dataset, DraftEngine]:
    champs = [
        Champion(champion_id=cid, name=f"Champion {cid}", roles=[Role.MID])
        for cid in ("C1", "C2", "C3", "C4", "C5", "C6")
    ] + [Champion(champion_id="TOP", name="Top", roles=[Role.TOP])]
    ds = Dataset(
        source_type=DataSourceType.SYNTHETIC,
        teams=[Team(team_id="A", name="Alpha"), Team(team_id="B", name="Bravo")],
        champions=champs,
        matches=[
            _match("m1", "A"), _match("m2", "A"), _match("m3", "B"),
            _match("m4", None), _match("m5", "A", red="C"),
        ],
        drafts=[
            _event("m1", "A", "pick", "C1"),
            _event("m1", "B", "pick", "C3", 2),
            _event("m1", "B", "ban", "C4", 3),
            _event("m2", "A", "pick", "C1"),
            _event("m2", "B", "pick", "C3", 2),
            _event("m2", "B", "ban", "C4", 3),
            _event("m3", "A", "pick", "C2"),
            _event("m3", "B", "pick", "C4", 2),
            _event("m3", "B", "ban", "C3", 3),
            _event("m4", "A", "pick", "C2"),
            _event("m4", "B", "pick", "C5", 2),
            _event("m4", "B", "ban", "C1", 3),
            _event("m5", "B", "pick", "C5"),
            _event("missing", "B", "pick", "C5"),
        ],
    )
    engine = DraftEngine(
        champions={c.champion_id: c for c in champs}, series_id="S",
        session_id="prep-session", team_ids=("A", "B"),
    )
    return ds, engine


def test_profile_counts_only_decided_games_and_recorded_events(sample):
    ds, _ = sample
    profile = build_opponent_profile(ds, "B")
    assert (profile.opponent_team_id, profile.name, profile.games, profile.wins) == ("B", "Bravo", 3, 1)
    assert profile.win_rate() == pytest.approx(1 / 3)
    assert profile.pick_counts == {"C3": 2, "C4": 1}
    assert profile.ban_counts == {"C4": 2, "C3": 1}
    assert profile.champ_games == {"C3": 2, "C4": 1}
    assert profile.champ_wins.get("C3", 0) == 0
    assert profile.champ_wins["C4"] == 1
    assert profile.faced_games == {"C1": 2, "C2": 1}
    assert profile.faced_wins.get("C1", 0) == 0
    assert profile.faced_wins["C2"] == 1
    assert profile.evidence["C1"] == ["m1", "m2"]
    assert "m4" not in {mid for ids in profile.evidence.values() for mid in ids}
    assert "C5" not in profile.evidence


def test_no_recorded_games_has_no_signals_or_invented_win_rate(sample):
    ds, engine = sample
    ds.matches = [_match("m4", None)]
    profile = build_opponent_profile(ds, "B")
    assert (profile.games, profile.wins, profile.win_rate()) == (0, 0, None)
    assert opponent_state(ds, "B") == "no_recorded_games"
    assert prep_signals(ds, engine, "B") == ([], {})
    assert opponent_state(ds, "missing-team") == "no_recorded_games"


def test_component_weights_and_weakness_prefer_losses(sample):
    ds, engine = sample
    signals, _ = prep_signals(ds, engine, "B", top_n=20)
    by_id = {signal.champion_id: signal for signal in signals}
    assert opponent_state(ds, "B") == "ok"
    assert EXPLOIT_POINTS + CONTEST_POINTS + COMFORT_POINTS == 100
    assert by_id["C1"].score > by_id["C2"].score
    assert by_id["C1"].components == pytest.approx({"exploit": 37.5, "contest": 30, "comfort": 10})
    assert by_id["C2"].components == pytest.approx({"exploit": 50 / 3, "contest": 30, "comfort": 10})
    assert by_id["C3"].components == pytest.approx({"exploit": 25, "contest": 0, "comfort": 15})
    assert by_id["C4"].components == pytest.approx({"exploit": 25, "contest": 0, "comfort": 20 / 3})
    assert by_id["C5"].components == pytest.approx({"exploit": 25, "contest": 30, "comfort": 10})
    assert all(0 <= signal.score <= 100 and signal.score == pytest.approx(sum(signal.components.values()))
               for signal in signals)
    assert any("nothing" in note.lower() for note in by_id["C5"].notes)


def test_engine_availability_and_catalog_role_are_both_required(sample):
    ds, engine = sample
    engine.ban("A", "C1")
    engine.pick("B", "C2")
    # Even if the engine catalog lists this champion as mid, the dataset does not.
    engine.champions["TOP"] = Champion(champion_id="TOP", name="Top", roles=[Role.MID])
    mid, _ = prep_signals(ds, engine, "B", role=Role.MID, top_n=20)
    assert {s.champion_id for s in mid} == {"C3", "C4", "C5", "C6"}
    any_role, _ = prep_signals(ds, engine, "B", top_n=20)
    assert "TOP" in {s.champion_id for s in any_role}
    assert not {"C1", "C2"} & {s.champion_id for s in any_role}


def test_evidence_notes_order_and_repeated_calls(sample):
    ds, engine = sample
    first = prep_signals(ds, engine, "B", top_n=20)
    assert first == prep_signals(ds, engine, "B", top_n=20)
    signals, evidence = first
    assert signals == sorted(signals, key=lambda s: (-s.score, -len(s.evidence_match_ids), s.champion_id))
    for signal in signals:
        assert any("recorded games" in note and any(c.isdigit() for c in note) for note in signal.notes)
        assert len(signal.evidence_match_ids) <= 3
        for i, mid in enumerate(signal.evidence_match_ids):
            ev_id = f"ev-prep-{engine.session_id}-{signal.champion_id}-{i}"
            ev = evidence[ev_id]
            assert (ev.evidence_id, ev.kind, ev.match_id, ev.ref) == (ev_id, "match", mid, "opponent_draft_record")
            assert f"Champion {signal.champion_id}" in ev.note
            assert "opponent" in ev.note.lower()
    assert len(evidence) == sum(len(s.evidence_match_ids) for s in signals)
    assert prep_signals(ds, engine, "B", top_n=0) == ([], {})


def test_per_game_counts_and_evidence_are_deduplicated_and_capped(sample):
    ds, engine = sample
    ds.matches.extend([_match("m6", "A"), _match("m7", "B")])
    ds.drafts.extend([
        _event("m1", "A", "pick", "C1", 4),
        _event("m1", "B", "pick", "C3", 5),
        _event("m6", "A", "pick", "C1"),
        _event("m7", "A", "pick", "C1"),
        _event("m7", "C", "pick", "C5", 2),
    ])
    profile = build_opponent_profile(ds, "B")
    assert profile.faced_games["C1"] == 4
    assert profile.faced_wins["C1"] == 1
    assert profile.champ_games["C3"] == 2
    assert profile.evidence["C1"] == ["m1", "m2", "m6"]
    assert "C5" not in profile.faced_games
    signals, _ = prep_signals(ds, engine, "B", top_n=20)
    assert next(s for s in signals if s.champion_id == "C1").evidence_match_ids == ["m1", "m2", "m6"]