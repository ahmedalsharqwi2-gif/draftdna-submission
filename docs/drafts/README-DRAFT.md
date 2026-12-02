# DraftDNA (README DRAFT, reflects commit 28d13c8)
> GATES: DRAFT. Nothing submitted. Ahmed must explicitly approve final text. No JetBrains usage is claimed (none exists yet). No Riot, Cloud9 or JetBrains marks in video. Tags: BUILT = observed in repo at commit 28d13c8 by us. PLANNED = not built. PENDING = needs input or evidence.

# DraftDNA
Read the opponent. Rewrite the game.

Evidence-linked League of Legends macro scouting and Fearless Draft planning for coaches. Independent project. Not affiliated with or endorsed by Cloud9, JetBrains or Riot Games.

## Status
Phase 1 is BUILT: schemas, provider interface, deterministic synthetic data, data-quality checks, 6 tests.
Everything else below is PLANNED and not in the repo.

## Data notice
All bundled data is synthetic and fictional (fictional teams, handles, "Champion NN"). It is not real match data. Dataset source type is carried in every record.

## What works today (BUILT)
| Feature | Where | Verified |
|---|---|---|
| 18-entity Pydantic data model | analytics/schemas.py | read and imported by tests |
| Provider interface | analytics/providers/base.py | read |
| Deterministic synthetic generator | analytics/providers/synthetic.py | same output on rerun, identical to committed data |
| Data-quality report | analytics/validation.py, data/demo/quality_report.json | tests detect 8 issue types |
| Tests | tests/test_phase1.py | 6 passed |

## Planned (not built)
Ingestion (CSV/JSON), opponent intelligence, tactical fingerprint, macro scouting, Draft Lab, versioned Fearless rulesets, recommender, scenario comparison, coaching brief, optional AI analyst, web UI, API, Docker.

## Quick start
```
pip install pydantic pytest
python3 scripts/generate_demo.py
python3 -m pytest -q tests
```
Expected: generate prints "pass {'matches': 66, ...}" and fingerprint prefix 84e8d95ca0bfc6ba; tests report 6 passed.

## Layout today
analytics/ (schemas, providers, validation), data/demo/, scripts/, tests/, docs/. apps/ and packages/ are PLANNED.

## Methodology (current)
Missing values stay empty, not zero. Findings must carry evidence references (model exists; findings PLANNED). Heuristic scores are not probabilities. See 06 methodology draft.

## Known limitations
No UI or API. Fearless is only a validation check ("all picks locked for the series"), not an official ruleset. Draft sequence simplified to 6 bans then 10 picks. No position or vision data. Demo data currently has no planted patterns.

## JetBrains
[PENDING: only genuine usage once it exists. None yet.]

## Data and licensing
Code: MIT (see LICENSE, copyright holder line to be set by owner). GRID: not used. Riot API: not used. Riot trademark notice, if Riot is referenced: "DraftDNA isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc." (text from repo DATA_LICENSES.md, not independently re-verified)

## Docs
DATA_LICENSES.md, DATA_PROVENANCE.md, docs/COMPLETION_MATRIX.md, docs/RULES_CHECK.md. Still to write: ARCHITECTURE, METHODOLOGY, INSTALLATION, SECURITY, PRIVACY_POLICY, CONTRIBUTING, AI_SHOWCASE, docs/JUDGING_EVIDENCE.
Housekeeping before public: remove committed .pyc files, add .gitignore.
