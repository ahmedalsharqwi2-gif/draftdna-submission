# DraftDNA
Read the opponent. Rewrite the game.

Evidence-linked League of Legends macro scouting and Fearless Draft planning for coaches.
Independent project. Not affiliated with or endorsed by Cloud9, JetBrains or Riot Games.

All bundled data is SYNTHETIC and fictional (fictional teams, "Champion NN"). Nothing here is real match data. See DATA_LICENSES.md, DATA_PROVENANCE.md and docs/DATA_PROVENANCE.md.

## What works today
- Data model (18 Pydantic entities), CSV/JSON ingestion with a data-quality report, original files preserved.
- Opponent scouting: metrics with definitions and evidence ids, tactical fingerprint (7 of 10 planned dimensions), patch-aware macro tendencies.
- Draft Lab: Fearless constraint engine and a heuristic recommender (a 0-100 index, not a win probability). The recommender's win signal is each champion's results across all teams in the dataset, not the opponent's own history.
- Coaching briefing (Markdown/HTML, 4 sections) and a rule-based explainer. No language model is used.
- FastAPI service and a React UI (Dashboard, Team Radar, Draft Lab, Evidence). With the API offline, the UI runs the same Python engine in the browser via Pyodide (loads from a CDN), with precomputed output as a labelled backup.

## Not done yet
Tactical map, match explorer, player/roster fit, series branching, undo/redo, PDF export, deployment. See docs/COMPLETION_MATRIX.md for the honest status of every requirement.

## Run it
```
pip install -r requirements.txt
python3 -m pytest -q
python3 scripts/generate_demo.py
python3 -m uvicorn apps.api.main:app --port 8000
cd apps/web && npm ci && npm run build && npx vite preview --port 4173
```
Docker files exist (DEPLOY.md) but the image build has not been verified.

License: MIT (see LICENSE; copyright holder name to be set by the owner).
