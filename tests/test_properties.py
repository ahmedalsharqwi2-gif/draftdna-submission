"""Property tests (hypothesis). SYNTHETIC data only."""
import csv, io, json
from hypothesis import given, settings, strategies as st
from analytics.schemas import *
from analytics.providers.synthetic import SyntheticProvider
from analytics.validation import fingerprint, quality_report
from analytics.ingest.pipeline import ingest_files, verify_originals

SET = settings(max_examples=60, deadline=None)
txt = st.text(min_size=1, max_size=20)

# Team-id strategy: draw from a CSV-safe ASCII alphabet directly, then strip,
# instead of filtering general text (the old filter kept <1% of draws and
# tripped Hypothesis's filter_too_much health check). Uniqueness is applied to
# the stripped value, matching what the ingest row will contain.
team_id_txt = st.text(
    alphabet=st.characters(codec="ascii", blacklist_categories=("Cc",), blacklist_characters=',"'),
    min_size=1,
    max_size=20,
).map(str.strip).filter(lambda s: s != "")


@SET
@given(st.integers(0, 10**6))
def test_synthetic_deterministic_and_labelled(seed):
    a = SyntheticProvider(seed=seed, n_series=2).load()
    b = SyntheticProvider(seed=seed, n_series=2).load()
    assert fingerprint(a) == fingerprint(b)
    assert all(t.is_synthetic for t in a.teams)
    assert all(m.source_type == DataSourceType.SYNTHETIC for m in a.matches)
    assert quality_report(a)["errors"] == 0


@SET
@given(st.one_of(st.integers(max_value=0), st.integers(min_value=8)))
def test_best_of_bounds_rejected(n):
    try:
        Series(series_id="s", tournament_id="t", team_a_id="a", team_b_id="b", best_of=n)
    except Exception:
        return
    raise AssertionError("best_of out of range accepted")


@SET
@given(st.floats(allow_nan=False, allow_infinity=False).filter(lambda x: x < 0 or x > 1))
def test_normalized_coordinates_enforced(x):
    try:
        PositionEvent(match_id="m", t_s=0, player_id="p", x=x, y=0.5)
    except Exception:
        return
    raise AssertionError("coordinate outside [0,1] accepted")


@SET
@given(st.integers(max_value=-1))
def test_negative_stats_rejected(n):
    try:
        PlayerMatchStats(match_id="m", player_id="p", team_id="t", role="top", champion_id="c", kills=n)
    except Exception:
        return
    raise AssertionError("negative kills accepted")


def test_missing_stats_stay_none():
    s = PlayerMatchStats(match_id="m", player_id="p", team_id="t", role="top", champion_id="c")
    assert s.kills is None and s.gold is None and s.vision_score is None


@SET
@given(st.dictionaries(st.text(max_size=8), st.text(max_size=8), max_size=4))
def test_extra_fields_forbidden(extra):
    extra = {k: v for k, v in extra.items() if k not in ("team_id", "name", "is_synthetic")}
    if not extra:
        return
    try:
        Team(team_id="t", name="n", **{k: v for k, v in extra.items() if k.isidentifier()}) if all(k.isidentifier() for k in extra) else Team.model_validate({"team_id": "t", "name": "n", **extra})
    except Exception:
        return
    raise AssertionError("unknown field accepted")


@SET
@given(st.binary(max_size=2000), st.sampled_from(["teams", "matches", "drafts", "stats", "bogus"]),
       st.sampled_from([".csv", ".json", ".txt", ""]))
def test_ingest_never_crashes_and_preserves_originals(tmp_path_factory, data, stem, ext):
    d = tmp_path_factory.mktemp("p")
    f = d / f"{stem}{ext}"; f.write_bytes(data)
    r = ingest_files([f], d / "store")
    assert r.report["status"] in ("pass", "warn", "fail")
    assert verify_originals(d / "store") == []
    assert f.read_bytes() == data                       # input untouched


@SET
@given(st.lists(st.tuples(team_id_txt, st.booleans()), min_size=1, max_size=8, unique_by=lambda t: t[0]))
def test_ingest_accepts_valid_team_rows_roundtrip(tmp_path_factory, rows):
    d = tmp_path_factory.mktemp("q")
    buf = io.StringIO(); w = csv.writer(buf); w.writerow(["team_id", "name", "is_synthetic"])
    ids = [r[0].strip() for r in rows]
    for (i, syn) in rows: w.writerow([i.strip(), "Team " + i.strip(), str(syn).lower()])
    (d / "teams.csv").write_text(buf.getvalue())
    r = ingest_files([d / "teams.csv"], d / "s")
    assert [t.team_id for t in r.dataset.teams] == ids
    assert [t.is_synthetic for t in r.dataset.teams] == [s for _, s in rows]
