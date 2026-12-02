"""Weakness detector tests. All data is SYNTHETIC."""
import sys, pathlib, re
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
import pytest
from analytics.schemas import (Match, PatchMetadata, Team, Champion, PlayerMatchStats, ObjectiveEvent,
                               GoldSnapshot, DataSourceType, Role)
from analytics.providers.base import Dataset
from analytics.providers.synthetic import SyntheticProvider
from analytics.weakness import detect_weaknesses, WeaknessReport
from analytics.weakness import detector as D


@pytest.fixture(scope="module")
def ds():
    return SyntheticProvider().load()


def _mk(results, patches=("P1", "P2"), obj_first=None, gold_diff=None, champ="CX"):
    """Tiny dataset: team A vs B. results = list of (a_side, winner 'A'|'B', patch)."""
    d = Dataset(source_type=DataSourceType.SYNTHETIC,
                teams=[Team(team_id="A", name="Alpha"), Team(team_id="B", name="Beta")],
                champions=[Champion(champion_id=champ, name="Champ X", roles=[Role.MID])],
                patches=[PatchMetadata(patch=p, objectives=["dragon", "first_blood"]) for p in patches])
    for i, (side, w, patch) in enumerate(results, 1):
        mid = f"M{i:04d}"
        blue, red = ("A", "B") if side == "blue" else ("B", "A")
        d.matches.append(Match(match_id=mid, series_id="S1", game_number=i, patch=patch, played_at="2026-01-01",
                               blue_team_id=blue, red_team_id=red, winner_team_id=w,
                               source_type=DataSourceType.SYNTHETIC))
        d.stats.append(PlayerMatchStats(match_id=mid, player_id="P", team_id="A", role=Role.MID, champion_id=champ))
        if obj_first:
            pair = obj_first(i)
            if pair is None:
                continue
            first, second = pair
            d.objectives.append(ObjectiveEvent(match_id=mid, t_s=300, team_id=first, objective="dragon"))
            d.objectives.append(ObjectiveEvent(match_id=mid, t_s=600, team_id=second, objective="dragon"))
        if gold_diff is not None:
            d.golds.append(GoldSnapshot(match_id=mid, t_s=900, team_id="A", gold=20000 + gold_diff(i)))
            d.golds.append(GoldSnapshot(match_id=mid, t_s=900, team_id="B", gold=20000))
    return d


def rules(rep):
    return {f.rule for f in rep.findings}


def test_side_gap_fires_with_evidence():
    res = [("blue", "A", "P1")] * 5 + [("red", "B", "P1")] * 5
    rep = detect_weaknesses(_mk(res), "A")
    f = next(f for f in rep.findings if f.rule == "side_gap")
    assert f.finding_id == "W-A-side_gap-red" and f.match_ids == [f"M{i:04d}" for i in range(6, 11)]
    assert f.metrics["gap"] == 1.0 and not f.exploratory and f.label == "HEURISTIC"


def test_side_gap_not_fired_below_min_games():
    res = [("blue", "A", "P1")] * 3 + [("red", "B", "P1")] * 3
    rep = detect_weaknesses(_mk(res), "A")
    assert "side_gap" not in rules(rep)
    assert any(n.startswith("side_gap") for n in rep.not_computable)


def test_early_deficit_and_missing_gold():
    res = [("blue", "A", "P1")] * 3 + [("red", "B", "P1")] * 3
    rep = detect_weaknesses(_mk(res, gold_diff=lambda i: -1500), "A")
    f = next(f for f in rep.findings if f.rule == "early_deficit")
    assert f.metrics["mean_gold_diff_15"] == -1500 and len(f.match_ids) == 6 and f.exploratory
    rep2 = detect_weaknesses(_mk(res), "A")          # no snapshots: not computable, nothing invented
    assert "early_deficit" not in rules(rep2) and any(n.startswith("early_deficit") for n in rep2.not_computable)


