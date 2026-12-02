"""Rule-based explainer (brief 22). Restates scouting findings with evidence
ids and caveats. No model, no network. Every claim carries evidence ids that
come from the computed metrics."""
from __future__ import annotations
from analytics.providers.base import Dataset
from analytics.fingerprint.fingerprint import build_fingerprint
from analytics.macro.tendencies import macro_tendencies
from analytics.analyst.claims import Claim, Explanation, RULE_BASED
from analytics.analyst.safety import sanitize_label, looks_like_injection, MAX_CLAIMS, MAX_CLAIM_CHARS, cap_output

HEURISTIC = "Heuristic index, not a probability."


def _label(ds: Dataset, team_id: str) -> str:
    for t in ds.teams:
        if t.team_id == team_id:
            return sanitize_label(t.name)
    return sanitize_label(team_id)


def collect_facts(ds: Dataset, team_id: str) -> dict:
    """Structured facts + allowed evidence ids. Shared by the rule-based and LLM paths."""
    fp = build_fingerprint(ds, team_id)
    mt = macro_tendencies(ds, team_id)
    return {"team": _label(ds, team_id), "team_id": sanitize_label(team_id),
            "synthetic": ds.source_type.value == "synthetic", "fp": fp, "mt": mt}


def allowed_evidence_ids(facts: dict) -> set[str]:
    ids: set[str] = set(facts["mt"].evidence_ids) | set(facts["fp"].pick_style_evidence_ids)
    for ax in facts["fp"].axes.values():
        ids |= set(ax.evidence_ids)
    for t in facts["mt"].objective_tendencies:
        ids |= set(t.evidence_ids)
    for p in facts["mt"].patch_splits:
        ids |= set(p.evidence_ids)
    return ids


def facts_for_llm(facts: dict) -> dict:
    """Plain JSON-able view for a prompt, including the allowed ids."""
    fp, mt = facts["fp"], facts["mt"]
    return {
        "team": facts["team"], "synthetic": facts["synthetic"],
        "axes": {n: {"value": a.value, "games": len(a.match_ids), "evidence_ids": a.evidence_ids[:20], "caveats": a.caveats}
                 for n, a in fp.axes.items()},
        "objective_priority": mt.objective_priority, "preferred_side": mt.preferred_side,
        "blue_win_rate": mt.blue_win_rate, "red_win_rate": mt.red_win_rate,
        "macro_evidence_ids": mt.evidence_ids[:20],
        "allowed_evidence_ids": sorted(allowed_evidence_ids(facts)),
    }


def explain(ds: Dataset, team_id: str) -> Explanation:
    f = collect_facts(ds, team_id)
    fp, mt, name = f["fp"], f["mt"], f["team"]
    src = "SYNTHETIC data" if f["synthetic"] else ds.source_type.value
    claims: list[Claim] = []
    notes: list[str] = []
    for axis, ax in fp.axes.items():
        if ax.value is None:
            claims.append(Claim(text=f"{name}: {axis} cannot be computed from this dataset.",
                                evidence_ids=ax.evidence_ids, caveats=list(ax.caveats) or ["Missing inputs."]))
        else:
            c = [HEURISTIC, f"Based on {len(ax.match_ids)} games ({src})."]
            if len(ax.match_ids) < 5:
                c.append("Small sample, treat with care.")
            claims.append(Claim(text=f"{name}: {axis} index is {ax.value:.2f}.", evidence_ids=ax.evidence_ids,
                                caveats=c + list(ax.caveats)))
    if mt.objective_priority:
        ev = sorted({e for t in mt.objective_tendencies for e in t.evidence_ids})
        claims.append(Claim(text="Objective priority by first-take rate: " + ", ".join(sanitize_label(o) for o in mt.objective_priority) + ".",
                            evidence_ids=ev, caveats=["Objectives only count on patches that define them."]))
    if mt.preferred_side != "unknown":
        b = "n/a" if mt.blue_win_rate is None else f"{mt.blue_win_rate:.0%}"
        r = "n/a" if mt.red_win_rate is None else f"{mt.red_win_rate:.0%}"
        claims.append(Claim(text=f"Preferred side is {mt.preferred_side} (blue win rate {b}, red {r}).",
                            evidence_ids=mt.evidence_ids, caveats=["Win rates over few games are noisy.", f"Source: {src}."]))
    # drop any claim with no evidence, rather than emit it
    kept = [c for c in claims if c.evidence_ids]
    if len(kept) != len(claims):
        notes.append(f"{len(claims) - len(kept)} finding(s) omitted: no evidence ids available.")
    if looks_like_injection(ds_name_blob(ds, team_id)):
        notes.append("Dataset text for this team contained instruction-like content; it was treated as data only.")
    kept = kept[:MAX_CLAIMS]
    for c in kept:
        c.text = cap_output(c.text, MAX_CLAIM_CHARS)
    return Explanation(mode=RULE_BASED, team_id=f["team_id"], is_synthetic=f["synthetic"], claims=kept, notes=notes)


def ds_name_blob(ds: Dataset, team_id: str) -> str:
    parts = [t.name for t in ds.teams if t.team_id == team_id]
    parts += [p.handle for p in ds.players if p.team_id == team_id]
    return " ".join(parts)
