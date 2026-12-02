"""Twelve-section match-preparation report (brief section 25), built ONLY from the briefing's claims,
the roster-fit and weakness engines, and dataset counts. Nothing here is a new analytical claim:
every item is either evidence-linked or a labelled NOTE (model rule, caveat, appendix)."""
from __future__ import annotations
import csv, io
from html import escape
from typing import Optional
from pydantic import BaseModel, ConfigDict

from analytics.providers.base import Dataset
from analytics.briefing.generator import (build_briefing, SEC_SCOUT, SEC_SIGNATURE, SEC_WEAK, SEC_DRAFT, SEC_WHATIF)
from analytics.briefing.model import Briefing, Claim, EvidenceItem, BriefingError, HEURISTIC, DESCRIPTIVE, LABELS
from analytics.rosterfit import build_roster_fit, rank_players_for_champion

NOTE = "NOTE"  # model rule, caveat or appendix text: carries no analytical claim, so no evidence is required
REPORT_VERSION = "0.1.0"
SECTION_TITLES = [
    "Match context", "Dataset scope", "Opponent tactical fingerprint", "Key macro tendencies",
    "Role-specific observations", "Talent and roster-fit findings", "Draft constraints",
    "Alternative draft strategies", "Evidence-linked recommendations", "Important uncertainties",
    "Practice priorities", "Source appendix",
]


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ReportItem(_M):
    text: str
    label: str
    evidence_ids: list[str] = []
    caveats: list[str] = []


class ReportSection(_M):
    number: int
    title: str
    items: list[ReportItem]


class Report(_M):
    report_id: str
    team_id: str
    team_name: str
    opponent_id: str
    opponent_name: str
    synthetic: bool
    source_type: str
    dataset_fingerprint: str
    analytics_version: str
    report_version: str = REPORT_VERSION
    sections: list[ReportSection]
    evidence: dict[str, EvidenceItem]
    notices: list[str]


def validate_report(r: Report) -> None:
    if [s.title for s in r.sections] != SECTION_TITLES:
        raise BriefingError("report sections are not the 12 required sections in order")
    for s in r.sections:
        if not s.items:
            raise BriefingError(f"section {s.number} is empty")
        for it in s.items:
            if it.label not in LABELS + (NOTE,):
                raise BriefingError(f"unknown label {it.label}")
            if it.label in (HEURISTIC, DESCRIPTIVE) and not it.evidence_ids:
                raise BriefingError(f"section {s.number}: claim without evidence: {it.text[:60]}")
            for e in it.evidence_ids:
                if e not in r.evidence:
                    raise BriefingError(f"section {s.number}: evidence {e} not in appendix")
            if it.label == HEURISTIC and "probab" not in " ".join([it.text] + it.caveats).lower():
                raise BriefingError(f"section {s.number}: heuristic item lost its not-a-probability wording")


