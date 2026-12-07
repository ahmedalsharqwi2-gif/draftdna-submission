"""Canonical analytical data model (brief section 7). Pydantic v2.
Missing values are None, never silently 0. Every result carries EvidenceReference ids."""
from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class DataSourceType(str, Enum):
    SYNTHETIC = "synthetic"          # generated, never real results
    USER_FILE = "user_file"          # user-provided match files
    GRID = "grid"                    # official GRID data (only if authorized)
    RIOT_API = "riot_api"            # approved Riot API access
    PUBLIC_DATASET = "public_dataset"


class Role(str, Enum):
    TOP = "top"; JUNGLE = "jungle"; MID = "mid"; BOT = "bot"; SUPPORT = "support"; UNKNOWN = "unknown"  # sources without role data (e.g. GRID meta has no roles)


class Side(str, Enum):
    BLUE = "blue"; RED = "red"


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Tournament(_M):
    tournament_id: str
    name: str
    source_type: DataSourceType


class Series(_M):
    series_id: str
    tournament_id: str
    team_a_id: str
    team_b_id: str
    best_of: int = Field(ge=1, le=7)
    # None = unknown. Sources without series-format metadata (GRID publishes none)
    # must not guess: no repeated picks does not prove Fearless, especially Bo1.
    fearless: bool | None = None


class Team(_M):
    team_id: str
    name: str
    is_synthetic: bool = True


class Player(_M):
    player_id: str
    handle: str            # synthetic handle only; no private player info
    team_id: str
    primary_role: Role


class Champion(_M):
    champion_id: str
    name: str
    roles: list[Role]
    tags: list[str] = []   # e.g. engage, scaling, split_push, poke


class PatchMetadata(_M):
    patch: str
    objectives: list[str]  # patch-aware objective set
    released: Optional[str] = None


class Match(_M):
    match_id: str
    series_id: str
    game_number: int = Field(ge=1)
    patch: str
    played_at: str         # ISO date
    duration_s: Optional[int] = Field(default=None, gt=0)
    blue_team_id: str
    red_team_id: str
    winner_team_id: Optional[str] = None
    source_type: DataSourceType


class PlayerMatchStats(_M):
    match_id: str
    player_id: str
    team_id: str
    role: Role
    champion_id: str
    kills: Optional[int] = Field(default=None, ge=0)
    deaths: Optional[int] = Field(default=None, ge=0)
    assists: Optional[int] = Field(default=None, ge=0)
    gold: Optional[int] = Field(default=None, ge=0)
    damage_to_champions: Optional[int] = Field(default=None, ge=0)
    vision_score: Optional[int] = Field(default=None, ge=0)


class TeamMatchStats(_M):
    match_id: str
    team_id: str
    first_blood: Optional[bool] = Field(default=None)
    first_dragon: Optional[bool] = Field(default=None)
    first_herald: Optional[bool] = Field(default=None)
    first_baron: Optional[bool] = Field(default=None)
    first_tower: Optional[bool] = Field(default=None)
    gold_diff_10: Optional[int] = Field(default=None)
    dragons: Optional[int] = Field(default=None, ge=0)
    opp_dragons: Optional[int] = Field(default=None, ge=0)
    heralds: Optional[int] = Field(default=None, ge=0)
    opp_heralds: Optional[int] = Field(default=None, ge=0)
    barons: Optional[int] = Field(default=None, ge=0)
    opp_barons: Optional[int] = Field(default=None, ge=0)
    towers: Optional[int] = Field(default=None, ge=0)
    opp_towers: Optional[int] = Field(default=None, ge=0)


class DraftEvent(_M):
    match_id: str
    order: int = Field(ge=1, le=20)
    team_id: str
    action: str            # "ban" | "pick"
    champion_id: str


class ObjectiveEvent(_M):
    match_id: str
    t_s: int = Field(ge=0)
    team_id: str
    objective: str         # first_blood, turret, dragon, herald, baron, ...


class PositionEvent(_M):
    match_id: str
    t_s: int = Field(ge=0)
    player_id: str
    x: float = Field(ge=0, le=1)   # normalized map coordinates
    y: float = Field(ge=0, le=1)


class GoldSnapshot(_M):
    match_id: str
    t_s: int = Field(ge=0)
    team_id: str
    gold: int = Field(ge=0)


class VisionEvent(_M):
    match_id: str
    t_s: int = Field(ge=0)
    player_id: str
    kind: str              # ward_placed | ward_cleared
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)


class EvidenceReference(_M):
    evidence_id: str
    kind: str              # match | event | record
    match_id: str
    ref: str               # e.g. objective_event index
    note: str = ""


class ScoutingReport(_M):
    report_id: str
    target_team_id: str
    dataset_fingerprint: str
    analytics_version: str
    findings: list[str]    # ids of findings; each finding links EvidenceReference ids
    evidence_ids: list[str]


class DraftSession(_M):
    session_id: str
    series_id: str
    fearless: bool
    used_champions: list[str] = []


class DraftRecommendation(_M):
    session_id: str
    champion_id: str
    action: str
    score: float
    is_heuristic_not_probability: bool = True
    evidence_ids: list[str]
    caveats: list[str] = []


class CoachDecision(_M):
    decision_id: str
    session_id: str
    recommendation_ref: Optional[str] = None
    decision: str          # accepted | rejected | modified
    rationale: str
