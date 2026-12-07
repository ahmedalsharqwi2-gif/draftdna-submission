# Devpost submission text for DraftDNA (DRAFT, unsubmitted)

GATES: draft only. Nothing is submitted. Ahmed approves the final text before anything is entered. Verified against the repository at the current head; every claim below is built and tested unless tagged [PENDING]. Slots in [brackets] wait on Ahmed.

## Project title
DraftDNA

## One-sentence pitch
Evidence-linked League of Legends macro scouting and Fearless Draft planning for coaches: every number carries its sample size and source matches, and no score is ever presented as a win probability.

## Category
Category 2 (LoL): Macro Scouting & Draft Management System. (GRID data optional and not used.)

## Inspiration
Pre-match prep for a draft series still lives in spreadsheets: pick and ban history, objective habits, and Fearless availability tracked by hand, across tabs, the night before a match. The hackathon brief named exactly that problem, and I wanted to build the tool I kept wishing existed: one pre-match briefing where every number links back to the matches behind it, so a coach can check a claim instead of trusting it. If the evidence chain is one click away, the analysis can be argued with, and that is what makes it useful.

## What it does
- Loads a match dataset (CSV/JSON) and validates it first: duplicates, unknown references, impossible event times, patch-inconsistent objectives, Fearless re-picks. Unsupported metrics are shown disabled with reasons, never faked.
- Team Radar: opponent scouting with a tactical fingerprint (7 of 10 planned axes; the 3 remaining dimensions are future work, and 2 unsupported metrics are shown disabled with reasons on the dashboard quality report), patch-aware macro tendencies, pick style, and per-player role and champion-pool profiles. Every claim shows its sample size and links to the matches behind it.
- Weakness detector: fixed-threshold flags over recorded games, each linked to its matches, labelled heuristic.
- Draft Lab: plans a Fearless series (DraftDNA's own simplified model, not an official ruleset). In the demo it runs on the synthetic dataset only, because it needs the full engine event schema the real Oracle's Elixir slice does not carry. Used champions lock for the series; "Try a pick" returns the rejection reason and legal alternatives; recommendations are a heuristic 0-100 index with caveats and evidence links; undo/redo for the used-champion list; a coach rationale is required to record a decision.
- Coaching briefing and a 12-section printable report (HTML/Markdown/CSV) plus a rule-based analyst that explains each tendency with citations. No language model is used by default; an optional BYO-key stub (analytics/analyst/byok.py) ships off and makes no network calls unless explicitly enabled.
- What a coach can do tomorrow that a spreadsheet cannot: open one 12-section pre-match briefing where every claim is clickable to its underlying matches. The sample TM1 vs TM6 report links 54 claims to 499 evidence rows (exports verified by tests); a spreadsheet can hold the numbers but not the evidence chain behind each one.
- Runs as a FastAPI service with a React UI, and the same analysis also runs offline in the browser via Pyodide (WebAssembly), with a precomputed fallback when the server is unreachable.
- 231 automated tests pass (1 more runs only where the local-only GRID slice exists). An independent validation script (standard library only) recomputes all published numbers from the raw data: 114 team-metric and 595 champion/pool values, 0 mismatches.

The demo bundles two labelled datasets, switchable in the header: a SYNTHETIC fictional dataset (fictional teams and players, "Champion NN") and a REAL slice of Oracle's Elixir 2014-2026 (1,068 pro games involving Cloud9 across 13 seasons, from the free public download at oracleselixir.com, used non-commercially; no endorsement). Every screen says which dataset it is showing. On the real slice all seven fingerprint axes compute: the four that need objective and gold data use Oracle's Elixir's team-level per-game aggregates (first blood, first dragon/herald/baron/tower, objective counts, gold difference at 10:00) through documented per-game fallbacks, with every fallback evidence id labelled team_stats:* and a "gold_diff_at_10" caveat where the 10-minute field stands in for 15-minute timeline data. Nothing was estimated or invented.

## How we built it
Python (Pydantic v2, FastAPI, pytest) analytics engine and API; React + TypeScript + Vite frontend; the engine is bundled for the browser through Pyodide with a precomputed JSON fallback; deterministic synthetic data generator (same seed, same SHA-256 dataset fingerprint) with disclosed planted patterns, plus a real Oracle's Elixir 2026 slice imported with full provenance (DATA_PROVENANCE.md). Git monorepo. Built and verified in PyCharm Professional (hackathon All Products Pack license): the full test suite runs green from the project root, the draft engine was breakpoint-debugged inside a real pytest run, and a whole-project Code Inspection was reviewed. The first Windows run surfaced a real cross-platform path bug in the engine-bundle check, fixed during that session. The test suite for analytics/validation.py was written by Junie CLI (JetBrains, junie-lite free tier) in a real Dec 7 session - verbatim prompt, session logs and review notes in audit_evidence/junie/ - taking the suite from 183 to 219 tests (docs/AI_SHOWCASE.md). The session's .idea folder is archived privately as evidence, not committed.

## Methodology write-up (required field)
1. Data quality before analysis: every dataset gets a pass/warn/fail report, and metrics the data cannot support are disabled with reasons instead of being estimated.
2. Interpretability over cleverness: every tendency is a documented heuristic over recorded games with the denominator shown; thin samples are marked; scores are indices, never probabilities or predictions.
3. Evidence on every claim: each finding carries evidence ids that resolve to match records; the UI drills from any number to the matches behind it.
4. Reproducibility: deterministic generator, dataset fingerprint, analytics version string, and a stdlib-only script that recomputes every published number from the raw files.
5. Honesty about the demo itself: both bundled datasets are labelled REAL or SYNTHETIC on every screen; planted patterns in the synthetic set are disclosed in DATA_PROVENANCE.md; the real slice is imported unmodified from Oracle's Elixir with its own provenance file.

## Challenges
Data was the first one. I could not touch real match data at the start, so I built a deterministic synthetic generator with disclosed planted patterns and labelled it SYNTHETIC on every screen. Later I imported a real slice of Oracle's Elixir 2014-2026 (1,068 pro games involving Cloud9 across 13 seasons), and where that public data has no timeline events, the app says so with the reason instead of estimating a number. The second was interpretability: every score is a documented heuristic with fixed weights and a shown denominator, never a probability, which meant cutting any metric I could not explain. The third was verification: the same Python engine runs in the browser via Pyodide so the demo works offline, and the first Windows run in PyCharm caught a real cross-platform path bug that Linux development had missed. Writing the validation test suite with Junie (JetBrains' coding agent, free tier) added one more: free-tier capacity limits meant retries, and generated tests only earned my trust after I read them by hand and ran a mutation check against the module under test.

