// In-browser engine: runs the repo's real Python analytics (analytics/) under Pyodide.
// Two data paths: the bundled SYNTHETIC dataset (default) or, when the page asks with
// kind "real", the REAL Oracle's Elixir C9 slice fetched from data/draft-engine-real.json.
// Pinned Pyodide version, loaded from the jsdelivr CDN.
importScripts("https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js");
let ready = null;
async function init(base, kind) {
  const py = await loadPyodide();
  await py.loadPackage("pydantic");
  const buf = await (await fetch(base + "engine/analytics.zip")).arrayBuffer();
  py.unpackArchive(buf, "zip");
  let dsCode;
  if (kind === "real") {
    const txt = await (await fetch(base + "data/draft-engine-real.json")).text();
    py.globals.set("_payload", txt);
    dsCode = `
import json as _json
from analytics.providers.base import Dataset
from analytics.schemas import (DataSourceType, Team, Player, Champion, PatchMetadata,
                               Series, Match, DraftEvent, PlayerMatchStats)
_p = _json.loads(_payload)
_ds = Dataset(source_type=DataSourceType.PUBLIC_DATASET,
              teams=[Team(**x) for x in _p["teams"]],
              players=[Player(**x) for x in _p["players"]],
              champions=[Champion(**x) for x in _p["champions"]],
              patches=[PatchMetadata(**x) for x in _p["patches"]],
              series=[Series(**x) for x in _p["series"]],
              matches=[Match(**x) for x in _p["matches"]],
              drafts=[DraftEvent(**x) for x in _p["drafts"]],
              stats=[PlayerMatchStats(**x) for x in _p["stats"]])
`;
  } else {
    dsCode = `
from analytics.providers.synthetic import SyntheticProvider
_ds = SyntheticProvider().load()
`;
  }
  await py.runPythonAsync(`
import json
from analytics.service import recommend_for_session
from analytics.service import check_pick
from analytics.service import prep_for_session
from analytics.briefing import build_briefing
from analytics.analyst import explainer as _explainer
from analytics.rosterfit import rank_players_for_champion
` + dsCode + `
def rec(session_id, series_id, fearless, used, action, k):
    r = recommend_for_session(_ds, session_id, series_id, bool(fearless), list(used), action, int(k))
    return json.dumps([x.model_dump(mode="json") for x in r])
def prep(session_id, series_id, fearless, used, role, k):
    return json.dumps(prep_for_session(_ds, session_id, series_id, bool(fearless), list(used), role=role, k=int(k)))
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
      ready = ready || init(m.base, m.kind);
      await ready;
      self.postMessage({ id: m.id, ok: true });
    } else if (m.type === "recommend") {
      const py = await ready;
      const fn = py.globals.get("rec");
      const out = fn(m.session_id, m.series_id, m.fearless, py.toPy(m.used), m.action, m.k);
      self.postMessage({ id: m.id, ok: true, result: JSON.parse(out) });
    } else if (m.type === "prep") {
      const py = await ready;
      const out = py.globals.get("prep")(m.session_id, m.series_id, m.fearless, py.toPy(m.used), m.role ?? null, m.k);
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
