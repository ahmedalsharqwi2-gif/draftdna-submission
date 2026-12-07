# Junie (JetBrains) session 2 evidence - 2026-12-07

What happened, verifiably:

- Tool: Junie CLI 26.11.4 (JetBrains' coding agent), model `junie-lite`
  (Junie Lite, JetBrains' free tier; no paid plan, no card). Same account and
  OAuth flow as session 1 (audit_evidence/junie/).
- Task (verbatim in task-prompt.txt): implement team-level per-match
  statistics (TeamMatchStats) end to end - schema, Dataset/provider plumbing,
  Oracle's Elixir importer mapping, metrics/macro fallbacks used only when
  timeline events are absent, fingerprint gold_diff_10 fallback with honest
  component naming and caveat, tests, provenance docs.
- Session id: junie://sessions/session-261207-030558-9md8
  (log: session-output.log; internal logs under ~/.junie/logs/).
- Result: 11 files changed by Junie (schemas, providers base+jsondir, metrics
  compute+definitions, fingerprint, macro tendencies, importer, engine zip,
  DATA_PROVENANCE.md, REAL_DATA_NOTICE.txt) plus new tests
  (tests/test_teamstats_fallback.py, tests/fixtures/oe_teamstats_fixture.csv)
  and the regenerated data/real/c9_2026/teamstats.json (214 rows, one per team
  per game).
- Suite before/after: 219 -> 225 tests, all passing.
- Human review before merge (by the project owner's agent, documented here):
  (1) full diff read - fallbacks are per-game, event data takes precedence,
  every fallback evidence id is labelled team_stats:*, no invented values;
  (2) independent spot-check: 3 random teamstats rows re-derived from the raw
  Oracle's Elixir CSV - 9/9 values matched (first_blood, gold_diff_10, dragons);
  (3) mutation check: inverting the first_blood fallback made the new tests
  fail (1 failed, 5 passed); reverted, 6/6 pass again;
  (4) full suite re-run by the reviewer: 225 passed.
- Human follow-up fix, NOT written by Junie (disclosed honestly): Junie's
  change left analytics/validation.py's dataset fingerprint hashing the old
  entity list, so adding teamstats.json did not change the dataset
  fingerprint. The reviewer added "teamstats" to the hashed entities; the real
  slice fingerprint changed 7859d516... -> 510cfd56... (synthetic unchanged,
  it has no teamstats), and the engine bundle was regenerated. One line plus
  derived artifacts.
- Effect on the product: on the real Oracle's Elixir slice, the four
  previously empty fingerprint axes (early_aggression, objective_control,
  first_move, conversion) now compute from real team-level per-game
  aggregates. early_aggression carries the honest caveat "gold_diff_at_10"
  (10-minute OE field, not 15-minute timeline data).
