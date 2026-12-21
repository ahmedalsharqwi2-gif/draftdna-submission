# DraftDNA
Read the opponent. Rewrite the game.

Evidence-linked League of Legends macro scouting and Fearless Draft planning for coaches.
Independent project. Not affiliated with or endorsed by Cloud9, JetBrains or Riot Games.

JetBrains tools used: PyCharm Pro (tests, debugger, code inspection) and Junie CLI (junie-lite free tier) were genuinely used to build this project - Junie wrote tests/test_validation_junie.py, implemented the team-level per-match statistics feature end to end, and wrote the opponent-prep module. Evidence: docs/AI_SHOWCASE.md, audit_evidence/junie/, audit_evidence/junie2/, audit_evidence/junie3/.

The public demo bundles one dataset: a SYNTHETIC fictional demo set (fictional teams, "Champion NN"), labelled SYNTHETIC on every screen. No third-party match data is bundled or served: the Oracle's Elixir 2014-2026 slice was removed from the repository on 2026-12-11 (see DATA_LICENSES.md). The shipped win-forecast model is fitted on that synthetic set only; the Oracle's Elixir path is optional, is not part of what ships, and nothing in the shipped build depends on it.

JetBrains tooling and its evidence are collected in **[JETBRAINS.md](JETBRAINS.md)**: PyCharm
Professional screenshots (tests green in the IDE, a breakpoint in the debugger, code inspection), three
Junie CLI sessions with their verbatim prompts and logs, and the Air attempt that produced no session
and is therefore not claimed.

## Configuration, versions and authorship

- **Run settings are a file, not a code edit.** `configs/default.json` holds the parameters a run depends on (synthetic seed and series count, the API's store root and upload cap, the draft heuristics' sample-size knobs) and `analytics/settings.py` reads them. Point `DRAFTDNA_CONFIG` at another JSON file to override; unknown keys are ignored and a wrong type is an error. The defaults in the file are the constants the code used to hardcode, so nothing changes unless the file says so, and the engine bundle falls back to them when it runs without a config file.
- **Exact versions are pinned in `requirements.lock`** (`pip install -r requirements.lock` gives the versions a clean install resolves to; regenerate with `pip freeze` after changing `requirements.txt`). CI installs from `requirements.txt` so a new release surfaces early rather than hiding behind a pin.
- **Authorship:** every commit here is the owner's. Commits authored as `DraftDNA agent <agent@localhost>` are his own automation, reviewed by him before they landed, not a second person; AI assistants wrote code under his direction and he accepted it, as `JETBRAINS.md` and `docs/AI_SHOWCASE.md` record with prompts and logs. Third-party material is limited to what `DATA_LICENSES.md` and `DATA_PROVENANCE.md` describe. See `AUTHORS.md`.

The Elo-vs-draft ablation is documented in `docs/WINPROB_ABLATION.md`: the synthetic run's table is published there, the real-data run's figures are restricted and live in the judges' evidence sheet, and the result is negative:
on the 18-match synthetic holdout the full model and the Elo-only fit both score 0.3889 accuracy, Elo-only is
marginally better on Brier and log loss, and always predicting blue side scores 0.6111. The draft features add
nothing measurable, so the model is an offline experiment artifact wired to no screen. What the product claims
instead is the evidence trail and the series cutoff, both visible in the demo. **No study with coaches was run;
every figure was produced by an automated operator, on the synthetic set except the real-data run above,
which says so where it appears.** We also sent the demo link to 30 collegiate esports coaches and
programmes on 2026-12-13 and asked for one concrete disagreement with the draft logic; none replied.

The GRID hackathon dataset (`cloud9esports/stl-hackathon-2026-grid-starter`) is proprietary, and its
licence grants participants a limited licence **for the hackathon period only**: no redistribution (including
committing the data or any derivative to a public repository or website), no commercial use, no use after the
period, and no machine-learning model trained on it may be available outside the project or used after the
hackathon. DraftDNA therefore keeps every GRID file and every derivative out of this repository, out of the
deployed demo and out of any shipped model. There are two different things and they should not be confused:
a licensed local analysis on the owner's own machine (its counts are restricted and live in the judges'
evidence sheet), and the public build, which contains no GRID path, no GRID bundle and no GRID-derived
number. The public banner states on every page that no number on screen is derived from GRID data.
Terms read from the starter repository's `LICENSE.md` on 2026-12-14; see DATA_LICENSES.md for the full record.

