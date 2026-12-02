# Completion matrix
Statuses: Planned, Implemented, Unit-tested, Integration-tested, Live-verified, Blocked, Deferred.
Evidence column is filled with commit SHA once committed.

| # | Requirement | Status | Evidence |
|---|---|---|---|
| 2 | Genuine JetBrains usage (Air/Junie/IDE) | Blocked (gate open) | Needs owner JetBrains account + code activation. None used so far. |
| 4 | Provider interface + synthetic fallback | Unit-tested | analytics/providers, tests/test_phase1.py |
| 4 | Data rights check (GRID/Riot) | Partly done | DATA_LICENSES.md. GRID access terms not yet verified. |
| 4 | DATA_LICENSES.md, DATA_PROVENANCE.md | Implemented | root |
| 5 | Monorepo layout | Implemented (empty web/api) | dirs |
| 6 | Ingestion pipeline (CSV/JSON) | Planned (Phase 2) | |
| 6 | Quality checks (duplicates, missing, invalid champion, event after end, Fearless violation, unknown patch/team) | Unit-tested | analytics/validation.py |
| 7 | Canonical schemas (18 entities) | Implemented (Pydantic) | analytics/schemas.py. Generated TS contracts: Planned |
| 8-10 | Dashboard, fingerprint, macro scouting | Planned | |
| 15-18 | Draft Lab, Fearless engine, recommender, counterfactuals | Planned (Phase 3) | Fearless check exists only as data validation |
| 24-25 | Decision room, briefing | Planned | |
| 29 | Open-source license | Implemented (MIT, owner name pending) | LICENSE |
| 29 | Public repo | Blocked | Needs owner approval + GitHub account |
| 30 | Automated tests | Unit-tested (6 tests) | tests/ |
| 37 | Video | Planned (Phase 6) | |
| 44 | Audit package | Planned (Phase 5) | |
