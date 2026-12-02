"""Player / roster fit (brief: player-role fit section).

Everything here is computed from stat lines, champions and players the dataset already has
(the SYNTHETIC provider; nothing added). Nothing is a win probability. Observed counts and
rates are labelled OBSERVED; indices built by a formula are labelled HEURISTIC and expose
their components. Every number carries EvidenceReference ids, one per contributing match
(id shape "roster_fit:<player>:<match>:<champion>", so the UI can open the match).
Missing stat values stay None; they are never treated as 0.
"""
from __future__ import annotations
from collections import Counter
from typing import Optional
from pydantic import BaseModel, ConfigDict
from analytics import ANALYTICS_VERSION
from analytics.providers.base import Dataset
from analytics.schemas import EvidenceReference

ROSTERFIT_VERSION = "0.1.0"
MIN_GAMES_CONFIDENT = 10      # below this a player's numbers are flagged exploratory
FAMILIARITY_CAP = 5           # games on a champion after which familiarity stops growing
W_ROLE, W_FAMILIAR, W_TAG = 0.4, 0.4, 0.2   # heuristic weights, disclosed in the response

HEURISTIC_NOTE = ("HEURISTIC fit index (0-1) from role eligibility, familiarity and tag overlap. "
                  "It ranks options; it is not a win probability and was not validated against outcomes.")


class RosterFitError(ValueError):
    pass


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PoolEntry(_M):
    champion_id: str
    games: int
    wins: int                              # OBSERVED
    win_rate: Optional[float] = None       # OBSERVED, wins / games
    avg_kills: Optional[float] = None
    avg_deaths: Optional[float] = None
    avg_assists: Optional[float] = None
    evidence_ids: list[str] = []


class PlayerFit(_M):
    player_id: str
    handle: str
    primary_role: str
    games: int
    wins: int
    win_rate: Optional[float] = None               # OBSERVED
    role_consistency: Optional[float] = None       # OBSERVED: games in primary role / games
    off_role_games: int = 0
    pool: list[PoolEntry] = []                     # sorted by games desc
    pool_size: int = 0
    top_champion_share: Optional[float] = None     # OBSERVED
    effective_pool_size: Optional[float] = None    # HEURISTIC: 1 / sum(share^2)
    role_eligible_pick_rate: Optional[float] = None  # OBSERVED: picks whose champion lists the player's role
    tag_affinity: dict[str, float] = {}            # OBSERVED: share of games on a champion carrying the tag
    avg_damage: Optional[float] = None
    avg_damage_share: Optional[float] = None       # OBSERVED: player damage / team damage, per game
    avg_vision: Optional[float] = None
    avg_deaths: Optional[float] = None
    labels: dict[str, str] = {}                    # metric name -> OBSERVED | HEURISTIC
    exploratory: bool = False
    caveats: list[str] = []
    evidence_ids: list[str] = []


class RosterFit(_M):
    team_id: str
    team_name: str
    is_synthetic: bool
    players: list[PlayerFit]
    roles_covered: list[str]
    roles_missing: list[str]
    caveats: list[str]
    evidence_ids: list[str]
    rosterfit_version: str = ROSTERFIT_VERSION
    analytics_version: str = ANALYTICS_VERSION


class ChampionFitComponent(_M):
    name: str
    value: Optional[float] = None
    weight: float
    note: str = ""


class ChampionFit(_M):
    player_id: str
    handle: str
    champion_id: str
    fit_index: float                               # HEURISTIC 0-1
    label: str = "HEURISTIC"
    is_heuristic_not_probability: bool = True
    components: list[ChampionFitComponent]
    games_on_champion: int
    evidence_ids: list[str]
    caveats: list[str] = []
    note: str = HEURISTIC_NOTE


def _ev(player_id: str, match_id: str, champion_id: str, note: str) -> EvidenceReference:
    return EvidenceReference(evidence_id=f"roster_fit:{player_id}:{match_id}:{champion_id}", kind="match",
                             match_id=match_id, ref=champion_id, note=note)


def _mean(vals: list[int]) -> Optional[float]:
    return round(sum(vals) / len(vals), 4) if vals else None


def _lines(ds: Dataset, team_id: str):
    """Stat lines for the team, with match lookup. Only games this team played."""
    matches = {m.match_id: m for m in ds.matches}
    return [s for s in ds.stats if s.team_id == team_id and s.match_id in matches], matches


