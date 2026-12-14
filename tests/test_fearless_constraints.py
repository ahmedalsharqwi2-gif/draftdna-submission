"""Extra Fearless constraint tests: full Bo5 lock accumulation, bans never lock,
both teams share the lock, draft-complete limit, and a real-series replay
(skipped when the local-only GRID slice is absent)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics.draft import DraftEngine, InvalidDraftAction  # noqa: E402
from analytics.draft import engine as eng  # noqa: E402
from analytics.schemas import Champion, Role  # noqa: E402


def _pool(n=60):
    return {f"C{i:02d}": Champion(champion_id=f"C{i:02d}", name=f"Champion {i:02d}", roles=[Role.MID], tags=[])
            for i in range(1, n + 1)}


def _engine(fearless=True):
    return DraftEngine(champions=_pool(), series_id="S", session_id="D", team_ids=("A", "B"), fearless=fearless)


def _synthetic_dataset():
    from analytics.providers.synthetic import SyntheticProvider
    return SyntheticProvider().load()


def _play_game(e, start):
    """Each team bans 5 and picks 5 distinct champions, ids from start."""
    ids = [f"C{i:02d}" for i in range(start, start + 15)]
    bans, picks = ids[:5], ids[5:15]
    for i, c in enumerate(bans):
        e.ban("A" if i % 2 == 0 else "B", c)
    for i, c in enumerate(picks):
        e.pick("A" if i % 2 == 0 else "B", c)
    return bans, picks


def test_bo5_locks_accumulate_and_both_teams_share_them():
    e = _engine()
    all_picks = []
    for g in range(4):
        _, picks = _play_game(e, 1 + g * 15)
        all_picks += picks
        e.new_game()
    assert set(e.to_session().used_champions) == set(all_picks) and len(all_picks) == 40
    for c in all_picks:
        for team in ("A", "B"):
            with pytest.raises(InvalidDraftAction) as ei:
                e.pick(team, c)
            assert ei.value.code == eng.FEARLESS_LOCKED


def test_bans_do_not_lock_under_fearless():
    e = _engine()
    bans, _ = _play_game(e, 1)
    e.new_game()
    for c in bans:
        assert e.is_available(c)


def test_non_fearless_never_locks_across_games():
    e = _engine(fearless=False)
    _, picks = _play_game(e, 1)
    e.new_game()
    assert all(e.is_available(c) for c in picks)


def test_twenty_first_event_rejected():
    e = _engine(fearless=False)
    _play_game(e, 1)
    for i in range(5):
        e.ban("A", f"C{40 + i:02d}")
    with pytest.raises(InvalidDraftAction) as ei:
        e.ban("A", "C50")
    assert ei.value.code == eng.DRAFT_COMPLETE


def _replay_every_draft(ds, limit=None):
    """Push each recorded match's draft through the engine; return games replayed."""
    from analytics.draft import DraftEngine, InvalidDraftAction  # noqa: F401
    champs = {c.champion_id: c for c in ds.champions}
    by_match: dict[str, list] = {}
    for d in ds.drafts:
        by_match.setdefault(d.match_id, []).append(d)
    n = 0
    for m in ds.matches:
        evs = sorted(by_match.get(m.match_id, []), key=lambda d: d.order)
        if not evs:
            continue
        e = DraftEngine(champions=champs, series_id=m.series_id, session_id="r",
                        team_ids=(m.blue_team_id, m.red_team_id), fearless=False)
        for d in evs:
            (e.ban if d.action == "ban" else e.pick)(d.team_id, d.champion_id)
        n += 1
        if limit and n >= limit:
            break
    return n


def test_every_recorded_draft_replays_without_illegal_events():
    """Replay recorded drafts through the engine as non-Fearless: a recorded
    draft must never trip a constraint, which is what validates the engine
    against pick/ban order. CI runs this on the bundled SYNTHETIC set, which
    ships; when the local-only GRID slice is present it replays 40 real series
    on top of that (the slice itself is never committed)."""
    n = _replay_every_draft(_synthetic_dataset())
    assert n >= 40, f"only {n} synthetic matches replayed"
    full = ROOT / "data" / "local" / "grid_lol_full"
    if not (full / "series.json").exists():
        return
    from analytics.providers.jsondir import JsonDirProvider
    ds = JsonDirProvider(full).load()
    champs = {c.champion_id: c for c in ds.champions}
    by_match: dict[str, list] = {}
    for d in ds.drafts:
        by_match.setdefault(d.match_id, []).append(d)
    n = 0
    for s in ds.series[:40]:
        for m in sorted((m for m in ds.matches if m.series_id == s.series_id), key=lambda m: m.game_number):
            e = DraftEngine(champions=champs, series_id=s.series_id, session_id="r",
                            team_ids=(s.team_a_id, s.team_b_id), fearless=False)
            evs = sorted(by_match.get(m.match_id, []), key=lambda d: d.order)
            if len(evs) != 20:
                continue
            for d in evs:
                (e.ban if d.action == "ban" else e.pick)(d.team_id, d.champion_id)
            n += 1
    assert n >= 40


def test_full_bo5_five_games_lock_fifty_distinct_champions():
    e = DraftEngine(champions={f"C{i:03d}": Champion(champion_id=f"C{i:03d}", name=str(i), roles=[Role.MID], tags=[])
                               for i in range(1, 121)},
                    series_id="S", session_id="D", team_ids=("A", "B"), fearless=True)
    locked = []
    for g in range(5):
        base = g * 20
        for i in range(5):
            e.ban("A" if i % 2 == 0 else "B", f"C{base + 1 + i:03d}")
        for i in range(10):
            c = f"C{base + 6 + i:03d}"
            e.pick("A" if i % 2 == 0 else "B", c)
            locked.append(c)
        if g < 4:
            e.new_game()
    # game 5 in progress: all 40 earlier picks locked, current game's picks block repeats too
    assert len(set(e.to_session().used_champions)) == 40  # locks carried into game 5
    for c in locked:  # 40 locked + 10 picked this game
        assert not e.is_available(c)
    # game-5 bans from games 1-4 are free again (bans never carry)
    assert e.is_available("C001") and e.is_available("C021")
