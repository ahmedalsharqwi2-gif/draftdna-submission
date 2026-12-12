"""Build a coaching briefing from analytics.scouting and analytics.draft.

Rules: each claim links evidence ids that resolve in the evidence appendix,
heuristic wording is kept, and a claim with nothing to cite is only allowed
as NOT_COMPUTABLE. Nothing here invents numbers: values come from the
scouting report text and the draft recommender/counterfactual outputs.
"""
from __future__ import annotations
from collections import Counter
from typing import Optional

from analytics.providers.base import Dataset
from analytics.schemas import Role
from analytics.scouting import build_report
from analytics.fingerprint.fingerprint import build_fingerprint
from analytics.macro.tendencies import macro_tendencies
from analytics.draft import DraftEngine, recommend, counterfactuals, champion_histories
from analytics.window import dataset_as_of, history_window_note
from analytics.briefing.model import (Briefing, Claim, EvidenceItem, BriefingError,
                                      HEURISTIC, DESCRIPTIVE, HYPOTHETICAL, NOT_COMPUTABLE, LABELS)

SEC_SCOUT = "Scouting"
SEC_SIGNATURE = "Signature champions"
SEC_WEAK = "Possible weaknesses (heuristic)"
SEC_DRAFT = "Draft suggestions"
SEC_WHATIF = "Unavailable champions (what-if)"
SYN_NOTICE = "SYNTHETIC: all data is fictional demo data, not real matches or teams."
HEUR_NOTICE = "Indices and scores are heuristics, never win probabilities."


def _match_of(evidence_id: str) -> str:
    parts = evidence_id.split(":")
    return parts[2] if len(parts) >= 3 and not evidence_id.startswith("ev-") else ""


def _opponent(ds: Dataset, team_id: str) -> str:
    c = Counter()
    for s in ds.series:
        if s.team_a_id == team_id:
            c[s.team_b_id] += 1
        elif s.team_b_id == team_id:
            c[s.team_a_id] += 1
    if c:
        return sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    others = sorted(t.team_id for t in ds.teams if t.team_id != team_id)
    if not others:
        raise BriefingError("no opponent available in dataset")
    return others[0]


