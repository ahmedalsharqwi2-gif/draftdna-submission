"""Precompute the real engine's briefing, analyst and champion-fit output for every team as a static fallback
(used only when neither the live API nor the in-browser engine is available). Labelled precomputed, never live."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from analytics.providers.synthetic import SyntheticProvider
from analytics.briefing import build_briefing
from analytics.analyst import explainer
from analytics.rosterfit import rank_players_for_champion
ds = SyntheticProvider().load()
out = {"label": "PRECOMPUTED (real engine output, synthetic data, not live)", "briefing": {}, "analyst": {}, "champion_fit": {}}
for t in ds.teams:
    out["briefing"][t.team_id] = json.loads(build_briefing(ds, t.team_id).model_dump_json())
    out["analyst"][t.team_id] = json.loads(explainer.explain(ds, t.team_id).model_dump_json())
    out["champion_fit"][t.team_id] = {c.champion_id: [json.loads(x.model_dump_json()) for x in rank_players_for_champion(ds, t.team_id, c.champion_id)]
                                      for c in ds.champions}
p = ROOT / "apps/web/public/data/static-analysis.json"
p.write_text(json.dumps(out, separators=(",", ":")))
print(p, p.stat().st_size, "bytes")
