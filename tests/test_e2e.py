"""End-to-end: demo data files -> ingest -> quality report -> provider contract. SYNTHETIC data only.
Smoke-tests the merged downstream streams (analytics.scouting, analytics.draft, analytics.fingerprint)."""
import importlib, json, shutil
import pytest
from pathlib import Path
from analytics.schemas import DataSourceType
from analytics.providers.base import DataProvider, Dataset
from analytics.providers.synthetic import SyntheticProvider
from analytics.ingest.pipeline import ingest_files, verify_originals, UserFileProvider
from analytics.validation import fingerprint, quality_report

DEMO = Path(__file__).resolve().parents[1] / "data" / "demo"
ENT = ["teams", "players", "champions", "patches", "series", "matches", "stats", "drafts", "objectives", "golds"]


def test_demo_dir_is_labelled_synthetic():
    assert "SYNTHETIC" in (DEMO / "SYNTHETIC_DATA_NOTICE.txt").read_text().upper()


def test_full_pipeline(tmp_path):
    files = [DEMO / f"{e}.json" for e in ENT if (DEMO / f"{e}.json").exists()]
    assert len(files) >= 8
    prov = UserFileProvider(files, tmp_path / "store")
    assert isinstance(prov, DataProvider)
    ds = prov.load()
    assert isinstance(ds, Dataset) and ds.matches and ds.drafts
    rep = prov.last.report
    assert rep["errors"] == 0, rep["issues"][:5]
    assert verify_originals(tmp_path / "store") == []
    # user upload is never silently relabelled as synthetic or official
    assert ds.source_type == DataSourceType.USER_FILE
    assert (tmp_path / "store" / "quality_report.json").exists()


def test_user_file_and_synthetic_agree_on_content(tmp_path):
    ds = ingest_files([DEMO / f"{e}.json" for e in ENT if (DEMO / f"{e}.json").exists()], tmp_path).dataset
    syn = SyntheticProvider().load()
    assert len(ds.matches) == len(syn.matches) and len(ds.drafts) == len(syn.drafts)


def test_bad_fixtures_are_reported_not_repaired(tmp_path):
    bad = sorted((DEMO / "bad_fixtures").glob("*.csv")) + sorted((DEMO / "bad_fixtures").glob("*.json"))
    r = ingest_files(bad, tmp_path)
    assert r.report["status"] == "fail" and r.report["errors"] > 0
    assert verify_originals(tmp_path) == []


def test_fingerprint_changes_when_data_changes():
    a = SyntheticProvider().load(); b = SyntheticProvider().load()
    b.matches[0].duration_s = (b.matches[0].duration_s or 0) + 1
    assert fingerprint(a) != fingerprint(b)


# Real module names of the merged downstream streams. The old placeholders
# ("analytics.drafting", "analytics.evidence") never existed; the evidence-linked
# layer is analytics.fingerprint (every axis keeps its evidence ids).
@pytest.mark.parametrize("mod", ["analytics.scouting", "analytics.draft", "analytics.fingerprint"])
def test_optional_layers(mod):
    """Smoke-test the merged downstream streams."""
    try:
        m = importlib.import_module(mod)
    except ModuleNotFoundError:
        pytest.skip(f"{mod} not merged yet")
    assert m is not None
