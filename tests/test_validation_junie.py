import hashlib

import pytest
from pydantic import ValidationError

from analytics import ANALYTICS_VERSION
from analytics.providers.base import Dataset
from analytics.schemas import (
    Champion,
    DataSourceType,
    DraftEvent,
    GoldSnapshot,
    Match,
    ObjectiveEvent,
    PatchMetadata,
    Player,
    PlayerMatchStats,
    PositionEvent,
    Role,
    Series,
    Team,
)
from analytics.validation import fingerprint, quality_report


def make_dataset(*, fearless=False, duration_s=100):
    ds = Dataset(source_type=DataSourceType.SYNTHETIC)
    ds.teams = [Team(team_id="A", name="Alpha"), Team(team_id="B", name="Beta")]
    ds.champions = [
        Champion(champion_id=champion_id, name=champion_id, roles=[Role.MID])
        for champion_id in ("C1", "C2", "C3")
    ]
    ds.patches = [PatchMetadata(patch="P1", objectives=["dragon"])]
    ds.series = [
        Series(
            series_id="S1",
            tournament_id="T1",
            team_a_id="A",
            team_b_id="B",
            best_of=3,
            fearless=fearless,
        )
    ]
    ds.matches = [
        Match(
            match_id="M1",
            series_id="S1",
            game_number=1,
            patch="P1",
            played_at="2026-01-01",
            duration_s=duration_s,
            blue_team_id="A",
            red_team_id="B",
            winner_team_id="A",
            source_type=DataSourceType.SYNTHETIC,
        )
    ]
    return ds


def issue_tuples(report):
    return [(issue["severity"], issue["code"], issue["ref"]) for issue in report["issues"]]


def make_blue_team_unknown(ds):
    ds.matches[0].blue_team_id = "NO_BLUE"
    ds.matches[0].winner_team_id = "B"


def test_fingerprint_is_deterministic_for_equal_datasets():
    assert fingerprint(make_dataset()) == fingerprint(make_dataset())


def test_fingerprint_of_empty_dataset_is_sha256_of_empty_bytes():
    empty = Dataset(source_type=DataSourceType.SYNTHETIC)
    assert fingerprint(empty) == hashlib.sha256(b"").hexdigest()


@pytest.mark.parametrize(
    ("collection", "row"),
    [
        ("teams", Team(team_id="A", name="Alpha")),
        ("players", Player(player_id="A1", handle="alpha", team_id="A", primary_role=Role.TOP)),
        ("champions", Champion(champion_id="C1", name="One", roles=[Role.MID])),
        ("patches", PatchMetadata(patch="P1", objectives=[])),
        (
            "series",
            Series(
                series_id="S1", tournament_id="T1", team_a_id="A", team_b_id="B", best_of=1
            ),
        ),
        (
            "matches",
            Match(
                match_id="M1", series_id="S1", game_number=1, patch="P1", played_at="2026-01-01",
                blue_team_id="A", red_team_id="B", source_type=DataSourceType.SYNTHETIC,
            ),
        ),
        (
            "stats",
            PlayerMatchStats(
                match_id="M1", player_id="A1", team_id="A", role=Role.TOP, champion_id="C1"
            ),
        ),
        (
            "drafts",
            DraftEvent(match_id="M1", order=1, team_id="A", action="pick", champion_id="C1"),
        ),
        ("objectives", ObjectiveEvent(match_id="M1", t_s=0, team_id="A", objective="dragon")),
        ("golds", GoldSnapshot(match_id="M1", t_s=0, team_id="A", gold=0)),
    ],
)
def test_fingerprint_includes_each_documented_collection(collection, row):
    ds = Dataset(source_type=DataSourceType.SYNTHETIC)
    before = fingerprint(ds)
    getattr(ds, collection).append(row)
    assert fingerprint(ds) != before


def test_fingerprint_is_sensitive_to_row_order_and_content():
    first = make_dataset()
    second = make_dataset()
    first.teams.append(Team(team_id="C", name="Gamma"))
    second.teams.append(Team(team_id="C", name="Gamma"))
    assert fingerprint(first) == fingerprint(second)

    second.teams.reverse()
    assert fingerprint(first) != fingerprint(second)

    second.teams.reverse()
    second.teams[0].name = "Changed"
    assert fingerprint(first) != fingerprint(second)


def test_fingerprint_raises_for_a_row_without_model_dump():
    ds = Dataset(source_type=DataSourceType.SYNTHETIC)
    ds.teams.append(object())
    with pytest.raises(AttributeError, match="model_dump"):
        fingerprint(ds)


