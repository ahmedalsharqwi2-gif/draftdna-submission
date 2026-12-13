"""Tests for the opponent draft tendency panel numbers."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from analytics.drafttendency import draft_tendencies
from analytics.providers.jsondir import JsonDirProvider

DEMO = Path(__file__).resolve().parents[2] / "data" / "demo"


@pytest.fixture(scope="module")
def ds():
    return JsonDirProvider(str(DEMO)).load()


@pytest.fixture(scope="module")
def team_ids(ds):
    return [t.team_id for t in ds.teams]


def test_opening_picks_denominator_is_games_with_picks(ds, team_ids):
    for tid in team_ids:
        r = draft_tendencies(ds, tid)
        mine = [d for d in ds.drafts if d.team_id == tid and d.action == "pick"]
        games_with_picks = {d.match_id for d in mine}
        assert r.games >= len(games_with_picks)
        # every opening pick counted once per game it happened in
        assert sum(c.times for c in r.opening_picks) <= r.games
        for c in r.opening_picks:
            assert len(c.match_ids) == c.times
            assert c.share is not None and 0 < c.share <= 1
            assert len(c.evidence_ids) == c.times


def test_opening_pick_matches_raw_actions(ds, team_ids):
    """Recompute one team's first pick per game straight from the raw rows."""
    tid = team_ids[0]
    raw = json.loads((DEMO / "drafts.json").read_text())
    first_by_match = {}
    for row in raw:
        if row["team_id"] != tid or row["action"] != "pick":
            continue
        cur = first_by_match.get(row["match_id"])
        if cur is None or row["order"] < cur["order"]:
            first_by_match[row["match_id"]] = row
    expected: dict[str, int] = {}
    for row in first_by_match.values():
        expected[row["champion_id"]] = expected.get(row["champion_id"], 0) + 1
    r = draft_tendencies(ds, tid, top=50)
    got = {c.champion_id: c.times for c in r.opening_picks}
    assert got == expected
    assert r.opening_repeat_max == max(expected.values())


def test_ban_targets_are_bans_by_this_team(ds, team_ids):
    for tid in team_ids:
        r = draft_tendencies(ds, tid)
        for c in r.ban_targets:
            assert c.times >= 1
            assert len(c.match_ids) == c.times
            for mid in c.match_ids:
                assert any(
                    d.action == "ban" and d.champion_id == c.champion_id
                    and d.team_id == tid and d.match_id == mid
                    for d in ds.drafts
                ), f"{tid} did not ban {c.champion_id} in {mid}"


def test_ban_responses_only_report_repeats(ds, team_ids):
    for tid in team_ids:
        r = draft_tendencies(ds, tid)
        for resp in r.ban_responses:
            assert resp.times >= 2
            assert len(resp.match_ids) == resp.times
        if not r.ban_responses:
            assert r.ban_response_turns >= 0
            assert any("No ban-response pair repeats" in c for c in r.caveats)


def test_game3_requires_a_two_game_lead(ds, team_ids):
    for tid in team_ids:
        r = draft_tendencies(ds, tid)
        for series_id in r.game3_with_two_game_lead_series:
            games = sorted(
                (m for m in ds.matches if m.series_id == series_id),
                key=lambda m: m.game_number or 0,
            )
            first_two = [m for m in games if (m.game_number or 0) <= 2]
            assert len(first_two) == 2
            assert all(m.winner_team_id == tid for m in first_two)
            assert any((m.game_number or 0) == 3 for m in games)
        if not r.game3_with_two_game_lead_series:
            assert r.game3_with_two_game_lead == []
            assert any("No series in the dataset" in c for c in r.caveats)


def test_game_length_matches_recorded_durations(ds, team_ids):
    for tid in team_ids:
        r = draft_tendencies(ds, tid)
        games = [m for m in ds.matches if tid in (m.blue_team_id, m.red_team_id)]
        durations = [m.duration_s for m in games if m.duration_s]
        assert r.game_length.games == len(durations)
        assert len(r.game_length.match_ids) == len(durations)
        if durations:
            assert r.game_length.min_s == min(durations)
            assert r.game_length.max_s == max(durations)
            assert min(durations) <= r.game_length.mean_s <= max(durations)


def test_evidence_ids_are_attributable(ds, team_ids):
    tid = team_ids[0]
    r = draft_tendencies(ds, tid)
    assert r.evidence_ids
    for ev in r.evidence_ids:
        assert ev.startswith(("opening_pick:", "ban_target:", "ban_response:", "game3_lead:", "game_length:"))
        assert f":{tid}:" in ev


def test_deterministic(ds, team_ids):
    a = draft_tendencies(ds, team_ids[0]).model_dump_json()
    b = draft_tendencies(ds, team_ids[0]).model_dump_json()
    assert a == b