def _player_fit(ds: Dataset, player, lines, matches, champs, team_dmg) -> PlayerFit:
    mine = sorted([s for s in lines if s.player_id == player.player_id], key=lambda s: s.match_id)
    n = len(mine)
    ev_all = [_ev(player.player_id, s.match_id, s.champion_id, f"{s.role.value} on {s.champion_id}") for s in mine]
    caveats: list[str] = []
    if n == 0:
        return PlayerFit(player_id=player.player_id, handle=player.handle, primary_role=player.primary_role.value,
                         games=0, wins=0, exploratory=True,
                         caveats=["No stat lines for this player; nothing is computed."])
    wins = sum(1 for s in mine if matches[s.match_id].winner_team_id == s.team_id)
    decided = sum(1 for s in mine if matches[s.match_id].winner_team_id is not None)
    off = sum(1 for s in mine if s.role != player.primary_role)
    by_champ: dict[str, list] = {}
    for s in mine:
        by_champ.setdefault(s.champion_id, []).append(s)
    pool = []
    for cid, ss in by_champ.items():
        w = sum(1 for s in ss if matches[s.match_id].winner_team_id == s.team_id)
        d = sum(1 for s in ss if matches[s.match_id].winner_team_id is not None)
        pool.append(PoolEntry(
            champion_id=cid, games=len(ss), wins=w, win_rate=round(w / d, 4) if d else None,
            avg_kills=_mean([s.kills for s in ss if s.kills is not None]),
            avg_deaths=_mean([s.deaths for s in ss if s.deaths is not None]),
            avg_assists=_mean([s.assists for s in ss if s.assists is not None]),
            evidence_ids=[_ev(player.player_id, s.match_id, cid, "pool").evidence_id for s in ss]))
    pool.sort(key=lambda p: (-p.games, p.champion_id))
    shares = [p.games / n for p in pool]
    elig = sum(1 for s in mine if s.champion_id in champs and s.role in champs[s.champion_id].roles)
    tags = Counter()
    for s in mine:
        for t in set(champs[s.champion_id].tags) if s.champion_id in champs else ():
            tags[t] += 1
    dmg = [s.damage_to_champions for s in mine if s.damage_to_champions is not None]
    shr = [s.damage_to_champions / team_dmg[(s.match_id, s.team_id)] for s in mine
           if s.damage_to_champions is not None and team_dmg.get((s.match_id, s.team_id))]
    exploratory = n < MIN_GAMES_CONFIDENT
    if exploratory:
        caveats.append(f"Only {n} games; treat as exploratory (below {MIN_GAMES_CONFIDENT}).")
    if off == 0:
        caveats.append("Player appears only in their primary role in this dataset, so role flexibility cannot be assessed.")
    if len(dmg) < n:
        caveats.append(f"{n - len(dmg)} stat lines lack damage; averages use available values only.")
    if decided < n:
        caveats.append(f"{n - decided} games have no recorded winner and are excluded from win rate.")
    return PlayerFit(
        player_id=player.player_id, handle=player.handle, primary_role=player.primary_role.value,
        games=n, wins=wins, win_rate=round(wins / decided, 4) if decided else None,
        role_consistency=round((n - off) / n, 4), off_role_games=off, pool=pool, pool_size=len(pool),
        top_champion_share=round(shares[0], 4), effective_pool_size=round(1 / sum(x * x for x in shares), 3),
        role_eligible_pick_rate=round(elig / n, 4),
        tag_affinity={t: round(c / n, 4) for t, c in sorted(tags.items(), key=lambda kv: (-kv[1], kv[0]))},
        avg_damage=_mean(dmg), avg_damage_share=round(sum(shr) / len(shr), 4) if shr else None,
        avg_vision=_mean([s.vision_score for s in mine if s.vision_score is not None]),
        avg_deaths=_mean([s.deaths for s in mine if s.deaths is not None]),
        labels={"win_rate": "OBSERVED", "role_consistency": "OBSERVED", "top_champion_share": "OBSERVED",
                "role_eligible_pick_rate": "OBSERVED", "tag_affinity": "OBSERVED", "avg_damage_share": "OBSERVED",
                "effective_pool_size": "HEURISTIC"},
        exploratory=exploratory, caveats=caveats, evidence_ids=[e.evidence_id for e in ev_all])


