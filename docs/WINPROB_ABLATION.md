# The Elo-vs-draft ablation, in full

The win-probability panel was removed from the product on 2026-12-13, but its ablation was measured
before that and the numbers are still in the shipped model file. This document publishes them, because
"the draft features add nothing measurable" is a finding, not a detail to drop with the panel.

## What was measured

- **Model.** Logistic regression over features computed online in chronological order:
  `intercept`, `elo_diff_over_400`, `champ_form_diff`, `patch_blue_wr_minus_half`
  (`scripts/train_winprob_synthetic.py`, weights in `data/model/winprob_v6.json`).
- **Data.** The bundled SYNTHETIC demo set only: 59 matches, 6 fictional teams, champions named
  "Champion NN". No Oracle's Elixir data is used, so every figure below is publishable.
- **Split.** Fitted on the first 41 matches in chronological order, scored on the remaining 18.
- **Ablation.** The same fit restricted to `intercept` + `elo_diff_over_400` (Elo only), scored on the
  same 18 holdout matches.

## The numbers, as the fit scored them

| On the 18-match holdout | Accuracy | Brier | Log loss |
|---|---|---|---|
| Full model (Elo + champion form + patch side rate) | 0.3889 | 0.25291 | 0.69898 |
| Elo only | 0.3889 | 0.25284 | 0.69883 |
| Always predict blue side (baseline) | 0.6111 | - | - |

In sample, on all 59 matches: accuracy 0.4746, Brier 0.25046, log loss 0.69406.

## What this says, plainly

- **The draft features add nothing measurable.** Elo-only and the full model land on the same accuracy,
  and Elo-only is marginally better on Brier (0.25284 vs 0.25291) and log loss (0.69883 vs 0.69898).
  A difference in the fifth decimal on 18 games is noise, not a win for either side.
- **Neither beats the majority baseline.** Always predicting blue side scores 0.6111 on the same 18
  games, against 0.3889 for both models. The fitted model is worse than a constant.
- **This is a property of the sample, not a verdict on draft impact.** 18 holdout games over fictional
  teams cannot measure how much a draft matters. What they do measure is that this model, on this data,
  shows no incremental value from draft features, and no skill at all.

## What is not claimed

- No claim that drafting does not matter in real League of Legends. The experiment is too small to say
  anything about that.
- No claim that drafting does not matter in real League of Legends. What the real-data run below measures
  is narrower: these three draft features, in this model, add nothing over Elo.
- The panel is gone from the product. The model file ships as an offline experiment artifact and is not
  wired to any screen.
- **No study with coaches was run; every figure was produced by an automated operator, on the synthetic set
  except the real-data run above.** The demo link went to 30 collegiate esports coaches and programmes on
  2026-12-13 with a request for one concrete disagreement; none replied.

Reproduce: `python3 scripts/train_winprob_synthetic.py` rewrites `data/model/winprob_v6.json` and prints
the holdout block. It needs numpy and pandas (`requirements.txt`).

## The same ablation on real 2026 data

Run `python3 scripts/import_oracles_elixir.py <csv> <dir>` on the free Oracle's Elixir download, then
`python3 scripts/winprob_ablation.py <dir>`. The second script is the same fit as above; pointed at
`data/demo` it reproduces the synthetic table exactly (0.3889 / 0.25291 / 0.69898), which is the check that
it measures the same thing.

- **Data.** The full Oracle's Elixir 2026 file, imported locally: 9,963 complete games, 421 teams. Three
  games are skipped because a team name is recorded only in CJK characters and cannot produce a stable team
  code. The file is not redistributed here; download it yourself and run the two scripts.
- **Split.** The first 6,974 matches in chronological order are the fit, the remaining 2,989 the holdout.
- **Ablation.** The same fit restricted to `intercept` + `elo_diff_over_400`, scored on the same holdout.

| On the 2,989-match holdout | Accuracy | Brier | Log loss |
|---|---|---|---|
| Full model (Elo + champion form + patch side rate) | 0.5878 | 0.24026 | 0.67353 |
| Elo only | 0.5878 | 0.24027 | 0.67355 |
| Always predict the majority side (baseline) | 0.5443 | - | - |

In sample, on all 9,963 matches: accuracy 0.5831, Brier 0.24113, log loss 0.67529.

The earlier synthetic result and this real-data result agree on the thing that matters: the draft features
do not earn a place in the model. The synthetic set was more pessimistic about the model as a whole; the
real set shows it beats the majority baseline, but only through Elo.

What this does and does not say:

- On real games the model beats always predicting the majority side, 0.5878 against 0.5443. Every bit of
  that gain comes from Elo: adding champion form and the patch blue-side rate moves the fourth decimal and
  nothing else.
- It does not say that drafting does not matter in real League of Legends. It says these three draft
  features, in this model, add nothing measurable over Elo on this data.
- Aggregate results only; no row of the source data is redistributed here.
- Caveats: the source dates are day-granular, so within-day order is by match id rather than start time;
  Elo is computed online, so early games are rated from very little history; the import keeps team-level
  aggregates only, because the file carries no objective or position timeline events.
