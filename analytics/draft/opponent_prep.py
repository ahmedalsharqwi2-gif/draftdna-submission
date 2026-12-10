"""Opponent draft preparation heuristic index, not a win probability.

The 100-point index weights faced-champion results at 50, contest at 30,
and the opponent's own champion results at 20. The result components use
shrinkage for small samples; notes report the underlying recorded counts.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

from analytics.draft.engine import DraftEngine
from analytics.providers.base import Dataset
from analytics.schemas import EvidenceReference, Role


EXPLOIT_POINTS = 50
CONTEST_POINTS = 30
COMFORT_POINTS = 20


@dataclass
class OpponentProfile:
    opponent_team_id: str
    name: str | None
    games: int
    wins: int
    pick_counts: dict[str, int]
    ban_counts: dict[str, int]
    champ_games: dict[str, int]
    champ_wins: dict[str, int]
    faced_games: dict[str, int]
    faced_wins: dict[str, int]
    evidence: dict[str, list[str]]

    def win_rate(self) -> float | None:
        return self.wins / self.games if self.games else None


@dataclass
class PrepSignal:
    champion_id: str
    score: float
    components: dict[str, float]
    notes: list[str]
    evidence_match_ids: list[str]


def build_opponent_profile(ds: Dataset, opponent_team_id: str) -> OpponentProfile:
    """Count decided matches and their draft events, once per champion/game.

    Pick and ban counts count events; champion and faced results count games.
    Evidence includes opponent picks/bans and picks by the actual other team.
    """
    matches = {
        match.match_id: match for match in ds.matches
        if match.winner_team_id is not None
        and opponent_team_id in (match.blue_team_id, match.red_team_id)
    }
    name = next((team.name for team in ds.teams if team.team_id == opponent_team_id), None)
    picks: Counter[str] = Counter()
    bans: Counter[str] = Counter()
    own_games: dict[str, set[str]] = defaultdict(set)
    against_games: dict[str, set[str]] = defaultdict(set)
    evidence: dict[str, set[str]] = defaultdict(set)

    for event in ds.drafts:
        match = matches.get(event.match_id)
        if match is None:
            continue
        other_team = match.red_team_id if match.blue_team_id == opponent_team_id else match.blue_team_id
        if event.team_id == opponent_team_id and event.action == "pick":
            picks[event.champion_id] += 1
            own_games[event.champion_id].add(event.match_id)
            evidence[event.champion_id].add(event.match_id)
        elif event.team_id == opponent_team_id and event.action == "ban":
            bans[event.champion_id] += 1
            evidence[event.champion_id].add(event.match_id)
        elif event.team_id == other_team and event.action == "pick":
            against_games[event.champion_id].add(event.match_id)
            evidence[event.champion_id].add(event.match_id)

    def game_counts(games: dict[str, set[str]]) -> tuple[dict[str, int], dict[str, int]]:
        counts = {cid: len(ids) for cid, ids in games.items()}
        wins = {
            cid: sum(matches[mid].winner_team_id == opponent_team_id for mid in ids)
            for cid, ids in games.items()
        }
        return counts, wins

    champ_games, champ_wins = game_counts(own_games)
    faced_games, faced_wins = game_counts(against_games)
    return OpponentProfile(
        opponent_team_id=opponent_team_id,
        name=name,
        games=len(matches),
        wins=sum(match.winner_team_id == opponent_team_id for match in matches.values()),
        pick_counts=dict(picks),
        ban_counts=dict(bans),
        champ_games=champ_games,
        champ_wins=champ_wins,
        faced_games=faced_games,
        faced_wins=faced_wins,
        evidence={cid: sorted(ids)[:3] for cid, ids in evidence.items()},
    )


def prep_signals(
    ds: Dataset,
    engine: DraftEngine,
    opponent_team_id: str,
    role: Role | str | None = None,
    top_n: int = 5,
) -> tuple[list[PrepSignal], dict[str, EvidenceReference]]:
    """Rank available champions and return match references for selected signals.

    Signal evidence_match_ids contain match IDs, not reference IDs. References
    are keyed by ev-prep-<session>-<champion>-<index into evidence_match_ids>.
    """
    profile = build_opponent_profile(ds, opponent_team_id)
    if not profile.games or top_n <= 0:
        return [], {}

    catalog = {champion.champion_id: champion for champion in ds.champions}
    role_value = role.value if isinstance(role, Role) else role
    signals: list[PrepSignal] = []
    for cid in engine.available(role_value):
        if role_value is not None and (
            cid not in catalog or role_value not in catalog[cid].roles
        ):
            continue
        faced = profile.faced_games.get(cid, 0)
        faced_wins = profile.faced_wins.get(cid, 0)
        own = profile.champ_games.get(cid, 0)
        own_wins = profile.champ_wins.get(cid, 0)
        picks = profile.pick_counts.get(cid, 0)
        bans = profile.ban_counts.get(cid, 0)
        components = {
            "exploit": EXPLOIT_POINTS * (1 - (faced_wins + 1.0) / (faced + 2.0)),
            "contest": CONTEST_POINTS * (1 - min(1.0, (picks + bans) / profile.games)),
            "comfort": COMFORT_POINTS * (1 - (own_wins + 1.0) / (own + 2.0)),
        }
        notes = [
            f"Opponent {faced_wins}-{faced - faced_wins} in {faced} recorded games against this champion"
            + ("; nothing recorded, neutral component" if not faced else "") + ".",
            f"Opponent picked {picks} and banned {bans} in {profile.games} recorded games.",
            f"Opponent {own_wins}-{own - own_wins} in {own} recorded games playing this champion"
            + ("; nothing recorded, neutral component" if not own else "") + ".",
        ]
        signals.append(PrepSignal(cid, sum(components.values()), components, notes, profile.evidence.get(cid, [])))

    signals.sort(key=lambda signal: (-signal.score, -len(signal.evidence_match_ids), signal.champion_id))
    signals = signals[:top_n]
    references: dict[str, EvidenceReference] = {}
    for signal in signals:
        champion = catalog.get(signal.champion_id)
        name = champion.name if champion is not None else signal.champion_id
        for i, match_id in enumerate(signal.evidence_match_ids):
            evidence_id = f"ev-prep-{engine.session_id}-{signal.champion_id}-{i}"
            references[evidence_id] = EvidenceReference(
                evidence_id=evidence_id, kind="match", match_id=match_id,
                ref="opponent_draft_record", note=f"{name}: opponent played this game.",
            )
    return signals, references


def opponent_state(ds: Dataset, opponent_team_id: str) -> str:
    """Report whether the opponent has any games with a recorded winner."""
    return "ok" if any(
        match.winner_team_id is not None
        and opponent_team_id in (match.blue_team_id, match.red_team_id)
        for match in ds.matches
    ) else "no_recorded_games"