## Accomplishments
231 passing tests; the independent recomputation of all 709 published values matches the engine exactly; the full flow (data quality gate, scouting, weakness flags, Fearless planning with legality checks, briefing export) works end to end, offline included. No coach time-saving is claimed; none was measured.

## What we learned
Coaches do not need another black-box score. They need to see why a number exists and how much data backs it, so the whole product ended up built around evidence drill-down. I also learned that honesty scales better than polish: labelling the synthetic data, showing unsupported metrics disabled with their reasons, and publishing the real session logs (PyCharm and Junie) did more for the project than any extra feature would have. On the engineering side, an AI coding agent works best on a tightly scoped task behind a human review gate: Junie wrote 36 real test cases for the validation module, and the mutation check is what made merging them a decision instead of a hope.

## What's next
Tactical map and match explorer, series branching in Draft Lab, the remaining 3 fingerprint axes when position/vision data exists, GRID data if access is granted and terms allow, deployment.

## Links
- Code repository: https://github.com/ahmedalsharqwi2-gif/draftdna (public, MIT license, approved by Ahmed Dec 7 2026)
- License: MIT (LICENSE in repo; copyright holder is the owner's confirmed legal name).
- Demo URL: https://ahmedalsharqwi2-gif.github.io/draftdna/ (live, static GitHub Pages build approved by Ahmed Dec 7 2026; runs fully offline in the browser via the Pyodide engine with a precomputed fallback; two labelled datasets, REAL Oracle's Elixir 2026 slice by default and SYNTHETIC demo, switchable in the header)
- Video: [PENDING: YouTube URL once Ahmed approves the cut and uploads it as Public from his account. Review candidate v11 exists (98.25 s, English, real screen captures of the app and the public repo; opens with REAL Oracle's Elixir Cloud9 2026 footage with all 7 planned fingerprint axes populated, then the audit_evidence/junie2/ page with a factual two-task Junie line, then the labelled synthetic walkthrough sped 1.25x). Generated TTS voice (Charon, disclosed), no music, true peak -3.9 dBTP, integrated -19.0 LUFS, transcript available. Not uploaded.]
- AI workflow story (bonus): docs/AI_SHOWCASE.md documents the genuine JetBrains usage: a real PyCharm Pro session (tests, debugger, code inspection; a Windows path bug found and fixed) and a real Junie CLI session on Dec 7 2026 (junie-lite free tier, no card): Junie wrote a pytest suite for analytics/validation.py (tests/test_validation_junie.py, 36 cases), taking the suite from 183 to 219 green; reviewed by hand and mutation-checked before merging. In a second Junie session the same day, Junie implemented the team-level per-match statistics feature end to end (schema, importer, metrics and macro fallbacks, fingerprint wiring, tests, provenance docs), taking the suite from 219 to 225 green; the full diff was read, spot-checked against the raw Oracle's Elixir CSV and mutation-checked before merging, and one review-found gap (the dataset fingerprint not hashing the new entity) was fixed by the reviewer and disclosed. Verbatim prompts, session logs and review notes are committed in audit_evidence/junie/ and audit_evidence/junie2/.

## Testing instructions for judges
pip install -r requirements.txt; python3 scripts/generate_demo.py; python3 -m pytest -q (231 pass, 1 skipped on a fresh clone); python3 -m uvicorn apps.api.main:app --port 8000; cd apps/web && npm ci && npm run build && npx vite preview --port 4173. The offline build works without the API. Full instructions in README.md.

## Disclosures
Two labelled datasets: a SYNTHETIC fictional demo set (fictional teams and champions) and a REAL slice of Oracle's Elixir 2014-2026 (1,068 pro games involving Cloud9, real champion names as recorded by Oracle's Elixir; game statistics are the property of Riot Games, used under its fan-content policies). No Riot art or logos. No GRID data. Not affiliated with or endorsed by Cloud9, JetBrains or Riot Games. DraftDNA isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc. No language model is used in the product; the analyst is rule-based. The demo video's narration is a synthetic (text-to-speech generated) voice, not a human recording; the screen footage is real captures of the running app. The video contains no music.
