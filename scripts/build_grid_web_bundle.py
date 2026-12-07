"""Build the LOCAL-ONLY GRID web bundle for demo/video footage.

Output goes to data/local/grid_lol_full/web-bundle-grid.json - inside the
git-ignored local slice, never apps/web/public, so it can never be deployed
to the public Pages site. The UI only offers this dataset when built with
VITE_GRID_DEMO=1 (local demo builds only).

Run from the repo root:
    python3 scripts/build_grid_web_bundle.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "apps" / "web" / "scripts"))

from analytics.providers.jsondir import JsonDirProvider  # noqa: E402
from analytics.schemas import DataSourceType  # noqa: E402
from generate_web_bundle import write_bundle  # noqa: E402

SLICE = ROOT / "data" / "local" / "grid_lol_full"
OUT = SLICE / "web-bundle-grid.json"

NOTICE = (
    "All values computed by the analytics engine over the LOCAL GRID hackathon "
    "slice (728 series, 2023-2026 pro LoL). GRID data is licensed for local "
    "Hackathon use only: this bundle is never committed, deployed or "
    "distributed; it exists for local demo and submission-video footage. "
    "Series format and Fearless status are unknown (GRID publishes no format "
    "metadata); player roles are unknown (GRID publishes none); objective "
    "availability before patch 15 is approximated (no Atakhan). See "
    "docs/GRID_DATA.md."
)


def main() -> None:
    ds = JsonDirProvider(SLICE, DataSourceType.PUBLIC_DATASET).load()
    write_bundle(ds, "REAL · GRID LOCAL DEMO", NOTICE, OUT)


if __name__ == "__main__":
    main()