def build_report(ds: Dataset, team_id: str, opponent_id: Optional[str] = None) -> Report:
    b: Briefing = build_briefing(ds, team_id, opponent_id)
    names = {t.team_id: t.name for t in ds.teams}
    ev = dict(b.evidence)
    opp = b.opponent_id

    def mark(eid: str, match_id: str, note: str) -> str:
        ev.setdefault(eid, EvidenceItem(evidence_id=eid, match_id=match_id, kind="match", note=note))
        return eid

    def from_claims(section: str, pred=lambda c: True) -> list[ReportItem]:
        return [ReportItem(text=c.text, label=c.label, evidence_ids=list(c.evidence_ids), caveats=list(c.caveats))
                for c in b.claims if c.section == section and pred(c)]

    team_matches = sorted([m for m in ds.matches if team_id in (m.blue_team_id, m.red_team_id)], key=lambda m: m.match_id)
    h2h = [m for m in team_matches if opp in (m.blue_team_id, m.red_team_id)]
    team_ev = [mark(f"ev-scope-{team_id}-{m.match_id}", m.match_id, f"recorded game of {team_id}") for m in team_matches]
    h2h_ev = [mark(f"ev-h2h-{team_id}-{opp}-{m.match_id}", m.match_id, f"recorded game {team_id} vs {opp}") for m in h2h]
    patches = sorted({m.patch for m in team_matches})

    s1 = [ReportItem(text=f"Scouted team: {names[team_id]} ({team_id}), the team whose recorded games are analysed in sections 3 to 6 and 11. "
                          f"Comparison team for draft context: {names[opp]} ({opp}), chosen by the briefing rules. "
                          f"No specific upcoming match is in the data.", label=NOTE)]
    if h2h:
        s1.append(ReportItem(text=f"Recorded head-to-head games between the two teams: {len(h2h)}.", label=DESCRIPTIVE, evidence_ids=h2h_ev))
    else:
        s1.append(ReportItem(text="No recorded head-to-head games between these teams.", label="NOT_COMPUTABLE"))
    s2 = [ReportItem(text=f"{names[team_id]} has {len(team_matches)} recorded games across patches {', '.join(patches)}. "
                          f"Data source type: {ds.source_type.value}.", label=DESCRIPTIVE, evidence_ids=team_ev,
                     caveats=["Small samples: win rates over few games are noisy."])]
    if b.synthetic:
        s2.append(ReportItem(text="All data is SYNTHETIC and fictional. Nothing here describes real teams or matches.", label=NOTE))
    s3 = from_claims(SEC_SCOUT, lambda c: c.label == HEURISTIC)
    s4 = from_claims(SEC_SCOUT, lambda c: c.label != HEURISTIC)

    rf = build_roster_fit(ds, team_id)
    s5, s6 = [], []
    for p in rf.players:
        top = ", ".join(f"{e.champion_id} ({e.games} g, {e.wins} w)" for e in p.pool[:3]) or "no recorded champions"
        rc = "n/a" if p.role_consistency is None else f"{p.role_consistency:.0%}"
        s5.append(ReportItem(text=f"{p.handle} ({p.primary_role}): {p.games} games, role consistency {rc}; most played: {top}.",
                             label=DESCRIPTIVE, evidence_ids=_p_ev(ev, p.evidence_ids), caveats=list(p.caveats)))
        if p.effective_pool_size is not None:
            tags = ", ".join(f"{t} {v:.0%}" for t, v in list(p.tag_affinity.items())[:2]) or "n/a"
            s6.append(ReportItem(text=f"{p.handle}: effective champion pool {p.effective_pool_size:.1f} (heuristic index, not a probability); top tags {tags}.",
                                 label=HEURISTIC, evidence_ids=_p_ev(ev, p.evidence_ids),
                                 caveats=["Pool breadth heuristic from recorded games; not a prediction or probability."]))
    recs = [c for c in b.claims if c.section == SEC_DRAFT and c.evidence_ids]
    for c in recs[:2]:
        cid = c.text.split("(")[1].split(")")[0]
        try:
            ranked = rank_players_for_champion(ds, team_id, cid)
        except Exception:
            continue
        if ranked:
            top = ranked[0]
            s6.append(ReportItem(text=f"For {cid}, highest heuristic fit index on the roster: {top.handle} ({top.fit_index:.2f}). Weights 0.4/0.4/0.2 are a heuristic choice, not a probability.",
                                 label=HEURISTIC, evidence_ids=_p_ev(ev, top.evidence_ids),
                                 caveats=["Fit index is a ranking heuristic, not a win probability."]))
    if rf.roles_missing:
        s6.append(ReportItem(text=f"Roles with no recorded player: {', '.join(rf.roles_missing)}.", label=NOTE))
    s5 = s5 or [ReportItem(text="No player data.", label="NOT_COMPUTABLE")]
    s6 = s6 or [ReportItem(text="No roster-fit findings could be computed.", label="NOT_COMPUTABLE")]

    s7 = [ReportItem(text="Fearless rule used by the engine (DraftDNA's simplified model, not an official ruleset): a champion picked in an earlier game of a series cannot be picked again by either team. "
                          "This briefing starts from a state with no champions locked.", label=NOTE)]
    s8 = from_claims(SEC_WHATIF) or [ReportItem(text="No what-if alternatives were generated.", label="NOT_COMPUTABLE")]
    s9 = from_claims(SEC_DRAFT) + from_claims(SEC_SIGNATURE)
    wk = from_claims(SEC_WEAK)

    caveats: list[str] = []
    for c in b.claims:
        for cv in c.caveats:
            if cv not in caveats:
                caveats.append(cv)
    s10 = [ReportItem(text=cv, label=NOTE) for cv in b.notices + caveats[:12]]
    s10.append(ReportItem(text="Recommendations and indices are heuristics over a small recorded sample. They describe the recorded games only.", label=NOTE))

    s11 = [ReportItem(text=f"Review the recorded games behind this flag: {c.text.split('. ')[0]}.", label=HEURISTIC,
                      evidence_ids=list(c.evidence_ids),
                      caveats=["Review suggestion derived from a fixed-threshold flag; not a prediction or probability."] + list(c.caveats))
           for c in wk] or [ReportItem(text="No weakness flags fired for this team, so no practice priority is listed.", label=NOTE)]

    s12 = [ReportItem(text=f"Dataset fingerprint {b.dataset_fingerprint}; analytics {b.analytics_version}; report {REPORT_VERSION}; briefing {b.briefing_id}; scouting report {b.scouting_report_id}.", label=NOTE),
           ReportItem(text=f"{len(ev)} evidence items are listed in the appendix below.", label=NOTE)]
    bodies = [s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12]
    secs = [ReportSection(number=i + 1, title=t, items=bd) for i, (t, bd) in enumerate(zip(SECTION_TITLES, bodies))]
    # the possible-weaknesses claims are shown inside section 11 as practice priorities and in section 4/3 context
    r = Report(report_id=f"report-{team_id}-vs-{opp}-{b.dataset_fingerprint[:8]}", team_id=team_id, team_name=names[team_id],
               opponent_id=opp, opponent_name=names[opp], synthetic=b.synthetic, source_type=b.source_type,
               dataset_fingerprint=b.dataset_fingerprint, analytics_version=b.analytics_version, sections=secs,
               evidence=ev, notices=b.notices)
    validate_report(r)
    return r


