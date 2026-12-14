# Data licenses
| Source | Status | Notes |
|---|---|---|
| Synthetic generator (analytics/providers/synthetic.py) | Bundled, MIT | Fictional teams, players, champions. Not real results. |
| Oracle's Elixir yearly match data 2014-2026 (oracleselixir.com) | **REMOVED from the public repo on 2026-12-11** (was: a bundled REAL slice of Cloud9 pro games) | Free public download for analysts and fans under Riot's fan content policy; non-commercial use only; no endorsement by Oracle's Elixir, Riot Games or Cloud9 implied. Source and terms: https://oracleselixir.com/tools/downloads (read 2026-12-07). Imported unmodified; provenance and assumptions in DATA_PROVENANCE.md and data/real/c9_2014_2026/REAL_DATA_NOTICE.txt. |
| GRID official esports data (cloud9esports/stl-hackathon-2026-grid-starter) | USED locally only | Terms verified from its LICENSE.md (Dec 7, 2026): proprietary, licensed to hackathon participants for the hackathon period only; no redistribution (committing the data or any derived dataset to any repo/website is redistribution); no commercial use; judges may be shown derived outputs and small submission excerpts; ML models trained on it must not outlive the hackathon. Design: data and derivatives stay local and git-ignored (see docs/GRID_DATA.md); the public repo, the Pages demo and the public winprob model carry no GRID data or weights, and they carry no Oracle's Elixir data or weights either: the demo serves the synthetic set only and the model is fitted on that set only. |
| Riot Games API | NOT USED | Riot policy requires the product to be registered and audited on the Developer Portal, to use supported services for ingestion, and to carry the non-endorsement notice. No scraping, no rate-limit bypass. |
| User-provided files | Supported by design (Phase 2) | User must hold rights. Originals preserved, never redistributed. |
Source pages read 2026-12-02: https://cloud9.devpost.com/resources , https://cloud9.devpost.com/rules , https://developer.riotgames.com/policies/general
Riot notice to display when relevant: "DraftDNA isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc."

