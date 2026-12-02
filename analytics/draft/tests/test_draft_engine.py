"""Rule tests for the draft engine stream (brief sections 15-18).

Covers: invalid picks rejected (duplicate, banned, unknown, Fearless
re-pick), recommender only suggests available champions and scores as a
heuristic never a probability, counterfactuals for banned/unavailable
champions. All data is SYNTHETIC and fictional.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

import pytest

from analytics.draft import (
    Counterfactual,
    DraftEngine,
    InvalidDraftAction,
    counterfactuals,
    recommend,
)
from analytics.draft import engine as eng
from analytics.providers.base import Dataset
from analytics.providers.synthetic import SyntheticProvider
from analytics.schemas import Champion, DataSourceType, Match, PlayerMatchStats, Role


def pool(n=12):
    return {
        f"C{i:02d}": Champion(
            champion_id=f"C{i:02d}", name=f"Champion {i:02d}",
            roles=[Role.MID, Role.TOP], tags=["engage"] if i % 2 else ["scaling"],
        )
        for i in range(1, n + 1)
    }


def make_engine(fearless=True, n=12):
    return DraftEngine(champions=pool(n), series_id="S-T", session_id="DS-T",
                       team_ids=("T1", "T2"), fearless=fearless)


# ------------------------------------------------------------- constraints
def test_valid_ban_and_pick_accepted():
    e = make_engine()
    e.ban("T1", "C01")
    ev = e.pick("T2", "C02")
    assert ev.action == "pick" and ev.order == 2
    assert e.is_available("C03")


def test_duplicate_pick_rejected():
    e = make_engine()
    e.pick("T1", "C01")
    with pytest.raises(InvalidDraftAction) as x:
        e.pick("T2", "C01")
    assert x.value.code == eng.ALREADY_PICKED


def test_picking_banned_champion_rejected():
    e = make_engine()
    e.ban("T1", "C01")
    with pytest.raises(InvalidDraftAction) as x:
        e.pick("T2", "C01")
    assert x.value.code == eng.PICKED_BANNED


def test_unknown_champion_rejected():
    e = make_engine()
    with pytest.raises(InvalidDraftAction) as x:
        e.pick("T1", "NOPE")
    assert x.value.code == eng.UNKNOWN_CHAMPION
    with pytest.raises(InvalidDraftAction):
        e.ban("T1", "NOPE")


def test_duplicate_ban_rejected():
    e = make_engine()
    e.ban("T1", "C01")
    with pytest.raises(InvalidDraftAction) as x:
        e.ban("T2", "C01")
    assert x.value.code == eng.ALREADY_BANNED


def test_fearless_repick_across_games_rejected():
    e = make_engine(fearless=True)
    e.pick("T1", "C01")
    e.pick("T2", "C02")
    e.new_game()
    assert e.unavailable_reason("C01") == eng.FEARLESS_LOCKED
    with pytest.raises(InvalidDraftAction) as x:
        e.pick("T2", "C01")
    assert x.value.code == eng.FEARLESS_LOCKED
    with pytest.raises(InvalidDraftAction):
        e.pick("T1", "C02")   # locked regardless of which team picked it


def test_non_fearless_allows_repick():
    e = make_engine(fearless=False)
    e.pick("T1", "C01")
    e.new_game()
    assert e.is_available("C01")
    e.pick("T2", "C01")


def test_bans_do_not_carry_across_games():
    e = make_engine(fearless=True)
    e.ban("T1", "C01")
    e.new_game()
    assert e.is_available("C01")


def test_wrong_team_rejected():
    e = make_engine()
    with pytest.raises(InvalidDraftAction) as x:
        e.pick("T3", "C01")
    assert x.value.code == eng.WRONG_TEAM


def test_to_session_tracks_fearless_locks():
    e = make_engine(fearless=True)
    e.pick("T1", "C01")
    e.new_game()
    s = e.to_session()
    assert s.fearless and s.used_champions == ["C01"]


def test_rebuild_from_recorded_drafts():
    ds = SyntheticProvider(seed=7).load()
    ser = next(s for s in ds.series if s.fearless and s.best_of >= 3)
    e = DraftEngine.from_drafts(
        champions=ds.champions, series_id=ser.series_id,
        team_ids=(ser.team_a_id, ser.team_b_id), fearless=ser.fearless,
        drafts=ds.drafts, matches=ds.matches, session_id="rebuilt-1",
    )
    # every champion picked in the series must now be unavailable
    picked = {d.champion_id for d in ds.drafts
              if d.action == "pick"
              and any(m.match_id == d.match_id and m.series_id == ser.series_id for m in ds.matches)}
    assert picked and all(not e.is_available(c) for c in picked)
    # replays cleanly: no FEARLESS violations in the recorded data
    assert e.game_number >= 3


# ------------------------------------------------------------- recommender
def fixture():
    ds = SyntheticProvider().load()
    ser = ds.series[0]
    e = DraftEngine(champions={c.champion_id: c for c in ds.champions},
                    series_id=ser.series_id, session_id="DS-REC",
                    team_ids=(ser.team_a_id, ser.team_b_id), fearless=ser.fearless)
    return ds, ser, e


def test_recommender_never_suggests_unavailable():
    ds, ser, e = fixture()
    e.ban(ser.team_a_id, "C01")
    e.pick(ser.team_b_id, "C02")
    recs, _ = recommend(e, ds, ser.team_a_id, top_n=10)
    ids = {r.champion_id for r in recs}
    assert "C01" not in ids and "C02" not in ids
    assert all(e.is_available(c) for c in ids)


def test_recommender_scores_are_heuristic_not_probability():
    ds, ser, e = fixture()
    recs, evidence = recommend(e, ds, ser.team_a_id, role=Role.MID, top_n=5)
    assert recs, "expected recommendations for mid"
    for r in recs:
        assert r.is_heuristic_not_probability is True
        assert 0.0 <= r.score <= 100.0
        assert any("not a win probability" in c for c in r.caveats)
        assert any("SYNTHETIC" in c for c in r.caveats)
        for ev_id in r.evidence_ids:
            assert evidence[ev_id].match_id  # evidence links resolve


def test_recommender_respects_role_filter():
    ds, ser, e = fixture()
    recs, _ = recommend(e, ds, ser.team_a_id, role=Role.SUPPORT, top_n=20)
    assert recs
    for r in recs:
        assert Role.SUPPORT in ds.champions[int(r.champion_id[1:]) - 1].roles


def test_recommender_is_deterministic():
    ds, ser, e = fixture()
    a, _ = recommend(e, ds, ser.team_a_id, top_n=5)
    b, _ = recommend(e, ds, ser.team_a_id, top_n=5)
    assert [(r.champion_id, r.score) for r in a] == [(r.champion_id, r.score) for r in b]


def test_recommender_flags_small_samples():
    ds, ser, e = fixture()
    recs, _ = recommend(e, ds, ser.team_a_id, top_n=20)
    # champions with few recorded games must carry the weak-signal caveat
    assert any(any("form signal is weak" in c or "No recorded games" in c
                   for c in r.caveats) for r in recs)


def test_recommender_spreads_scores_and_breaks_ties_deterministically():
    """Identical win shares must not pile onto one score: the form component
    is shrunk toward neutral by sample size, and remaining ties resolve by
    games played, then champion id."""
    wins = {"CA": 1, "CB": 4, "CC": 2, "CD": 2}   # all wins; CA and CB share a 100% raw rate
    ds = Dataset(source_type=DataSourceType.SYNTHETIC)
    ds.champions = [Champion(champion_id=c, name=c, roles=[Role.TOP], tags=["engage"]) for c in wins]
    n = 0
    for c, w in wins.items():
        for _ in range(w):
            n += 1
            ds.matches.append(Match(match_id=f"M{n}", series_id="S", game_number=1, patch="p",
                                    played_at="2026-01-01", blue_team_id="T1", red_team_id="T2",
                                    winner_team_id="T1", source_type=DataSourceType.SYNTHETIC))
            ds.stats.append(PlayerMatchStats(match_id=f"M{n}", player_id="P", team_id="T1",
                                             role=Role.TOP, champion_id=c))
    e = DraftEngine(champions={c.champion_id: c for c in ds.champions}, series_id="S",
                    session_id="DS-TIE", team_ids=("T1", "T2"))
    recs, _ = recommend(e, ds, "T1", top_n=4)
    assert [r.champion_id for r in recs] == ["CB", "CC", "CD", "CA"]
    scores = {r.champion_id: r.score for r in recs}
    assert scores["CB"] > scores["CA"]            # sample size spreads identical raw win shares
    assert scores["CC"] == scores["CD"]           # equal data still ties on score...
    assert recs[1].champion_id < recs[2].champion_id  # ...and the order is the deterministic tie-break


# ----------------------------------------------------------- counterfactuals
def test_counterfactual_for_banned_champion():
    ds, ser, e = fixture()
    recs_before, _ = recommend(e, ds, ser.team_a_id, top_n=1)
    top = recs_before[0].champion_id
    e.ban(ser.team_b_id, top)
    cfs = counterfactuals(e, ds, ser.team_a_id, top_n=5)
    cf = next(c for c in cfs if c.champion_id == top)
    assert cf.unavailable_reason == eng.PICKED_BANNED
    assert "banned" in cf.reason_label
    assert cf.hypothetical_score == recs_before[0].score  # same heuristic, flagged hypothetical
    assert cf.score_gap is not None and cf.score_gap >= 0  # it outscored the field
    assert cf.substitute_id is not None and e.is_available(cf.substitute_id)
    assert any("Hypothetical" in c for c in cf.caveats)
    assert any("not a win probability" in c for c in cf.caveats)


def test_counterfactual_for_fearless_locked():
    ds, ser, e = fixture()
    e.fearless = True
    e.pick(ser.team_a_id, "C01")
    e.new_game()
    cfs = counterfactuals(e, ds, ser.team_a_id, top_n=len(e.champions))
    cf = next(c for c in cfs if c.champion_id == "C01")
    assert cf.unavailable_reason == eng.FEARLESS_LOCKED
    assert "Fearless" in cf.reason_label


def test_counterfactuals_exclude_available_champions():
    ds, ser, e = fixture()
    cfs = counterfactuals(e, ds, ser.team_a_id, top_n=50)
    # nothing is banned/picked yet, so there is nothing unavailable
    assert cfs == []
    e.ban(ser.team_a_id, "C05")
    cfs = counterfactuals(e, ds, ser.team_a_id, top_n=50)
    assert [c.champion_id for c in cfs] == ["C05"]
