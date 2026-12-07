"""Build the slim real-data payload for the in-browser draft engine.

The Pyodide worker ships with the synthetic dataset baked in; Draft Lab on the
REAL dataset loads this payload instead. Contains only what the draft engine
and recommender consume: teams, players, champions, patches, series, matches
and draft rows from the real Oracle's Elixir C9 slice (no objectives, golds or
stats - the recommender never reads them). Output:
apps/web/public/data/draft-engine-real.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from analytics.providers.jsondir import JsonDirProvider
from analytics.schemas import DataSourceType

SRC = ROOT / "data/real/c9_2014_2026"
OUT = ROOT / "apps/web/public/data/draft-engine-real.json"


def main() -> None:
    ds = JsonDirProvider(SRC, DataSourceType.PUBLIC_DATASET).load()
    payload = {
        "source_type": ds.source_type.value,
        "teams": [json.loads(t.model_dump_json()) for t in ds.teams],
        "players": [json.loads(p.model_dump_json()) for p in ds.players],
        "champions": [json.loads(c.model_dump_json()) for c in ds.champions],
        "patches": [json.loads(p.model_dump_json()) for p in ds.patches],
        "series": [json.loads(s.model_dump_json()) for s in ds.series],
        "matches": [json.loads(m.model_dump_json()) for m in ds.matches],
        "drafts": [json.loads(d.model_dump_json()) for d in ds.drafts],
        "stats": [json.loads(st.model_dump_json()) for st in ds.stats],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload))
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes): "
          f"{len(payload['matches'])} matches, {len(payload['drafts'])} draft rows, "
          f"{len(payload['champions'])} champions, {len(payload['series'])} series, "
          f"{len(payload['stats'])} player stat rows")


if __name__ == "__main__":
    main()
