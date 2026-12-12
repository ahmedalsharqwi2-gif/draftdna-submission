"""The prep board reaches the API: opponent block, prep signals, champion score as tie-break."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from apps.api.main import app
from analytics.providers.synthetic import SyntheticProvider
from analytics.providers.jsondir import JsonDirProvider
from analytics.service import prep_for_session

c = TestClient(app)


def _synthetic():
    return SyntheticProvider().load()


def _series_with_history(ds):
    """A series that has earlier games, so the pre-match window is not empty."""
    from analytics.service import series_first_game_date
    for ser in ds.series:
        cut = series_first_game_date(ds, ser.series_id)
        if cut and any(m.played_at < cut for m in ds.matches):
            return ser
    raise AssertionError("fixture has no series with earlier games")


def test_prep_payload_on_synthetic_carries_denominators():
    ds = _synthetic()
    ser = _series_with_history(ds)
    out = prep_for_session(ds, "s1", ser.series_id, False, [], role=None, k=3)
    assert out["opponent_team_id"] == ser.team_b_id
    assert out["opponent"]["games"] >= 0
    if out["opponent"]["games"]:
        assert isinstance(out["opponent"]["win_rate"], float)
        assert 0.0 <= out["opponent"]["win_rate"] <= 1.0
    else:
        assert out["opponent"]["win_rate"] is None
    for sig in out["signals"]:
        assert sig["notes"], "every signal must carry its counts"
        assert any(str(out["opponent"]["games"]) in n for n in sig["notes"])
        assert sig["tie_break_score"] is not None


def test_tie_break_covers_exactly_the_signals():
    ds = _synthetic()
    ser = _series_with_history(ds)
    out = prep_for_session(ds, "s1", ser.series_id, False, [], role=None, k=5)
    assert set(out["tie_break"]) == {s["champion_id"] for s in out["signals"]}


def test_unknown_opponent_has_no_recorded_games():
    ds = _synthetic()
    ser = _series_with_history(ds)
    out = prep_for_session(ds, "s1", ser.series_id, False, [])
    # same series, but ask about a team that never played: build the profile directly
    from analytics.draft.opponent_prep import build_opponent_profile, opponent_state
    assert opponent_state(ds, "NO-SUCH-TEAM") == "no_recorded_games"
    prof = build_opponent_profile(ds, "NO-SUCH-TEAM")
    assert prof.games == 0 and prof.win_rate() is None
    assert out["signals"], "the real opponent in the series still has signals"


def test_prep_endpoint_returns_signals_and_tie_break():
    c.post("/dataset/synthetic")
    ser = _series_with_history(_synthetic()).series_id
    sid = c.post("/draft/sessions", json={"series_id": ser, "fearless": False}).json()["session_id"]
    r = c.get(f"/draft/sessions/{sid}/prep?k=3")
    assert r.status_code == 200
    body = r.json()
    assert body["session_id"] == sid
    assert len(body["signals"]) <= 3
    assert body["caveats"], "the payload must say what the index is not"
    assert any("not a win probability" in x for x in body["caveats"])


def test_prep_endpoint_unknown_session_404():
    assert c.get("/draft/sessions/nope/prep").status_code == 404


def test_json_dir_dataset_prep_matches_direct_call():
    """The API path and a direct call agree on a JSON-dir dataset.

    Runs on the committed SYNTHETIC fixture, so it needs no third-party data.
    """
    ds = JsonDirProvider("data/fixtures/synthetic_slice").load()
    ser = ds.series[0]
    out = prep_for_session(ds, "s1", ser.series_id, False, [], k=3)
    from analytics.draft.engine import DraftEngine
    from analytics.draft.opponent_prep import prep_signals
    from analytics.service import dataset_as_of, series_first_game_date
    # the panel scores the pre-match window; the direct call must be made on the same window
    window = dataset_as_of(ds, series_first_game_date(ds, ser.series_id))
    eng = DraftEngine(champions={ch.champion_id: ch for ch in ds.champions}, series_id=ser.series_id,
                      session_id="s1", team_ids=(ser.team_a_id, ser.team_b_id), fearless=False)
    direct, _ = prep_signals(window, eng, ser.team_b_id, role=None, top_n=3)
    assert [s["champion_id"] for s in out["signals"]] == [s.champion_id for s in direct]
    assert [s["score"] for s in out["signals"]] == [round(s.score, 2) for s in direct]


@pytest.mark.skipif(not Path("data/real/c9_2014_2026").exists(),
                    reason="Oracle's Elixir slice is not in the repository; see DATA_LICENSES.md")
def test_real_slice_prep_matches_direct_call():
    """Same equivalence check on the owner's local Oracle's Elixir slice, when present."""
    ds = JsonDirProvider("data/real/c9_2014_2026").load()
    ser = ds.series[0]
    out = prep_for_session(ds, "s1", ser.series_id, False, [], k=3)
    from analytics.draft.engine import DraftEngine
    from analytics.draft.opponent_prep import prep_signals
    eng = DraftEngine(champions={ch.champion_id: ch for ch in ds.champions}, series_id=ser.series_id,
                      session_id="s1", team_ids=(ser.team_a_id, ser.team_b_id), fearless=False)
    direct, _ = prep_signals(ds, eng, ser.team_b_id, role=None, top_n=3)
    assert [s["champion_id"] for s in out["signals"]] == [s.champion_id for s in direct]
    assert [s["score"] for s in out["signals"]] == [round(s.score, 2) for s in direct]
