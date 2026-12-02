"""Hand-computed fixture tests for the metrics scoring engine.
Every expected value below is worked out by hand from analytics/metrics/testing.py."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import pytest
from analytics.metrics import DEFINITIONS, compute_all, compute_player_metrics, compute_team_metrics
from analytics.metrics.testing import build_fixture
from analytics.providers.synthetic import SyntheticProvider


@pytest.fixture(scope="module")
def ds():
    return build_fixture()


def idx(results):
    return {r.metric_id + "|" + r.scope: r for r in results}


# ---------- team metrics, hand-computed for TM1 ----------

def test_games_played(ds):
    r = idx(compute_team_metrics(ds, "TM1"))["games_played|all"]
    assert r.value == 3 and r.sample_size == 3
    assert sorted(r.match_ids) == ["M1", "M2", "M3"]


def test_win_rate(ds):
    r = idx(compute_team_metrics(ds, "TM1"))["win_rate|all"]
    assert r.value == pytest.approx(2 / 3)
    assert (r.numerator, r.denominator) == (2, 3)


def test_first_blood_rate(ds):
    r = idx(compute_team_metrics(ds, "TM1"))["first_blood_rate|all"]
    assert r.value == pytest.approx(2 / 3)


def test_gold_diff_15_excludes_one_sided_snapshot(ds):
    r = idx(compute_team_metrics(ds, "TM1"))["gold_diff_15|all"]
    # M1: +1000, M2: -500, M3 excluded (opponent snapshot missing) -> mean 250
    assert r.value == pytest.approx(250.0)
    assert sorted(r.match_ids) == ["M1", "M2"]


def test_objective_share_is_patch_aware(ds):
    m = idx(compute_team_metrics(ds, "TM1"))
    assert m["objective_share|all:dragon"].value == pytest.approx(2 / 4)       # both patches define dragon
    assert m["objective_share|all:baron"].value == pytest.approx(0 / 1)        # baron only exists on P1 (M1)
    assert m["objective_share|all:baron"].match_ids == ["M1"]
    assert m["objective_share|all:void_grubs"].value == pytest.approx(1 / 2)   # void_grubs only on P2 (M2, M3)
    assert sorted(m["objective_share|all:void_grubs"].match_ids) == ["M2", "M3"]


def test_first_objective_rate(ds):
    m = idx(compute_team_metrics(ds, "TM1"))
    # dragon: M1 TM1 first (500<800), M2 none, M3 TM1 only -> 2/3
    assert m["first_objective_rate|all:dragon"].value == pytest.approx(2 / 3)
    # baron: only M1, TM2 took it -> 0/1
    assert m["first_objective_rate|all:baron"].value == pytest.approx(0.0)


def test_avg_duration_excludes_missing(ds):
    r = idx(compute_team_metrics(ds, "TM1"))["avg_duration_s|all"]
    assert r.value == pytest.approx(2100.0)   # (1800+2400)/2, M3 missing
    assert sorted(r.match_ids) == ["M1", "M2"]


def test_side_win_rate(ds):
    m = idx(compute_team_metrics(ds, "TM1"))
    assert m["side_win_rate|all:blue"].value == pytest.approx(1.0)   # M1, M3 wins
    assert m["side_win_rate|all:red"].value == pytest.approx(0.0)    # M2 loss


def test_patch_scope(ds):
    m = idx(compute_team_metrics(ds, "TM1", patch="P2"))
    assert m["win_rate|P2"].value == pytest.approx(0.5)              # M2 loss, M3 win
    baron = m["objective_share|P2:baron"]
    assert baron.value is None and "no_events_for_objective" in baron.caveats


# ---------- player metrics, hand-computed ----------

def test_kda(ds):
    r = idx(compute_player_metrics(ds, "TM1-P1"))["kda|all"]
    # (3+2+5 + 2+1+3) / (1+4+0) = 16/5
    assert r.value == pytest.approx(16 / 5)
    assert (r.numerator, r.denominator) == (16, 5)


def test_kda_deathless_clamped(ds):
    r = idx(compute_player_metrics(ds, "TM1-P5"))["kda|all"]
    assert r.value == pytest.approx(3.0)    # (2+1)/max(0,1)
    assert "deaths_clamped" in r.caveats


def test_kill_participation(ds):
    r = idx(compute_player_metrics(ds, "TM1-P1"))["kill_participation|all"]
    # M1 (3+2)/5=1.0, M2 (2+1)/3=1.0, M3 (5+3)/10=0.8
    assert r.value == pytest.approx((1.0 + 1.0 + 0.8) / 3)


def test_damage_per_gold(ds):
    r = idx(compute_player_metrics(ds, "TM1-P1"))["damage_per_gold|all"]
    assert r.value == pytest.approx(45000 / 31000)


def test_vision_per_min_excludes_missing_duration(ds):
    r = idx(compute_player_metrics(ds, "TM1-P1"))["vision_per_min|all"]
    # M3 has no duration: only M1+M2 count -> (30+28) / ((1800+2400)/60)
    assert r.value == pytest.approx(58 / 70)


# ---------- definition registry and evidence guarantees ----------

def test_every_metric_has_definition_and_denominator():
    for mid, d in DEFINITIONS.items():
        assert d.definition and d.denominator and d.zero_denominator and d.unit


def test_every_number_links_to_match_ids(ds):
    valid = {m.match_id for m in ds.matches}
    for r in compute_team_metrics(ds, "TM1") + compute_player_metrics(ds, "TM1-P1"):
        if r.value is not None:
            assert r.evidence, f"{r.metric_id} has a value but no evidence"
            assert set(r.match_ids) <= valid
            assert len(r.evidence_ids) == len(set(r.evidence_ids))


def test_synthetic_dataset_evidence_links():
    ds = SyntheticProvider().load()
    valid = {m.match_id for m in ds.matches}
    out = compute_all(ds)
    for group in out.values():
        for results in group.values():
            for r in results:
                if r.value is not None:
                    assert r.evidence and set(r.match_ids) <= valid
