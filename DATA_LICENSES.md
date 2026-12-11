# Data licenses
| Source | Status | Notes |
|---|---|---|
| Synthetic generator (analytics/providers/synthetic.py) | Bundled, MIT | Fictional teams, players, champions. Not real results. |
| Oracle's Elixir yearly match data 2014-2026 (oracleselixir.com) | **REMOVED from the public repo on 2026-12-11** (was: a bundled REAL slice of 1,068 Cloud9 games) | Free public download for analysts and fans under Riot's fan content policy; non-commercial use only; no endorsement by Oracle's Elixir, Riot Games or Cloud9 implied. Source and terms: https://oracleselixir.com/tools/downloads (read 2026-12-07). Imported unmodified; provenance and assumptions in DATA_PROVENANCE.md and data/real/c9_2014_2026/REAL_DATA_NOTICE.txt. |
| GRID official esports data (cloud9esports/stl-hackathon-2026-grid-starter) | USED locally only | Terms verified from its LICENSE.md (Dec 7, 2026): proprietary, licensed to hackathon participants for the hackathon period only; no redistribution (committing the data or any derived dataset to any repo/website is redistribution); no commercial use; judges may be shown derived outputs and small submission excerpts; ML models trained on it must not outlive the hackathon. Design: data and derivatives stay local and git-ignored (see docs/GRID_DATA.md); the public repo, Pages demo and public winprob model remain Oracle's-Elixir/synthetic only. |
| Riot Games API | NOT USED | Riot policy requires the product to be registered and audited on the Developer Portal, to use supported services for ingestion, and to carry the non-endorsement notice. No scraping, no rate-limit bypass. |
| User-provided files | Supported by design (Phase 2) | User must hold rights. Originals preserved, never redistributed. |
Source pages read 2026-12-02: https://cloud9.devpost.com/resources , https://cloud9.devpost.com/rules , https://developer.riotgames.com/policies/general
Riot notice to display when relevant: "DraftDNA isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc."

Verification note: the Riot statements above come from the policy page fetched 2026-12-02 (https://developer.riotgames.com/policies/general). The 'one All Products Pack code and one AI Ultimate code per registrant' claim is quoted from https://cloud9.devpost.com/rules section on tools, 'while supplies last'.

## Owner decision on Oracle's Elixir redistribution (recorded Dec 7 2026, 18:21 Cairo)
Oracle's Elixir states its match data is provided free of charge for analysts, commentators and fans, that game statistics are the property of Riot Games, and that unclear usage terms should be clarified with its founder (pages read 2026-12-07: https://oracleselixir.com/tools/downloads and https://oracleselixir.com/about). No explicit redistribution licence for a bundled slice was found. Residual risk: the bundled 1,068-game Cloud9 slice is redistributed in this public repo and demo without a written grant from Oracle's Elixir. Decision by the project owner (WhatsApp, Dec 7 2026 18:21): keep using the data as is; no rework. A written permission request was sent on 9 December 2026 at 18:49 Cairo to tsevenhuysen@oracleselixir.com, subject "Permission request: Cloud9 game data from your downloads in a public hackathon repo". No reply had arrived by 10 December 2026, and there is still no written grant. This risk is disclosed, not resolved.

## Removal of the Oracle's Elixir slice from the public repository (Dec 11 2026)

No reply to the permission request of 9 December had arrived by 11 December 2026, so the project owner
stopped waiting and ordered the data out of the public repository. What was done, at his instruction:

- All 24 tracked files under `data/real/` were deleted from the repository with `git rm` and a normal
  commit, so the removal is visible in history rather than rewritten away. That covers the two raw
  Oracle's Elixir CSV exports under `data/real/originals/` and the 22 imported JSON files under
  `data/real/c9_2014_2026/` and `data/real/c9_2026/`.
- Nothing else in the repo was changed to work around the absence: the importer
  (`scripts/import_oracles_elixir.py`) stays, so the owner or a judge can rebuild the same slice locally
  from their own download of the free CSVs at https://oracleselixir.com/tools/downloads.
- The test that used the slice now runs on a committed SYNTHETIC fixture of the same shape
  (`data/fixtures/synthetic_slice/`, produced by `scripts/export_fixture.py`), and a second test that
  needs the real slice skips with an explicit reason when the directory is absent.
- Historical copies of the removed files remain in the repository's git history before this commit. They
  were not rewritten out of history on the owner's instruction, so the record of the earlier decision and
  its reversal stays visible. No further publication of that data is permitted without a written grant
  from Oracle's Elixir.

## The public demo now serves synthetic data only (same day, Dec 11 2026)

The owner's second decision, immediately after the removal: the closed door in the repository was still
open on the live site, and that was not acceptable. So:

- `apps/web/public/data/web-bundle-c9.json` (the bundle the GitHub Pages demo served, which carried the
  same 1,068 games in derived form) was deleted, together with the three other real-slice assets
  `draft-precomputed-real.json`, `draft-engine-real.json` and `counterstrategy-c9.json`.
- The public build now starts on the SYNTHETIC dataset and offers no other option; the real dataset appears
  only in a local build made with `VITE_REAL_DEMO=1` from data you imported yourself. A notice on every page
  says the demo data is synthetic and that the backtest numbers were measured on Oracle's Elixir data the
  reader downloads.
- Deployed gh-pages commit `4958e39`; the live site serves the new bundle and `data/web-bundle-c9.json`
  returns 404.

What still ships that was computed from Oracle's Elixir: the published figures in `docs/BACKTEST.md`, and
`apps/web/public/data/winprob-v6.json`. The second is a derived model file, not a copy of the dataset, and
this is what is actually in it: four fitted logistic weights (intercept, Elo difference over 400, champion-form
difference, patch blue-side rate minus 0.5); Elo ratings for 1,791 teams; play and win counts for 173 champions;
blue-side play and win counts for 220 patches; the ablation accuracies; the 2026 evaluation block (calibration,
paired bootstrap, same-split check); and the model's caveats. It carries no match records, no player names and
no per-game rows. It was fitted on Oracle's Elixir pro games (83,337 games with pick/ban data; weights fit on
2017-2024 only) and the published accuracies were measured on that data.
The demo video already published was recorded from the deployed public demo at tag `freeze-demo-v2` (commit
`35e8935`), which still served the Oracle's Elixir slice; that deployment was replaced by the synthetic-only
build `4958e39` on 11 December 2026 at 01:43 (Cairo). The video is not re-cut yet; the owner decided it stays
as it is until he asks for the re-cut.
