"""Hand-computed fixture tests for macro tendencies."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import pytest
from analytics.macro import macro_tendencies
from analytics.metrics.testing import build_fixture


@pytest.fixture(scope="module")
def tm1():
    return macro_tendencies(build_fixture(), "TM1")


def test_objective_tendencies(tm1):
    t = {o.objective: o for o in tm1.objective_tendencies}
    assert t["dragon"].share == pytest.approx(2 / 4)
    assert t["dragon"].first_rate == pytest.approx(2 / 3)
    assert t["dragon"].win_conversion == pytest.approx(1.0)     # M1, M3 both won
    assert t["baron"].win_conversion is None                    # TM1 never took baron
    assert "never_secured_on_defined_patches" in t["baron"].caveats
    assert t["void_grubs"].win_conversion == pytest.approx(0.0) # only M2, a loss
    assert t["baron"].patches == ["P1"]                         # patch awareness recorded
    assert t["void_grubs"].patches == ["P2"]


def test_objective_priority(tm1):
    # first_rate: dragon 2/3, first_blood 2/3, void_grubs 1/2, baron 0/0? baron 0/1 = 0.0
    # ties break alphabetically: dragon before first_blood
    assert tm1.objective_priority == ["dragon", "first_blood", "void_grubs", "baron"]


def test_first_blood_win_conversion(tm1):
    assert tm1.first_blood_win_conversion == pytest.approx(1.0)  # M1, M3 wins


def test_patch_splits(tm1):
    s = {p.patch: p for p in tm1.patch_splits}
    assert s["P1"].games == 1 and s["P1"].wins == 1 and s["P1"].win_rate == pytest.approx(1.0)
    assert s["P2"].games == 2 and s["P2"].wins == 1 and s["P2"].win_rate == pytest.approx(0.5)
    # patch-aware: baron share only under P1, void_grubs only under P2
    assert "baron" in s["P1"].objective_shares and "void_grubs" not in s["P1"].objective_shares
    assert "void_grubs" in s["P2"].objective_shares and "baron" not in s["P2"].objective_shares
    assert s["P1"].objective_shares["dragon"] == pytest.approx(0.5)
    assert s["P2"].objective_shares["first_blood"] == pytest.approx(0.5)


def test_side_tendency(tm1):
    assert tm1.blue_win_rate == pytest.approx(1.0)
    assert tm1.red_win_rate == pytest.approx(0.0)
    assert tm1.preferred_side == "blue"


def test_evidence_links(tm1):
    assert tm1.evidence_ids
    for o in tm1.objective_tendencies:
        if o.share is not None or o.win_conversion is not None:
            assert o.evidence_ids and o.match_ids
    for p in tm1.patch_splits:
        assert p.match_ids
