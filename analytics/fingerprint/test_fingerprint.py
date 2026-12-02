"""Hand-computed fixture tests for the tactical fingerprint."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import pytest
from analytics.fingerprint import build_fingerprint, build_fingerprints
from analytics.metrics.testing import build_fixture


@pytest.fixture(scope="module")
def fps():
    return build_fingerprints(build_fixture())


def test_early_aggression(fps):
    # TM1: first_blood_rate = 2/3; gold_diff_15 = +250 vs TM2 -250 -> norm 1.0
    # axis = 0.5 * 2/3 + 0.5 * 1.0
    ax = fps["TM1"].axes["early_aggression"]
    assert ax.value == pytest.approx(0.5 * (2 / 3) + 0.5 * 1.0)
    assert ax.components["first_blood_rate"] == pytest.approx(2 / 3)
    assert ax.components["gold_diff_15_norm"] == pytest.approx(1.0)
    # mirror team normalizes to 0 on gold and 1/3 on first blood
    assert fps["TM2"].axes["early_aggression"].value == pytest.approx(0.5 * (1 / 3) + 0.5 * 0.0)


def test_objective_control(fps):
    # mean of first_blood 2/3, dragon 2/4, baron 0/1, void_grubs 1/2
    ax = fps["TM1"].axes["objective_control"]
    assert ax.value == pytest.approx((2 / 3 + 0.5 + 0.0 + 0.5) / 4)


def test_tempo_tied_durations(fps):
    # both teams average 2100s -> min-max tie -> norm 0.5 -> tempo 0.5
    assert fps["TM1"].axes["tempo"].value == pytest.approx(0.5)


def test_side_bias(fps):
    ax = fps["TM1"].axes["side_bias"]
    assert ax.value == pytest.approx(1.0)    # blue 1.0 - red 0.0
    # TM2: blue only in M2 (win) -> 1.0, red in M1+M3 (losses) -> 0.0 -> +1.0
    assert fps["TM2"].axes["side_bias"].value == pytest.approx(1.0)


def test_pick_style(fps):
    fp = fps["TM1"]
    # TM1 picks: engage 7, scaling 3, poke 3, peel 2 out of 15 tag assignments
    assert fp.pick_style["engage"] == pytest.approx(7 / 15)
    assert fp.pick_style["scaling"] == pytest.approx(3 / 15)
    assert fp.pick_style["poke"] == pytest.approx(3 / 15)
    assert fp.pick_style["peel"] == pytest.approx(2 / 15)
    assert sum(fp.pick_style.values()) == pytest.approx(1.0)


def test_evidence_and_label(fps):
    fp = fps["TM1"]
    assert fp.is_synthetic is True
    assert fp.dataset_fingerprint
    for ax in fp.axes.values():
        if ax.value is not None:
            assert ax.evidence_ids and ax.match_ids
    assert fp.pick_style_evidence_ids


def test_unknown_team(fps):
    with pytest.raises(KeyError):
        build_fingerprint(build_fixture(), "NOPE")
