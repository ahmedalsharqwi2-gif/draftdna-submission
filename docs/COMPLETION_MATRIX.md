# Completion matrix
Statuses: Planned, Implemented, Unit-tested, Integration-tested, Live-verified, Blocked, Deferred.
"Live-verified" means run against the deployed demo. The app bundles two labelled datasets: a SYNTHETIC fictional demo set and a REAL Oracle's Elixir 2014-2026 slice (1,068 C9 pro games); every screen labels which one it shows.
Evidence base: see git log, 244 collected; 242 passed + 2 skipped on a fresh clone with numpy (pytest -q, measured 2026-12-09; the 2 skips need the local-only GRID slice).

| # | Requirement | Status | Evidence |
|---|---|---|---|
| 2 | Genuine JetBrains usage (Air/Junie/IDE) | Implemented (IDE + Junie verified) | Real PyCharm Pro 2026.3 session on the owner's laptop Dec 2-3 2026: 183 tests green, breakpoint debug of the draft engine, whole-project Code Inspection; a Windows path bug found and fixed. Plus two real Junie CLI 26.11.4 sessions Dec 7 2026 (junie-lite free tier): (1) Junie wrote tests/test_validation_junie.py (36 cases), suite 183 -> 219 green; (2) Junie implemented the TeamMatchStats feature end to end (schema, importer, metrics/macro fallbacks, tests, docs), suite 219 -> 225 green. Both human-reviewed with diff reads, mutation checks and raw-CSV spot-checks. See docs/AI_SHOWCASE.md, audit_evidence/junie/ and audit_evidence/junie2/ |
| 4 | Provider interface + synthetic fallback | Unit-tested | analytics/providers, tests/test_phase1.py |
| 4 | Data rights (GRID/Riot) | Documented | DATA_LICENSES.md. GRID data used locally under its hackathon license (728 series, 1,697 games, git-ignored, never committed or deployed); the public demo, the public model and the video use Oracle's Elixir data (Riot game statistics, fan-content terms, non-commercial) and synthetic data only. |
| 4 | DATA_LICENSES.md, DATA_PROVENANCE.md | Implemented | root |
| 5 | Monorepo layout + Docker | Implemented; Docker build VERIFIED in CI (GitHub Actions 'docker' job, first green run Dec 7 2026) | Dockerfile, docker-compose.yml, DEPLOY.md. Substitute check RE-VERIFIED 2026-12-03 at 4998386: clean `git archive` checkout, fresh venv `pip install -r requirements.txt`, 183 passed, uvicorn /health OK; web `npm ci && npm run build` OK (dist 7.9M) |
| 5 | Runs without external AI | Integration-tested | tests/test_full_flow.py |
| 4 | Disclosed planted demo patterns (recurring opponent, 5 contradictory records via /quality?demo=planted) | Unit-tested | tests/test_planted_patterns.py, docs/DATA_PROVENANCE.md |
| 6 | Ingestion CSV/JSON, validation, originals kept, quality report | Integration-tested | analytics/ingest, apps/api tests |
| 7 | 18 canonical schemas + TS contracts | Unit-tested | analytics/schemas.py, packages/contracts (tsc passes) |
| 8 | Executive dashboard metrics with definitions/denominators/evidence | Unit-tested (engine). Dashboard page built | analytics/metrics |
| 9 | Tactical fingerprint, evidence-linked | Unit-tested. Partial: 7 of 10 dimensions (fingerprint v0.2.0) | analytics/fingerprint |
| 10 | Macro scouting, patch-aware | Unit-tested | analytics/macro |
| 11-14 | Tactical map, match explorer, player/role fit | Partial | Player/role fit done (analytics.rosterfit, /teams/{id}/roster-fit, Team Radar panel). Tactical map, match explorer not in this change. |
| 15-18 | Draft Lab engine, Fearless constraints, heuristic recommender, counterfactuals | Unit-tested + API integration-tested | analytics/draft, tests/test_full_flow.py. Fearless is DraftDNA's own simplified model: the Resources page only names Fearless restrictions across a series and defines no rule; no league ruleset is cited. Draft Lab has undo/redo of the used-champion list and a "Try a pick" check (engine legality rule, reason code and legal alternatives; live API and in-browser engine both browser-verified, tests/test_check_pick.py). No side-by-side scenario comparison UI. |
| 19-20 | Series branching, weakness detector | Partial | Weakness detector done (analytics/weakness, GET /teams/{id}/weaknesses, Team Radar panel). Series branching not done. |
| 21 | Evidence explorer | Implemented (Evidence page, match drill-down from every claim link); browser-checked | apps/web/src/pages/Evidence.tsx. No fully featured match explorer yet. |
| 22-23 | Rule-based analyst, citation checker, injection defences | Unit-tested | analytics/analyst. No LLM used. BYO-key stub off by default. |
| 24 | Coaching Decision Room | Partly (decision endpoints) | apps/api |
| 28b | Offline panels | Browser-verified | Briefing, analyst, champion-fit ranking and weaknesses work with the API off: in-browser engine, else precomputed apps/web/public/data/static-analysis.json (tests/test_static_analysis.py keeps it equal to the engine). |
| 25 | Match-preparation briefing | Unit-tested + API integration-tested. 12-section report: Implemented (partial) | analytics/briefing/report.py, GET /teams/{id}/report?format=json|html|md|csv|evidence-csv, tests/test_report12.py (12 non-empty sections, evidence integrity, unsupported claims rejected). Printable HTML; PDF is made with the browser's Print (sample PDF built with headless Chrome in docs/sample_report/). Gaps: no charts in the report, live API only (offline build keeps the 5-section brief), no server-side PDF, sections 5/6/11 are rule-built text over roster-fit and weakness output, not analyst-written prose. |
| 26-27 | Visual identity, navigation | Implemented (4 pages, dark theme, SYNTHETIC badges); screenshots checked | apps/web |
| 28 | Free deployment, judge-accessible demo | Deployed: https://ahmedalsharqwi2-gif.github.io/draftdna/ (GitHub Pages, approved by Ahmed Dec 7 2026). Static sub-path build verified in headless Chrome with API off: in-browser Pyodide engine (about 4 s, needs jsdelivr CDN), precomputed fallback verified with CDN blocked | apps/web, apps/web/public/engine. No URL exists |
| 29 | Open-source license | Implemented (MIT; holder's full legal name is in LICENSE only) | LICENSE |
| 29 | Public repo | Done (approved Dec 7 2026) | https://github.com/ahmedalsharqwi2-gif/draftdna |
| 30-31 | Automated tests, analytical validation | Unit-tested. Headline metrics independently recomputed from raw data (114 + 595 values, 0 mismatches; same author, see docs/INDEPENDENT_VALIDATION.md). Heuristic scores not independently recomputed | 225 passing (see Evidence base) |
| 32 | Security review | Partly | tests/SECURITY_REVIEW.md |
| 33 | Accessibility/performance | Partly | axe (WCAG 2A/AA/2.1AA) 0 violations on 4 pages via apps/web/scripts/a11y_axe.mjs; no formal keyboard-only or screen-reader walkthrough; performance only spot-checked |
| 36 | AI_SHOWCASE.md | Implemented | docs/AI_SHOWCASE.md, written only from the real sessions; documents both the PyCharm session and the Junie Lite session, with evidence committed in audit_evidence/junie/ |
| 37-38 | Video | In progress, no finished file | A 1:53 silent screen capture of the live public demo is recorded (Oracle's Elixir and synthetic data only, no GRID footage); the voice read, retiming and owner review are still to come. Nothing uploaded and no YouTube URL exists yet. Script and narration windows: docs/DEMO_VIDEO_SCRIPT_LIVE.md |
| 39 | Devpost package | Draft in repo (docs/DEVPOST_SUBMISSION.md), personal slots open (Inspiration, Challenges, What we learned need Ahmed's own words). Nothing submitted | docs/DEVPOST_SUBMISSION.md |
| 44 | Audit package | Implemented | scripts/build_audit_package.py (sha256 manifest, real test output, real JetBrains evidence bundled Dec 7 2026 after review found the stale STATUS text); rerun at the final commit |
