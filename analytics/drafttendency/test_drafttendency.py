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


# ---------------------------------------------------------------------------
# The window. A tendency panel used to prepare for a series must not count the
# games of that series, or anything played after it: that is the leak these
# tests exist to keep shut.
# ---------------------------------------------------------------------------

from analytics.providers.base import Dataset  # noqa: E402
from analytics.schemas import DataSourceType, DraftEvent, Match  # noqa: E402


def _match(mid: str, series: str, game: int, played_at: str) -> Match:
    return Match(match_id=mid, series_id=series, game_number=game, patch="1",
                 played_at=played_at, duration_s=1800, blue_team_id="T1",
                 red_team_id="T2", winner_team_id="T1",
                 source_type=DataSourceType.SYNTHETIC)


def _draft(mid: str, team: str, action: str, champ: str, order: int) -> DraftEvent:
    return DraftEvent(match_id=mid, order=order, team_id=team, action=action,
                      champion_id=champ)


def _dataset(matches, drafts) -> Dataset:
    return Dataset(source_type=DataSourceType.SYNTHETIC, matches=list(matches),
                   drafts=list(drafts))


def _past_series() -> tuple[list, list]:
    """One series (S1) of three games, T1 opening on champ-1 every game."""
    matches = [_match("M1", "S1", 1, "2026-01-01"), _match("M2", "S1", 2, "2026-01-02"),
               _match("M3", "S1", 3, "2026-01-03")]
    drafts = []
    for mid in ("M1", "M2", "M3"):
        drafts.append(_draft(mid, "T1", "pick", "champ-1", 1))
        drafts.append(_draft(mid, "T2", "pick", "champ-2", 2))
    return matches, drafts


def _future_series() -> tuple[list, list]:
    """A later series (S2) where T1 opens on champ-9 every game."""
    matches = [_match("M4", "S2", 1, "2026-02-01"), _match("M5", "S2", 2, "2026-02-02")]
    drafts = []
    for mid in ("M4", "M5"):
        drafts.append(_draft(mid, "T1", "pick", "champ-9", 1))
        drafts.append(_draft(mid, "T2", "pick", "champ-2", 2))
    return matches, drafts


def test_window_excludes_the_target_series_and_everything_after_it():
    pm, pd = _past_series()
    fm, fd = _future_series()
    ds = _dataset(pm + fm, pd + fd)

    r = draft_tendencies(ds, "T1", before_series_id="S2")

    assert r.window_kind == "before_series"
    assert r.window_target == "S2"
    assert r.window_games == 3
    assert r.excluded_match_ids == ["M4", "M5"]
    assert [c.champion_id for c in r.opening_picks] == ["champ-1"]
    assert r.games == 3
    assert any("strictly before series S2" in c for c in r.caveats)


def _later_series() -> tuple[list, list]:
    """A series played after the target (S3), where T1 opens on champ-7."""
    matches = [_match("M6", "S3", 1, "2026-03-01")]
    drafts = [_draft("M6", "T1", "pick", "champ-7", 1),
              _draft("M6", "T2", "pick", "champ-2", 2)]
    return matches, drafts


def _answer(r) -> dict:
    """The fields that carry an answer, without the window bookkeeping."""
    payload = json.loads(r.model_dump_json())
    return {k: payload[k] for k in (
        "team_id", "games", "opening_picks", "ban_targets", "ban_responses",
        "ban_response_turns", "opening_repeat_max", "game3_with_two_game_lead",
        "game3_with_two_game_lead_series", "game_length",
        "window_kind", "window_target", "window_games",
    )}


def test_future_matches_cannot_change_a_past_window():
    """The leak: add matches played after the target series; the answer must not move."""
    pm, pd = _past_series()
    tm, td = _future_series()          # S2 is the series being prepared for
    lm, ld = _later_series()           # S3 is played after it
    at_target = _dataset(pm + tm, pd + td)
    with_later = _dataset(pm + tm + lm, pd + td + ld)

    before = draft_tendencies(at_target, "T1", before_series_id="S2")
    after = draft_tendencies(with_later, "T1", before_series_id="S2")

    # Every count, denominator and match id behind the answer is identical.
    # excluded_match_ids is bookkeeping, not an answer: it lists what the cutoff
    # left out, so it grows when the dataset grows, and that growth is checked
    # separately below.
    assert _answer(before) == _answer(after)
    assert before.excluded_match_ids == ["M4", "M5"]
    assert after.excluded_match_ids == ["M4", "M5", "M6"]


def test_the_same_dataset_without_a_cutoff_does_move():
    """Proof the guard is doing work: without the cutoff the later games leak in."""
    pm, pd = _past_series()
    tm, td = _future_series()
    lm, ld = _later_series()
    at_target = _dataset(pm + tm, pd + td)
    with_later = _dataset(pm + tm + lm, pd + td + ld)

    before = draft_tendencies(at_target, "T1").model_dump_json()
    after = draft_tendencies(with_later, "T1").model_dump_json()

    assert before != after
    leaked = draft_tendencies(with_later, "T1")
    assert leaked.window_kind == "all_matches"
    assert {c.champion_id for c in leaked.opening_picks} == {"champ-1", "champ-9", "champ-7"}
    assert "No cutoff is applied" in leaked.window_note


def test_before_match_excludes_that_match_and_later_ones():
    pm, pd = _past_series()
    ds = _dataset(pm, pd)

    r = draft_tendencies(ds, "T1", before_match_id="M3")

    assert r.window_kind == "before_match"
    assert r.window_target == "M3"
    assert r.window_games == 2
    assert r.excluded_match_ids == ["M3"]


def test_unknown_cutoff_is_an_error_not_a_silent_full_history():
    pm, pd = _past_series()
    ds = _dataset(pm, pd)

    with pytest.raises(ValueError):
        draft_tendencies(ds, "T1", before_series_id="NOPE")
    with pytest.raises(ValueError):
        draft_tendencies(ds, "T1", before_match_id="NOPE")
    with pytest.raises(ValueError):
        draft_tendencies(ds, "T1", before_series_id="S1", before_match_id="M1")


def test_every_team_reports_its_window(ds, team_ids):
    """The shipped bundle carries the window, so the panel can print it."""
    for tid in team_ids:
        r = draft_tendencies(ds, tid)
        assert r.window_note
        assert r.window_games == r.games or r.window_games >= r.games
        assert r.window_kind in {"all_matches", "before_series", "before_match"}
