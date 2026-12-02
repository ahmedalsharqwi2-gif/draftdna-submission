from __future__ import annotations
from pydantic import BaseModel, ConfigDict, Field

RULE_BASED = "Rule-based"
LLM_USER_KEY = "LLM (user key)"


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str
    evidence_ids: list[str] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)


class Explanation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: str = RULE_BASED            # the only two allowed labels
    team_id: str = ""
    is_synthetic: bool = True
    claims: list[Claim] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)   # e.g. injection flags, fallback reasons
    rejected: list[str] = Field(default_factory=list)