A judge who wants to run the same pipeline on their own copy of that public data can: `python3 scripts/import_oracles_elixir.py <csv> data/real/c9_2014_2026` imports it locally and `VITE_REAL_DEMO=1 npm run build` shows it in the UI, with nothing committed and nothing published. See DATA_LICENSES.md, DATA_PROVENANCE.md and docs/BACKTEST.md.

For judges and reviewers, stated plainly: the backtest described in docs/BACKTEST.md was measured on Oracle's Elixir pro match data (oracleselixir.com; the game statistics are the property of Riot Games). No written redistribution grant exists: a permission request was sent on 9 December 2026 and no reply has been received. No data from it is redistributed: not a row, not a file, not a slice. The one result this submission computes from that data is the Elo-versus-draft ablation described in docs/WINPROB_ABLATION.md, and its figures are not printed in this repository: with no written redistribution grant, even derived numbers stay out of the public tree. The figures travel in a separate evidence sheet for judges and organizers, and what this repository keeps is the method - the scripts, the feature set, the split and the scoring - so anyone who downloads the same free file can reproduce the ablation privately. The per-champion and per-pick backtest figures in docs/BACKTEST.md are not republished as numbers, and the shipped win-forecast model (apps/web/public/data/winprob-v6.json) is fitted on the synthetic demo set only (59 matches, weights fit on the first 41, scored on the remaining 18). What this repository keeps is the method, the qualitative finding, and the commands that reproduce the figures on your own import of the same free data. The public demo runs on synthetic data only.

The model file that stays in the repository, `apps/web/public/data/winprob-v6.json`, is fitted on the synthetic demo set only and is not shown in the product, and neither weights nor any derived figure from Oracle's Elixir is published in this repository: the ablation's real-data numbers are restricted and live in the judges' evidence sheet, while docs/WINPROB_ABLATION.md keeps the method and the synthetic table. The use of the method and of the qualitative finding is limited to this non-commercial hackathon submission.

## What was built inside the submission period

The Cloud9 x JetBrains submission period opened on 17 November 2026. This project did not exist before it: the first
commit in this repository's history is dated 2 December 2026, and every component below was written, tested and
committed inside the period - the analytics engine and API, the React UI, the synthetic data generator, the Draft Lab,
the evidence drill-down, the coaching briefing and report exports, the test suite, and the documentation. Nothing was
carried in from an earlier project. The commit history here is that record: it starts on 2 December 2026 and runs to
the submission.

## GRID, and the win forecast that was removed (read before judging)
- **No win forecast in the product.** A pre-game win-probability panel existed until 2026-12-13 and was removed: on its own held-out measurement it scored 38.9% against a 61.1% blue-side baseline over 18 matches, so it does not beat the baseline and has no business in front of a coach. The model code and its synthetic-fitted weights stay in the repository as an offline experiment (`analytics/model/train_winprob.py`, `apps/web/public/data/winprob-v6.json`, `tests/test_winprob_leakage.py`); no screen shows or claims a win probability, and neither weights nor any derived figure from Oracle's Elixir is published here; the real-data numbers are restricted to the judges' evidence sheet.
- GRID: the official hackathon GRID data was converted and analysed locally under its license. No GRID build, bundle or dataset is part of this submission: there is no GRID data in this repository, none in the deployed demo, and none in the video. What exists is a local analysis on the owner's machine (git-ignored and guarded; `docs/GRID_DATA.md`), whose counts are kept out of the public tree for the same licence reason. The public demo serves synthetic data only. The submission video (https://www.youtube.com/watch?v=iJemeAgalWQ) was recorded from the synthetic-only build the public demo serves. It contains no GRID data or footage. An earlier cut, recorded on a deployment that still served the Oracle's Elixir slice before it was removed on 11 December, remains public on the same channel; it is not the submission video. GRID has no series-format, Fearless or role fields, so none are claimed.

