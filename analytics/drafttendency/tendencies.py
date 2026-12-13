"""Draft tendency computation for the opponent panel.

Answers four coach questions that the product previously could not, using only
recorded draft actions and match records:

- opening picks: the champion a team picked first in a game, per game
- ban targets: the champions a team banned, per game
- ban responses: what a team picked on the turn immediately after the
  opposing team banned champion X
- game 3 with a 2-0 series lead: picks in the third game of a series the team
  led 2-0 after two games

Every count carries its denominator and the match ids behind it. Nothing is
inferred: a champion is never reported as a tendency unless the recorded
actions contain it, and an empty result is reported as empty with the reason.

The window matters. By default every match in the dataset that the team played
is counted, which is right for scouting a team you are not about to face. A
consumer preparing for a specific series must pass ``before_series_id`` (or
``before_match_id``) so that the target series and everything played after it
are excluded: otherwise the games it is trying to predict are inside its own
evidence. Every result names the window it used and the matches it left out.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean, median
from typing import Optional

from pydantic import BaseModel, ConfigDict

from analytics import ANALYTICS_VERSION
from analytics.providers.base import Dataset

DRAFTTENDENCY_VERSION = "0.1.0"


class ChampionCount(BaseModel):
    model_config = ConfigDict(extra="forbid")

    champion_id: str
    times: int
    share: Optional[float] = None      # times / the denominator named on the parent block
    match_ids: list[str] = []
    evidence_ids: list[str] = []


class BanResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    banned_champion_id: str            # what the opposing team banned
    pick_champion_id: str              # what this team picked on the next turn
    times: int
    share_of_those_bans: Optional[float] = None
    match_ids: list[str] = []
    evidence_ids: list[str] = []


class GameLength(BaseModel):
    model_config = ConfigDict(extra="forbid")

    games: int = 0
    mean_s: Optional[float] = None
    median_s: Optional[float] = None
    min_s: Optional[int] = None
    max_s: Optional[int] = None
    match_ids: list[str] = []
    evidence_ids: list[str] = []


class DraftTendencies(BaseModel):
    model_config = ConfigDict(extra="forbid")

    team_id: str
    games: int = 0                     # games with at least one recorded draft action
    opening_picks: list[ChampionCount] = []
    ban_targets: list[ChampionCount] = []
    ban_responses: list[BanResponse] = []      # only pairs that repeat at least twice
    ban_response_turns: int = 0                # ban turns examined, repeated or not
    opening_repeat_max: int = 0                # highest opening-pick count, any champion
    game3_with_two_game_lead: list[ChampionCount] = []
    game3_with_two_game_lead_series: list[str] = []
    game_length: GameLength = GameLength()
    # The window the counts were computed over. A cutoff is the only thing that
    # keeps a target series out of its own evidence.
    window_kind: str = "all_matches"          # all_matches | before_series | before_match
    window_target: Optional[str] = None       # the series or match id the cutoff names
    window_games: int = 0                     # team matches inside the window
    window_note: str = ""                     # one line, printed next to the counts
    excluded_match_ids: list[str] = []        # team matches the cutoff left out
    caveats: list[str] = []
    evidence_ids: list[str] = []
    drafttendency_version: str = DRAFTTENDENCY_VERSION
    analytics_version: str = ANALYTICS_VERSION


def _drafts_by_match(ds: Dataset) -> dict[str, list]:
    out: dict[str, list] = defaultdict(list)
    for d in ds.drafts:
        out[d.match_id].append(d)
    for actions in out.values():
        actions.sort(key=lambda a: a.order)
    return dict(out)


def _top(counter: Counter, denominator: int, team_id: str, top: int,
         match_ids_by_champ: dict[str, list[str]], kind: str) -> list[ChampionCount]:
    rows: list[ChampionCount] = []
    for champ, times in counter.most_common(top):
        mids = sorted(match_ids_by_champ[champ])
        rows.append(
            ChampionCount(
                champion_id=champ,
                times=times,
                share=round(times / denominator, 4) if denominator else None,
                match_ids=mids,
                evidence_ids=[f"{kind}:{team_id}:{mid}:{champ}" for mid in mids],
            )
        )
    return rows


def _order_key(m) -> tuple:
    """Total chronological order over matches: date, then series, then game."""
    return (m.played_at, m.series_id, m.game_number or 0, m.match_id)


def _window(ds: Dataset, team_id: str,
            before_series_id: Optional[str],
            before_match_id: Optional[str]) -> tuple[list, Optional[tuple], str, Optional[str], list[str]]:
    """Resolve the cutoff into (team matches inside the window, cutoff key, kind, target, excluded ids)."""
    if before_series_id and before_match_id:
        raise ValueError("pass at most one cutoff: before_series_id or before_match_id")
    all_games = [m for m in ds.matches if team_id in (m.blue_team_id, m.red_team_id)]
    kind, target, cutoff = "all_matches", None, None
    if before_series_id:
        target_matches = [m for m in ds.matches if m.series_id == before_series_id]
        if not target_matches:
            raise ValueError(f"unknown series {before_series_id!r}: no match carries that series_id")
        cutoff = min(_order_key(m) for m in target_matches)
        kind, target = "before_series", before_series_id
    elif before_match_id:
        target_matches = [m for m in ds.matches if m.match_id == before_match_id]
        if not target_matches:
            raise ValueError(f"unknown match {before_match_id!r}")
        cutoff = _order_key(target_matches[0])
        kind, target = "before_match", before_match_id
    if cutoff is None:
        return all_games, None, kind, target, []
    inside = [m for m in all_games if _order_key(m) < cutoff]
    kept = {m.match_id for m in inside}
    excluded = sorted(m.match_id for m in all_games if m.match_id not in kept)
    return inside, cutoff, kind, target, excluded


def draft_tendencies(ds: Dataset, team_id: str, top: int = 5, *,
                     before_series_id: Optional[str] = None,
                     before_match_id: Optional[str] = None) -> DraftTendencies:
    games, _cutoff, window_kind, window_target, excluded_ids = _window(
        ds, team_id, before_series_id, before_match_id)
    by_match = _drafts_by_match(ds)
    played = [m for m in games if by_match.get(m.match_id)]
    caveats: list[str] = []

    opening: Counter = Counter()
    opening_mids: dict[str, list[str]] = defaultdict(list)
    bans: Counter = Counter()
    ban_mids: dict[str, list[str]] = defaultdict(list)
    response: Counter = Counter()
    response_mids: dict[str, list[str]] = defaultdict(list)
    ban_turns_by_champ: Counter = Counter()

    for m in played:
        actions = by_match[m.match_id]
        mine = [a for a in actions if a.team_id == team_id]
        picks = [a for a in mine if a.action == "pick"]
        if picks:
            first = picks[0]
            opening[first.champion_id] += 1
            opening_mids[first.champion_id].append(m.match_id)
        for a in mine:
            if a.action == "ban":
                bans[a.champion_id] += 1
                ban_mids[a.champion_id].append(m.match_id)
        for i, a in enumerate(actions):
            if a.action != "pick" or a.team_id != team_id or i == 0:
                continue
            prev = actions[i - 1]
            if prev.action != "ban" or prev.team_id == team_id:
                continue
            ban_turns_by_champ[prev.champion_id] += 1
            key = f"{prev.champion_id}>{a.champion_id}"
            response[key] += 1
            response_mids[key].append(m.match_id)

    # Game 3 picks in a series the team led 2-0 after two games.
    by_series: dict[str, list] = defaultdict(list)
    for m in games:
        if m.series_id:
            by_series[m.series_id].append(m)
    g3: Counter = Counter()
    g3_mids: dict[str, list[str]] = defaultdict(list)
    g3_series: list[str] = []
    for series_id, ms in sorted(by_series.items()):
        ordered = sorted(ms, key=lambda m: m.game_number or 0)
        first_two = [m for m in ordered if (m.game_number or 0) <= 2]
        third = [m for m in ordered if (m.game_number or 0) == 3]
        if not third or len(first_two) < 2:
            continue
        if all(m.winner_team_id == team_id for m in first_two):
            g3_series.append(series_id)
            m3 = third[0]
            for a in by_match.get(m3.match_id, []):
                if a.team_id == team_id and a.action == "pick":
                    g3[a.champion_id] += 1
                    g3_mids[a.champion_id].append(m3.match_id)

    durations = [m.duration_s for m in games if getattr(m, "duration_s", None)]
    game_length = GameLength(
        games=len(durations),
        mean_s=round(mean(durations), 1) if durations else None,
        median_s=round(median(durations), 1) if durations else None,
        min_s=min(durations) if durations else None,
        max_s=max(durations) if durations else None,
        match_ids=sorted(m.match_id for m in games if getattr(m, "duration_s", None)),
        evidence_ids=[f"game_length:{team_id}:{m.match_id}"
                      for m in games if getattr(m, "duration_s", None)],
    )

    n_games = len(played)
    if window_kind == "all_matches":
        window_note = (
            f"Window: every match in this dataset that this team played ({n_games} with "
            "recorded draft actions). No cutoff is applied, so a match played after the "
            "series a coach is preparing for would be counted here too; pass before_series_id "
            "to keep the target series out of its own evidence."
        )
    else:
        window_note = (
            f"Window: {n_games} matches for this team strictly before "
            f"{'series' if window_kind == 'before_series' else 'match'} {window_target}; "
            f"{len(excluded_ids)} later match(es) in the dataset are excluded."
        )
        caveats.append(window_note)
    if n_games < 10:
        caveats.append(
            f"Small sample: {n_games} games carry draft actions for this team."
        )
    if not g3_series:
        caveats.append(
            "No series in the dataset where this team led 2-0 after two games, so "
            "there is no game-3 pick to report. This is an empty result, not a zero."
        )
    elif len(g3_series) <= 2:
        caveats.append(
            f"Game-3 sample is {len(g3_series)} series; read the picks as examples, "
            "not as a rate."
        )
    if not any(t >= 2 for t in response.values()):
        caveats.append(
            f"No ban-response pair repeats: {sum(ban_turns_by_champ.values())} turns examined, and every "
            "champion this team picked straight after an opposing ban appeared once. Nothing "
            "is reported as a response pattern."
        )
    caveats.append(
        "Counts are recorded draft actions only. The dataset does not record why a "
        "champion was picked or banned, so no reason is inferred."
    )

    responses: list[BanResponse] = []
    ban_response_turns = sum(ban_turns_by_champ.values())
    for key, times in response.most_common(top):
        if times < 2:
            continue
        banned, picked = key.split(">", 1)
        denom = ban_turns_by_champ[banned]
        mids = sorted(response_mids[key])
        responses.append(
            BanResponse(
                banned_champion_id=banned,
                pick_champion_id=picked,
                times=times,
                share_of_those_bans=round(times / denom, 4) if denom else None,
                match_ids=mids,
                evidence_ids=[f"ban_response:{team_id}:{mid}:{banned}>{picked}" for mid in mids],
            )
        )

    opening_rows = opening_picks_rows(opening, opening_mids, team_id, top)
    ban_rows = _top(bans, n_games, team_id, top, ban_mids, "ban_target")
    g3_rows = _top(g3, 0, team_id, top, g3_mids, "game3_lead")
    evidence = (
        [e for r in opening_rows for e in r.evidence_ids]
        + [e for r in ban_rows for e in r.evidence_ids]
        + [e for r in responses for e in r.evidence_ids]
        + [e for r in g3_rows for e in r.evidence_ids]
        + game_length.evidence_ids
    )

    return DraftTendencies(
        team_id=team_id,
        games=n_games,
        opening_picks=opening_rows,
        ban_targets=ban_rows,
        ban_responses=responses,
        ban_response_turns=ban_response_turns,
        opening_repeat_max=max(opening.values()) if opening else 0,
        game3_with_two_game_lead=g3_rows,
        game3_with_two_game_lead_series=g3_series,
        game_length=game_length,
        window_kind=window_kind,
        window_target=window_target,
        window_games=n_games,
        window_note=window_note,
        excluded_match_ids=excluded_ids,
        caveats=caveats,
        evidence_ids=evidence,
    )


def opening_picks_rows(opening: Counter, mids: dict[str, list[str]], team_id: str,
                       top: int) -> list[ChampionCount]:
    denom = sum(opening.values())
    return _top(opening, denom, team_id, top, mids, "opening_pick")
