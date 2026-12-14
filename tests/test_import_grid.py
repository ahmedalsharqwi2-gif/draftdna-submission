"""Tests for scripts/import_grid.py using FABRICATED mini GRID-format input.

No real GRID data is used or committed here (license: no redistribution);
the fixtures are our own synthetic envelopes in the GRID envelope shape."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import zstandard

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.import_grid import convert_series, _dur_s  # noqa: E402


def _env(seq: int, events: list[dict]) -> str:
    return json.dumps({"id": f"env-{seq}", "correlationId": "c", "occurredAt": "2026-01-01T10:00:00Z",
                       "seriesId": "1", "sequenceNumber": seq, "events": events})


def _full_state() -> dict:
    return {
        "id": "e-full", "includesFullState": True, "type": "tournament-ended-series",
        "actor": {"type": "tournament", "id": "T"}, "action": "ended", "target": {"type": "series", "id": "1"},
        "seriesState": {"id": "1", "games": [{
            "id": "game-uuid-1", "sequenceNumber": 1, "map": {"name": "Summoner's Rift"},
            "started": True, "finished": True, "duration": "PT30M0S",
            "startedAt": "2026-01-01T09:30:00Z", "clock": {},
            "draftActions": [
                {"id": "da-1", "sequenceNumber": 1, "type": "ban",
                 "drafter": {"id": "100", "type": "team"}, "draftable": {"id": "c1", "type": "character", "name": "Ahri"}},
                {"id": "da-2", "sequenceNumber": 2, "type": "pick",
                 "drafter": {"id": "200", "type": "team"}, "draftable": {"id": "c2", "type": "character", "name": "Vi"}},
            ],
            "teams": [
                {"id": "100", "name": "Team A", "side": "blue", "won": True, "firstKill": True,
                 "objectives": [{"id": "slayBaron", "type": "slayBaron", "completionCount": 1, "completedFirst": True},
                                {"id": "slayCloudDrake", "type": "slayCloudDrake", "completionCount": 2, "completedFirst": True}],
                 "players": [{"id": "p1", "name": "Player1", "character": {"id": "c1", "name": "Ahri"},
                              "kills": 5, "deaths": 1, "killAssistsGiven": 7, "totalMoneyEarned": 14000,
                              "damageDealt": 22000.4, "visionScore": 45.6}]},
                {"id": "200", "name": "Team B", "side": "red", "won": False, "firstKill": False,
                 "objectives": [], "players": []},
            ],
        }]},
    }


def _write_series(tmp: Path) -> Path:
    events = [
        _env(1, [{"id": "e1", "includesFullState": True, "type": "series-started-game",
                  "actor": {"type": "series", "id": "1",
                            "stateDelta": {"games": [{"id": "game-uuid-1", "started": True,
                                                      "startedAt": "2026-01-01T09:30:00Z"}]}},
                  "action": "started", "target": {"type": "game", "id": "game-uuid-1"}}]),
        _env(2, [{"id": "e2", "includesFullState": False, "type": "player-killed-player",
                  "actor": {"type": "player", "id": "p1"}, "action": "killed",
                  "target": {"type": "player", "id": "p2"}}]),
        _env(3, [{"id": "e3", "includesFullState": False, "type": "player-completed-slayBaron",
                  "actor": {"type": "player", "id": "p1"}, "action": "completed",
                  "target": {"type": "npc", "id": "baron"}}]),
        _env(4, [_full_state()]),
    ]
    fp = tmp / "events_1_grid.jsonl.zst"
    cctx = zstandard.ZstdCompressor()
    fp.write_bytes(cctx.compress(("\n".join(events) + "\n").encode()))
    return fp


def test_dur_parsing():
    assert _dur_s("PT32M56.028S") == 1976
    assert _dur_s("PT45S") == 45
    assert _dur_s(None) is None
    assert _dur_s("garbage") is None
    assert _dur_s("PT0M0S") is None  # remake guard


def test_convert_series_drafts_stats_objectives(tmp_path):
    fp = _write_series(tmp_path)
    conv = convert_series(fp, {"p1": "100"})
    assert conv is not None
    assert conv["durations"] == {1: 1800}
    assert conv["drafts"] == [
        {"game": 1, "order": 1, "team_id": "100", "action": "ban", "champion_id": "c1"},
        {"game": 1, "order": 2, "team_id": "200", "action": "pick", "champion_id": "c2"},
    ]
    ts = [t for t in conv["teamstats"] if t["team_id"] == "100"][0]
    assert ts["first_blood"] is True and ts["first_baron"] is True
    assert ts["barons"] == 1 and ts["dragons"] == 2
    st = conv["stats"][0]
    assert st["kills"] == 5 and st["assists"] == 7 and st["gold"] == 14000
    assert st["damage_to_champions"] == 22000  # fractional GRID values rounded
    assert st["vision_score"] == 46
    objs = {(o["objective"], o["team_id"]) for o in conv["objectives"]}
    assert ("first_blood", "100") in objs and ("baron", "100") in objs
    assert all(o["t_s"] >= 0 for o in conv["objectives"])


def test_same_second_objective_events_are_not_duplicates(tmp_path):
    """Two distinct objective events can share a whole second: GRID timestamps carry
    milliseconds and the row keeps whole seconds for compatibility. Without the
    millisecond value they look like a feed-rollback duplicate, and the reconciliation
    reports a leak that is not there. A true replay must still be deduped."""
    from collections import Counter

    def env(seq, occurred, evs):
        return json.dumps({"id": f"env-{seq}", "correlationId": "c", "occurredAt": occurred,
                           "seriesId": "1", "sequenceNumber": seq, "events": evs})

    started = {"id": "e0", "includesFullState": True, "type": "series-started-game",
               "actor": {"type": "series", "id": "1",
                         "stateDelta": {"games": [{"id": "game-uuid-1", "started": True,
                                                   "startedAt": "2026-01-01T09:30:00Z"}]}},
               "action": "started", "target": {"type": "game", "id": "game-uuid-1"}}
    tower = lambda pid: {"includesFullState": False, "type": "player-completed-destroyTower",
                         "actor": {"type": "player", "id": pid}, "action": "completed",
                         "target": {"type": "tower", "id": "t"}}
    events = [env(1, "2026-01-01T09:30:00Z", [started]),
              env(2, "2026-01-01T09:35:12.243Z", [dict(tower("p1"), id="e1")]),
              env(3, "2026-01-01T09:35:12.642Z", [dict(tower("p2"), id="e2")]),
              env(4, "2026-01-01T09:35:12.243Z", [dict(tower("p1"), id="e1")]),  # replay
              env(5, "2026-01-01T09:35:13.000Z", [_full_state()])]
    fp = tmp_path / "events_9_grid.jsonl.zst"
    fp.write_bytes(zstandard.ZstdCompressor().compress(("\n".join(events) + "\n").encode()))

    conv = convert_series(fp, {"p1": "100", "p2": "100"})
    turrets = [o for o in conv["objectives"] if o["objective"] == "turret"]
    assert len(turrets) == 2, turrets                       # replay collapsed, second player kept
    assert {o["t_s"] for o in turrets} == {312}             # same whole second
    assert len({o["t_ms"] for o in turrets}) == 2           # distinct at millisecond precision
    keys = Counter((o["game_id"], o["t_ms"], o["team_id"], o["objective"]) for o in conv["objectives"])
    assert max(keys.values()) == 1


def test_convert_series_no_full_state(tmp_path):
    fp = tmp_path / "events_x_grid.jsonl.zst"
    cctx = zstandard.ZstdCompressor()
    fp.write_bytes(cctx.compress((_env(1, [{"id": "e", "includesFullState": False, "type": "grid-started-feed",
                                            "actor": {"type": "grid", "id": "g"}, "action": "started",
                                            "target": {"type": "feed", "id": "f"}}]) + "\n").encode()))
    assert convert_series(fp, {}) is None


# --- Gap-5 boundary fixtures: transfers, rollback duplicates, invalid games,
# remakes, Bo3 sweep. Full-pipeline tests over a FABRICATED mini GRID repo.

import subprocess  # noqa: E402


def _mini_grid_repo(tmp: Path) -> Path:
    """Fabricate a tiny GRID-shaped repo: 2 series, one transferred player,
    one feed-rollback duplicate, one invalid game, one 0-duration remake."""
    src = tmp / "grid"
    (src / "lol").mkdir(parents=True)
    (src / "meta").mkdir()
    (src / "lol" / "series.csv").write_text(
        "series_id,event,stage,scheduled_start,teams,file\n"
        "S1,EV,Groups,2026-01-01,\"Team A vs Team B\",lol/events_s1_grid.jsonl.zst\n"
        "S2,EV,Groups,2026-01-02,\"Team C vs Team A\",lol/events_s2_grid.jsonl.zst\n")
    # S2 game 2 is invalid (session_valid=False): must be excluded everywhere.
    (src / "meta" / "games.csv").write_text(
        "title,series_id,game_id,game_number,map,patch,started_at,finished,winner_team_id,"
        "team1_id,team1_name,team1_side,team1_score,team2_id,team2_name,team2_side,team2_score,session,session_valid\n"
        "lol,S1,g1,1,SR,16.1,2026-01-01T09:30:00Z,True,100,100,Team A,blue,1,200,Team B,red,0,f1,True\n"
        "lol,S2,g2,1,SR,16.1,2026-01-02T09:30:00Z,True,300,300,Team C,blue,1,100,Team A,red,0,f2,True\n"
        "lol,S2,g3,2,SR,16.1,2026-01-02T10:30:00Z,False,,300,Team C,blue,0,100,Team A,red,0,f2,False\n")
    (src / "meta" / "teams.csv").write_text(
        "title,team_id,name,other_names,series_count,events,first_seen,last_seen\n"
        "lol,100,Team A,,2,EV,,\nlol,200,Team B,,1,EV,,\nlol,300,Team C,,1,EV,,\n")
    (src / "meta" / "players.csv").write_text(
        "title,player_id,name,other_names,latest_team_id,latest_team_name,team_ids,series_count,first_seen,last_seen\n"
        "lol,p1,Transfer,,100,Team A,100;200,2,,\n")
    (src / "meta" / "characters.csv").write_text(
        "title,character_id,name,games_played\nlol,c1,Ahri,2\nlol,c2,Vi,2\n")
    (src / "meta" / "tournaments.csv").write_text(
        "title,tournament_id,tournament_name,event,event_tournament_id,stage,series_count,first_scheduled,last_scheduled\n"
        "lol,T1,Fabricated Cup,EV,X,Groups,2,,\n")
    # TRANSFER: p1 plays for team 100 in S1 and team 200 in S2.
    (src / "meta" / "rosters.csv").write_text(
        "title,series_id,game_id,game_number,team_id,team_name,side,player_id,player_name,"
        "character_id,character_name,participation_status,session\n"
        "lol,S1,g1,1,100,Team A,blue,p1,Transfer,c1,Ahri,starter,f1\n"
        "lol,S2,g2,1,200,Team B,red,p1,Transfer,c1,Ahri,starter,f2\n")

    def series_file(sid: str, gid: str, team_a: str, team_b: str, dur: str,
                    rollback_dup: bool) -> bytes:
        full = _full_state()
        full["seriesState"]["games"][0]["id"] = gid
        full["seriesState"]["games"][0]["duration"] = dur
        full["seriesState"]["games"][0]["teams"][0]["id"] = team_a
        full["seriesState"]["games"][0]["teams"][1]["id"] = team_b
        evs = [
            _env(1, [{"id": "s1", "includesFullState": True, "type": "series-started-game",
                      "actor": {"type": "series", "id": sid,
                                "stateDelta": {"games": [{"id": gid, "started": True,
                                                          "startedAt": "2026-01-01T09:30:00Z"}]}},
                      "action": "started", "target": {"type": "game", "id": gid}}]),
            _env(2, [{"id": "s2", "includesFullState": False, "type": "player-completed-slayBaron",
                      "actor": {"type": "player", "id": "p1"}, "action": "completed",
                      "target": {"type": "npc", "id": "baron"}}]),
        ]
        if rollback_dup:  # feed reconnect replays the same event
            evs.append(evs[1])
        evs.append(_env(3, [full]))
        return zstandard.ZstdCompressor().compress(("\n".join(evs) + "\n").encode())

    (src / "lol" / "events_s1_grid.jsonl.zst").write_bytes(series_file("S1", "g1", "100", "200", "PT30M0S", True))
    (src / "lol" / "events_s2_grid.jsonl.zst").write_bytes(series_file("S2", "g2", "300", "100", "PT0M0S", False))
    return src


def test_full_pipeline_boundaries(tmp_path):
    src = _mini_grid_repo(tmp_path)
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "import_grid.py"),
                        "--data-dir", str(src), "--out", str(out)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    load = lambda k: json.loads((out / f"{k}.json").read_text())

    # transfer: p1's baron in S1 attributes to team 100, in S2 to team 200
    objs = load("objectives")
    by_match = {o["match_id"]: o for o in objs if o["objective"] == "baron"}
    assert by_match["GRID-G-g1"]["team_id"] == "GRID-100"
    assert by_match["GRID-G-g2"]["team_id"] == "GRID-200"

    # rollback duplicate: the replayed baron event in S1 was deduped
    assert sum(1 for o in objs if o["match_id"] == "GRID-G-g1") == 1

    # invalid game excluded everywhere: no match, no objectives for g3
    assert all(m["match_id"] != "GRID-G-g3" for m in load("matches"))
    assert all(o["match_id"] != "GRID-G-g3" for o in objs)

    # provenance stamp: the output names the tool and the commit it ran from, so a local
    # artifact can be tied to this version of the code (DATA_LICENSES.md, removal/expiry plan)
    prov = json.loads((out / "_provenance.json").read_text())
    assert prov["tool"] == "scripts/import_grid.py"
    assert prov["generated_at_utc"].endswith("+00:00")
    assert "repo_commit" in prov and "license" in prov
    assert prov["counts"]["matches"] >= 1
    assert prov["series_converted"].endswith("/2")

    # remake: 0-duration game yields duration_s null, not 0
    m2 = [m for m in load("matches") if m["match_id"] == "GRID-G-g2"][0]
    assert m2["duration_s"] is None

    # Bo3-sweep semantics: best_of is games played, fearless unknown (None)
    s1 = [s for s in load("series") if s["series_id"] == "GRID-S1"][0]
    assert s1["best_of"] == 1 and s1["fearless"] is None

    # patch gating: 16.1 includes atakhan; a fabricated 14.x would not
    patches = {p["patch"]: p["objectives"] for p in load("patches")}
    assert "atakhan" in patches["16.1"]

    # reconciliation invariants hold on the fixture slice
    rr = subprocess.run([sys.executable, str(ROOT / "scripts" / "reconcile_grid.py"),
                         "--dir", str(out)], capture_output=True, text=True)
    assert rr.returncode == 0, rr.stderr


def _draft_lab_check(ds, expected_actions=None):
    """Recommend from a recorded draft: the picks already used must not come back."""
    from analytics.service import recommend_for_session
    s = ds.series[0]
    sess_games = [m for m in ds.matches if m.series_id == s.series_id]
    assert sess_games, "series has no games"
    g1 = [m for m in sess_games if m.game_number == 1]
    drafts_g1 = [d for d in ds.drafts if d.match_id == g1[0].match_id] if g1 else []
    if expected_actions is not None:
        assert len(drafts_g1) == expected_actions, (
            f"expected a full {expected_actions}-action draft, got {len(drafts_g1)}")
    else:
        assert len(drafts_g1) >= 10, f"draft too short to recommend from: {len(drafts_g1)}"
    used = [d.champion_id for d in drafts_g1 if d.action == "pick"][:4]
    recs = recommend_for_session(ds, session_id="t", series_id=s.series_id,
                                 fearless=False, used=used, action="pick", k=5)
    assert recs and all(r.champion_id not in used for r in recs)


def test_draft_lab_recommends_after_a_recorded_draft():
    """The Draft Lab recommends from a recorded draft. CI runs this on the
    bundled SYNTHETIC set; when the local-only GRID slice is present the same
    check also runs on a real 20-action GRID draft (the slice is never
    committed, so it cannot be the only case the suite covers)."""
    from analytics.providers.synthetic import SyntheticProvider
    _draft_lab_check(SyntheticProvider().load())
    full = ROOT / "data" / "local" / "grid_lol_full"
    if not (full / "series.json").exists():
        return
    from analytics.providers.jsondir import JsonDirProvider
    _draft_lab_check(JsonDirProvider(full).load(), expected_actions=20)
