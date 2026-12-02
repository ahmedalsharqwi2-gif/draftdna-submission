"""Weakness detector data model. Every finding carries evidence ids and the HEURISTIC label."""
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, ConfigDict
from analytics.briefing.model import EvidenceItem

WEAKNESS_VERSION = "0.1.0"
LABEL = "HEURISTIC"


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid")


class WeaknessFinding(_M):
    finding_id: str                 # stable: W-<team>-<rule>[-<subject>]
    team_id: str
    rule: str                       # side_gap | early_deficit | objective_first | objective_conversion | patch_dip | champion_record
    title: str
    text: str                       # plain description of the recorded numbers
    label: str = LABEL              # threshold rule, never a probability
    severity: float                 # heuristic gap-size index 0..1; not a probability
    sample_size: int                # games behind the flag
    exploratory: bool               # True when sample_size < EXPLORATORY_BELOW
    metrics: dict[str, Optional[float]] = {}
    threshold: str                  # the fixed rule that fired, in words
    evidence_ids: list[str]
    match_ids: list[str]
    caveats: list[str] = []


class WeaknessReport(_M):
    report_id: str
    team_id: str
    team_name: str
    source_type: str
    synthetic: bool
    dataset_fingerprint: str
    analytics_version: str
    weakness_version: str = WEAKNESS_VERSION
    findings: list[WeaknessFinding]
    not_computable: list[str]       # rules that could not run, with the reason
    evidence: dict[str, EvidenceItem]
    notices: list[str]
