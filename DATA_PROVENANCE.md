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