## What works today
- Data model (18 Pydantic entities), CSV/JSON ingestion with a data-quality report, original files preserved.
- Opponent scouting: metrics with definitions and evidence ids, tactical fingerprint (7 of 10 planned dimensions), patch-aware macro tendencies. On the real Oracle's Elixir slice all 7 axes compute: four of them use OE's team-level per-game aggregates (first blood, first objectives, objective counts, 10-minute gold difference) through documented fallbacks, each labelled team_stats:* in the evidence and carrying a "gold_diff_at_10" caveat where the 10-minute field replaces 15-minute timeline data.
- Player and role fit: per-player role, champion pool and tag profile, and a champion-to-player fit ranking (a heuristic index with fixed 0.4/0.4/0.2 weights, not a win probability). Synthetic players play one role only.
- Weakness detector: fixed-threshold flags over recorded games, each linked to its matches (heuristic, not a prediction). Two rules fire on no synthetic team and are covered by hand-built tests only.
- Draft Lab (runs on the synthetic set, and on the real slice in a local VITE_REAL_DEMO build after your own import; its headline is opponent preparation: the opponent's own record, what they pick, what they ban and how they have fared against each candidate, with the champion ranking demoted to a visible tie-break - out of sample that prep score ranks picks above the champion-only score, see docs/BACKTEST.md for the method and the reproduction commands (the measured figures were taken on the locally imported Oracle's Elixir slice (no redistribution grant) and are not republished here); every score is computed only from games dated before the series' first game, and the panel names that window - docs/LEAKAGE_FIX.md records the look-ahead defect this replaced and the test that now pins it; on the real slice pick order and champion role tags are limited by what that public data carries): Fearless constraint engine (DraftDNA's own simplified model, not an official ruleset), a heuristic recommender (0-100 index, not a win probability; its win signal is each champion's results across all teams in the dataset, plus the opposing team's own recorded record against that champion - the counter-pick component - so two opponents produce different lists), a "Try a pick" legality check that returns the rejection reason and legal alternatives, and undo/redo of the used-champion list. No series branching.
- Coaching briefing (5 sections offline; live API also serves a 12-section printable report with CSV exports at /teams/{id}/report; sections: scouting, signature champions, possible weaknesses, draft suggestions, what-if) and a rule-based explainer. No language model is used.
- Independent validation: scripts/independent_validation.py recomputes every published number from the raw demo data with the standard library only (114 team-metric and 595 champion/pool values, 0 mismatches). That check runs on the synthetic demo dataset only, so exact agreement shows the code computes the documented definitions and says nothing about real-world accuracy. See docs/INDEPENDENT_VALIDATION.md.
- Genuine JetBrains usage, documented with evidence: a real PyCharm Pro session (tests, debugger, code inspection; a Windows path bug found and fixed) and three real Junie CLI sessions (junie-lite free tier; two on 7 December 2026, one on 11 December 2026): Junie wrote tests/test_validation_junie.py (36 cases), then implemented the team-level per-match statistics feature end to end (suite 183 to 225 green), then wrote analytics/draft/opponent_prep.py (173 lines) with tests/test_opponent_prep.py (6 tests) from a scoped prompt - each one reviewed by hand, mutation-checked and spot-checked against the raw data. See docs/AI_SHOWCASE.md and audit_evidence/junie/, junie2/, junie3/.
- FastAPI service and a React UI (Dashboard, Team Radar, Draft Lab, Evidence). With the API offline, the UI runs the same Python in the browser via Pyodide. Pyodide itself is fetched from the jsdelivr CDN on first load, so a cold start needs internet once; if it is unreachable the UI falls back to labelled precomputed output. Weaknesses and roster profiles come from the bundled engine output offline.

