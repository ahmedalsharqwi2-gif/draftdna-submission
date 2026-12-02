#!/usr/bin/env python3
"""Generate TypeScript contracts from the frozen Pydantic schemas.

Reads analytics/schemas.py (canonical data model) and the API DTOs in
apps/api/main.py, then emits packages/contracts/src/index.ts.

Regenerate after any schema change:
    python3 packages/contracts/generate_ts.py

schemas.py and providers/base.py are frozen: if a type mismatch appears,
fix the consumer, not the schemas.
"""
from __future__ import annotations

import sys
import typing
from enum import Enum
from pathlib import Path

import annotated_types
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from analytics import ANALYTICS_VERSION  # noqa: E402
from analytics import schemas  # noqa: E402
from analytics.briefing import model as briefing_model  # noqa: E402
from analytics.analyst import claims as analyst_claims  # noqa: E402
from analytics.rosterfit import fit as rosterfit_model  # noqa: E402
from analytics.weakness import model as weakness_model  # noqa: E402
from apps.api import main as api_main  # noqa: E402

OUT = Path(__file__).resolve().parent / "src" / "index.ts"

ENUMS = [schemas.DataSourceType, schemas.Role, schemas.Side]

SCHEMA_MODELS = [
    schemas.Tournament,
    schemas.Series,
    schemas.Team,
    schemas.Player,
    schemas.Champion,
    schemas.PatchMetadata,
    schemas.Match,
    schemas.PlayerMatchStats,
    schemas.DraftEvent,
    schemas.ObjectiveEvent,
    schemas.PositionEvent,
    schemas.GoldSnapshot,
    schemas.VisionEvent,
    schemas.EvidenceReference,
    schemas.ScoutingReport,
    schemas.DraftSession,
    schemas.DraftRecommendation,
    schemas.CoachDecision,
]

API_MODELS = [
    api_main.Health,
    api_main.DatasetInfo,
    api_main.IngestResponse,
    api_main.QualityIssue,
    api_main.QualityReport,
    api_main.SessionCreate,
    api_main.SessionUpdate,
    api_main.DecisionCreate,
]

# Response models of /briefing and /analyst. Both modules define a `Claim`,
# so the exported TypeScript names are disambiguated here; ts_type resolves
# field references through the same overrides.
RESPONSE_MODELS = [
    briefing_model.Briefing,
    briefing_model.Claim,
    briefing_model.EvidenceItem,
    analyst_claims.Explanation,
    analyst_claims.Claim,
    rosterfit_model.RosterFit,
    rosterfit_model.PlayerFit,
    rosterfit_model.PoolEntry,
    rosterfit_model.ChampionFit,
    rosterfit_model.ChampionFitComponent,
    weakness_model.WeaknessFinding,
    weakness_model.WeaknessReport,
]

NAME_OVERRIDES = {
    briefing_model.Claim: "BriefingClaim",
    analyst_claims.Claim: "AnalystClaim",
}

PRIMITIVES = {str: "string", int: "number", float: "number", bool: "boolean"}


def ts_name(model: type) -> str:
    return NAME_OVERRIDES.get(model, model.__name__)


def ts_type(annotation: typing.Any) -> str:
    """Map a resolved Python annotation to a TypeScript type."""
    if annotation in PRIMITIVES:
        return PRIMITIVES[annotation]
    if annotation is dict:
        return "Record<string, unknown>"
    if annotation is list:
        return "unknown[]"
    if isinstance(annotation, type):
        if issubclass(annotation, Enum):
            return annotation.__name__
        if issubclass(annotation, BaseModel):
            return ts_name(annotation)
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)
    if origin in (list, tuple):
        return f"{ts_type(args[0])}[]"
    if origin is dict:
        return f"Record<{ts_type(args[0])}, {ts_type(args[1])}>"
    if origin is typing.Union or str(origin) == "typing.Union":
        non_none = [a for a in args if a is not type(None)]
        parts = [ts_type(a) for a in non_none]
        if len(parts) < len(args):
            parts.append("null")
        return " | ".join(parts)
    raise TypeError(f"unsupported annotation: {annotation!r}")


def constraint_comment(field: typing.Any) -> str | None:
    """Render pydantic field constraints (ge/le/gt/...) as a JSDoc note."""
    notes = []
    for meta in field.metadata:
        if isinstance(meta, annotated_types.Ge):
            notes.append(f">= {meta.ge}")
        elif isinstance(meta, annotated_types.Gt):
            notes.append(f"> {meta.gt}")
        elif isinstance(meta, annotated_types.Le):
            notes.append(f"<= {meta.le}")
        elif isinstance(meta, annotated_types.Lt):
            notes.append(f"< {meta.lt}")
        elif isinstance(meta, annotated_types.MinLen):
            notes.append(f"min length {meta.min_length}")
        elif isinstance(meta, annotated_types.MaxLen):
            notes.append(f"max length {meta.max_length}")
    if field.annotation in (str,) and getattr(field, "pattern", None):
        notes.append(f"pattern {field.metadata and ''}{getattr(field, 'pattern', '')}")
    return "; ".join(notes) or None


def emit_enum(enum_cls: type[Enum]) -> str:
    values = " | ".join(f'"{m.value}"' for m in enum_cls)
    return f"export type {enum_cls.__name__} = {values};"


def emit_model(model: type[BaseModel]) -> str:
    lines = [f"export interface {ts_name(model)} {{"]
    for name, field in model.model_fields.items():
        comment = constraint_comment(field)
        doc = field.description or ""
        if comment:
            doc = f"{doc} ({comment})" if doc else comment
        if doc:
            lines.append(f"  /** {doc} */")
        # `| null` only when the annotation is Optional[...]; `?` when the
        # field has a default (callers may omit it; responses always send it).
        t = ts_type(field.annotation)
        marker = "?" if not field.is_required() else ""
        lines.append(f"  {name}{marker}: {t};")
    lines.append("}")
    return "\n".join(lines)


def main() -> None:
    parts = [
        "/* eslint-disable */",
        "/**",
        " * GENERATED FILE - do not edit by hand.",
        " * Source of truth: analytics/schemas.py (frozen) and apps/api/main.py DTOs.",
        f" * analytics version: {ANALYTICS_VERSION}",
        " * Regenerate: python3 packages/contracts/generate_ts.py",
        " *",
        " * Numeric constraints from the Pydantic models are documented in JSDoc",
        " * only; TypeScript cannot enforce them. Validate at the boundary if needed.",
        " */",
        "",
        "// ---- Enums ----",
        "",
    ]
    parts += [emit_enum(e) + "\n" for e in ENUMS]
    parts.append("// ---- Canonical schemas (analytics/schemas.py) ----\n")
    parts += [emit_model(m) + "\n" for m in SCHEMA_MODELS]
    parts.append("// ---- API DTOs (apps/api/main.py) ----\n")
    parts += [emit_model(m) + "\n" for m in API_MODELS]
    parts.append("// ---- /quality, /briefing and /analyst response models ----\n")
    parts += [emit_model(m) + "\n" for m in RESPONSE_MODELS]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(parts).rstrip() + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
