"""Counter-strategy and Fearless tendency analysis (hackathon brief:
"Data-Backed 'How to Win' Insights" and "how does the opponent's draft
strategy shift in a Fearless Draft Game 3, 4, or 5 scenario?").

Everything is computed from the recorded dataset (C9's pro games), with the
sample size shown on every statement. Numbers describe the record; they are
not predictions. The dataset contains C9's games only, so "opponent win rate"
means the opponent's win rate in their games against Cloud9.

Fearless era is 2025+ (LTA introduced Fearless Draft); game-1 pick rates and
deep-game comfort picks are computed on 2025+ series; ban-response rates use
all series 2014-2026 for sample size and say so.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from typing import Optional

from pydantic import BaseModel, ConfigDict

from analytics.providers.base import Dataset

COUNTERSTRATEGY_VERSION = "0.1.0"
FEARLESS_ERA_START = 2025
MIN_SERIES = 3  # below this, statements are suppressed as too thin to show


class PickRate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    champion_id: str
    games: int
    series: int
    rate: float                    # series in which the champion was picked by this team in game 1
    match_ids: list[str] = []


class BanResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    champion_id: str
    era: str                       # "all years 2014-2026" - sample is too thin per era
    series_when_banned: int
    wins_when_banned: int
    win_rate_when_banned: Optional[float]
    series_when_open: int
    wins_when_open: int
    win_rate_when_open: Optional[float]
    match_ids: list[str] = []


class CounterStrategy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    team_id: str
    series_vs_c9: int
    fearless_series: int
    game1_pick_rates: list[PickRate] = []       # fearless era, game 1 only, sorted by rate
    deep_game_picks: list[PickRate] = []        # fearless era, games 3-5 comfort picks
    ban_responses: list[BanResponse] = []       # top game-1 champs: record when banned vs open
    match_ids: list[str] = []


def _series_games(ds: Dataset) -> dict[str, list]:
    out: dict[str, list] = defaultdict(list)
    for m in ds.matches:
        out[m.series_id].append(m)
    return out


def _year(m) -> int:
    return int(str(m.played_at)[:4])


def counter_strategies(ds: Dataset, focus_team_id: str = "C9", min_series: int = MIN_SERIES) -> list[CounterStrategy]:
    games_by_series = _series_games(ds)
    picks_by_match: dict[str, list] = defaultdict(list)
    bans_by_match: dict[str, list] = defaultdict(list)
    for d in ds.drafts:
        if d.action == "pick":
            picks_by_match[d.match_id].append(d)
        elif d.action == "ban":
            bans_by_match[d.match_id].append(d)

    opponents: dict[str, list] = defaultdict(list)  # team_id -> list of (series, games sorted)
    for s in ds.series:
        if focus_team_id not in (s.team_a_id, s.team_b_id):
            continue
        opp = s.team_b_id if s.team_a_id == focus_team_id else s.team_a_id
        games = sorted(games_by_series.get(s.series_id, []), key=lambda m: m.game_number)
        if games:
            opponents[opp].append((s, games))

    out: list[CounterStrategy] = []
    for opp, entries in sorted(opponents.items()):
        if len(entries) < min_series:
            continue
        fe = [(s, g) for s, g in entries if _year(g[0]) >= FEARLESS_ERA_START]
        g1_counts: Counter = Counter(); g1_series: dict[str, set] = defaultdict(set)
        deep_counts: Counter = Counter(); deep_series: dict[str, set] = defaultdict(set)
        for s, games in fe:
            for m in games:
                opp_picks = [d.champion_id for d in picks_by_match.get(m.match_id, []) if d.team_id == opp]
                if m.game_number == 1 and opp_picks:
                    for c in set(opp_picks):
                        g1_counts[c] += 1
                        g1_series[c].add(s.series_id)
                if m.game_number >= 3 and opp_picks:
                    for c in set(opp_picks):
                        deep_counts[c] += 1
                        deep_series[c].add(s.series_id)
        n_fe = len(fe)
        g1_rates = [PickRate(champion_id=c, games=g1_counts[c], series=len(g1_series[c]),
                             rate=len(g1_series[c]) / n_fe if n_fe else 0.0,
                             match_ids=[])
                    for c in g1_counts]
        g1_rates.sort(key=lambda r: (-r.rate, -r.series, r.champion_id))
        deep_rates = [PickRate(champion_id=c, games=deep_counts[c], series=len(deep_series[c]),
                               rate=deep_counts[c] / max(1, sum(1 for _, games in fe for m in games if m.game_number >= 3)),
                               match_ids=[])
                      for c in deep_counts]
        deep_rates.sort(key=lambda r: (-r.games, -r.series, r.champion_id))

        # ban response on the top game-1 champions, all years for sample size
        responses: list[BanResponse] = []
        for top in g1_rates[:3]:
            c = top.champion_id
            banned_w = banned_n = open_w = open_n = 0
            mids: list[str] = []
            for s, games in entries:
                g1 = next((m for m in games if m.game_number == 1), None)
                later = [m for m in games if m.game_number >= 2]
                if g1 is None or not later:
                    continue
                c9_bans = {d.champion_id for d in bans_by_match.get(g1.match_id, []) if d.team_id == focus_team_id}
                opp_picked = c in {d.champion_id for d in picks_by_match.get(g1.match_id, []) if d.team_id == opp}
                if not opp_picked and c not in c9_bans:
                    continue
                wins = sum(1 for m in later if m.winner_team_id == opp)
                mids.extend(m.match_id for m in later)
                if c in c9_bans:
                    banned_n += len(later); banned_w += wins
                else:
                    open_n += len(later); open_w += wins
            responses.append(BanResponse(
                champion_id=c, era="all years 2014-2026",
                series_when_banned=banned_n, wins_when_banned=banned_w,
                win_rate_when_banned=(banned_w / banned_n) if banned_n else None,
                series_when_open=open_n, wins_when_open=open_w,
                win_rate_when_open=(open_w / open_n) if open_n else None,
                match_ids=sorted(mids)))
        out.append(CounterStrategy(
            team_id=opp, series_vs_c9=len(entries), fearless_series=n_fe,
            game1_pick_rates=g1_rates[:10], deep_game_picks=deep_rates[:10],
            ban_responses=responses,
            match_ids=sorted({m.match_id for _, games in entries for m in games})))
    return out
