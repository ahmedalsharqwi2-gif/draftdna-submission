"""Precompute real-engine draft recommendations (top 10, pick, no champions locked yet and Fearless locked sets
of each series' actual earlier games) as a static fallback. Output is labelled precomputed, never live."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from analytics.providers.synthetic import SyntheticProvider
from analytics.service import recommend_for_session
ds = SyntheticProvider().load()
out = {"label": "PRECOMPUTED (real engine output, synthetic data, not live)", "states": []}
for s in ds.series:
    games = sorted([m for m in ds.matches if m.series_id == s.series_id], key=lambda m: m.game_number)
    locked: list[str] = []
    for i, g in enumerate(games):
        for fearless in ([True, False] if s.fearless else [False]):
            used = locked if fearless else []
            recs = recommend_for_session(ds, "pre", s.series_id, fearless, used, "pick", 10)
            out["states"].append({"series_id": s.series_id, "game_number": g.game_number, "fearless": fearless,
                                  "used": used, "recs": [r.model_dump(mode="json") for r in recs]})
        locked = sorted(set(locked) | {e.champion_id for e in ds.drafts if e.match_id == g.match_id and e.action == "pick"})
p = ROOT / "apps/web/public/data/draft-precomputed.json"
p.write_text(json.dumps(out, separators=(",", ":")))
print(p, len(out["states"]), "states", p.stat().st_size, "bytes")
