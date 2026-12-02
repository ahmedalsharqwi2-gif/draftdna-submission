"""Tiny fully hand-computable fixture dataset for scoring-engine tests.

Every expected number in the tests is worked out by hand from these rows.
All entities are SYNTHETIC and fictional.

Layout:
- Teams TM1/TM2, players TM1-P1/P2/P5 and TM2-P1/P2 (only rows the metrics need).
- Patch P1 defines [first_blood, dragon, baron]; patch P2 defines
  [first_blood, dragon, void_grubs] (baron removed, void_grubs added), which
  exercises patch-aware objective handling.
- M1 (P1, TM1 blue, TM1 wins, 1800s), M2 (P2, TM2 blue, TM2 wins, 2400s),
  M3 (P2, TM1 blue, TM1 wins, duration missing).
"""
from __future__ import annotations
from analytics.providers.base import Dataset
from analytics.schemas import (
    Champion, DataSourceType, DraftEvent, GoldSnapshot, Match, ObjectiveEvent,
    PatchMetadata, Player, PlayerMatchStats, Role, Series, Team, Tournament,
)

SYN = DataSourceType.SYNTHETIC

CHAMPS = [
    ("C01", [Role.TOP], ["engage"]), ("C02", [Role.JUNGLE], ["scaling"]),
    ("C03", [Role.MID], ["poke"]), ("C04", [Role.BOT], ["engage"]),
    ("C05", [Role.SUPPORT], ["peel"]), ("C06", [Role.TOP], ["scaling"]),
    ("C07", [Role.JUNGLE], ["engage"]), ("C08", [Role.MID], ["scaling"]),
    ("C09", [Role.BOT], ["poke"]), ("C10", [Role.SUPPORT], ["engage"]),
]

MATCHES = [
    # match_id, patch, blue, red, winner, duration_s
    ("M1", "P1", "TM1", "TM2", "TM1", 1800),
    ("M2", "P2", "TM2", "TM1", "TM2", 2400),
    ("M3", "P2", "TM1", "TM2", "TM1", None),
]

OBJECTIVES = [
    # match_id, t_s, team, objective
    ("M1", 200, "TM1", "first_blood"),
    ("M1", 500, "TM1", "dragon"),
    ("M1", 800, "TM2", "dragon"),
    ("M1", 1200, "TM2", "baron"),
    ("M2", 300, "TM2", "first_blood"),
    ("M2", 600, "TM2", "dragon"),
    ("M2", 700, "TM1", "void_grubs"),
    ("M3", 250, "TM1", "first_blood"),
    ("M3", 900, "TM1", "dragon"),
    ("M3", 1000, "TM2", "void_grubs"),
]

GOLDS_900 = [  # t_s=900 snapshots; M3 has only one side on purpose
    ("M1", "TM1", 16000), ("M1", "TM2", 15000),
    ("M2", "TM1", 14500), ("M2", "TM2", 15000),
    ("M3", "TM1", 15000),
]

STATS = [
    # match_id, player_id, team_id, k, d, a, gold, dmg, vision
    ("M1", "TM1-P1", "TM1", 3, 1, 2, 10000, 15000, 30),
    ("M1", "TM1-P2", "TM1", 2, 2, 4, 9000, 10000, 25),
    ("M1", "TM2-P1", "TM2", 1, 3, 1, 8000, 9000, 20),
    ("M1", "TM2-P2", "TM2", 0, 2, 1, 7000, 6000, 15),
    ("M2", "TM1-P1", "TM1", 2, 4, 1, 9000, 12000, 28),
    ("M2", "TM1-P2", "TM1", 1, 3, 2, 8500, 8000, 22),
    ("M2", "TM2-P1", "TM2", 4, 1, 3, 11000, 16000, 35),
    ("M2", "TM2-P2", "TM2", 2, 1, 5, 10000, 11000, 30),
    ("M3", "TM1-P1", "TM1", 5, 0, 3, 12000, 18000, 40),
    ("M3", "TM1-P2", "TM1", 3, 2, 6, 10000, 12000, 30),
    ("M3", "TM1-P5", "TM1", 2, 0, 1, 5000, 4000, 10),   # deathless record: KDA clamp test
    ("M3", "TM2-P1", "TM2", 2, 4, 2, 9500, 10000, 25),
    ("M3", "TM2-P2", "TM2", 1, 5, 2, 9000, 7000, 20),
]

