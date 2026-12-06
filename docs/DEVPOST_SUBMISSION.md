# Devpost submission text for DraftDNA (DRAFT, unsubmitted)

GATES: draft only. Nothing is submitted. Ahmed approves the final text before anything is entered. Verified against the repository at the current head; every claim below is built and tested unless tagged [PENDING]. Slots in [brackets] wait on Ahmed.

## Project title
DraftDNA

## One-sentence pitch
Evidence-linked League of Legends macro scouting and Fearless Draft planning for coaches: every number carries its sample size and source matches, and no score is ever presented as a win probability.

## Category
Category 2 (LoL): Macro Scouting & Draft Management System. (GRID data optional and not used.)

## Inspiration
[PENDING: Ahmed's own sentence. Factual framing he can use or replace: pre-match prep for a draft series means tracking opponent pick/ban history, objective habits and Fearless availability by hand in spreadsheets, which is the problem the category brief names.]

## What it does
- Loads a match dataset (CSV/JSON) and validates it first: duplicates, unknown references, impossible event times, patch-inconsistent objectives, Fearless re-picks. Unsupported metrics are shown disabled with reasons, never faked.
- Team Radar: opponent scouting with a tactical fingerprint (7 of 10 planned axes; the 3 remaining dimensions are future work, and 2 unsupported metrics are shown disabled with reasons on the dashboard quality report), patch-aware macro tendencies, pick style, and per-player role and champion-pool profiles. Every claim shows its sample size and links to the matches behind it.
- Weakness detector: fixed-threshold flags over recorded games, each linked to its matches, labelled heuristic.
- Draft Lab: plans a Fearless series (DraftDNA's own simplified model, not an official ruleset). Used champions lock for the series; "Try a pick" returns the rejection reason and legal alternatives; recommendations are a heuristic 0-100 index with caveats and evidence links; undo/redo for the used-champion list; a coach rationale is required to record a decision.
- Coaching briefing and a 12-section printable report (HTML/Markdown/CSV) plus a rule-based analyst that explains each tendency with citations. No language model is used by default; an optional BYO-key stub (analytics/analyst/byok.py) ships off and makes no network calls unless explicitly enabled.
- What a coach can do tomorrow that a spreadsheet cannot: open one 12-section pre-match briefing where every claim is clickable to its underlying matches. The sample TM1 vs TM6 report links 54 claims to 499 evidence rows (exports verified by tests); a spreadsheet can hold the numbers but not the evidence chain behind each one.
- Runs as a FastAPI service with a React UI, and the same analysis also runs offline in the browser via Pyodide (WebAssembly), with a precomputed fallback when the server is unreachable.
- 183 automated tests pass. An independent validation script (standard library only) recomputes all published numbers from the raw data: 114 team-metric and 595 champion/pool values, 0 mismatches.

All bundled data is synthetic and fictional (fictional teams, fictional players, "Champion NN") so the method is demonstrated without touching real match data or Riot assets.

## How we built it
Python (Pydantic v2, FastAPI, pytest) analytics engine and API; React + TypeScript + Vite frontend; the engine is bundled for the browser through Pyodide with a precomputed JSON fallback; deterministic synthetic data generator (same seed, same SHA-256 dataset fingerprint) with disclosed planted patterns. Git monorepo. Built and verified in PyCharm Professional (hackathon All Products Pack license): the full 183-test suite runs green from the project root, the draft engine was breakpoint-debugged inside a real pytest run, and a whole-project Code Inspection was reviewed. The first Windows run surfaced a real cross-platform path bug in the engine-bundle check, fixed during that session (docs/AI_SHOWCASE.md). The session's .idea folder is archived privately as evidence, not committed.

## Methodology write-up (required field)
1. Data quality before analysis: every dataset gets a pass/warn/fail report, and metrics the data cannot support are disabled with reasons instead of being estimated.
2. Interpretability over cleverness: every tendency is a documented heuristic over recorded games with the denominator shown; thin samples are marked; scores are indices, never probabilities or predictions.
3. Evidence on every claim: each finding carries evidence ids that resolve to match records; the UI drills from any number to the matches behind it.
4. Reproducibility: deterministic generator, dataset fingerprint, analytics version string, and a stdlib-only script that recomputes every published number from the raw files.
5. Honesty about the demo itself: all data is synthetic and labelled SYNTHETIC on every screen; planted patterns are disclosed in DATA_PROVENANCE.md; no real team, player or champion names appear.

## Challenges
[PENDING: confirm with Ahmed. True candidates: making synthetic data realistic enough to exercise the analytics without ever presenting it as real; keeping every score interpretable (fixed weights, shown denominators) instead of chasing accuracy; running the same Python in the browser so the demo works offline.]

## Accomplishments
183 passing tests; the independent recomputation of all 709 published values matches the engine exactly; the full flow (data quality gate, scouting, weakness flags, Fearless planning with legality checks, briefing export) works end to end, offline included. No coach time-saving is claimed; none was measured.

## What we learned
[PENDING: Ahmed's voice. Offered draft: coaches do not need another black-box score; they need to see why a number exists and how much data backs it, so the product is built around evidence drill-down.]

## What's next
Tactical map and match explorer, series branching in Draft Lab, the remaining 3 fingerprint axes when position/vision data exists, GRID data if access is granted and terms allow, deployment.

## Links
- Code repository: https://github.com/ahmedalsharqwi2-gif/draftdna (public, MIT license, approved by Ahmed Dec 7 2026)
- License: MIT (LICENSE in repo; copyright holder is the owner's confirmed legal name).
- Demo URL: https://ahmedalsharqwi2-gif.github.io/draftdna/ (live, static GitHub Pages build approved by Ahmed Dec 7 2026; runs fully offline in the browser via the Pyodide engine with a precomputed fallback, all SYNTHETIC-labelled)
- Video: [PENDING: YouTube URL once Ahmed approves the cut and uploads it as Public from his account. Review candidate v9 exists (80.4 s, English, real screen captures of the app; radar and evidence scenes re-captured with zoom at commit a61235e after the 7.8/10 review, other scenes from the 2f616c9 captures, unchanged visually). Generated TTS voice (Charon, disclosed), no music, true peak -0.7 dBTP, transcript available. Not uploaded.]
- AI workflow story (bonus): docs/AI_SHOWCASE.md documents the genuine PyCharm usage. JetBrains AI/Junie has NOT been used yet; if a real session happens before submission this entry is updated, otherwise the bonus category is not claimed.

## Testing instructions for judges
pip install -r requirements.txt; python3 scripts/generate_demo.py; python3 -m pytest -q (183 pass); python3 -m uvicorn apps.api.main:app --port 8000; cd apps/web && npm ci && npm run build && npx vite preview --port 4173. The offline build works without the API. Full instructions in README.md.

## Disclosures
All data synthetic and fictional. No Riot Games champion names, art or data. No GRID data. Not affiliated with or endorsed by Cloud9, JetBrains or Riot Games. No language model is used in the product; the analyst is rule-based. The demo video's narration is a synthetic (text-to-speech generated) voice, not a human recording; the screen footage is real captures of the running app. The video contains no music.
