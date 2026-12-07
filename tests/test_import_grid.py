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


def test_convert_series_no_full_state(tmp_path):
    fp = tmp_path / "events_x_grid.jsonl.zst"
    cctx = zstandard.ZstdCompressor()
    fp.write_bytes(cctx.compress((_env(1, [{"id": "e", "includesFullState": False, "type": "grid-started-feed",
                                            "actor": {"type": "grid", "id": "g"}, "action": "started",
                                            "target": {"type": "feed", "id": "f"}}]) + "\n").encode()))
    assert convert_series(fp, {}) is None