def _p_ev(ev: dict, ids: list[str]) -> list[str]:
    """Roster-fit evidence ids are opaque strings; add them to the appendix as player-record evidence."""
    out = []
    for e in ids[:6]:
        mid = e.split("-")[-1] if e.split("-")[-1].startswith("M") else ""
        ev.setdefault(e, EvidenceItem(evidence_id=e, match_id=mid, kind="match", note="roster fit record"))
        out.append(e)
    return out


def _evtxt(ids: list[str], link: bool = False, limit: int = 3) -> str:
    """Show the first few evidence ids and a count; the appendix and CSV keep every id."""
    shown = ids[:limit]
    more = f" (+{len(ids) - limit} more, see appendix)" if len(ids) > limit else ""
    return shown, more


def _badge(r: Report) -> str:
    return "SYNTHETIC DATA" if r.synthetic else f"DATA SOURCE: {r.source_type.upper()}"


def report_to_markdown(r: Report) -> str:
    validate_report(r)
    o = [f"# Match-preparation report: {r.team_name} vs {r.opponent_name}", "", f"**[{_badge(r)}]**", ""]
    o += [f"> {n}" for n in r.notices] + [""]
    for s in r.sections:
        o += [f"## {s.number}. {s.title}", ""]
        for it in s.items:
            sh, more = _evtxt(it.evidence_ids)
            ev = ", ".join(f"`{e}`" for e in sh) + more
            o.append(f"- **[{it.label}]** {it.text}" + (f" _Evidence: {ev}._" if sh else ""))
            o += [f"  - Caveat: {c}" for c in it.caveats]
        o.append("")
    o += ["## Evidence appendix", "", "| Evidence id | Match | Kind | Note |", "|---|---|---|---|"]
    for e in sorted(r.evidence.values(), key=lambda x: x.evidence_id):
        o.append(f"| `{e.evidence_id}` | {e.match_id or '-'} | {e.kind} | {e.note.replace('|', '/')} |")
    o += ["", f"_{_badge(r)}. Heuristic labels are kept; nothing here is a prediction._", ""]
    return "\n".join(o)


