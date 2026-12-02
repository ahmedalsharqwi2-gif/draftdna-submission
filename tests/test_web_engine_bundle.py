import sys, pathlib, zipfile, json
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/web/scripts"))
# noinspection PyUnresolvedReferences (path inserted above; silences IDE-only warning)
import build_engine_bundle as B


def test_engine_zip_matches_sources():
    z = zipfile.ZipFile(ROOT / "apps/web/public/engine/analytics.zip")
    names = {rel.as_posix() for rel, _ in B.files()}
    assert set(z.namelist()) == names, "run apps/web/scripts/build_engine_bundle.py"
    for rel, p in B.files():
        assert z.read(rel.as_posix()) == p.read_bytes(), f"stale: {rel}"


def test_precomputed_matches_engine_and_respects_fearless():
    from analytics.providers.synthetic import SyntheticProvider
    from analytics.service import recommend_for_session
    ds = SyntheticProvider().load()
    d = json.loads((ROOT / "apps/web/public/data/draft-precomputed.json").read_text())
    assert "not live" in d["label"] and d["states"]
    for st in d["states"][:20]:
        live = recommend_for_session(ds, "pre", st["series_id"], st["fearless"], st["used"], "pick", 10)
        assert [r["champion_id"] for r in st["recs"]] == [r.champion_id for r in live]
        if st["fearless"]:
            assert not (set(st["used"]) & {r["champion_id"] for r in st["recs"]})