Counterfactual tests: `tests/test_counterfactual.py` (4 tests) checks the counterfactual scorer against hand-built cases. It was developed on a Junie branch of the working repository and merged into `main` there; that repository's history is not part of this submission, so no branch or commit hash from it is cited here. See docs/AI_SHOWCASE.md.

## Not done yet
Tactical map, match explorer, series branching, server-side PDF and report charts (the printable HTML saves to PDF from the browser), 3 of 10 fingerprint dimensions, a hosted API. Deployment status: only the static GitHub Pages demo is live (https://ahmedalsharqwi2-gif.github.io/draftdna-submission/, in-browser engine, no server); there is no hosted API. The Docker image build is verified in CI (GitHub Actions 'docker' job, first green run 2026-12-07). See docs/COMPLETION_MATRIX.md for the status of every requirement.

## Run it
```
pip install -r requirements.txt
python3 -m pytest -q          # clean clone: 304 passed, 1 skipped (305 collected)
python3 scripts/generate_demo.py
python3 -m uvicorn apps.api.main:app --port 8000
cd apps/web && npm ci && npm run build && npx vite preview --port 4173
```
Test environment: Python 3.10 with `pip install -r requirements.txt`. The GRID hackathon slice (licensed for the hackathon period; not redistributable) is git-ignored, so a clean clone does not have it. The run below was made on 2026-12-12 on the tree at commit `591eaf1`:

```
git archive HEAD | tar -x -C /tmp/cleancheck && cd /tmp/cleancheck
python3 -m pytest -q            # clean clone, no GRID slice, measured 2026-12-13 at 591eaf1
304 passed, 1 skipped, 1 warning
```

Measured 2026-12-14 on the commit that adds the draft-tendency window (the run that added six tests to
`analytics/drafttendency/test_drafttendency.py`); the test job is green on that commit.

The count above is measured on one commit and one run, not carried forward: commit
`84a35ad2efc512fe8e571beed7c1efcce4f5820b` (run `49355612022`,
tests job `151888485209`,
<https://github.com/ahmedalsharqwi2-gif/draftdna-submission/actions/runs/49355612022/job/151888485209>) collects 305
tests, and that job's own log ends `304 passed, 1 skipped, 1 warning`. Locally on the same commit
`--collect-only` also reports 305. This paragraph claims nothing about any other commit: CI re-runs on
every push to `main`, so the newest run for the current HEAD is always on the Actions tab
(<https://github.com/ahmedalsharqwi2-gif/draftdna-submission/actions>). The 2026-12-11 figures (273 collected, 270 passed, 3 skipped)
are historical: they describe the smaller tree before the eleven look-ahead tests were added on 2026-12-12,
and they are not the current count. The run on a machine that holds the GRID hackathon slice was not re-measured
here, because that slice is not on this machine, so no number is quoted for it.

The one skip on a clean clone is a test that needs the Oracle's Elixir slice, which is no longer in the repository (see DATA_LICENSES.md). The two tests that used to skip for the GRID slice now run in CI on the bundled SYNTHETIC set - replaying every recorded draft through the engine, and recommending from a recorded draft - and replay the GRID slice's own recorded series and a real GRID draft as well on a machine that holds that slice, which is never committed (its counts stay out of this repository). `requirements.txt` carries every test dependency, including numpy and pandas (the win-probability leakage tests import `analytics/model/train_winprob.py`, which needs both; without them the module skips instead of collecting).

Docker files exist (DEPLOY.md); the image build is verified in CI (GitHub Actions 'docker' job, first green run 2026-12-07).

Docs: docs/COMPLETION_MATRIX.md (requirement status), docs/TIME_TO_ANSWER.md (ten coach questions, what the product answers and what the raw export costs), docs/DEMO_VIDEO_SCRIPT_LIVE.md (the recorded demo and its narration windows), docs/UX_REVIEW.md, docs/DEVPOST_SUBMISSION.md (the submitted text), docs/INDEPENDENT_VALIDATION.md.

License: MIT. Copyright (c) 2026 Ahmed Abdelfattah Kamal Husnien Alsharqwi (see LICENSE).