def test_quality_report_for_empty_dataset_has_expected_pass_shape():
    ds = Dataset(source_type=DataSourceType.SYNTHETIC)
    report = quality_report(ds)

    assert report == {
        "analytics_version": ANALYTICS_VERSION,
        "dataset_fingerprint": fingerprint(ds),
        "source_type": "synthetic",
        "counts": {"matches": 0, "stats": 0, "drafts": 0, "objectives": 0},
        "errors": 0,
        "warnings": 0,
        "status": "pass",
        "issues": [],
        "unsupported_metrics": [
            "position heatmaps (no PositionEvent in dataset)",
            "ward clears (no VisionEvent in dataset)",
        ],
    }


def test_quality_report_clean_data_and_positions_have_no_issues_or_unsupported_metrics():
    ds = make_dataset()
    ds.positions.append(PositionEvent(match_id="M1", t_s=0, player_id="A1", x=0, y=1))
    ds.objectives.append(ObjectiveEvent(match_id="M1", t_s=100, team_id="A", objective="dragon"))
    ds.stats.append(
        PlayerMatchStats(
            match_id="M1", player_id="A1", team_id="A", role=Role.TOP, champion_id="C1",
            kills=0, deaths=0,
        )
    )

    report = quality_report(ds)
    assert report["status"] == "pass"
    assert report["issues"] == []
    assert report["errors"] == report["warnings"] == 0
    assert report["unsupported_metrics"] == []
    assert report["counts"] == {"matches": 1, "stats": 1, "drafts": 0, "objectives": 1}
    assert report["dataset_fingerprint"] == fingerprint(ds)


@pytest.mark.parametrize(
    ("mutation", "expected"),
    [
        (lambda ds: ds.matches.append(ds.matches[0].model_copy(deep=True)), [("error", "DUPLICATE_MATCH", "M1")]),
        (
            make_blue_team_unknown,
            [("error", "UNKNOWN_TEAM", "M1")],
        ),
        (lambda ds: setattr(ds.matches[0], "red_team_id", "A"), [("error", "SAME_TEAM_BOTH_SIDES", "M1")]),
        (lambda ds: setattr(ds.matches[0], "duration_s", None), [("warning", "MISSING_DURATION", "M1")]),
        (lambda ds: setattr(ds.matches[0], "winner_team_id", None), [("warning", "MISSING_OUTCOME", "M1")]),
        (
            lambda ds: setattr(ds.matches[0], "winner_team_id", "C"),
            [("error", "WINNER_NOT_PARTICIPANT", "M1")],
        ),
        (lambda ds: setattr(ds.matches[0], "patch", "P404"), [("error", "UNKNOWN_PATCH", "M1")]),
        (
            lambda ds: setattr(ds.matches[0], "series_id", "S404"),
            [("error", "UNKNOWN_SERIES", "M1")],
        ),
    ],
)
def test_quality_report_checks_match_integrity(mutation, expected):
    ds = make_dataset()
    mutation(ds)
    report = quality_report(ds)
    assert issue_tuples(report) == expected
    assert report["errors"] == sum(severity == "error" for severity, _, _ in expected)
    assert report["status"] == ("fail" if report["errors"] else "warn")


def test_quality_report_counts_duplicate_match_rows_and_references_match_id():
    ds = make_dataset()
    ds.matches.extend([ds.matches[0].model_copy(deep=True), ds.matches[0].model_copy(deep=True)])
    report = quality_report(ds)
    duplicate = next(issue for issue in report["issues"] if issue["code"] == "DUPLICATE_MATCH")
    assert duplicate == {
        "severity": "error",
        "code": "DUPLICATE_MATCH",
        "message": "match id appears 3 times",
        "ref": "M1",
    }


def test_quality_report_checks_drafts_for_unknown_duplicate_and_banned_picks():
    ds = make_dataset()
    ds.drafts = [
        DraftEvent(match_id="M1", order=1, team_id="A", action="pick", champion_id="UNKNOWN"),
        DraftEvent(match_id="M1", order=2, team_id="A", action="pick", champion_id="C1"),
        DraftEvent(match_id="M1", order=3, team_id="B", action="pick", champion_id="C1"),
        DraftEvent(match_id="M1", order=4, team_id="B", action="ban", champion_id="C1"),
    ]

    report = quality_report(ds)
    assert issue_tuples(report) == [
        ("error", "INVALID_CHAMPION", "M1"),
        ("error", "DUPLICATE_PICK", "M1"),
        ("error", "PICKED_BANNED", "M1"),
    ]
    assert report["status"] == "fail"


