"""Generate apps/web/public/data/web-bundle.json from the analytics engine.

The web UI calls the live API for everything apps/api/openapi.json exposes.
Views the API does not cover yet (team radar metrics, macro tendencies,
match-level evidence drill-down) read this bundle, which is computed by the
real analytics engine (analytics.metrics / fingerprint / macro) over the
bundled dataset - never hand-written numbers.

Run from the repo root:
    python3 apps/web/scripts/generate_web_bundle.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from analytics import ANALYTICS_VERSION  # noqa: E402
from analytics.metrics.compute import compute_team_metrics  # noqa: E402
from analytics.metrics.definitions import METRICS_VERSION  # noqa: E402
from analytics.fingerprint.fingerprint import FINGERPRINT_VERSION, build_fingerprints  # noqa: E402
from analytics.macro.tendencies import MACRO_VERSION, macro_tendencies  # noqa: E402
from analytics.rosterfit import ROSTERFIT_VERSION, build_roster_fit  # noqa: E402
from analytics.drafttendency import draft_tendencies  # noqa: E402
from analytics.weakness import detect_weaknesses  # noqa: E402
from analytics.weakness.model import WEAKNESS_VERSION  # noqa: E402
from analytics.providers.synthetic import SyntheticProvider  # noqa: E402
from analytics.providers.jsondir import JsonDirProvider  # noqa: E402
from analytics.schemas import DataSourceType  # noqa: E402
from analytics.validation import fingerprint as dataset_fingerprint, quality_report  # noqa: E402

OUT = ROOT / "apps" / "web" / "public" / "data" / "web-bundle.json"
OUT_REAL = ROOT / "apps" / "web" / "public" / "data" / "web-bundle-c9.json"


def _team_series_ids(ds, team_id: str) -> list[str]:
    """Every series this team played, in the order it played them."""
    first_match: dict[str, str] = {}
    for m in ds.matches:
        if team_id not in (m.blue_team_id, m.red_team_id) or not m.series_id:
            continue
        if m.series_id not in first_match or m.played_at < first_match[m.series_id]:
            first_match[m.series_id] = m.played_at
    return [sid for sid, _ in sorted(first_match.items(), key=lambda kv: (kv[1], kv[0]))]


def build_bundle(ds, label: str, notice: str) -> dict:
    fp = dataset_fingerprint(ds)

    matches: dict[str, dict] = {}
    for m in ds.matches:
        matches[m.match_id] = {"match": json.loads(m.model_dump_json()),
                               "drafts": [], "objectives": [], "golds": [], "stats": []}
    for d in ds.drafts:
        if d.match_id in matches:
            matches[d.match_id]["drafts"].append(json.loads(d.model_dump_json()))
    for o in ds.objectives:
        if o.match_id in matches:
            matches[o.match_id]["objectives"].append(json.loads(o.model_dump_json()))
    for g in ds.golds:
        if g.match_id in matches:
            matches[g.match_id]["golds"].append(json.loads(g.model_dump_json()))
    for s in ds.stats:
        if s.match_id in matches:
            matches[s.match_id]["stats"].append(json.loads(s.model_dump_json()))
    for v in matches.values():
        v["drafts"].sort(key=lambda d: d["order"])
        v["objectives"].sort(key=lambda o: o["t_s"])
        v["golds"].sort(key=lambda g: g["t_s"])

    bundle = {
        "meta": {
            "label": label,
            "source_type": ds.source_type.value,
            "dataset_fingerprint": fp,
            "analytics_version": ANALYTICS_VERSION,
            "metrics_version": METRICS_VERSION,
            "fingerprint_version": FINGERPRINT_VERSION,
            "macro_version": MACRO_VERSION,
            "rosterfit_version": ROSTERFIT_VERSION,
            "weakness_version": WEAKNESS_VERSION,
            "generator": "apps/web/scripts/generate_web_bundle.py",
            "quality": quality_report(ds),
            "notice": notice,
        },
        "teams": [json.loads(t.model_dump_json()) for t in ds.teams],
        "players": [json.loads(p.model_dump_json()) for p in ds.players],
        "champions": [json.loads(c.model_dump_json()) for c in ds.champions],
        "patches": [json.loads(p.model_dump_json()) for p in ds.patches],
        "series": [json.loads(s.model_dump_json()) for s in ds.series],
        "team_metrics": {t.team_id: [json.loads(r.model_dump_json())
                                     for r in compute_team_metrics(ds, t.team_id)]
                         for t in ds.teams},
        # one dataset-wide pass (was: build_fingerprint per team, each recomputing all teams)
        "fingerprints": {tid: json.loads(f.model_dump_json())
                         for tid, f in build_fingerprints(ds).items()},
        "macro": {t.team_id: json.loads(macro_tendencies(ds, t.team_id).model_dump_json())
                  for t in ds.teams},
        "roster_fit": {t.team_id: json.loads(build_roster_fit(ds, t.team_id).model_dump_json())
                       for t in ds.teams},
        "weaknesses": {t.team_id: json.loads(detect_weaknesses(ds, t.team_id).model_dump_json())
                       for t in ds.teams},
        "draft_tendencies": {t.team_id: json.loads(draft_tendencies(ds, t.team_id).model_dump_json())
                             for t in ds.teams},
        # The same numbers with a cutoff at every series the team played, so the
        # panel can show a coach what the evidence looked like BEFORE the series
        # they are preparing for. Keyed by target series id.
        "draft_tendencies_by_series": {
            t.team_id: {
                sid: json.loads(draft_tendencies(ds, t.team_id, before_series_id=sid).model_dump_json())
                for sid in _team_series_ids(ds, t.team_id)
            }
            for t in ds.teams
        },
        "matches": matches,
    }
    return bundle, fp


def write_bundle(ds, label: str, notice: str, out: Path) -> None:
    bundle, fp = build_bundle(ds, label, notice)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(bundle, separators=(",", ":")))
    print(f"wrote {out} ({out.stat().st_size} bytes), fingerprint {fp[:16]}, "
          f"{len(bundle['matches'])} matches, {len(ds.teams)} teams")


def main() -> None:
    write_bundle(
        SyntheticProvider().load(),
        "SYNTHETIC",
        "All values computed by the analytics engine over the bundled SYNTHETIC "
        "demonstration dataset. Fictional teams and champions; not real results.",
        OUT,
    )
    oe_dir = ROOT / "data" / "real" / "c9_2014_2026"
    if oe_dir.exists():
        write_bundle(
            JsonDirProvider(oe_dir, DataSourceType.PUBLIC_DATASET).load(),
            "REAL \u00b7 ORACLE'S ELIXIR 2014-2026",
            "All values computed by the analytics engine over the bundled REAL Oracle's Elixir "
            "2014-2026 slice: professional games played by Cloud9 across 13 seasons "
            "(source and license: data/real/c9_2014_2026/REAL_DATA_NOTICE.txt). Real teams, "
            "real results. Metrics that need objective/gold timeline events are unavailable in "
            "this public data and show as no-data by design; nothing was invented to fill them.",
            OUT_REAL,
        )


if __name__ == "__main__":
    main()
