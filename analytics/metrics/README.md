# Scoring engine (analytics/metrics, analytics/fingerprint, analytics/macro)

Brief sections 8-10. Three packages, one contract: every metric has a written
definition, an explicit denominator, and evidence that links the number back
to match ids. Missing values stay None; a zero denominator yields `value=None`
plus a caveat, never a fabricated 0.

## metrics/

- `definitions.py` - the registry. Each `MetricDefinition` pins the numerator,
  denominator, unit, subject and zero-denominator policy. Changing a
  calculation bumps `METRICS_VERSION`.
- `compute.py` - pure functions over a `Dataset`:
  `compute_team_metrics(ds, team_id, patch=None)`,
  `compute_player_metrics(ds, player_id, patch=None)`, `compute_all(ds)`.
  Every `MetricResult` carries `evidence` (one `EvidenceReference` per
  contributing match), plus `numerator`, `denominator`, `sample_size` and
  `caveats`.
- Patch-aware objectives: `objective_share` and `first_objective_rate` are
  computed per objective type and only count matches whose `PatchMetadata`
  defines that objective (the synthetic S1.3 void_grubs swap is the demo case).
- Team metrics: games_played, win_rate, first_blood_rate, gold_diff_15,
  objective_share / first_objective_rate per objective, avg_duration_s,
  side_win_rate (blue/red).
- Player metrics: kda (deaths clamped to 1 with a `deaths_clamped` caveat),
  kill_participation, damage_per_gold, vision_per_min.

## fingerprint/

`build_fingerprints(ds) -> {team_id: TacticalFingerprint}`: a style vector per
team. Axes: early_aggression (first blood + normalized 15:00 gold diff),
objective_control (mean patch-aware objective share), tempo (inverse
normalized duration), side_bias (blue minus red win rate). `pick_style` gives
champion-tag shares over the team's picks. Axes are min-max normalized across
the dataset's teams, so fingerprints are relative to the loaded competition.
Each axis keeps the evidence ids and match ids of its inputs, and the
fingerprint carries the dataset fingerprint hash and `is_synthetic` label.

## macro/

`macro_tendencies(ds, team_id) -> MacroTendencies`: per-objective tendencies
(share, first-to rate, win conversion, defining patches), objective priority
ordering, per-patch splits (record + patch-defined objective shares only),
side win rates and preferred side.

## Tests

Hand-computed fixture in `metrics/testing.py` (3 matches, 2 teams, 2 patches
with different objective sets, one missing duration, one deathless player).
Run everything:

```
python3 -m pytest -q analytics tests
```

All data used in tests and demos is SYNTHETIC and fictional.
