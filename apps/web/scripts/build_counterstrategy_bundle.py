"""Generate apps/web/public/data/counterstrategy-c9.json (items 2/3).

Per-opponent draft tendencies vs Cloud9 BY COUNT from the real Oracle's
Elixir 2014-2026 slice (no modelling): fearless-era (2025+) game-1 pick
rates, games 3-5 comfort picks, and ban-response records (all-years
sample, labelled). Every number carries its sample size and match ids.
Computed by analytics.counterstrategy - never hand-written.

Run from the repo root:
    python3 apps/web/scripts/build_counterstrategy_bundle.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from analytics.counterstrategy import counter_strategies  # noqa: E402
from analytics.providers.jsondir import JsonDirProvider  # noqa: E402
from analytics.schemas import DataSourceType  # noqa: E402
from analytics.validation import fingerprint as dataset_fingerprint  # noqa: E402

OUT = ROOT / "apps" / "web" / "public" / "data" / "counterstrategy-c9.json"


def main() -> None:
    ds = JsonDirProvider(ROOT / "data" / "real" / "c9_2014_2026", DataSourceType.PUBLIC_DATASET).load()
    strategies = counter_strategies(ds)
    payload = {
        "meta": {
            "label": "REAL \u00b7 ORACLE'S ELIXIR 2014-2026",
            "dataset_fingerprint": dataset_fingerprint(ds),
            "focus_team_id": "C9",
            "min_series": 3,
            "notice": (
                "Counts over real series played against Cloud9 (fearless-era = 2025+ for "
                "pick tendencies; ban responses use the all-years sample and are labelled). "
                "Each opponent is shown as seen against Cloud9; international samples are "
                "small. Descriptive record, not a prediction."
            ),
            "generator": "apps/web/scripts/build_counterstrategy_bundle.py",
        },
        "strategies": [s.model_dump() for s in strategies],
    }
    OUT.write_text(json.dumps(payload, separators=(",", ":")))
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes, {len(strategies)} opponents)")


if __name__ == "__main__":
    main()
