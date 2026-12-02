from pathlib import Path
from fastapi.testclient import TestClient
from apps.api.main import app

c = TestClient(app)
BAD = Path("data/demo/bad_fixtures")


def test_health_and_labels():
    h = c.get("/health").json()
    assert h["status"] == "ok"
    d = c.post("/dataset/synthetic").json()
    assert d["label"] == "SYNTHETIC" and d["counts"]["matches"] > 0


def test_scouting_and_unknown_team():
    c.post("/dataset/synthetic")
    tid = c.get("/teams").json()[0]["team_id"]
    assert c.get(f"/teams/{tid}/scouting").status_code == 200
    assert c.get("/teams/nope/scouting").status_code == 404


def test_draft_flow_fearless():
    c.post("/dataset/synthetic")
    sid = c.get("/dataset").json() and c.post("/draft/sessions", json={"series_id": _series(), "fearless": True}).json()["session_id"]
    champs = [r["champion_id"] for r in c.get(f"/draft/sessions/{sid}/recommendations?k=3").json()]
    assert len(champs) == 3
    assert c.put(f"/draft/sessions/{sid}", json={"used_champions": champs[:1]}).status_code == 200
    again = [r["champion_id"] for r in c.get(f"/draft/sessions/{sid}/recommendations?k=20").json()]
    assert champs[0] not in again
    assert c.put(f"/draft/sessions/{sid}", json={"used_champions": ["zzz"]}).status_code == 422
    r = c.post(f"/draft/sessions/{sid}/decisions", json={"decision": "accepted", "rationale": "fits"})
    assert r.status_code == 201
    assert c.post(f"/draft/sessions/{sid}/decisions", json={"decision": "maybe", "rationale": "x"}).status_code == 422
    assert len(c.get(f"/draft/sessions/{sid}/decisions").json()) == 1


def _series():
    from analytics.providers.synthetic import SyntheticProvider
    return SyntheticProvider().load().series[0].series_id


def test_ingest_bad_fixtures_reports_not_repairs():
    files = [("files", (p.name, p.read_bytes())) for p in BAD.iterdir() if p.suffix in (".csv", ".json")]
    r = c.post("/ingest", files=files).json()
    assert r["label"] == "USER_FILE" and r["errors"] > 0 and r["originals_intact"]
    assert c.get("/dataset").json()["label"] == "USER_FILE"
    c.post("/dataset/synthetic")


def test_briefing_and_analyst_endpoints():
    c.post("/dataset/synthetic")
    r = c.get("/teams/TM1/briefing")
    assert r.status_code == 200
    assert "SYNTHETIC" in c.get("/teams/TM1/briefing?format=md").text.upper()
    assert c.get("/teams/TM1/briefing?format=html").status_code == 200
    assert c.get("/teams/NOPE/briefing").status_code == 404
    a = c.get("/teams/TM1/analyst")
    assert a.status_code == 200 and a.json()["mode"] == "rule_based" or "rule" in a.json()["mode"].lower()
    assert c.get("/teams/NOPE/analyst").status_code == 404


def test_weaknesses_endpoint():
    c.post("/dataset/synthetic")
    r = c.get("/teams/TM3/weaknesses")
    assert r.status_code == 200
    j = r.json()
    assert j["synthetic"] is True and j["findings"]
    assert all(f["label"] == "HEURISTIC" and f["evidence_ids"] and all(e in j["evidence"] for e in f["evidence_ids"])
               for f in j["findings"])
    assert c.get("/teams/NOPE/weaknesses").status_code == 404
