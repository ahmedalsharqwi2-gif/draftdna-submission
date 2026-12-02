# Data provenance and planted demo patterns

All committed demo data is SYNTHETIC: fictional teams, players and champions,
produced deterministically by `analytics/providers/synthetic.py`. It is never
real match data and must be labelled synthetic wherever it appears.

## Regeneration (deterministic)

```
python3 scripts/generate_demo.py                 # data/demo/*.json + quality reports
python3 apps/web/scripts/generate_web_bundle.py  # apps/web/public/data/web-bundle.json
```

Same seed (`20270112`) gives the same bytes and the same SHA-256 dataset
fingerprint (tested in `tests/test_planted_patterns.py`). The current
fingerprint is recorded in `data/demo/quality_report.json`.

## Planted pattern 1: a recurring opponent (in the default dataset)

So the scouting, briefing and analyst layers have a real, readable tendency to
surface, the generator plants one disclosed pattern team:

- **Team:** Tidebreak (`TM5`), the "recurring opponent".
- **Signature first-pick:** whenever champion `C01` ("Champion 01") is open
  (not banned, not Fearless-locked), Tidebreak first-picks it with probability
  `PATTERN_SIGNATURE_RATE` (0.85). Because Fearless locks a picked champion for
  the rest of a series, the signature appears roughly once per series, which is
  why its raw count is modest but still clearly the team's most-recorded pick.
- **Herald-first:** on patches that define herald, Tidebreak secures the first
  herald early with probability `PATTERN_HERALD_FIRST_RATE` (0.80).

Where it shows up:

- `GET /teams/TM5/scouting` lists herald first in "Objective priority by
  first-take rate" and the signature pick skews the pick-style tag shares.
- `GET /teams/TM5/briefing` lists Champion 01 (C01) as Tidebreak's top
  signature champion with per-match evidence ids.
- `GET /teams/TM5/analyst` restates the same with citations.

The constants live at the top of `analytics/providers/synthetic.py`
(`PATTERN_TEAM_ID`, `PATTERN_SIGNATURE_CHAMPION`, ...). The pattern is part of
the fictional data, not a finding about any real team.

## Planted pattern 2: contradictory records (quality-demo dataset only)

The default dataset is intentionally clean: `/quality` on it keeps passing and
`data/demo/quality_report.json` shows `status: pass`. To demonstrate the
quality checker, `SyntheticProvider.load_quality_demo()` returns the clean
dataset plus exactly five disclosed contradictory records:

| # | Planted record | Expected quality code | Severity |
|---|----------------|-----------------------|----------|
| 1 | One game with no recorded winner | `MISSING_OUTCOME` | warning |
| 2 | One game with no recorded duration | `MISSING_DURATION` | warning |
| 3 | A baron event after the game ended | `EVENT_AFTER_END` | error |
| 4 | A champion picked twice in one game | `DUPLICATE_PICK` | error |
| 5 | A herald event on patch S1.3, which does not define herald | `OBJECTIVE_NOT_IN_PATCH` | warning |

Where it shows up:

- `GET /quality?demo=planted` runs the checker over this dataset and returns
  `status: fail` with the five issues above.
- `data/demo/quality_demo_report.json` is the same report, committed.
- `tests/test_planted_patterns.py` pins both the planted codes and the
  committed report so the demo cannot silently rot.

The checker reports these records; nothing repairs or hides them.
