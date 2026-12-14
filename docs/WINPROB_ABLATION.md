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
`data/demo` it reproduces the synthetic table exactly, which is the check that it measures the same thing.

- **Data.** The full Oracle's Elixir 2026 file, imported locally. The file is not in this repository.
- **Split.** The earliest matches in chronological order are the fit; the remainder is the holdout, at
  the same 0.7 fraction the synthetic run uses.
- **Ablation.** The same fit restricted to `intercept` + `elo_diff_over_400`, scored on the same holdout.

**The figures are deliberately not printed here.** There is no written redistribution grant for that
data, so no derived number from it is published in this repository, not even an aggregate. The measured
accuracy, Brier and log loss, the two model variants and the majority-side baseline travel in a separate
evidence sheet that goes to judges and organizers only, alongside the run that produced them. Anyone can
reproduce them from the free download with the two scripts above.

What the run says, without its numbers: on real games the model beats always predicting the majority
side, and the whole of that gain comes from Elo - adding champion form and the patch blue-side rate
changes nothing measurable. The earlier synthetic result and the real-data result agree on the thing
that matters: the draft features do not earn a place in the model.

What this does and does not say:

- It does not say that drafting does not matter in real League of Legends. It says these three draft
  features, in this model, add nothing measurable over Elo on this data.
- Aggregate results are still results; the reason they are not printed is the licence, not their quality.
- Caveats: the source dates are day-granular, so within-day order is by match id rather than start time;
  Elo is computed online, so early games are rated from very little history; the import keeps team-level
  aggregates only, because the file carries no objective or position timeline events.
