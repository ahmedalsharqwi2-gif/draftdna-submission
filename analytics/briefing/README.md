# analytics.briefing

Coaching briefing generator (brief section 25). Built on `analytics.scouting` and `analytics.draft`.

    from analytics.briefing import build_briefing, to_markdown, to_html
    b = build_briefing(ds, "TM1")            # optional: opponent_id, engine, role
    open("brief.md", "w").write(to_markdown(b)); open("brief.html", "w").write(to_html(b))

Rules: each claim has evidence ids that resolve in the evidence appendix; labels HEURISTIC / DESCRIPTIVE /
HYPOTHETICAL / NOT_COMPUTABLE are kept; heuristic claims must say they are not probabilities; a claim with
no evidence is only allowed as NOT_COMPUTABLE; synthetic data gets a SYNTHETIC badge. `validate_briefing`
runs inside `build_briefing` and both exporters.
Run tests: `python -m pytest analytics/briefing`.