def build_briefing(ds: Dataset, team_id: str, opponent_id: Optional[str] = None,
                   engine: Optional[DraftEngine] = None, role: Optional[Role] = None,
                   top_n: int = 5, as_of: Optional[str] = None) -> Briefing:
    """Briefing about ``team_id`` (the team being scouted/coached).

    ``as_of`` cuts the records to games dated strictly before that date, the same rule the draft
    recommendations follow. The default is the whole imported dataset, which is what a team-level
    briefing usually means; the payload then says so in a caveat instead of implying a pre-match view.
    """
    window_note = history_window_note(as_of, len(dataset_as_of(ds, as_of).matches))
    ds = dataset_as_of(ds, as_of)
    names = {t.team_id: t.name for t in ds.teams}
    if team_id not in names:
        raise BriefingError(f"unknown team {team_id}")
    opp = opponent_id or _opponent(ds, team_id)
    if opp not in names or opp == team_id:
        raise BriefingError(f"invalid opponent {opp}")

    report = build_report(ds, team_id)
    fp = build_fingerprint(ds, team_id)
    mt = macro_tendencies(ds, team_id)
    evidence: dict[str, EvidenceItem] = {}
    claims: list[Claim] = []

    def add_ev(eid: str, match_id: str = "", kind: str = "record", note: str = "") -> str:
        if eid not in evidence:
            evidence[eid] = EvidenceItem(evidence_id=eid, match_id=match_id or _match_of(eid),
                                         kind=kind, note=note)
        return eid

    def add(section: str, text: str, label: str, eids: list[str], caveats: list[str]) -> None:
        claims.append(Claim(claim_id=f"C{len(claims) + 1:02d}", section=section, text=text,
                            label=label, evidence_ids=sorted(set(eids)), caveats=caveats))

    # --- scouting: per-finding evidence, in the order build_report emits them
    per_finding: list[tuple[list[str], list[str]]] = []
    for ax in fp.axes.values():
        per_finding.append((ax.evidence_ids, ax.caveats))
    if mt.objective_priority:
        per_finding.append(([e for t in mt.objective_tendencies for e in t.evidence_ids], []))
    per_finding.append((mt.evidence_ids, []))
    if len(per_finding) != len(report.findings):
        raise BriefingError("scouting findings no longer line up with their evidence")
    for text, (eids, cav) in zip(report.findings, per_finding):
        computable = "not computable" not in text
        for e in eids:
            add_ev(e)
        if computable and not eids:
            raise BriefingError(f"scouting finding without evidence: {text}")
        label = HEURISTIC if "heuristic index" in text else (DESCRIPTIVE if computable else NOT_COMPUTABLE)
        add(SEC_SCOUT, text, label, eids if computable else [], list(cav) + [window_note])
    missing = set(report.evidence_ids) - set(evidence)
    if missing:
        raise BriefingError("scouting report cites evidence the briefing could not resolve")

    # --- signature champions of the scouted team (recorded picks)
    played = Counter()
    mids: dict[str, list[str]] = {}
    for s in ds.stats:
        if s.team_id == team_id:
            played[s.champion_id] += 1
            mids.setdefault(s.champion_id, []).append(s.match_id)
    champ_name = {c.champion_id: c.name for c in ds.champions}
    for cid, n in sorted(played.items(), key=lambda kv: (-kv[1], kv[0]))[:3]:
        eids = []
        for i, m in enumerate(sorted(set(mids[cid]))[:3]):
            eids.append(add_ev(f"ev-sig-{team_id}-{cid}-{i}", m, "match", f"{cid} played by {team_id}"))
        add(SEC_SIGNATURE, f"{champ_name.get(cid, cid)} ({cid}) recorded in {n} game(s) for {names[team_id]}.",
            DESCRIPTIVE, eids, [f"Evidence lists up to 3 of {len(set(mids[cid]))} games."])

    # --- weaknesses: fixed-threshold flags from analytics.weakness (not predictions)
    from analytics.weakness import detect_weaknesses  # lazy: weakness imports briefing.model
    wk = detect_weaknesses(ds, team_id)
    for f in wk.findings:
        for e in f.evidence_ids:
            ev = wk.evidence.get(e)
            add_ev(e, ev.match_id if ev else "", ev.kind if ev else "record", ev.note if ev else "")
        cav = list(f.caveats) + ["Heuristic flag from a fixed threshold; not a prediction or probability."]
        if f.exploratory:
            cav.append(f"Exploratory: only {f.sample_size} games behind this flag.")
        add(SEC_WEAK, f"{f.title}. {f.text} Rule: {f.threshold}.", HEURISTIC, list(f.evidence_ids), cav)

    # --- draft: recommendations for the scouted team
    if engine is None:
        engine = DraftEngine(champions={c.champion_id: c for c in ds.champions},
                             series_id="BRIEFING", session_id=f"brief-{team_id}-{opp}",
                             team_ids=(team_id, opp), fearless=True)
    recs, rec_ev = recommend(engine, ds, team_id, role=role, top_n=top_n)
    for r in recs:
        for e in r.evidence_ids:
            ev = rec_ev[e]
            add_ev(e, ev.match_id, ev.kind, ev.note)
        cname = champ_name.get(r.champion_id, r.champion_id)
        if r.evidence_ids:
            add(SEC_DRAFT, f"Consider {cname} ({r.champion_id}): heuristic score {r.score:.2f}. Not a probability.",
                HEURISTIC, list(r.evidence_ids), list(r.caveats) + [window_note])
        else:
            add(SEC_DRAFT, f"{cname} ({r.champion_id}): heuristic score {r.score:.2f} with no recorded games to cite.",
                NOT_COMPUTABLE, [], list(r.caveats) + [window_note])

    # --- what-if for champions blocked in this draft state
    hist = champion_histories(ds)
    for cf in counterfactuals(engine, ds, team_id, role=role, top_n=3, as_of=as_of):
        h = hist.get(cf.champion_id)
        eids = [add_ev(f"ev-cf-{engine.session_id}-{cf.champion_id}-{i}", m, "match", "recorded game on this champion")
                for i, m in enumerate((h.match_ids if h else [])[:3])]
        sub = f" Nearest available: {cf.substitute_id}." if cf.substitute_id else ""
        txt = (f"Hypothetical: {champ_name.get(cf.champion_id, cf.champion_id)} ({cf.champion_id}) is unavailable "
               f"({cf.reason_label}); heuristic score would be {cf.hypothetical_score:.2f}.{sub}")
        add(SEC_WHATIF, txt, HYPOTHETICAL if eids else NOT_COMPUTABLE, eids, list(cf.caveats))

    synthetic = ds.source_type.value == "synthetic"
    notices = ([SYN_NOTICE] if synthetic else []) + [HEUR_NOTICE]
    b = Briefing(briefing_id=f"brief-{team_id}-vs-{opp}-{report.dataset_fingerprint[:8]}", team_id=team_id,
                 team_name=names[team_id], opponent_id=opp, source_type=ds.source_type.value,
                 synthetic=synthetic, dataset_fingerprint=report.dataset_fingerprint,
                 analytics_version=report.analytics_version, scouting_report_id=report.report_id,
                 claims=claims, evidence=evidence, notices=notices)
    validate_briefing(b)
    return b


def validate_briefing(b: Briefing) -> None:
    """Raise BriefingError if any claim breaks the evidence/label rules."""
    for c in b.claims:
        if c.label not in LABELS:
            raise BriefingError(f"{c.claim_id}: unknown label {c.label}")
        if c.label != NOT_COMPUTABLE and not c.evidence_ids:
            raise BriefingError(f"{c.claim_id}: claim has no evidence")
        for e in c.evidence_ids:
            if e not in b.evidence:
                raise BriefingError(f"{c.claim_id}: evidence {e} not in appendix")
        if c.label == HEURISTIC and "probab" not in " ".join([c.text] + c.caveats).lower():
            raise BriefingError(f"{c.claim_id}: heuristic claim lost its not-a-probability wording")
    if b.synthetic and not any("SYNTHETIC" in n for n in b.notices):
        raise BriefingError("synthetic briefing missing SYNTHETIC notice")
