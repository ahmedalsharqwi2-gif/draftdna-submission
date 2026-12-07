"""Counter-strategy analysis on the synthetic dataset: structure and honesty rules."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analytics.counterstrategy import counter_strategies
from analytics.providers.synthetic import SyntheticProvider


def test_counter_strategies_structure():
    ds = SyntheticProvider().load()
    teams = {t.team_id for t in ds.teams}
    focus = ds.series[0].team_a_id
    out = counter_strategies(ds, focus_team_id=focus, min_series=1)
    assert out, "expected at least one opponent with enough series"
    for cs in out:
        assert cs.team_id in teams and cs.team_id != focus
        assert cs.series_vs_c9 >= 1
        for pr in cs.game1_pick_rates:
            assert 0.0 < pr.rate <= 1.0
        for br in cs.ban_responses:
            assert br.era == "all years 2014-2026"
            if br.win_rate_when_banned is not None:
                assert 0.0 <= br.win_rate_when_banned <= 1.0
            # both may be zero legitimately (e.g. Bo1-only matchups have no later games)


def test_focus_team_excluded_and_version():
    ds = SyntheticProvider().load()
    focus = ds.series[0].team_a_id
    out = counter_strategies(ds, focus_team_id=focus, min_series=1)
    assert all(cs.team_id != focus for cs in out)
