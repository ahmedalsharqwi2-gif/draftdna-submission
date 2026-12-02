import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import copy
from analytics.providers.synthetic import SyntheticProvider
from analytics.validation import quality_report, fingerprint
from analytics.schemas import *


def test_deterministic():
    assert fingerprint(SyntheticProvider().load()) == fingerprint(SyntheticProvider().load())
    assert fingerprint(SyntheticProvider(seed=1).load()) != fingerprint(SyntheticProvider().load())


def test_clean_synthetic_passes():
    r = quality_report(SyntheticProvider().load())
    assert r["errors"] == 0, r["issues"][:5]
    assert r["source_type"] == "synthetic"


def test_all_synthetic_labelled():
    ds = SyntheticProvider().load()
    assert all(t.is_synthetic for t in ds.teams) and all(m.source_type == DataSourceType.SYNTHETIC for m in ds.matches)


def test_detects_duplicate_match_and_missing_fields():
    ds = SyntheticProvider().load()
    ds.matches.append(copy.deepcopy(ds.matches[0]))
    ds.matches[1].duration_s = None
    codes = {i["code"] for i in quality_report(ds)["issues"]}
    assert {"DUPLICATE_MATCH", "MISSING_DURATION"} <= codes


def test_detects_invalid_champion_and_event_after_end():
    ds = SyntheticProvider().load()
    ds.drafts[0].champion_id = "NOPE"
    ds.objectives[0].t_s = 99999
    codes = {i["code"] for i in quality_report(ds)["issues"]}
    assert {"INVALID_CHAMPION", "EVENT_AFTER_END"} <= codes


def test_detects_fearless_violation():
    ds = SyntheticProvider().load()
    ser = next(s for s in ds.series if s.fearless)
    ms = [m for m in ds.matches if m.series_id == ser.series_id]
    first = next(e for e in ds.drafts if e.match_id == ms[0].match_id and e.action == "pick")
    tgt = next(e for e in ds.drafts if e.match_id == ms[1].match_id and e.action == "pick")
    tgt.champion_id = first.champion_id
    assert "FEARLESS_VIOLATION" in {i["code"] for i in quality_report(ds)["issues"]}