Verification note: the Riot statements above come from the policy page fetched 2026-12-02 (https://developer.riotgames.com/policies/general). The 'one All Products Pack code and one AI Ultimate code per registrant' claim is quoted from https://cloud9.devpost.com/rules section on tools, 'while supplies last'.

## Why an aggregate result can be published while no data is

The source states the permission it grants, in its own words: "All data has been aggregated and released
by Tim Sevenhuysen of OraclesElixir.com. It is provided free of charge, and is intended for use by
analysts, commentators, and fans." (https://oracleselixir.com/tools/downloads, read 2026-12-14).

This submission is analyst use. It publishes one summary computed from that data (accuracy, Brier and log
loss for the Elo-versus-draft ablation, docs/WINPROB_ABLATION.md) and publishes no row, file or slice of
it. The permission quoted above covers using the data for analysis; nothing here needs a redistribution
grant, because nothing of the data is redistributed. The one position, applied in README.md,
docs/DEVPOST_SUBMISSION.md, docs/WINPROB_ABLATION.md and the public submission page, is: no data
redistributed, one aggregate result published and recomputable from the reader's own download.

If a reviewer reads the terms as forbidding even derived numbers, the remedy is one deletion: remove the
real-data section of docs/WINPROB_ABLATION.md. The scripts stay, so the same result can be recomputed
privately from the reader's own download without this repository printing it.

## Verification a reviewer can run

```
git ls-files | grep -c '^data/real/'          # 0: no Oracle's Elixir path is tracked
git ls-files | grep -c '\.csv$'               # the CSVs that exist are synthetic fixtures
```

Nothing from Oracle's Elixir is redistributed in this repository: no raw row, no slice, no derived
dataset, and no model weights fitted on it. Two things in the tree carry the `oe_` name and neither is
that data:

- `scripts/import_oracles_elixir.py` is the importer. It ships so that the owner or a judge can rebuild
  the slice locally from their own download of the free CSVs.
- `tests/fixtures/oe_teamstats_fixture.csv` is a hand-written fixture: two invented teams ("Team Alpha",
  "Team Beta"), one invented game id, and one deliberately malformed value to exercise the importer's
  optional-field handling. It contains no Oracle's Elixir row.

Aggregate results are not redistributed data. `docs/WINPROB_ABLATION.md` publishes accuracy, Brier and
log loss for one ablation over 9,963 games. Those are summary statistics: anyone who downloads the same
free file and runs `scripts/import_oracles_elixir.py` then `scripts/winprob_ablation.py` gets the same
numbers, and no game, team or champion record is reproduced anywhere in this repository.

## Owner decision on Oracle's Elixir redistribution (recorded Dec 7 2026, 18:21 Cairo)
Oracle's Elixir states its match data is provided free of charge for analysts, commentators and fans, that game statistics are the property of Riot Games, and that unclear usage terms should be clarified with its founder (pages read 2026-12-07: https://oracleselixir.com/tools/downloads and https://oracleselixir.com/about). No explicit redistribution licence for a bundled slice was found. Residual risk at the time: a bundled Cloud9 slice was redistributed in the then-public repo and demo without a written grant from Oracle's Elixir. Decision by the project owner (WhatsApp, Dec 7 2026 18:21): keep using the data as is; no rework. That decision was reversed on 11 December 2026 (see the removal sections below); the disclosure stays because the risk was real while it lasted. A written permission request was sent on 9 December 2026 at 18:49 Cairo to tsevenhuysen@oracleselixir.com, subject "Permission request: Cloud9 game data from your downloads in a public hackathon repo". No reply had arrived by 10 December 2026, and there is still no written grant. This risk is disclosed, not resolved.

## Removal of the Oracle's Elixir slice from the public repository (Dec 11 2026)

No reply to the permission request of 9 December had arrived by 11 December 2026, so the project owner
stopped waiting and ordered the data out of the public repository. What was done, at his instruction:

- All 24 tracked files under `data/real/` were taken out on 2026-12-11, first by `git rm` in a normal
  commit in the working repository, and then by publishing this submission repository from a filtered
  history: those paths appear in no commit here. That covers the two raw
  Oracle's Elixir CSV exports under `data/real/originals/` and the 22 imported JSON files under
  `data/real/c9_2014_2026/` and `data/real/c9_2026/`.
- Nothing else in the repo was changed to work around the absence: the importer
  (`scripts/import_oracles_elixir.py`) stays, so the owner or a judge can rebuild the same slice locally
  from their own download of the free CSVs at https://oracleselixir.com/tools/downloads.
- The test that used the slice now runs on a committed SYNTHETIC fixture of the same shape
  (`data/fixtures/synthetic_slice/`, produced by `scripts/export_fixture.py`), and a second test that
  needs the real slice skips with an explicit reason when the directory is absent.
- This submission repository carries no copy of that data in any commit: the history it was published
  with was filtered so the 24 raw files, the derived web bundles and the model artifacts fitted on them
  appear in no commit on any branch. The earlier working repository, which still holds that history, is
  not the submission. No further publication of that data is permitted without a written grant from
  Oracle's Elixir.

## The public demo now serves synthetic data only (same day, Dec 11 2026)

The owner's second decision, immediately after the removal: the closed door in the repository was still
open on the live site, and that was not acceptable. So:

- `apps/web/public/data/web-bundle-c9.json` (the bundle the earlier demo served, which carried the same
  games in derived form) was deleted, together with the three other real-slice assets
  `draft-precomputed-real.json`, `draft-engine-real.json` and `counterstrategy-c9.json`.
- The public build now starts on the SYNTHETIC dataset and offers no other option; the real dataset appears
  only in a local build made with `VITE_REAL_DEMO=1` from data you imported yourself. A notice on every page
  says the demo data is synthetic and that the backtest numbers were measured on Oracle's Elixir data the
  reader downloads.
- The demo now served from this repository's `gh-pages` branch is built from the synthetic-only source and
  requests no Oracle's Elixir asset at all.

What ships that was computed from Oracle's Elixir: no data, no weights and no measured figure. What remains is qualitative: docs/BACKTEST.md states the method and the finding in words, and the app's banner names the source of the backtest without printing any of its numbers. The model file that used to be fitted on that data
(`winprob-v6.json`) was replaced on 2026-12-12 by a model fitted on the synthetic demo set only
(`scripts/train_winprob_synthetic.py`, 59 matches, weights fit on the first 41, holdout on the remaining 18), and the
two older Oracle's-Elixir-derived artifacts (`data/model/winprob_v1.json`, `winprob_v5.json`) were removed. The
backtest figures themselves are not redistributed here: `docs/BACKTEST.md` keeps the method and the finding but
replaces the measured numbers with one line saying the backtest was run on Oracle's Elixir data. No data, weights or
aggregates derived from that source ship in this repository.
The demo video on the submission (https://www.youtube.com/watch?v=iJemeAgalWQ) was recorded from the synthetic-only build the
deployed demo serves, so it carries no Oracle's Elixir screen. An earlier cut, recorded before the slice was
removed on 11 December 2026, is still public on the same channel; it is not the submission video.

## Removal / expiry plan

GRID is used under its proprietary hackathon licence, which ends with the hackathon period. Oracle's Elixir is
a public-download source under fan-content terms with no explicit redistribution grant, and no written
permission reply has arrived; the two are handled separately below. The plan says what is removed, and where it
lives now, so a judge can check it against the repository rather than take it on trust.

The licence's own rule at the end of the period is narrower than deletion: copies need not be deleted, but
they may not be used (LICENSE.md section 6). The steps below delete them anyway, because a copy that cannot be
used is easier to check when it is gone.

**The GRID licence ends with the hackathon period and expires on its own: no renewal is assumed.** We stop using
GRID-derived work at submission, earlier than the licence requires, because nothing we ship needs it after
that; the licence period itself runs to the end of judging. The
submission deadline is 12 January 2027, 11:00 PT (21:00 Cairo), and after that date no GRID-derived work is
used in any form - no data, no extract, no derivative, and nothing trained on it. The removal steps below are
what that end date leads us to do; none of them touches anything the public repository or the demo serves.

- **GRID data is local only: not in this repository, not on the demo, not in any commit.** The official GRID
  starter is cloned outside this repo (default `../stl-hackathon-2026-grid-starter`, override with
  `STL_DATA_DIR`), and everything `scripts/import_grid.py` writes goes to `data/local/grid_lol/`, which is
  git-ignored. The pre-commit guard `scripts/check_no_grid_data.sh` blocks known GRID shapes from being
  committed. No GRID data, extract, derived dataset, chart or series record is committed, deployed or served.
- **The shipped model has zero GRID dependency.** `apps/web/public/data/winprob-v6.json` is fitted on the
  synthetic demo set only (`scripts/train_winprob_synthetic.py`: 59 matches, weights fitted on the first 41,
  scored on the remaining 18). No GRID weights, aggregates or features ship anywhere, and no model trained on
  GRID data ships at all, so the "models trained on it must not outlive the hackathon" term binds nothing in
  what is published. The same holds for Oracle's Elixir: no data, no weights and no measured figure ship.
- **Removal steps when the hackathon period ends.** 1) Delete the local clone of the GRID starter and
  `data/local/grid_lol/` (and any other `data/local/*` output produced from it). 2) Delete the local Oracle's
  Elixir import under `data/real/` and the raw CSVs downloaded from oracleselixir.com. 3) Delete the git
  bundle backup of the earlier working history that is kept outside the repo on the development machine. 4)
  The private working repository that still holds the Oracle's Elixir history is not part of this submission
  and must not be made public; whether it is deleted is the owner's call, since it is the only copy of that
  history. 5) Re-check the public side: `scripts/check_no_grid_data.sh` and a `git grep` for the guard's
  shapes on a fresh clone. Nothing on the public side needs deleting: this repository and the Pages demo have
  carried no GRID or Oracle's Elixir data since 11 December 2026.
- **Importing is the reader's own action, from the reader's own copy.** Neither dataset is redistributed here:
  `scripts/import_grid.py` and `scripts/import_oracles_elixir.py` read a copy the reader obtained themselves
  (the GRID starter for hackathon participants; the free Oracle's Elixir download at oracleselixir.com). Every
  GRID import stamps its output directory with `_provenance.json` - the tool, the commit of this repository the
  run started from, the source directory, the UTC timestamp, the series converted and the row counts - so a
  derived artifact can be tied back to the exact code that produced it. The stamp is local-only, like the
  output it sits in.
