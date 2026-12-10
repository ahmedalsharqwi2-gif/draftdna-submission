"""Precompute real-engine recommendations for the REAL Oracle's Elixir slice so the first
session on a cold visit renders instantly instead of waiting for the in-browser Pyodide
engine. Output is labelled a precomputed snapshot of the real data, never live."""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from analytics.providers.base import Dataset
from analytics.schemas import (
    DataSourceType, Team, Player, Champion, PatchMetadata,
    Series, Match, DraftEvent, PlayerMatchStats,
)
from analytics.service import recommend_for_session

payload = json.loads((ROOT / "apps/web/public/data/draft-engine-real.json").read_text())
ds = Dataset(
    source_type=DataSourceType.PUBLIC_DATASET,
    teams=[Team(**x) for x in payload["teams"]],
    players=[Player(**x) for x in payload["players"]],
    champions=[Champion(**x) for x in payload["champions"]],
    patches=[PatchMetadata(**x) for x in payload["patches"]],
    series=[Series(**x) for x in payload["series"]],
    matches=[Match(**x) for x in payload["matches"]],
    drafts=[DraftEvent(**x) for x in payload["drafts"]],
    stats=[PlayerMatchStats(**x) for x in payload["stats"]],
)

# The picker's own order (the bundle's series list), first 40, plus the two demo series.
bundle = json.loads((ROOT / "apps/web/public/data/web-bundle-c9.json").read_text())
by_id = {s.series_id: s for s in ds.series}
chosen = [by_id[sid] for sid in [x["series_id"] for x in bundle["series"][:40]] if sid in by_id]
for sid in ("OE-S-2022-01-23-C9-CLG", "OE-S-2022-04-09-C9-GG"):
    extra = next((s for s in ds.series if s.series_id == sid), None)
    if extra and extra not in chosen:
        chosen.append(extra)

out = {
    "label": "PRECOMPUTED SNAPSHOT of the REAL Oracle's Elixir slice - exact engine output, computed offline, not live",
    "states": [],
}
for s in chosen:
    for fearless in (False, True):
        for action, k in (("pick", 10), ("ban", 5)):
            recs = recommend_for_session(ds, "pre", s.series_id, fearless, [], action, k)
            out["states"].append({
                "series_id": s.series_id,
                "fearless": fearless,
                "used": [],
                "action": action,
                "k": k,
                "recs": [r.model_dump(mode="json") for r in recs],
            })

p = ROOT / "apps/web/public/data/draft-precomputed-real.json"
p.write_text(json.dumps(out, separators=(",", ":")))
print(p, len(out["states"]), "states", p.stat().st_size, "bytes")
