"""The recommendation for a series must not see anything that happened at or after that series.

This is the regression test for a defect found on 2026-12-12: `recommend_for_session` scored every
champion from the whole imported dataset, so flipping the winners of matches played *after* a series
changed that series' recommendations. The fix restricts the score to games dated strictly before the
series' first game (`as_of="auto"`), and `as_of=None` is the only way back to the whole-import view,
which the caveats then label as not a pre-match view.

The dataset here is the committed SYNTHETIC demo set: no licensed data is involved, and the test runs
in the ordinary `tests` CI job.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analytics.providers.synthetic import SyntheticProvider  # noqa: E402
from analytics.service import (  # noqa: E402
    recommend_for_session,
    series_first_game_date,
)


def _dataset():
    return SyntheticProvider().load()


def _flip(ds, matches):
    for m in matches:
        if not m.winner_team_id:
            continue
        m.winner_team_id = m.red_team_id if m.winner_team_id == m.blue_team_id else m.blue_team_id


def _ids(recs):
    return [r.champion_id for r in recs]


def test_series_with_prior_games_exists_in_the_fixture():
    ds = _dataset()
    with_prior = [s.series_id for s in ds.series
                  if sum(1 for m in ds.matches if m.played_at < series_first_game_date(ds, s.series_id)) >= 10]
    assert len(with_prior) >= 10, "fixture must contain series with real prior history for this test to mean anything"


def test_flipping_future_results_does_not_change_a_series_recommendation():
    ds = _dataset()
    series = next(s for s in ds.series if s.series_id == "S013")
    cutoff = series_first_game_date(ds, series.series_id)
    base = recommend_for_session(ds, "s1", series.series_id, False, [], "pick", 10)

    flipped = copy.deepcopy(ds)
    future = [m for m in flipped.matches if m.played_at >= cutoff]
    assert len(future) >= 10, "the fixture must have games at or after this series for the test to bite"
    _flip(flipped, future)
    after = recommend_for_session(flipped, "s1", series.series_id, False, [], "pick", 10)

    assert _ids(base) == _ids(after), "future results reached the recommendation"
    assert [r.score for r in base] == [r.score for r in after]


def test_flipping_past_results_does_change_it_so_the_test_has_power():
    ds = _dataset()
    series = next(s for s in ds.series if s.series_id == "S013")
    cutoff = series_first_game_date(ds, series.series_id)
    base = recommend_for_session(ds, "s1", series.series_id, False, [], "pick", 10)

    changed = copy.deepcopy(ds)
    past = [m for m in changed.matches if m.played_at < cutoff]
    assert past
    _flip(changed, past)
    after = recommend_for_session(changed, "s1", series.series_id, False, [], "pick", 10)

    assert _ids(base) != _ids(after), "changing earlier results must move the score, or the test proves nothing"


def test_window_is_named_in_the_caveats():
    ds = _dataset()
    recs = recommend_for_session(ds, "s1", "S013", False, [], "pick", 3)
    notes = [c for c in recs[0].caveats if c.startswith("History window:")]
    assert len(notes) == 1
    assert "dated before 2026-10-13" in notes[0]
    assert "excluded" in notes[0]


def test_a_series_with_no_earlier_games_says_so_instead_of_using_later_ones():
    ds = _dataset()
    first = min(ds.series, key=lambda s: series_first_game_date(ds, s.series_id) or "9999")
    assert series_first_game_date(ds, first.series_id) is not None
    recs = recommend_for_session(ds, "s1", first.series_id, False, [], "pick", 3)
    note = [c for c in recs[0].caveats if c.startswith("History window:")][0]
    assert "no game in this import is dated before" in note
    assert "prior with no recorded game behind it" in note


def test_the_whole_import_view_is_available_but_labelled_as_not_pre_match():
    ds = _dataset()
    recs = recommend_for_session(ds, "s1", "S013", False, [], "pick", 3, as_of=None)
    note = [c for c in recs[0].caveats if c.startswith("History window:")][0]
    assert "whole imported dataset" in note
    assert "not a pre-match view" in note


def test_prep_panel_uses_the_same_window():
    ds = _dataset()
    from analytics.service import prep_for_session
    prep = prep_for_session(ds, "s1", "S013", False, [], k=3)
    notes = [c for c in prep["caveats"] if c.startswith("History window:")]
    assert len(notes) == 1 and "dated before 2026-10-13" in notes[0]


def test_ban_frequency_uses_the_same_window():
    ds = _dataset()
    cutoff = series_first_game_date(ds, "S013")
    bans = recommend_for_session(ds, "s1", "S013", False, [], "ban", 5)
    if not bans:  # no champion was banned before this series: nothing to rank, and that is honest
        pytest.skip("no bans in the window for this fixture")
    assert all(any(c.startswith("History window:") for c in r.caveats) for r in bans)
    flipped = copy.deepcopy(ds)
    _flip(flipped, [m for m in flipped.matches if m.played_at >= cutoff])
    after = recommend_for_session(flipped, "s1", "S013", False, [], "ban", 5)
    assert [r.champion_id for r in bans] == [r.champion_id for r in after]


def test_briefing_with_a_cutoff_ignores_future_results():
    from analytics.briefing import build_briefing
    ds = _dataset()
    cutoff = "2026-10-13"
    base = build_briefing(ds, "TM1", as_of=cutoff)
    flipped = copy.deepcopy(ds)
    _flip(flipped, [m for m in flipped.matches if m.played_at >= cutoff])
    after = build_briefing(flipped, "TM1", as_of=cutoff)
    assert [c.text for c in base.claims] == [c.text for c in after.claims]
    notes = {c for cl in base.claims for c in cl.caveats if c.startswith("History window:")}
    assert len(notes) == 1 and cutoff in list(notes)[0]


def test_briefing_without_a_cutoff_says_it_is_the_whole_import():
    from analytics.briefing import build_briefing
    b = build_briefing(_dataset(), "TM1")
    notes = {c for cl in b.claims for c in cl.caveats if c.startswith("History window:")}
    assert len(notes) == 1
    note = list(notes)[0]
    assert "whole imported dataset" in note and "not a pre-match view" in note


def test_counterfactuals_with_a_cutoff_ignore_future_results():
    from analytics.draft import DraftEngine
    from analytics.draft.counterfactual import counterfactuals
    ds = _dataset()
    ser = next(s for s in ds.series if s.series_id == "S013")
    cutoff = series_first_game_date(ds, ser.series_id)
    eng = DraftEngine(champions={c.champion_id: c for c in ds.champions}, series_id=ser.series_id,
                      session_id="s1", team_ids=(ser.team_a_id, ser.team_b_id), fearless=False)
    base = counterfactuals(eng, ds, ser.team_a_id, top_n=3, as_of=cutoff)
    flipped = copy.deepcopy(ds)
    _flip(flipped, [m for m in flipped.matches if m.played_at >= cutoff])
    eng2 = DraftEngine(champions={c.champion_id: c for c in flipped.champions}, series_id=ser.series_id,
                       session_id="s1", team_ids=(ser.team_a_id, ser.team_b_id), fearless=False)
    after = counterfactuals(eng2, flipped, ser.team_a_id, top_n=3, as_of=cutoff)
    assert [c.champion_id for c in base] == [c.champion_id for c in after]
