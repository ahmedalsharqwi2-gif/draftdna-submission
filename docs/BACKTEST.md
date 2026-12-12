# Read the opponent: an out-of-sample test of the draft recommendation

Status: measured on licensed data, figures not redistributed. The test was run on the Oracle's Elixir
slice that used to be in this repository; it was removed on 2026-12-11 because no written
redistribution grant exists (DATA_LICENSES.md). The measured numbers are therefore not in this
repository: what is here is the method, the finding in words, and the commands that reproduce the
figures on your own import of the same free data. Nothing was re-run on different data to make this
document easier to publish, and no number below is invented or rounded from memory.

The result is small, it comes from one component, and the negative findings are printed with the
positive one. The product leads with that component: opponent preparation is the Draft Lab's headline
score and the champion ranking is a tie-break.

## The claim under test

The pitch is "read the opponent, not just the champion pool". If that is true, then a recommendation
that uses the opponent should beat a recommendation that only looks at how champions have done, and
the margin should be visible on games the recommendation never saw. That is what this test measures.

## Method

Backtest was run on licensed data; figures are not redistributed here. Source: the yearly CSVs
downloaded free from oracleselixir.com, imported with
`python3 scripts/import_oracles_elixir.py <csv> data/real/c9_2014_2026`. The slice covers the 2014
through 2026 seasons; both teams are present in every match that was scored.

**Unit of evaluation.** One observed champion pick: one match x one team x one role slot.

**Label.** The picking team won that match. Each pick is scored against the result of the game it was
actually made in, so a pick's label is the game's result, not a separate judgement.

**Out-of-sample rule.** Every statistic a rule uses is fitted on matches strictly before the cutoff
date and scored on matches on or after it. No test match contributes to any rule's inputs. Three
cutoffs are reported (2025-01-01, 2024-01-01, 2026-01-01) so the result does not rest on one split.

**Rules compared.**