def test_quality_report_detects_fearless_repick_by_game_order_not_list_order():
    ds = make_dataset(fearless=True)
    second = ds.matches[0].model_copy(deep=True, update={"match_id": "M2", "game_number": 2})
    ds.matches = [second, ds.matches[0]]
    ds.drafts = [
        DraftEvent(match_id="M2", order=1, team_id="A", action="pick", champion_id="C1"),
        DraftEvent(match_id="M1", order=1, team_id="A", action="pick", champion_id="C1"),
    ]

    report = quality_report(ds)
    violation = next(issue for issue in report["issues"] if issue["code"] == "FEARLESS_VIOLATION")
    assert violation["severity"] == "error"
    assert violation["ref"] == "M2"
    assert violation["message"] == "re-picked in series: ['C1']"


def test_quality_report_allows_repeat_picks_in_non_fearless_series():
    ds = make_dataset(fearless=False)
    ds.matches.append(ds.matches[0].model_copy(deep=True, update={"match_id": "M2", "game_number": 2}))
    ds.drafts = [
        DraftEvent(match_id=match_id, order=1, team_id="A", action="pick", champion_id="C1")
        for match_id in ("M1", "M2")
    ]
    assert quality_report(ds)["issues"] == []


def test_quality_report_checks_objective_time_patch_rules_and_unknown_match_behavior():
    ds = make_dataset(duration_s=100)
    ds.objectives = [
        ObjectiveEvent(match_id="M1", t_s=100, team_id="A", objective="dragon"),
        ObjectiveEvent(match_id="M1", t_s=101, team_id="A", objective="dragon"),
        ObjectiveEvent(match_id="M1", t_s=0, team_id="A", objective="baron"),
        ObjectiveEvent(match_id="M404", t_s=200, team_id="A", objective="baron"),
    ]

    report = quality_report(ds)
    assert issue_tuples(report) == [
        ("error", "EVENT_AFTER_END", "M1"),
        ("warning", "OBJECTIVE_NOT_IN_PATCH", "M1"),
    ]
    assert report["issues"][0]["message"] == "dragon at 101s after game end"
    assert report["issues"][1]["message"] == "baron not defined for patch P1"
    assert report["counts"]["objectives"] == 4


def test_quality_report_warns_for_objective_with_unknown_patch_and_missing_duration_skips_end_check():
    ds = make_dataset(duration_s=None)
    ds.matches[0].patch = "P404"
    ds.objectives = [ObjectiveEvent(match_id="M1", t_s=10_000, team_id="A", objective="dragon")]

    report = quality_report(ds)
    assert issue_tuples(report) == [
        ("warning", "MISSING_DURATION", "M1"),
        ("error", "UNKNOWN_PATCH", "M1"),
        ("warning", "OBJECTIVE_NOT_IN_PATCH", "M1"),
    ]


@pytest.mark.parametrize(
    ("kills", "deaths"),
    [(None, 0), (0, None), (None, None)],
)
def test_quality_report_warns_when_either_kills_or_deaths_are_missing(kills, deaths):
    ds = make_dataset()
    ds.stats = [
        PlayerMatchStats(
            match_id="M1", player_id="A1", team_id="A", role=Role.TOP, champion_id="C1",
            kills=kills, deaths=deaths,
        )
    ]
    report = quality_report(ds)
    assert issue_tuples(report) == [("warning", "MISSING_KD", "M1")]
    assert report["warnings"] == 1
    assert report["status"] == "warn"


def test_quality_report_aggregates_error_and_warning_counts():
    ds = make_dataset()
    ds.matches[0].winner_team_id = None
    ds.matches[0].blue_team_id = "UNKNOWN"
    ds.stats = [
        PlayerMatchStats(
            match_id="M1", player_id="A1", team_id="A", role=Role.TOP, champion_id="C1"
        )
    ]
    report = quality_report(ds)
    assert report["errors"] == 1
    assert report["warnings"] == 2
    assert report["status"] == "fail"


def test_quality_report_raises_for_malformed_match_row():
    ds = make_dataset()
    ds.matches.append(object())
    with pytest.raises(AttributeError, match="match_id"):
        quality_report(ds)


def test_schema_rejects_malformed_rows_and_boundary_violations():
    with pytest.raises(ValidationError):
        Match(
            match_id="M1", series_id="S1", game_number=0, patch="P1", played_at="2026-01-01",
            blue_team_id="A", red_team_id="B", source_type=DataSourceType.SYNTHETIC,
        )
    with pytest.raises(ValidationError):
        DraftEvent(match_id="M1", order=21, team_id="A", action="pick", champion_id="C1")
    with pytest.raises(ValidationError):
        ObjectiveEvent(match_id="M1", t_s=-1, team_id="A", objective="dragon")
