# Independent validation of the analytics

What was done: `scripts/independent_validation.py` recomputes headline numbers from the RAW files in `data/demo/*.json` using only the standard library (it does not import the analytics calculation code) and compares them with the engine. Run: `python3 scripts/independent_validation.py`. It runs in the test suite as `tests/test_independent_validation.py`.

Result at this commit: 114 team-metric values (6 teams: games played, win rate, first-blood rate, gold diff at 15 min, average duration, side win rates, objective share and first-objective rate per objective) and 595 champion and player-pool values (games and wins per champion across all teams, per-player champion pools) match the engine exactly, 0 mismatches.

Check that the check can fail: injecting a deliberate error into a copy of the validator (a different first-objective rule) produced 6 mismatches.

Limits, stated plainly:
- The validator was written by the same author from the same metric definitions. It proves the code computes what the definitions say, not that the definitions are the right way to measure scouting. It is not an external review.
- It covers the metrics, champion win/pool counts and nothing else. Fingerprint axes, macro tendencies, the recommender score, roster-fit index and weakness thresholds are heuristics with documented formulas and unit tests, not independently recomputed here.
- The synthetic numbers above say nothing about real-world accuracy. The real slice is covered by the separate validator described in the next bullet.
- A second validator, `scripts/independent_validation_real.py`, covers the real slice: it was run on the full locally imported 2026 file and recomputed every team, champion and pool value against the raw JSON with zero differences. The counts, like every derived figure from that data, are in the judges' evidence sheet and not in this repository; the slice itself is not redistributed, so the run is reproducible only by downloading the file yourself.
