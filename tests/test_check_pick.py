from fastapi.testclient import TestClient
from analytics.providers.synthetic import SyntheticProvider
from analytics.service import check_pick
from apps.api.main import app

DS = SyntheticProvider().load()
S = DS.series[0].series_id
C = [c.champion_id for c in DS.champions]


def test_fearless_blocks_used_champion_with_reason_and_alternatives():
    r = check_pick(DS, "t", S, True, [C[0]], C[0])
    assert r["allowed"] is False and r["reason"] == "FEARLESS_LOCKED"
    assert r["alternatives"] and C[0] not in [a["champion_id"] for a in r["alternatives"]]


def test_unused_champion_is_legal_and_non_fearless_ignores_lock():
    assert check_pick(DS, "t", S, True, [C[0]], C[1])["allowed"] is True
    assert check_pick(DS, "t", S, False, [], C[0])["allowed"] is True


def test_unknown_champion_rejected():
    assert check_pick(DS, "t", S, True, [], "NOPE")["reason"] == "UNKNOWN_CHAMPION"


def test_api_check_pick():
    c = TestClient(app)
    sid = c.post("/draft/sessions", json={"series_id": S, "fearless": True}).json()["session_id"]
    j = c.get(f"/draft/sessions/{sid}/check-pick", params={"champion_id": C[2], "used": C[2]}).json()
    assert j["allowed"] is False and j["reason"] == "FEARLESS_LOCKED"
    assert c.get(f"/draft/sessions/{sid}/check-pick", params={"champion_id": C[2], "used": ""}).json()["allowed"] is True
    assert c.get("/draft/sessions/zzz/check-pick", params={"champion_id": C[0]}).status_code == 404
