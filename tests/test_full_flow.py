"""End-to-end: ingest bad files -> quality report -> switch to synthetic -> scouting -> Fearless draft -> briefing -> analyst."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from apps.api.main import app
from analytics.providers.synthetic import SyntheticProvider

c = TestClient(app)


def test_full_flow_synthetic_labelled_and_fearless_enforced():
    assert c.post("/dataset/synthetic").status_code in (200, 201)
    assert c.get("/dataset").json()["label"] == "SYNTHETIC"
    assert c.get("/quality").json()["status"] == "pass"
    sc = c.get("/teams/TM1/scouting").json()
    assert sc["evidence_ids"] and all("probab" not in f.lower() or "not a probability" in f.lower() for f in sc["findings"])
    sid = SyntheticProvider().load().series[0].series_id
    s = c.post("/draft/sessions", json={"series_id": sid, "fearless": True}).json()["session_id"]
    top = [r["champion_id"] for r in c.get(f"/draft/sessions/{s}/recommendations?k=5").json()]
    c.put(f"/draft/sessions/{s}", json={"used_champions": top[:2]})
    after = {r["champion_id"] for r in c.get(f"/draft/sessions/{s}/recommendations?k=20").json()}
    assert not (set(top[:2]) & after)
    assert c.get("/health").json()["draft_mock"] is False
    md = c.get("/teams/TM1/briefing?format=md").text
    assert "synthetic" in md.lower()
    assert c.get("/teams/TM1/analyst").status_code == 200
