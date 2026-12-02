import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from analytics.providers.synthetic import SyntheticProvider
from analytics.validation import quality_report
out = pathlib.Path(__file__).resolve().parents[1] / "data" / "demo"
prov = SyntheticProvider()
ds = prov.load()
for name in ("teams", "players", "champions", "patches", "series", "matches", "stats", "drafts", "objectives", "golds"):
    (out / f"{name}.json").write_text(json.dumps([r.model_dump(mode="json") for r in getattr(ds, name)], indent=1))
rep = quality_report(ds)
(out / "quality_report.json").write_text(json.dumps(rep, indent=1))
(out / "SYNTHETIC_DATA_NOTICE.txt").write_text("SYNTHETIC DEMONSTRATION DATA. Fictional teams, players and champions. Not real match results.\n")
print(rep["status"], rep["counts"], rep["dataset_fingerprint"][:16])
# Disclosed contradictory-records demo: same generator, deterministic, documented
# in docs/DATA_PROVENANCE.md. The clean dataset above is never affected.
demo_rep = quality_report(prov.load_quality_demo())
(out / "quality_demo_report.json").write_text(json.dumps(demo_rep, indent=1))
print("quality-demo:", demo_rep["status"], sorted({i["code"] for i in demo_rep["issues"]}))
