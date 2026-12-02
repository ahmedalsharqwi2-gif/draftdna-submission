import sys, pathlib, shutil, json, os
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
import pytest
from analytics.ingest import ingest_files, verify_originals, UserFileProvider, IngestFailed
from analytics.providers.synthetic import SyntheticProvider
FIX = pathlib.Path(__file__).resolve().parents[3] / "data/demo/bad_fixtures"


def codes(r): return {i["code"] for i in r["issues"]}


def test_bad_fixtures_caught_and_originals_preserved(tmp_path):
    files = sorted(p for p in FIX.iterdir() if p.name != "README.txt")
    r = ingest_files(files, tmp_path)
    c = codes(r.report)
    assert {"UNSUPPORTED_TYPE", "MALFORMED_JSON", "EMPTY_FILE", "BAD_ENCODING", "DUPLICATE_COLUMN", "INVALID_VALUE",
            "UNKNOWN_COLUMN", "MISSING_REQUIRED", "ROW_NOT_OBJECT"} <= c, c
    assert r.report["status"] == "fail" and r.report["rows_rejected"] > 0
    assert r.report["files"] and len(r.manifest) == len(files)
    for p in files:   # byte-identical, every file including the invalid ones
        stored = [pathlib.Path(e["stored_as"]) for e in r.manifest if e["filename"] == p.name][0]
        assert stored.read_bytes() == p.read_bytes()
    assert verify_originals(tmp_path) == []


def test_tamper_detected(tmp_path):
    r = ingest_files([FIX / "matches.csv"], tmp_path)
    f = pathlib.Path(r.manifest[0]["stored_as"]); os.chmod(f, 0o644); f.write_bytes(b"x")
    assert verify_originals(tmp_path)[0]["problem"] == "modified"


def test_roundtrip_clean_json(tmp_path):
    src = pathlib.Path(__file__).resolve().parents[3] / "data/demo"
    names = ["teams", "players", "champions", "patches", "series", "matches", "stats", "drafts", "objectives", "golds"]
    r = ingest_files([src / f"{n}.json" for n in names], tmp_path)
    assert r.report["rows_rejected"] == 0
    assert len(r.dataset.matches) == len(SyntheticProvider().load().matches)
    assert "SOURCE_TYPE_MISMATCH" in codes(r.report)   # synthetic rows flagged inside user upload
    assert r.report["errors"] == 0


def test_missing_values_not_zeroed(tmp_path):
    p = tmp_path / "stats.csv"
    p.write_text("match_id,player_id,team_id,role,champion_id,kills\nM,P,T,top,C1,\n")
    r = ingest_files([p], tmp_path / "s")
    assert r.dataset.stats[0].kills is None and "MISSING_KD" in codes(r.report)


def test_pipe_lists_and_nonexistent(tmp_path):
    p = tmp_path / "champions.csv"
    p.write_text("champion_id,name,roles,tags\nC1,Fake,top|mid,engage|poke\n")
    r = ingest_files([p, tmp_path / "nope.csv"], tmp_path / "s")
    assert r.dataset.champions[0].roles[1].value == "mid" and "UNREADABLE_FILE" in codes(r.report)


def test_formula_prefixes_flagged_but_signed_numbers_pass(tmp_path):
    p = tmp_path / "teams.csv"
    p.write_text('team_id,name,is_synthetic\n"+SUM(A1:A2)",X,true\n-1,Neg,true\n@cmd,Y,true\n')
    r = ingest_files([p], tmp_path / "s")
    flags = [i for i in r.report["issues"] if i["code"] == "FORMULA_LIKE_CELL"]
    assert len(flags) == 2                       # the + and @ rows; the plain -1 number row is clean
    assert {t.team_id for t in r.dataset.teams} == {"+SUM(A1:A2)", "-1", "@cmd"}


def test_user_file_provider_raises_on_failed_ingest(tmp_path):
    p = tmp_path / "teams.json"; p.write_text("not json")
    prov = UserFileProvider([p], tmp_path / "s")
    with pytest.raises(IngestFailed) as ei:
        prov.load()
    assert ei.value.result.report["status"] == "fail" and ei.value.result.report["errors"] > 0
    assert prov.last is ei.value.result          # full report + manifest stay reachable


def test_user_file_provider_returns_dataset_on_warn_or_pass(tmp_path):
    p = tmp_path / "teams.csv"
    p.write_text("team_id,name,is_synthetic\nT1,Alpha,true\n")
    ds = UserFileProvider([p], tmp_path / "s").load()
    assert [t.team_id for t in ds.teams] == ["T1"]
