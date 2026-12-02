"""Markdown and HTML export. Both carry the badge, labels, and evidence ids."""
from __future__ import annotations
from html import escape
from analytics.briefing.model import Briefing
from analytics.briefing.generator import validate_briefing


def _sections(b: Briefing):
    order: list[str] = []
    for c in b.claims:
        if c.section not in order:
            order.append(c.section)
    return [(s, [c for c in b.claims if c.section == s]) for s in order]


def _badge(b: Briefing) -> str:
    return "SYNTHETIC DATA" if b.synthetic else f"DATA SOURCE: {b.source_type.upper()}"


def to_markdown(b: Briefing) -> str:
    validate_briefing(b)
    o = [f"# Coaching briefing: {b.team_name} vs {b.opponent_id}", "", f"**[{_badge(b)}]**", ""]
    o += [f"> {n}" for n in b.notices]
    o += ["", f"Briefing `{b.briefing_id}` | scouting report `{b.scouting_report_id}` | "
          f"analytics {b.analytics_version} | dataset `{b.dataset_fingerprint[:12]}`", ""]
    for name, cs in _sections(b):
        o += [f"## {name}", ""]
        for c in cs:
            ev = ", ".join(f"`{e}`" for e in c.evidence_ids) or "none (not computable)"
            o.append(f"- **[{c.label}]** {c.text} _Evidence: {ev}._ ({c.claim_id})")
            for cav in c.caveats:
                o.append(f"  - Caveat: {cav}")
        o.append("")
    o += ["## Evidence appendix", "", "| Evidence id | Match | Kind | Note |", "|---|---|---|---|"]
    for e in sorted(b.evidence.values(), key=lambda x: x.evidence_id):
        o.append(f"| `{e.evidence_id}` | {e.match_id or '-'} | {e.kind} | {e.note.replace('|', '/')} |")
    o += ["", f"_{_badge(b)}. Heuristic labels are kept; nothing here is a prediction._", ""]
    return "\n".join(o)


def to_html(b: Briefing) -> str:
    validate_briefing(b)
    h = escape
    o = ["<!doctype html>", '<html lang="en"><head><meta charset="utf-8">',
         f"<title>Coaching briefing: {h(b.team_name)}</title>",
         "<style>body{font-family:sans-serif;max-width:60rem;margin:2rem auto;line-height:1.5}"
         ".badge{background:#b00020;color:#fff;padding:.2rem .6rem;border-radius:.3rem;font-weight:bold}"
         ".label{border:1px solid #444;padding:0 .3rem;border-radius:.2rem;font-size:.8rem}"
         "table{border-collapse:collapse}td,th{border:1px solid #999;padding:.2rem .5rem}</style>",
         "</head><body>", f"<h1>Coaching briefing: {h(b.team_name)} vs {h(b.opponent_id)}</h1>",
         f'<p><span class="badge">{h(_badge(b))}</span></p>']
    o += [f"<p><em>{h(n)}</em></p>" for n in b.notices]
    o.append(f"<p>Briefing <code>{h(b.briefing_id)}</code>, scouting report <code>{h(b.scouting_report_id)}</code>, "
             f"analytics {h(b.analytics_version)}.</p>")
    for name, cs in _sections(b):
        o += [f"<h2>{h(name)}</h2>", "<ul>"]
        for c in cs:
            ev = ", ".join(f'<a href="#ev-{h(e)}"><code>{h(e)}</code></a>' for e in c.evidence_ids) or "none (not computable)"
            cav = "".join(f"<br><small>Caveat: {h(x)}</small>" for x in c.caveats)
            o.append(f'<li><span class="label">{h(c.label)}</span> {h(c.text)} Evidence: {ev}. ({h(c.claim_id)}){cav}</li>')
        o.append("</ul>")
    o += ["<h2>Evidence appendix</h2>", "<table><tr><th>Evidence id</th><th>Match</th><th>Kind</th><th>Note</th></tr>"]
    for e in sorted(b.evidence.values(), key=lambda x: x.evidence_id):
        o.append(f'<tr id="ev-{h(e.evidence_id)}"><td><code>{h(e.evidence_id)}</code></td><td>{h(e.match_id or "-")}</td>'
                 f"<td>{h(e.kind)}</td><td>{h(e.note)}</td></tr>")
    o += ["</table>", f"<p><span class=\"badge\">{h(_badge(b))}</span></p>", "</body></html>", ""]
    return "\n".join(o)
