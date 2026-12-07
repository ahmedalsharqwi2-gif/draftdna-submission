import csv
import json

import pytest

from analytics.fingerprint import build_fingerprint
from analytics.macro import macro_tendencies
from analytics.metrics import compute_team_metrics
from analytics.providers.base import Dataset
from analytics.providers.jsondir import JsonDirProvider
from analytics.schemas import (
    DataSourceType,
    Match,
    ObjectiveEvent,
    PatchMetadata,
    Team,
    TeamMatchStats,
)
from scripts.import_oracles_elixir import team_match_stats_from_row


def _dataset(with_events=True):
    ds = Dataset(source_type=DataSourceType.PUBLIC_DATASET)
    ds.teams = [Team(team_id="A", name="Team Alpha"), Team(team_id="B", name="Team Beta")]
    ds.patches = [PatchMetadata(
        patch="P1", objectives=["first_blood", "dragon", "herald", "baron", "turret"])]
    for i, winner in ((1, "A"), (2, "B")):
        mid = f"M{i}"
        ds.matches.append(Match(
            match_id=mid, series_id=f"S{i}", game_number=1, patch="P1",
            played_at="2026-01-01", blue_team_id="A", red_team_id="B",
            winner_team_id=winner, source_type=DataSourceType.PUBLIC_DATASET))
        ds.teamstats.extend([
            TeamMatchStats(
                match_id=mid, team_id="A", first_blood=True, first_dragon=True,
                first_herald=True, first_baron=True, first_tower=True,
                gold_diff_10=100 if i == 1 else 300,
                dragons=2 if i == 1 else 5, opp_dragons=1 if i == 1 else 0,
                heralds=1 if i == 1 else 0, opp_heralds=0 if i == 1 else 1,
                barons=0 if i == 1 else 1, opp_barons=1 if i == 1 else 0,
                towers=3 if i == 1 else 4, opp_towers=2 if i == 1 else 1),
            TeamMatchStats(
                match_id=mid, team_id="B", first_blood=False, first_dragon=False,
                first_herald=False, first_baron=False, first_tower=False,
                gold_diff_10=-100 if i == 1 else -300,
                dragons=1 if i == 1 else 0, opp_dragons=2 if i == 1 else 5,
                heralds=0 if i == 1 else 1, opp_heralds=1 if i == 1 else 0,
                barons=1 if i == 1 else 0, opp_barons=0 if i == 1 else 1,
                towers=2 if i == 1 else 1, opp_towers=3 if i == 1 else 4),
        ])
    if with_events:
        # M2's events override its contradictory team-level values, per objective.
        ds.objectives.extend([
            ObjectiveEvent(match_id="M2", t_s=100, team_id="B", objective="first_blood"),
            ObjectiveEvent(match_id="M2", t_s=200, team_id="B", objective="dragon"),
        ])
    return ds


def _index(ds, team="A"):
    return {f"{m.metric_id}|{m.scope}": m for m in compute_team_metrics(ds, team)}


def test_team_match_stats_optional_fields_default_to_none():
    stats = TeamMatchStats(match_id="M1", team_id="A")
    for name in (
        "first_blood", "first_dragon", "first_herald", "first_baron", "first_tower",
        "gold_diff_10", "dragons", "opp_dragons", "heralds", "opp_heralds",
        "barons", "opp_barons", "towers", "opp_towers",
    ):
        assert getattr(stats, name) is None


def test_json_dir_provider_loads_teamstats(tmp_path):
    rows = [TeamMatchStats(match_id="M1", team_id="A", dragons=2).model_dump(mode="json")]
    (tmp_path / "teamstats.json").write_text(json.dumps(rows))

    ds = JsonDirProvider(tmp_path).load()

    assert len(ds.teamstats) == 1
    assert ds.teamstats[0].dragons == 2
    assert ds.teamstats[0].opp_dragons is None


def test_oracles_elixir_teamstats_mapping_from_two_row_csv_fixture():
    fixture = __import__("pathlib").Path(__file__).parent / "fixtures" / "oe_teamstats_fixture.csv"
    with fixture.open(newline="") as source:
        rows = list(csv.DictReader(source))

    stats = [team_match_stats_from_row("OE-GAME-1", row["teamname"], row) for row in rows]

    assert stats[0].first_blood is True and stats[0].first_herald is False
    assert stats[0].gold_diff_10 == 125 and stats[0].dragons == 2
    assert stats[0].opp_dragons == 1 and stats[0].towers == 3
    assert stats[1].first_blood is False and stats[1].first_tower is False
    assert stats[1].gold_diff_10 is None
    assert stats[1].heralds is None and stats[1].opp_heralds == 1


def test_teamstats_metrics_fallback_and_event_precedence():
    metrics = _index(_dataset())

    assert metrics["first_blood_rate|all"].value == pytest.approx(0.5)
    assert any(e.ref == "team_stats:first_blood" for e in metrics["first_blood_rate|all"].evidence)
    assert metrics["gold_diff_10|all"].value == pytest.approx(200)
    assert all(e.ref == "team_stats:gold_diff_10" for e in metrics["gold_diff_10|all"].evidence)

    dragon_share = metrics["objective_share|all:dragon"]
    assert dragon_share.value == pytest.approx(0.5)  # M1 fallback counts + M2 event
    assert {e.ref for e in dragon_share.evidence} == {"team_stats:dragon_counts", "objective:dragon"}
    dragon_first = metrics["first_objective_rate|all:dragon"]
    assert dragon_first.value == pytest.approx(0.5)
    assert {e.ref for e in dragon_first.evidence} == {"team_stats:first_dragon", "objective:dragon"}

    for objective, count_field in (("herald", "heralds"), ("baron", "barons"), ("tower", "towers")):
        share = metrics[f"objective_share|all:{objective}"]
        first = metrics[f"first_objective_rate|all:{objective}"]
        assert share.value is not None, count_field
        assert all(e.ref == f"team_stats:{objective}_counts" for e in share.evidence)
        assert first.value == pytest.approx(1.0)
        assert all(e.ref == f"team_stats:first_{objective}" for e in first.evidence)


def test_fingerprint_uses_gold_diff_10_with_explicit_caveat():
    axis = build_fingerprint(_dataset(with_events=False), "A").axes["early_aggression"]

    assert "gold_diff_10_norm" in axis.components
    assert "gold_diff_15_norm" not in axis.components
    assert "gold_diff_at_10" in axis.caveats


def test_macro_win_conversion_uses_teamstats_first_flags():
    tendencies = macro_tendencies(_dataset(with_events=False), "A")
    by_objective = {t.objective: t for t in tendencies.objective_tendencies}

    for objective in ("dragon", "herald", "baron", "tower"):
        tendency = by_objective[objective]
        assert tendency.win_conversion == pytest.approx(0.5)
        assert tendency.matches_with_events == 2
        assert any(f"team_stats:first_{objective}" in evidence for evidence in tendency.evidence_ids)