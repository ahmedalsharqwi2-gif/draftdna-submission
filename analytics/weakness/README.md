# analytics.weakness

Weakness detector (brief items 19-20, detector half). Fixed-threshold rules over recorded games.

    from analytics.weakness import detect_weaknesses
    rep = detect_weaknesses(ds, "TM1")   # WeaknessReport

Rules: side_gap, early_deficit (15:00 gold), objective_first, objective_conversion (patch-aware),
patch_dip, champion_record. Thresholds and minimum sample sizes are constants in `detector.py`.

Guarantees: every finding is labelled HEURISTIC, lists the exact matches behind it (evidence ids resolve in
`report.evidence`), is tagged exploratory under 10 games, and carries its rule text. Severity is a gap-size
index (0..1), not a probability. Rules without enough data are listed in `not_computable`; nothing is filled in.
Synthetic data is badged. API: `GET /teams/{team_id}/weaknesses`. Tests: `python -m pytest analytics/weakness`.