PICKS = {
    "M1": {"TM1": ["C01", "C02", "C03", "C04", "C05"], "TM2": ["C06", "C07", "C08", "C09", "C10"]},
    "M2": {"TM1": ["C06", "C07", "C03", "C09", "C05"], "TM2": ["C01", "C02", "C08", "C04", "C10"]},
    "M3": {"TM1": ["C01", "C07", "C08", "C04", "C10"], "TM2": ["C06", "C02", "C03", "C09", "C05"]},
}

ROLE_OF_PLAYER = {"P1": Role.TOP, "P2": Role.JUNGLE, "P5": Role.SUPPORT}
CHAMP_OF_PLAYER = {"P1": "C01", "P2": "C02", "P5": "C05"}


def build_fixture() -> Dataset:
    ds = Dataset(source_type=SYN)
    ds.tournaments = [Tournament(tournament_id="T-FX", name="Fixture League", source_type=SYN)]
    ds.patches = [PatchMetadata(patch="P1", objectives=["first_blood", "dragon", "baron"]),
                  PatchMetadata(patch="P2", objectives=["first_blood", "dragon", "void_grubs"])]
    ds.teams = [Team(team_id="TM1", name="Fixture Alpha", is_synthetic=True),
                Team(team_id="TM2", name="Fixture Beta", is_synthetic=True)]
    ds.players = [Player(player_id=f"{t}-{p}", handle=f"{t}_{p}", team_id=t, primary_role=r)
                  for t in ("TM1", "TM2") for p, r in ROLE_OF_PLAYER.items()]
    ds.champions = [Champion(champion_id=cid, name=f"Fixture {cid}", roles=roles, tags=tags)
                    for cid, roles, tags in CHAMPS]
    ds.series = [Series(series_id=f"S{i}", tournament_id="T-FX", team_a_id="TM1", team_b_id="TM2", best_of=1)
                 for i in (1, 2, 3)]
    for i, (mid, patch, blue, red, winner, dur) in enumerate(MATCHES, start=1):
        ds.matches.append(Match(match_id=mid, series_id=f"S{i}", game_number=1, patch=patch,
                                played_at=f"2026-10-0{i}", duration_s=dur, blue_team_id=blue,
                                red_team_id=red, winner_team_id=winner, source_type=SYN))
    for mid, t_s, team, obj in OBJECTIVES:
        ds.objectives.append(ObjectiveEvent(match_id=mid, t_s=t_s, team_id=team, objective=obj))
    for mid, team, gold in GOLDS_900:
        ds.golds.append(GoldSnapshot(match_id=mid, t_s=900, team_id=team, gold=gold))
    for mid, pid, team, k, d, a, gold, dmg, vis in STATS:
        suffix = pid.rsplit("-", 1)[1]
        ds.stats.append(PlayerMatchStats(match_id=mid, player_id=pid, team_id=team,
                                         role=ROLE_OF_PLAYER[suffix], champion_id=CHAMP_OF_PLAYER[suffix],
                                         kills=k, deaths=d, assists=a, gold=gold,
                                         damage_to_champions=dmg, vision_score=vis))
    order = 1
    for mid, _patch, _b, _r, _w, _d in MATCHES:
        for team in ("TM1", "TM2"):
            for cid in PICKS[mid][team]:
                ds.drafts.append(DraftEvent(match_id=mid, order=order, team_id=team, action="ban" if False else "pick",
                                            champion_id=cid))
                order += 1
    return ds
