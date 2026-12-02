"""Fearless Draft constraint engine (brief sections 15-16).

Tracks one draft series and enforces pick/ban legality:

- a champion can be banned at most once per game;
- a champion can be picked at most once per game (either team);
- a champion banned in the current game cannot be picked in it;
- under Fearless rules, a champion picked in any earlier game of the
  series is locked out of every later game (bans do not carry over).

The engine only validates and tracks state. It never invents availability:
anything unknown is rejected with a stable machine-readable code.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from analytics.schemas import Champion, DraftEvent, DraftSession

# Stable rejection codes (mirrors validation.py style).
UNKNOWN_CHAMPION = "UNKNOWN_CHAMPION"
ALREADY_BANNED = "ALREADY_BANNED"
ALREADY_PICKED = "ALREADY_PICKED"
PICKED_BANNED = "PICKED_BANNED"
FEARLESS_LOCKED = "FEARLESS_LOCKED"
WRONG_TEAM = "WRONG_TEAM"
DRAFT_COMPLETE = "DRAFT_COMPLETE"


class InvalidDraftAction(ValueError):
    """A ban/pick that violates draft rules. Carries a stable ``code``."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass
class DraftEngine:
    """Constraint state for one series draft, game by game."""

    champions: dict[str, Champion]
    series_id: str
    session_id: str
    team_ids: tuple[str, str]
    fearless: bool = False
    game_number: int = field(default=0, init=False)
    _bans: set[str] = field(default_factory=set, init=False)
    _picks: set[str] = field(default_factory=set, init=False)
    _series_locked: set[str] = field(default_factory=set, init=False)
    _events: list[DraftEvent] = field(default_factory=list, init=False)
    _order_in_game: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        if len(set(self.team_ids)) != 2:
            raise ValueError("a series draft needs exactly two distinct teams")
        self.new_game()

    # ------------------------------------------------------------------ state
    def new_game(self) -> int:
        """Start the next game. Under Fearless, earlier picks stay locked."""
        if self.game_number > 0 and self.fearless:
            self._series_locked |= self._picks
        self.game_number += 1
        self._bans = set()
        self._picks = set()
        self._order_in_game = 0
        return self.game_number

    def to_session(self) -> DraftSession:
        """Snapshot as the canonical DraftSession schema."""
        return DraftSession(
            session_id=self.session_id,
            series_id=self.series_id,
            fearless=self.fearless,
            used_champions=sorted(self._series_locked),
        )

    @property
    def events(self) -> list[DraftEvent]:
        return list(self._events)

    # -------------------------------------------------------------- validity
    def unavailable_reason(self, champion_id: str) -> Optional[str]:
        """Why a champion cannot be picked right now, or None if it can."""
        if champion_id not in self.champions:
            return UNKNOWN_CHAMPION
        if champion_id in self._bans:
            return PICKED_BANNED
        if champion_id in self._picks:
            return ALREADY_PICKED
        if self.fearless and champion_id in self._series_locked:
            return FEARLESS_LOCKED
        return None

    def is_available(self, champion_id: str) -> bool:
        return self.unavailable_reason(champion_id) is None

    def available(self, role: Optional[str] = None) -> list[str]:
        """Champion ids pickable right now, optionally filtered by role."""
        out = []
        for cid, c in sorted(self.champions.items()):
            if role is not None and not any(r.value == role for r in c.roles):
                continue
            if self.is_available(cid):
                out.append(cid)
        return out

    # -------------------------------------------------------------- actions
    def _check_team(self, team_id: str) -> None:
        if team_id not in self.team_ids:
            raise InvalidDraftAction(WRONG_TEAM, f"team {team_id} is not in this series")

    def _record(self, team_id: str, action: str, champion_id: str) -> DraftEvent:
        if self._order_in_game >= 20:
            raise InvalidDraftAction(DRAFT_COMPLETE, "draft is complete (20 events)")
        self._order_in_game += 1
        e = DraftEvent(
            match_id=f"{self.session_id}-G{self.game_number}",
            order=self._order_in_game,
            team_id=team_id,
            action=action,
            champion_id=champion_id,
        )
        self._events.append(e)
        return e

    def ban(self, team_id: str, champion_id: str) -> DraftEvent:
        self._check_team(team_id)
        if champion_id not in self.champions:
            raise InvalidDraftAction(UNKNOWN_CHAMPION, f"champion {champion_id} is not in the pool")
        if champion_id in self._bans:
            raise InvalidDraftAction(ALREADY_BANNED, f"{champion_id} is already banned this game")
        if champion_id in self._picks:
            raise InvalidDraftAction(ALREADY_PICKED, f"{champion_id} is already picked this game")
        self._bans.add(champion_id)
        return self._record(team_id, "ban", champion_id)

    def pick(self, team_id: str, champion_id: str) -> DraftEvent:
        self._check_team(team_id)
        reason = self.unavailable_reason(champion_id)
        if reason is not None:
            raise InvalidDraftAction(reason, f"cannot pick {champion_id}: {reason}")
        self._picks.add(champion_id)
        return self._record(team_id, "pick", champion_id)

    # -------------------------------------------------------------- rebuild
    @classmethod
    def from_drafts(
        cls,
        champions: list[Champion],
        series_id: str,
        team_ids: tuple[str, str],
        fearless: bool,
        drafts: list[DraftEvent],
        matches: list,
        session_id: str = "rebuilt",
    ) -> "DraftEngine":
        """Rebuild engine state from recorded draft events of a series.

        ``matches`` supplies game ordering (match_id -> game_number); events
        are replayed in (game_number, order) sequence. Any illegal event in
        the record raises InvalidDraftAction, surfacing data problems instead
        of hiding them.
        """
        eng = cls(
            champions={c.champion_id: c for c in champions},
            series_id=series_id,
            session_id=session_id,
            team_ids=team_ids,
            fearless=fearless,
        )
        game_no = {m.match_id: m.game_number for m in matches if m.series_id == series_id}
        evs = [e for e in drafts if e.match_id in game_no]
        evs.sort(key=lambda e: (game_no[e.match_id], e.order))
        current = 1
        for e in evs:
            g = game_no[e.match_id]
            while current < g:
                eng.new_game()
                current += 1
            if e.action == "ban":
                eng.ban(e.team_id, e.champion_id)
            else:
                eng.pick(e.team_id, e.champion_id)
        return eng
