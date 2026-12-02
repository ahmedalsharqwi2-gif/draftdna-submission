# DraftDNA
Read the opponent. Rewrite the game.

Evidence-linked League of Legends macro scouting and Fearless Draft planning for coaches.
Independent project. Not affiliated with or endorsed by Cloud9, JetBrains or Riot Games.

All bundled data is SYNTHETIC and fictional (fictional teams, "Champion NN"). Nothing here is real match data. See DATA_LICENSES.md, DATA_PROVENANCE.md and docs/DATA_PROVENANCE.md.

## What works today
- Data model (18 Pydantic entities), CSV/JSON ingestion with a data-quality report, original files preserved.
- Opponent scouting: metrics with definitions and evidence ids, tactical fingerprint (7 of 10 planned dimensions), patch-aware macro tendencies.
- Player and role fit: per-player role, champion pool and tag profile, and a champion-to-player fit ranking (a heuristic index with fixed 0.4/0.4/0.2 weights, not a win probability). Synthetic players play one role only.
- Weakness detector: fixed-threshold flags over recorded games, each linked to its matches (heuristic, not a prediction). Two rules fire on no synthetic team and are covered by hand-built tests only.
- Draft Lab: Fearless constraint engine (DraftDNA's own simplified model, not an official ruleset), a heuristic recommender (0-100 index, not a win probability; its win signal is each champion's results across all teams in the dataset), a "Try a pick" legality check that returns the rejection reason and legal alternatives, and undo/redo of the used-champion list. No series branching.
- Coaching briefing (5 sections offline; live API also serves a 12-section printable report with CSV exports at /teams/{id}/report; sections: scouting, signature champions, possible weaknesses, draft suggestions, what-if) and a rule-based explainer. No language model is used.
- Independent validation: scripts/independent_validation.py recomputes every published number from the raw demo data with the standard library only (114 team-metric and 595 champion/pool values, 0 mismatches). See docs/INDEPENDENT_VALIDATION.md.
- FastAPI service and a React UI (Dashboard, Team Radar, Draft Lab, Evidence). With the API offline, the UI runs the same Python in the browser via Pyodide (loads from the jsdelivr CDN), with precomputed output as a labelled backup. Weaknesses and roster profiles come from the bundled engine output offline.

## Not done yet
Tactical map, match explorer, series branching, server-side PDF and report charts (the printable HTML saves to PDF from the browser), 3 of 10 fingerprint dimensions, deployment. The Docker files have not been built (no Docker was available); the Python install and web build were checked from a clean checkout instead. See docs/COMPLETION_MATRIX.md for the status of every requirement.

## Run it
```
pip install -r requirements.txt
python3 -m pytest -q
python3 scripts/generate_demo.py
python3 -m uvicorn apps.api.main:app --port 8000
cd apps/web && npm ci && npm run build && npx vite preview --port 4173
```
Docker files exist (DEPLOY.md) but the image build has not been verified.

Docs: docs/COMPLETION_MATRIX.md (requirement status), docs/DEMO_VIDEO_SCRIPT.md (recording plan), docs/UX_REVIEW.md, docs/DEVPOST_SUBMISSION.md (draft, unsubmitted), docs/INDEPENDENT_VALIDATION.md.

License: MIT (see LICENSE; copyright holder name to be set by the owner).