def report_to_html(r: Report) -> str:
    """Printable: use the browser's Print > Save as PDF (A4, page breaks between sections)."""
    validate_report(r)
    h = escape
    o = ["<!doctype html>", '<html lang="en"><head><meta charset="utf-8">',
         f"<title>Match-preparation report: {h(r.team_name)}</title>",
         "<style>body{font-family:Arial,sans-serif;max-width:56rem;margin:2rem auto;line-height:1.45;color:#111}"
         ".badge{background:#b00020;color:#fff;padding:.2rem .6rem;border-radius:.3rem;font-weight:bold}"
         ".label{border:1px solid #444;padding:0 .3rem;border-radius:.2rem;font-size:.75rem;font-weight:bold}"
         "h2{border-bottom:2px solid #333;margin-top:1.6rem}li{margin:.35rem 0}small{color:#444}"
         "table{border-collapse:collapse;font-size:.8rem}td,th{border:1px solid #999;padding:.15rem .4rem}"
         "@media print{@page{size:A4;margin:14mm}h2{break-after:avoid}li{break-inside:avoid}tr{break-inside:avoid}}</style>",
         "</head><body><main>", f"<h1>Match-preparation report: {h(r.team_name)} vs {h(r.opponent_name)}</h1>",
         f'<p><span class="badge">{h(_badge(r))}</span></p>'] + [f"<p><em>{h(n)}</em></p>" for n in r.notices]
    for s in r.sections:
        o += [f"<h2>{s.number}. {h(s.title)}</h2>", "<ul>"]
        for it in s.items:
            sh, more = _evtxt(it.evidence_ids)
            ev = ", ".join(f'<a href="#ev-{h(e)}"><code>{h(e)}</code></a>' for e in sh) + h(more)
            cav = "".join(f"<br><small>Caveat: {h(c)}</small>" for c in it.caveats)
            o.append(f'<li><span class="label">{h(it.label)}</span> {h(it.text)}' + (f" Evidence: {ev}." if sh else "") + f"{cav}</li>")
        o.append("</ul>")
    o += ["<h2>Evidence appendix</h2>", "<table><tr><th>Evidence id</th><th>Match</th><th>Kind</th><th>Note</th></tr>"]
    for e in sorted(r.evidence.values(), key=lambda x: x.evidence_id):
        o.append(f'<tr id="ev-{h(e.evidence_id)}"><td><code>{h(e.evidence_id)}</code></td><td>{h(e.match_id or "-")}</td><td>{h(e.kind)}</td><td>{h(e.note)}</td></tr>')
    o += ["</table>", f'<p><span class="badge">{h(_badge(r))}</span></p>', "</main></body></html>", ""]
    return "\n".join(o)


def report_claims_csv(r: Report) -> str:
    validate_report(r)
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["section_number", "section", "label", "text", "evidence_ids", "caveats", "data_source"])
    for s in r.sections:
        for it in s.items:
            w.writerow([s.number, s.title, it.label, it.text, ";".join(it.evidence_ids), " | ".join(it.caveats), _badge(r)])
    return buf.getvalue()


def report_evidence_csv(r: Report) -> str:
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["evidence_id", "match_id", "kind", "note", "data_source"])
    for e in sorted(r.evidence.values(), key=lambda x: x.evidence_id):
        w.writerow([e.evidence_id, e.match_id, e.kind, e.note, _badge(r)])
    return buf.getvalue()
