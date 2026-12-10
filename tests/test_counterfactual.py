from __future__ import annotations

import pytest

from analytics.draft import DraftEngine
from analytics.draft.counterfactual import counterfactuals
from analytics.draft.engine import ALREADY_PICKED, FEARLESS_LOCKED, PICKED_BANNED
from analytics.draft.recommender import recommend
from analytics.providers.base import Dataset
from analytics.schemas import Champion, DataSourceType, Role


TARGET = "TARGET"
SUBSTITUTE = "MID_SUBSTITUTE"


@pytest.fixture
def champions():
    pool = [
        Champion(champion_id=TARGET, name="Target", roles=[Role.MID], tags=["engage", "magic"]),
        Champion(champion_id=SUBSTITUTE, name="Mid substitute", roles=[Role.MID], tags=["engage"]),
        Champion(champion_id="MID_OTHER", name="Other mid", roles=[Role.MID], tags=["magic"]),
        Champion(champion_id="SUPPORT", name="Support", roles=[Role.SUPPORT], tags=["engage", "magic"]),
    ]
    return {champion.champion_id: champion for champion in pool}


@pytest.fixture
def dataset():
    return Dataset(source_type=DataSourceType.SYNTHETIC)


def _engine(champions, *, fearless=False):
    return DraftEngine(
        champions=champions,
        series_id="series",
        session_id="session",
        team_ids=("A", "B"),
        fearless=fearless,
    )


@pytest.mark.parametrize(
    ("action", "expected_reason"),
    [("ban", PICKED_BANNED), ("pick", ALREADY_PICKED)],
)
def test_banned_or_picked_champion_is_hypothetical_not_recommended(
    champions, dataset, action, expected_reason
):
    engine = _engine(champions)
    getattr(engine, action)("A", TARGET)

    recommendations, _ = recommend(engine, dataset, "A", role=Role.MID, top_n=10)
    results = counterfactuals(engine, dataset, "A", role=Role.MID)

    assert TARGET not in {recommendation.champion_id for recommendation in recommendations}
    counterfactual = next(result for result in results if result.champion_id == TARGET)
    assert counterfactual.unavailable_reason == expected_reason
    assert counterfactual.hypothetical_score > 0


def test_fearless_locked_champion_is_hypothetical_not_recommended(champions, dataset):
    engine = _engine(champions, fearless=True)
    engine.pick("A", TARGET)
    engine.new_game()

    recommendations, _ = recommend(engine, dataset, "A", role=Role.MID, top_n=10)
    results = counterfactuals(engine, dataset, "A", role=Role.MID)

    assert TARGET not in {recommendation.champion_id for recommendation in recommendations}
    counterfactual = next(result for result in results if result.champion_id == TARGET)
    assert counterfactual.unavailable_reason == FEARLESS_LOCKED
    assert counterfactual.hypothetical_score > 0


def test_nearest_substitute_is_available_and_matches_requested_role(champions, dataset):
    engine = _engine(champions)
    engine.ban("A", TARGET)

    results = counterfactuals(engine, dataset, "A", role=Role.MID)
    counterfactual = next(result for result in results if result.champion_id == TARGET)
    available_mid = set(engine.available(Role.MID.value))

    assert counterfactual.substitute_id is not None
    assert counterfactual.substitute_id in available_mid
    assert Role.MID in champions[counterfactual.substitute_id].roles