"""Briefing data model. Every claim carries evidence ids and a label."""
from __future__ import annotations
from pydantic import BaseModel, ConfigDict

HEURISTIC = "HEURISTIC"          # index or score, never a probability
DESCRIPTIVE = "DESCRIPTIVE"      # plain count/rate read from recorded games
HYPOTHETICAL = "HYPOTHETICAL"    # what-if, not currently possible
NOT_COMPUTABLE = "NOT_COMPUTABLE"  # data missing; carries no evidence by design
LABELS = (HEURISTIC, DESCRIPTIVE, HYPOTHETICAL, NOT_COMPUTABLE)


class BriefingError(ValueError):
    pass


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EvidenceItem(_M):
    evidence_id: str
    match_id: str = ""
    kind: str = "record"
    note: str = ""


class Claim(_M):
    claim_id: str
    section: str
    text: str
    label: str
    evidence_ids: list[str] = []
    caveats: list[str] = []


class Briefing(_M):
    briefing_id: str
    team_id: str
    team_name: str
    opponent_id: str
    source_type: str
    synthetic: bool
    dataset_fingerprint: str
    analytics_version: str
    scouting_report_id: str
    claims: list[Claim]
    evidence: dict[str, EvidenceItem]
    notices: list[str]
