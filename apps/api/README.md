# DraftDNA API
FastAPI over analytics/. Default data is SYNTHETIC; uploads become USER_FILE (originals preserved, bad rows reported not repaired).
Scouting (stream 2) and draft (stream 3) go through `adapters.py`: real `analytics.scouting.build_report` / `analytics.draft.recommend` if present, else labelled mocks (`/health` shows scouting_mock/draft_mock).
Needs: fastapi, python-multipart (uvicorn to serve). Spec: `python -m apps.api.export_openapi`. Tests: `pytest apps/api`.
Session/decision state is in memory only.
`/quality`, `/teams/{id}/briefing` and `/teams/{id}/analyst` return typed response models (QualityReport, Briefing, Explanation), so openapi.json carries their real schemas and packages/contracts is regenerated from them (`python3 packages/contracts/generate_ts.py`).
`/quality?demo=planted` runs the checker over the disclosed contradictory-records demo dataset (docs/DATA_PROVENANCE.md); the default dataset stays clean.
