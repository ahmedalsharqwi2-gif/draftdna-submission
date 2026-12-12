"""Ban recommendations must be counted from recorded bans, never a placeholder.

The web draft tool exposes a pick/ban toggle. A ban list that returns 0.0 for every
champion and sorts alphabetically is a dead control, so these tests pin the behaviour
that replaced it: a frequency counted from the dataset's own recorded bans, ranked,
with the count and the denominator carried in the caveat.
"""
from analytics.providers.synthetic import SyntheticProvider
from analytics.service import ban_frequency, recommend_for_session


def _dataset():
    return SyntheticProvider().load()


def _series_with_prior_games(ds):
    """A series whose bans are visible inside the pre-match window the app now uses."""
    from analytics.service import series_first_game_date
    for ser in ds.series:
        cut = series_first_game_date(ds, ser.series_id)
        if cut and any(m.played_at < cut for m in ds.matches):
            return ser
    raise AssertionError("fixture has no series with earlier games")


def test_ban_frequency_counts_recorded_bans():
    ds = _dataset()
    counts, evidence, games = ban_frequency(ds)
    recorded = sum(1 for d in ds.drafts if d.action == "ban")
    assert games == len({m.match_id for m in ds.matches})
    assert sum(counts.values()) == recorded
    assert all(len(ids) <= 5 for ids in evidence.values())


def test_ban_recommendations_are_ranked_frequencies():
    ds = _dataset()
    series = _series_with_prior_games(ds)
    recs = recommend_for_session(ds, "t", series.series_id, False, [], "ban", 5)
    assert recs, "the synthetic dataset has recorded bans"
    scores = [r.score for r in recs]
    assert scores == sorted(scores, reverse=True)
    assert all(0.0 < r.score <= 100.0 for r in recs)
    assert all(r.action == "ban" for r in recs)
    assert all(r.evidence_ids for r in recs), "every ban recommendation cites recorded games"
    assert all("banned in" in r.caveats[0] for r in recs)
    assert not any("not implemented" in c for r in recs for c in r.caveats)


def test_ban_recommendations_skip_used_champions():
    ds = _dataset()
    series = _series_with_prior_games(ds)
    first = recommend_for_session(ds, "t", series.series_id, False, [], "ban", 3)
    assert first
    taken = first[0].champion_id
    again = recommend_for_session(ds, "t", series.series_id, False, [taken], "ban", 3)
    assert taken not in [r.champion_id for r in again]