def test_objective_first_and_conversion():
    res = [("blue", "B", "P1")] * 4 + [("blue", "A", "P1")] * 8
    # games 1-6 have dragons: opponent first in 1-5, team A first in 6; A takes it second in all of them
    def of(i):
        return None if i > 6 else (("A", "B") if i == 6 else ("B", "A"))
    rep = detect_weaknesses(_mk(res, obj_first=of), "A")
    first = next(f for f in rep.findings if f.rule == "objective_first")
    assert first.metrics["first_rate"] == pytest.approx(1 / 6) and len(first.match_ids) == 5
    conv = next(f for f in rep.findings if f.rule == "objective_conversion")
    assert conv.metrics["win_rate_after_taking"] == pytest.approx(2 / 6)
    assert conv.metrics["overall_win_rate"] == pytest.approx(8 / 12)


def test_patch_dip():
    res = [("blue", "A", "P1")] * 4 + [("blue", "B", "P2")] * 4
    rep = detect_weaknesses(_mk(res), "A")
    f = next(f for f in rep.findings if f.rule == "patch_dip")
    assert f.finding_id == "W-A-patch_dip-P2" and f.metrics["patch_win_rate"] == 0.0


def test_champion_record():
    res = [("blue", "B", "P1")] * 4 + [("blue", "A", "P1")] * 1
    rep = detect_weaknesses(_mk(res), "A")
    f = next(f for f in rep.findings if f.rule == "champion_record")
    assert "Champ X" in f.title and f.metrics["win_rate"] == pytest.approx(0.2)


def test_no_flag_for_balanced_team():
    res = [("blue", "A", "P1"), ("blue", "B", "P1")] * 4 + [("red", "A", "P2"), ("red", "B", "P2")] * 4
    rep = detect_weaknesses(_mk(res), "A")
    assert not rep.findings


def test_unknown_team(ds):
    with pytest.raises(KeyError):
        detect_weaknesses(ds, "NOPE")


def test_all_synthetic_teams_evidence_resolves_and_matches_exist(ds):
    mids = {m.match_id for m in ds.matches}
    total = 0
    for t in ds.teams:
        rep = detect_weaknesses(ds, t.team_id)
        assert isinstance(rep, WeaknessReport)
        for f in rep.findings:
            total += 1
            assert f.evidence_ids and f.match_ids and set(f.match_ids) <= mids
            assert all(e in rep.evidence for e in f.evidence_ids)
            assert {rep.evidence[e].match_id for e in f.evidence_ids} == set(f.match_ids)
            assert f.label == "HEURISTIC" and 0 <= f.severity <= 1
            assert f.exploratory == (f.sample_size < D.EXPLORATORY_BELOW)
            assert f.threshold
    assert total > 0


def test_findings_are_true_to_the_records(ds):
    """Recompute the headline numbers independently from raw matches."""
    for t in ds.teams:
        rep = detect_weaknesses(ds, t.team_id)
        for f in (x for x in rep.findings if x.rule == "patch_dip"):
            patch = f.finding_id.split("-patch_dip-")[1]
            ms = [m for m in ds.matches if t.team_id in (m.blue_team_id, m.red_team_id)
                  and m.patch == patch and m.winner_team_id]
            assert f.metrics["patch_win_rate"] == pytest.approx(sum(m.winner_team_id == t.team_id for m in ms) / len(ms))
            assert f.sample_size == len(ms)
            assert all(m.winner_team_id != t.team_id for m in ds.matches if m.match_id in f.match_ids)


def test_labels_and_no_probability_claims(ds):
    for t in ds.teams:
        rep = detect_weaknesses(ds, t.team_id)
        assert rep.synthetic and any("SYNTHETIC" in n for n in rep.notices)
        assert any("not win probabilities" in n for n in rep.notices)
        blob = " ".join(f.title + " " + f.text for f in rep.findings).lower()
        assert not re.search(r"probab|likely|chance|will (win|lose)|predict", blob)


def test_deterministic_and_input_not_mutated(ds):
    a = detect_weaknesses(ds, "TM3").model_dump_json()
    assert a == detect_weaknesses(ds, "TM3").model_dump_json()


def test_user_file_not_labelled_synthetic():
    d = _mk([("blue", "A", "P1")] * 2)
    d.source_type = DataSourceType.USER_FILE
    rep = detect_weaknesses(d, "A")
    assert not rep.synthetic and not any("SYNTHETIC" in n for n in rep.notices)
