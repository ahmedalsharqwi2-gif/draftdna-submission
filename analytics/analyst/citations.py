"""Evidence-citation checker (brief 23). Works on claims from the rule-based
explainer and on parsed LLM output alike. A claim passes only if it cites at
least one evidence id and every cited id exists in the allowed set."""
from __future__ import annotations
import json
import re
from pydantic import BaseModel
from analytics.analyst.claims import Claim
from analytics.analyst.safety import MAX_CLAIMS, MAX_OUTPUT_CHARS, MAX_CLAIM_CHARS, sanitize_text

_INLINE_ID = re.compile(r"\b[a-z_]+:[A-Za-z0-9_-]+:[A-Za-z0-9_-]+:[A-Za-z0-9_.-]+\b")


class CheckResult(BaseModel):
    ok: bool
    accepted: list[Claim] = []
    rejected: list[str] = []      # reasons; claim text is not echoed in full


def check_claims(claims: list[Claim], known_ids: set[str]) -> CheckResult:
    acc: list[Claim] = []
    rej: list[str] = []
    for i, c in enumerate(claims[:MAX_CLAIMS]):
        if not c.text.strip():
            rej.append(f"claim {i}: empty text"); continue
        if len(c.text) > MAX_CLAIM_CHARS:
            rej.append(f"claim {i}: text over length cap"); continue
        if not c.evidence_ids:
            rej.append(f"claim {i}: no evidence id"); continue
        bad = [e for e in c.evidence_ids if e not in known_ids]
        if bad:
            rej.append(f"claim {i}: unknown evidence id {sanitize_text(bad[0], 80)}"); continue
        inline_bad = [m for m in _INLINE_ID.findall(c.text) if m not in known_ids]
        if inline_bad:
            rej.append(f"claim {i}: text cites unknown id {sanitize_text(inline_bad[0], 80)}"); continue
        acc.append(c)
    if len(claims) > MAX_CLAIMS:
        rej.append(f"{len(claims) - MAX_CLAIMS} claim(s) over the claim cap")
    return CheckResult(ok=bool(acc) and not rej, accepted=acc, rejected=rej)


def parse_llm_output(raw: str) -> tuple[list[Claim], list[str]]:
    """Parse {"claims":[{"text","evidence_ids"}]}. Anything else is an error, never partial trust."""
    if not isinstance(raw, str):
        return [], ["output is not text"]
    if len(raw) > MAX_OUTPUT_CHARS:
        return [], ["output over length cap"]
    try:
        data = json.loads(raw)
        items = data["claims"]
        assert isinstance(items, list)
    except Exception:
        return [], ["output is not the expected JSON"]
    claims: list[Claim] = []
    errs: list[str] = []
    for i, it in enumerate(items[:MAX_CLAIMS + 1]):
        try:
            if not isinstance(it, dict) or not isinstance(it.get("text"), str):
                raise ValueError
            ids = it.get("evidence_ids", [])
            if not isinstance(ids, list) or not all(isinstance(x, str) for x in ids):
                raise ValueError
            claims.append(Claim(text=it["text"], evidence_ids=ids, caveats=[]))
        except Exception:
            errs.append(f"claim {i}: malformed")
    return claims, errs


def check_raw_output(raw: str, known_ids: set[str]) -> CheckResult:
    claims, errs = parse_llm_output(raw)
    res = check_claims(claims, known_ids)
    res.rejected = errs + res.rejected
    res.ok = res.ok and not errs
    return res
