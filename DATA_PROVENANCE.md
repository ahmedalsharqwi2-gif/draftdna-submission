# Data provenance
- data/demo/*.json: produced by `scripts/generate_demo.py` from `SyntheticProvider(seed=20270112)`.
- Deterministic: same seed gives identical SHA-256 dataset fingerprint (tested).
- Fingerprint of current demo set (first 16 hex): see data/demo/quality_report.json.
- Champions are named "Champion NN" on purpose. They are not Riot champions.
- Never represent this data as real professional results.

## Disclosed simplifications of the synthetic data
- Drafts have 6 bans and 10 picks (16 events), not the full competitive format.
- Patches S1.1 to S1.3 and their objective sets are invented. They exist to test patch-aware logic.
- The clean dataset is statistically unremarkable on purpose. Two DISCLOSED planted demo patterns (a recurring opponent and a set of contradictory records for the quality checker) are documented in docs/DATA_PROVENANCE.md.
- Fearless here means: a champion picked in an earlier game of the series cannot be picked again by either team. The hackathon Resources page names 'Fearless Draft restrictions across a series' as a planning concept but does not define the rule. This is DraftDNA's simplified Fearless model, not an official ruleset. Rulesets differ between leagues, so the engine's rule is configurable only where the code says so.

## Real data: the Oracle's Elixir slice was removed from this repository (Dec 11 2026)

- Until 2026-12-11 the repo carried `data/real/c9_2014_2026/` (real pro games involving Cloud9 across 13 seasons, 2014-2026) and `data/real/c9_2026/` (an earlier 107-game 2026-only slice), imported by `scripts/import_oracles_elixir.py` from the public Oracle's Elixir yearly CSVs, plus those two raw CSVs under `data/real/originals/`. 24 files in total.
- All 24 were taken out on 2026-12-11 because there is no written redistribution grant from Oracle's Elixir (request sent 9 December 2026, no reply; see DATA_LICENSES.md). They were first deleted in a normal commit in the working repository; this submission repository was then published from a filtered history, so those paths appear in no commit here. The deletion commit, with its message, remains the record in the working repository.
- The importer stays in the repo. Anyone who downloads the free CSVs from https://oracleselixir.com/tools/downloads can rebuild the same slice locally: `python3 scripts/import_oracles_elixir.py <csv> data/real/c9_2014_2026`. `data/real/` is git-ignored from this commit on, so a rebuilt slice cannot be committed by accident.
- Tests no longer depend on it. `data/fixtures/synthetic_slice/` is a committed SYNTHETIC dataset of the same JSON-dir shape (3 series, 8 matches, 128 draft events), produced by `scripts/export_fixture.py` from `analytics/providers/synthetic.py`; every value in it is fictional and champions are named "Champion NN". A test that needs the real slice skips with an explicit reason when the directory is absent.
- The `teamstats.json` paragraph below describes the per-game team-level fields that import preserves. It stays as documentation of the importer's behaviour, not as a claim that the file is still in the repo.

The new `teamstats.json` preserves per-game `first_blood`, `first_dragon`, `first_herald`, `first_baron`, `first_tower`, `gold_diff_10`, `dragons`, `opp_dragons`, `heralds`, `opp_heralds`, `barons`, `opp_barons`, `towers`, and `opp_towers` from Oracle's Elixir columns `firstblood`, `firstdragon`, `firstherald`, `firstbaron`, `firsttower`, `golddiffat10`, `dragons`, `opp_dragons`, `heralds`, `opp_heralds`, `barons`, `opp_barons`, `towers`, and `opp_towers`. These are team-level per-game aggregates, not timeline events.
