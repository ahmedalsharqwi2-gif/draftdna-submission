import json
import pytest
from fastapi.testclient import TestClient
from analytics.providers.synthetic import SyntheticProvider
from analytics.rosterfit import build_roster_fit, rank_players_for_champion, RosterFitError
from apps.api.main import app

ds = SyntheticProvider().load()
TEAM = ds.teams[0].team_id


def test_counts_match_raw_stats():
    rf = build_roster_fit(ds, TEAM)
    assert len(rf.players) == 5
    for p in rf.players:
        raw = [s for s in ds.stats if s.player_id == p.player_id]
        assert p.games == len(raw) == sum(e.games for e in p.pool)
        assert p.role_consistency == 1.0 and p.off_role_games == 0


def test_every_number_has_evidence_that_resolves_to_a_match():
    rf = build_roster_fit(ds, TEAM)
    mids = {m.match_id for m in ds.matches}
    for p in rf.players:
        assert len(p.evidence_ids) == p.games
        for e in p.evidence_ids:
            assert e.split(":")[2] in mids
        for entry in p.pool:
            assert len(entry.evidence_ids) == entry.games


def test_labels_and_no_probability_claims():
    rf = build_roster_fit(ds, TEAM)
    dump = rf.model_dump_json().lower()
    assert "probability" in dump  # only in the disclaimer
    assert "win probability is claimed" in dump
    assert all(v in ("OBSERVED", "HEURISTIC") for p in rf.players for v in p.labels.values())
    assert rf.players[0].labels["effective_pool_size"] == "HEURISTIC"
    assert rf.is_synthetic is True


def test_missing_values_stay_none_not_zero():
    ds2 = SyntheticProvider().load()
    victim = next(s for s in ds2.stats if s.team_id == TEAM)
    victim.damage_to_champions = None
    victim.kills = None
    rf = build_roster_fit(ds2, TEAM)
    p = next(p for p in rf.players if p.player_id == victim.player_id)
    assert any("lack damage" in c for c in p.caveats)
    raw = [s.damage_to_champions for s in ds2.stats if s.player_id == p.player_id and s.damage_to_champions is not None]
    assert p.avg_damage == round(sum(raw) / len(raw), 4)


def test_player_with_no_games_is_empty_not_invented():
    ds2 = SyntheticProvider().load()
    ds2.stats = [s for s in ds2.stats if s.player_id != f"{TEAM}-P1"]
    p = next(p for p in build_roster_fit(ds2, TEAM).players if p.player_id == f"{TEAM}-P1")
    assert p.games == 0 and p.win_rate is None and p.pool == [] and p.exploratory


def test_champion_fit_ranks_and_is_heuristic():
    rf = build_roster_fit(ds, TEAM)
    star = rf.players[0]
    cid = star.pool[0].champion_id
    ranked = rank_players_for_champion(ds, TEAM, cid)
    assert ranked == sorted(ranked, key=lambda f: (-f.fit_index, f.player_id))
    top = ranked[0]
    assert top.is_heuristic_not_probability and top.label == "HEURISTIC"
    assert 0 <= top.fit_index <= 1
    assert abs(sum(c.weight for c in top.components) - 1.0) < 1e-9
    for f in ranked:
        if f.games_on_champion:
            assert f.evidence_ids


def test_unknown_inputs():
    with pytest.raises(RosterFitError):
        build_roster_fit(ds, "nope")
    with pytest.raises(RosterFitError):
        rank_players_for_champion(ds, TEAM, "nope")


def test_deterministic():
    assert build_roster_fit(ds, TEAM).model_dump_json() == build_roster_fit(ds, TEAM).model_dump_json()


def test_api_endpoints():
    c = TestClient(app)
    c.post("/dataset/synthetic")
    r = c.get(f"/teams/{TEAM}/roster-fit")
    assert r.status_code == 200 and len(r.json()["players"]) == 5
    cid = r.json()["players"][0]["pool"][0]["champion_id"]
    r2 = c.get(f"/teams/{TEAM}/roster-fit/champions/{cid}")
    assert r2.status_code == 200 and r2.json()[0]["is_heuristic_not_probability"] is True
    assert c.get("/teams/nope/roster-fit").status_code == 404
    assert c.get(f"/teams/{TEAM}/roster-fit/champions/nope").status_code == 404
