"""The shipped static-analysis.json must equal fresh engine output (rebuild with apps/web/scripts/build_static_analysis.py)."""
import json
from pathlib import Path
from analytics.providers.synthetic import SyntheticProvider
from analytics.briefing import build_briefing
from analytics.analyst import explainer
from analytics.rosterfit import rank_players_for_champion

P = Path(__file__).resolve().parents[1] / "apps/web/public/data/static-analysis.json"
DS = SyntheticProvider().load()
S = json.loads(P.read_text())


def test_covers_every_team_and_champion():
    teams = {t.team_id for t in DS.teams}
    assert set(S["briefing"]) == set(S["analyst"]) == set(S["champion_fit"]) == teams
    assert all(set(v) == {c.champion_id for c in DS.champions} for v in S["champion_fit"].values())
    assert "not live" in S["label"]


def test_briefing_and_analyst_match_engine():
    for t in DS.teams:
        assert S["briefing"][t.team_id] == json.loads(build_briefing(DS, t.team_id).model_dump_json())
        assert S["analyst"][t.team_id] == json.loads(explainer.explain(DS, t.team_id).model_dump_json())


def test_champion_fit_sample_matches_engine():
    for t in DS.teams[:2]:
        for c in DS.champions[:5]:
            got = [json.loads(x.model_dump_json()) for x in rank_players_for_champion(DS, t.team_id, c.champion_id)]
            assert S["champion_fit"][t.team_id][c.champion_id] == got