def build_roster_fit(ds: Dataset, team_id: str) -> RosterFit:
    team = next((t for t in ds.teams if t.team_id == team_id), None)
    if team is None:
        raise RosterFitError(f"unknown team {team_id}")
    lines, matches = _lines(ds, team_id)
    champs = {c.champion_id: c for c in ds.champions}
    team_dmg: dict = {}
    for s in ds.stats:
        if s.damage_to_champions is not None:
            k = (s.match_id, s.team_id)
            team_dmg[k] = team_dmg.get(k, 0) + s.damage_to_champions
    roster = sorted([p for p in ds.players if p.team_id == team_id], key=lambda p: p.player_id)
    players = [_player_fit(ds, p, lines, matches, champs, team_dmg) for p in roster]
    covered = sorted({p.primary_role for p in players if p.games > 0})
    missing = sorted({"top", "jungle", "mid", "bot", "support"} - set(covered))
    caveats = [f"Data is {'SYNTHETIC (fictional teams and champions)' if ds.source_type.value == 'synthetic' else ds.source_type.value}.",
               "Fit values are descriptive and heuristic. No win probability is claimed."]
    if missing:
        caveats.append("Roles with no data: " + ", ".join(missing) + ".")
    return RosterFit(team_id=team_id, team_name=team.name, is_synthetic=ds.source_type.value == "synthetic",
                     players=players, roles_covered=covered, roles_missing=missing, caveats=caveats,
                     evidence_ids=sorted({e for p in players for e in p.evidence_ids}))


def rank_players_for_champion(ds: Dataset, team_id: str, champion_id: str) -> list[ChampionFit]:
    """Rank the team's players for one candidate champion. Heuristic index, components shown."""
    champs = {c.champion_id: c for c in ds.champions}
    if champion_id not in champs:
        raise RosterFitError(f"unknown champion {champion_id}")
    rf = build_roster_fit(ds, team_id)
    cand = champs[champion_id]
    out: list[ChampionFit] = []
    for p in rf.players:
        if p.games == 0:
            continue
        eligible = 1.0 if next(pl for pl in ds.players if pl.player_id == p.player_id).primary_role in cand.roles else 0.0
        entry = next((e for e in p.pool if e.champion_id == champion_id), None)
        g = entry.games if entry else 0
        familiar = min(g, FAMILIARITY_CAP) / FAMILIARITY_CAP
        tag_vals = [p.tag_affinity.get(t, 0.0) for t in cand.tags]
        tag_overlap = round(sum(tag_vals) / len(tag_vals), 4) if tag_vals else None
        idx = W_ROLE * eligible + W_FAMILIAR * familiar + W_TAG * (tag_overlap or 0.0)
        ev = list(entry.evidence_ids) if entry else []
        if tag_overlap:
            tagged = [e for e in p.evidence_ids
                      if champs.get(e.rsplit(":", 1)[1]) and set(champs[e.rsplit(":", 1)[1]].tags) & set(cand.tags)]
            ev = sorted(set(ev) | set(tagged))
        cav = list(p.caveats)
        if g == 0:
            cav.append("Player has no games on this champion; fit rests on role eligibility and tag overlap only.")
        if tag_overlap is None:
            cav.append("Champion has no tags; tag component is not computable and counts as 0 in the index.")
        out.append(ChampionFit(
            player_id=p.player_id, handle=p.handle, champion_id=champion_id, fit_index=round(idx, 4),
            components=[ChampionFitComponent(name="role_eligibility", value=eligible, weight=W_ROLE,
                                             note="1 if the champion lists the player's primary role"),
                        ChampionFitComponent(name="familiarity", value=round(familiar, 4), weight=W_FAMILIAR,
                                             note=f"games on champion capped at {FAMILIARITY_CAP}, divided by cap"),
                        ChampionFitComponent(name="tag_overlap", value=tag_overlap, weight=W_TAG,
                                             note="mean share of the player's games on champions with the same tags")],
            games_on_champion=g, evidence_ids=ev, caveats=cav))
    out.sort(key=lambda f: (-f.fit_index, f.player_id))
    return out