| rule | what it is |
| --- | --- |
| `app` | the shipped score, reimplemented from `analytics/draft/recommender.py`: 30 role fit + 30 form (champion win share over all recorded games, shrunk by 2 pseudo-games at 50%) + 20 synergy (tag overlap) + 20 counter (the opponent's own record against the champion) |
| `winrate` | baseline A: the champion's win share in training data. The highest win rate wins. |
| `winrate_min5` | baseline A': the same, but champions with fewer than 5 training games score neutral (0.5). |
| `mostplayed` | baseline B: the champion's pick count in training data. The most played wins. |

**Metric.** AUC: the probability that a winning pick scores above a losing pick. 0.5 is no signal.
Intervals are 95%, from 1,000 bootstrap resamples of *matches* (the ten picks in a match are not
independent, so resampling picks would understate the interval). Paired rows resample the same matches
for both rules, so they compare the two rules on identical data.

**Fidelity.** The reimplementation was checked against the app's own `_score_components` on sampled
(opponent team, champion, role) cases: no mismatches at 1e-9. The numbers the script prints are the
app's rule, not a paraphrase of it.

## What the test found

- The shipped score beat the trivial "pick the highest recorded win rate" rule out of sample at two of
  the three cutoffs, with a paired interval that excluded zero. The margin was small: a few hundredths
  of an AUC, which is a few percentage points of ranking quality on a task where the trivial rule is
  close to a coin flip.
- At the smallest split (the 2026 cutoff, the fewest test matches) the margin over the trivial rule was
  not distinguishable from zero. It is reported as not distinguishable rather than as a win.
- The whole margin came from the opponent term. Replacing the counter term with a neutral value dropped
  the score back to what champion form alone scores, which is where the plain highest-win-rate rule
  already sits. The champion-level components of the shipped score are the trivial rule.
- The opponent's record on its own, with no champion involved, predicted the same picks better than the
  champion-level counter term did. Within a single opponent, the counter component scored at chance.

So the honest statement of the result is the pitch, measured: **the opponent's record predicts the
outcome, and our champion ranking against a fixed opponent does not.** The score earns its margin by
knowing who the opponent is, not by choosing between champions better than the win-rate rule does.

## What the product now ships

The finding is not a footnote any more, it is the product. The Draft Lab's headline is opponent
preparation: the opponent's own record, what they pick, what they ban, and how they have fared when a
champion was picked against them, turned into a per-champion prep index
(`analytics/draft/opponent_prep.py`: 50 exploit, 30 contest, 20 comfort, every note printed with its
counts and denominator). The champion ranking is demoted to a visible tie-break.

The shipped prep priority was measured out of sample on the same procedure and the same test picks. It
scored above the champion-only score at all three cutoffs, by a wider margin than the champion score
had over the trivial rule. The honest limit is measured in the same run: once the opponent's own
strength is in the score, the champion-level half of it adds nothing measurable, and at two of the
three cutoffs that half was slightly negative. The product therefore claims exactly this: the
opponent's record is the signal that predicts the outcome, the prep board tells a coach what that
record says to prepare for, and the champion ranking breaks ties between candidates the prep board
rates alike. It does not claim the ranking wins games, and the section above is the evidence for why
that claim would be false.

## What this does not show

- **No per-pick counterfactual.** The champion we recommended instead of the one the team picked was
  never played, so its result is not in the data. Nothing here supports a claim of the form "following
  the advice would have won N more games". No such claim is made, and none was manufactured by
  imputing an outcome.
- **A degenerate head-to-head.** Asking which rule's top-ranked champion actually won is not usable
  here: the highest-win-rate champion in training is usually an obscure champion with a tiny sample
  that nobody plays again in the test window, so it has no test games to score. The count of such picks
  is too small to mean anything and is not presented as evidence.
- **The opponent is in every test pick.** The slice is one team's games, so opponent strength is not
  independent of who is being measured.
- **Patch drift is uncontrolled.** Form is fitted on up to eleven years of history and applied to
  2025-2026 games. A recent-form variant (365-day window before each cutoff) scored no better than the
  shipped all-time form at any of the three cutoffs.
- **Synergy is a defect in the data, not a footnote.** The shipped champion catalog carries no tags, so
  a 20-point component of the score is inert on the real slice. It contributes zero here and the app
  already says so in each recommendation's caveats.

## What we tried next, and why it did not ship

Gate, set before the experiment ran: a replacement score ships only if it beats the shipped score's
out-of-sample AUC at the 2025 cutoff with a bootstrap interval that excludes zero, and the improvement
holds with the opponent held fixed.

Candidate v2 replaced the shipped signals with three champion-level ones, each computed only from
matches strictly before the match being scored:

- **patch-windowed form**: the champion's win share inside a window before the match;
- **opponent-adjusted form**: that win share corrected for the strength of the teams the champion was
  picked against (mean of won minus expected over its window games, expected from each team's window
  win rate);
- **matchup**: the champion's record in that role against the enemy laner's champion.

Window sensitivity was measured at five windows from 180 to 2,000 days. No window cleared the gate: the
best case was below the shipped score, and with the opponent held fixed it was at chance. Short windows
starve the champion signals in this data, and widening the window to 2,000 days did not help.

What this means: on this slice, champion-level information (recent form, strength-adjusted form, and
champion-versus-champion history) does not predict the outcome above chance once the opponent's
identity is removed. The recommendation therefore ships unchanged, and this section is the record that
the alternative was tried and measured rather than assumed.

## Reproduction

The figures this document describes come from the licensed slice, imported locally as above. Then:

```
python3 scripts/backtest_advice.py 2025-01-01 2024-01-01 2026-01-01
```

That prints the AUC table for the three cutoffs, the quintile realized win rates, the bootstrap
intervals, the paired differences, the component decomposition and the controls. The window experiment
is `python3 scripts/backtest_v2.py 2025-01-01 2024-01-01 2026-01-01`, with the window passed to
`score_all`. `scripts/backtest_advice.py` also exposes `run_extra` and `run_controls` for the component
and within-opponent sections.

The output of those commands is deliberately not committed. It is derived from licensed data, and this
repository publishes the method and the finding instead of the figures. Running the commands on your own
import gives you every number this document used to print.
