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

## Real data: Cloud9 2026 (Oracle's Elixir)
- data/real/c9_2014_2026/*.json: 1,068 real pro games involving Cloud9 across 13 seasons (2014-2026), imported by scripts/import_oracles_elixir.py from the public Oracle's Elixir yearly CSVs (source details in data/real/c9_2014_2026/REAL_DATA_NOTICE.txt).
- data/real/c9_2026/*.json: earlier 2026-only slice (107 games), superseded by data/real/c9_2014_2026 and kept for reference.
- source_type "public_dataset"; these teams/players are real (is_synthetic=false) - real names, real results, unlike the synthetic demo set.
- Modeling choices and absences (draft order assumption, no timeline events) are documented in REAL_DATA_NOTICE.txt. Nothing was invented to fill gaps.

The new `teamstats.json` preserves per-game `first_blood`, `first_dragon`, `first_herald`, `first_baron`, `first_tower`, `gold_diff_10`, `dragons`, `opp_dragons`, `heralds`, `opp_heralds`, `barons`, `opp_barons`, `towers`, and `opp_towers` from Oracle's Elixir columns `firstblood`, `firstdragon`, `firstherald`, `firstbaron`, `firsttower`, `golddiffat10`, `dragons`, `opp_dragons`, `heralds`, `opp_heralds`, `barons`, `opp_barons`, `towers`, and `opp_towers`. These are team-level per-game aggregates, not timeline events.
