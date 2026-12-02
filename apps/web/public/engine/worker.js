// In-browser engine: runs the repo's real Python analytics (analytics/) under Pyodide. Synthetic data only.
// Pinned Pyodide version, loaded from the jsdelivr CDN.
importScripts("https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js");
let ready = null;
async function init(base) {
  const py = await loadPyodide();
  await py.loadPackage("pydantic");
  const buf = await (await fetch(base + "engine/analytics.zip")).arrayBuffer();
  py.unpackArchive(buf, "zip");
  await py.runPythonAsync(`
import json
from analytics.providers.synthetic import SyntheticProvider
from analytics.service import recommend_for_session
_ds = SyntheticProvider().load()
def rec(session_id, series_id, fearless, used, action, k):
    r = recommend_for_session(_ds, session_id, series_id, bool(fearless), list(used), action, int(k))
    return json.dumps([x.model_dump(mode="json") for x in r])
from analytics.service import check_pick
from analytics.briefing import build_briefing
from analytics.analyst import explainer as _explainer
from analytics.rosterfit import rank_players_for_champion
def checkpick(session_id, series_id, fearless, used, champion_id):
    return json.dumps(check_pick(_ds, session_id, series_id, bool(fearless), list(used), champion_id))
def brief(team_id):
    return build_briefing(_ds, team_id).model_dump_json()
def analyst(team_id):
    return _explainer.explain(_ds, team_id).model_dump_json()
def champfit(team_id, champion_id):
    return json.dumps([x.model_dump(mode="json") for x in rank_players_for_champion(_ds, team_id, champion_id)])
`);
  return py;
}
self.onmessage = async (e) => {
  const m = e.data;
  try {
    if (m.type === "init") {
      ready = ready || init(m.base);
      await ready;
      self.postMessage({ id: m.id, ok: true });
    } else if (m.type === "recommend") {
      const py = await ready;
      const fn = py.globals.get("rec");
      const out = fn(m.session_id, m.series_id, m.fearless, py.toPy(m.used), m.action, m.k);
      self.postMessage({ id: m.id, ok: true, result: JSON.parse(out) });
    } else if (m.type === "checkpick") {
      const py = await ready;
      const out = py.globals.get("checkpick")(m.session_id, m.series_id, m.fearless, py.toPy(m.used), m.champion_id);
      self.postMessage({ id: m.id, ok: true, result: JSON.parse(out) });
    } else if (m.type === "brief" || m.type === "analyst" || m.type === "champfit") {
      const py = await ready;
      const fn = py.globals.get(m.type);
      const out = m.type === "champfit" ? fn(m.team_id, m.champion_id) : fn(m.team_id);
      self.postMessage({ id: m.id, ok: true, result: JSON.parse(out) });
    }
  } catch (err) {
    self.postMessage({ id: m.id, ok: false, error: String(err) });
  }
};
