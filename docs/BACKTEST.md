# Read the opponent: an out-of-sample test of the draft recommendation

Status: measured, not asserted. This document reports what the draft recommendation is worth when it
is scored on matches it never saw, against two rules a reader could apply by hand. The result is small,
it comes from one component, and the negative findings are printed with the positive one. The product
now leads with that component: opponent preparation is the Draft Lab's headline score and the champion
ranking is a tie-break. The section "What the product now ships" reports the shipped score's own
out-of-sample number, 0.5998 at the 2025 cutoff against 0.5470 for the champion ranking alone.

## The claim under test

The pitch is "read the opponent, not just the champion pool". If that is true, then a recommendation
that uses the opponent should beat a recommendation that only looks at how champions have done, and
the margin should be visible on games the recommendation never saw. That is what this test measures.

## Method

**Data.** `data/real/c9_2014_2026/`, the REAL Oracle's Elixir slice: 1,068 matches from
2014-01-17 to 2026-10-16, 10,680 player-picks, both teams present in every match.

**That directory is no longer in the repository.** The 24 files of the Oracle's Elixir slice were
removed from the public repo on 2026-12-11 because there is no written redistribution grant (see
DATA_LICENSES.md). Every number below was measured on the slice before it was removed, and nothing
here was re-run on different data. To reproduce it: download the free yearly CSVs from
oracleselixir.com, then
`python3 scripts/import_oracles_elixir.py <csv> data/real/c9_2014_2026` and
`python3 scripts/backtest_advice.py 2025-01-01 2024-01-01 2026-01-01`.

**Unit of evaluation.** One observed champion pick: one match x one team x one role slot.

**Label.** The picking team won that match. Each pick is scored against the result of the game it was
actually made in, so a pick's label is the game's result, not a separate judgement.

**Out-of-sample rule.** Every statistic a rule uses is fitted on matches strictly before the cutoff
date and scored on matches on or after it. No test match contributes to any rule's inputs. Three
cutoffs are reported (2025-01-01, 2024-01-01, 2026-01-01) so the result does not rest on one split.

**Rules compared.**

| rule | what it is |
| --- | --- |
| `app` | the shipped score, reimplemented from `analytics/draft/recommender.py`: 30 role fit + 30 form (champion win share over all recorded games, shrunk by 2 pseudo-games at 50%) + 20 synergy (tag overlap with allies) + 20 counter (1 minus the opponent's win share in games where the champion was picked against them, shrunk the same way, neutral 10 when the opponent has no such game) |
| `winrate` | baseline A: the champion's win share in training data. The highest win rate wins. |
| `winrate_min5` | baseline A': the same, but champions with fewer than 5 training games score neutral (0.5). |
| `mostplayed` | baseline B: the champion's pick count in training data. The most played wins. |

**Metric.** AUC: the probability that a winning pick scores above a losing pick. 0.5 is no signal.
Intervals are 95%, from 1,000 bootstrap resamples of *matches* (the ten picks in a match are not
independent, so resampling picks would understate the interval). Paired rows resample the same matches
for both rules, so they compare the two rules on identical data.

**Fidelity.** The reimplementation was checked against the app's own `_score_components` on 96 sampled
(opponent team, champion, role) cases: 0 mismatches at 1e-9. The numbers below are the app's rule, not
a paraphrase of it.

## Result

Cutoff 2025-01-01. Train: 886 matches, 8,860 picks. Test: 182 matches, 1,820 picks, 50.0% of picks won.
145 of 163 champions have at least 5 training games; the median champion has 40.

| rule | AUC | 95% interval |
| --- | --- | --- |
| `app` | **0.5470** | [0.5058, 0.5892] |
| `winrate` (highest win rate) | 0.5070 | [0.4781, 0.5367] |
| `winrate_min5` | 0.5047 | [0.4778, 0.5335] |
| `mostplayed` (most played) | 0.5038 | [0.4776, 0.5325] |

Paired differences on the same resamples:

| comparison | difference | 95% interval |
| --- | --- | --- |
| `app` minus `winrate` | **+0.0400** | [+0.0017, +0.0738] |
| `app` minus `winrate_min5` | +0.0422 | [+0.0038, +0.0765] |
| `app` minus `mostplayed` | +0.0432 | [-0.0068, +0.0922] |

Realized win rates by quintile of score: top fifth 206/365 = 56.4%, bottom fifth 168/369 = 45.5%
(+10.9 pp) for `app`; 52.5% vs 48.3% (+4.2 pp) for `winrate`; 49.3% vs 50.4% for `mostplayed`.

Other cutoffs, same procedure:

| cutoff | train / test | `app` AUC | `winrate` AUC | `mostplayed` AUC | `app` minus `winrate` |
| --- | --- | --- | --- | --- | --- |
| 2025-01-01 | 886 / 182 matches | 0.5470 [0.5058, 0.5892] | 0.5070 | 0.5038 | +0.0400 [+0.0017, +0.0738] |
| 2024-01-01 | 839 / 229 matches | 0.5235 [0.4865, 0.5645] | 0.4855 | 0.5099 | +0.0379 [+0.0053, +0.0697] |
| 2026-01-01 | 961 / 107 matches | 0.5457 [0.4883, 0.6008] | 0.5122 | 0.4926 | +0.0334 [-0.0114, +0.0822] |

The margin over the trivial rule is real at two cutoffs and not distinguishable from zero at the
smallest one (107 test matches). It is small everywhere: about 0.03 to 0.04 AUC, roughly three to four
percentage points of ranking quality, on a task where the trivial rule is close to a coin flip.

## What the product now ships, and what it scores

The finding above is not a footnote any more, it is the product. The Draft Lab's headline is opponent
preparation: the opponent's own record, what they pick, what they ban, and how they have fared when a
champion was picked against them, turned into a per-champion prep index (`analytics/draft/opponent_prep.py`:
50 exploit, 30 contest, 20 comfort, every note printed with its counts and denominator). The champion
ranking is demoted to a visible tie-break.

Three scores are measured out of sample on the same procedure and the same test picks:

| cutoff | shipped champion score (`app`) | prep index alone (`prep`) | opponent strength alone | prep priority as shipped (`prep_full`) |
| --- | --- | --- | --- | --- |
| 2025-01-01 | 0.5470 | 0.5768 | 0.5971 | **0.5998** |
| 2024-01-01 | 0.5235 | 0.5614 | 0.5809 | **0.5769** |
| 2026-01-01 | 0.5457 | 0.5676 | 0.5991 | **0.5943** |

`prep_full` is the panel's number: half opponent strength (how beatable the opponent has looked, with
its game count) and half the champion-level prep index. It beats the shipped champion score at all
three cutoffs by about +0.03 to +0.05 AUC.

The honest limit is in the same table. `prep_full` minus opponent strength alone is +0.0027
[-0.0107, +0.0156] at the 2025 cutoff, -0.0040 at 2024 and -0.0048 at 2026: the champion-level half
does not add anything once the opponent's own record is in the score. Within one opponent, the prep
index ranks that opponent's own picks at 0.5128 (Cloud9, 910 picks), 0.5184 (FlyQuest, 165) and
0.4696-0.5100 elsewhere, which is chance. The product therefore claims exactly this: the opponent's
record is the signal that predicts the outcome, the prep board tells a coach what that record says to
prepare for, and the champion ranking breaks ties between candidates the prep board rates alike. It
does not claim the ranking wins games, and the earlier section of this document is the evidence for why
that claim would be false.

Quintile spread at the 2025 cutoff, top fifth against bottom fifth of picks by score: `prep_full`
64.3% against 40.7% (+23.6 pp), `app` 56.4% against 45.5% (+10.9 pp).

## Where the margin comes from

Cutoff 2025-01-01, each component scored on its own:

| component | AUC alone |
| --- | --- |
| role fit | 0.5000 (a constant: every observed pick was played in its role) |
| form (champion win share, shrunk) | 0.5078 |
| synergy (tag overlap) | contributes nothing: 0 of 171 champions in the shipped catalog carry tags |
| counter (opponent's record against the champion) | 0.5608 |
| full `app` score | 0.5470 |

Replacing the counter term with a neutral 10 points drops the score from 0.5470 to 0.5078, and the
paired difference is +0.0392 [+0.0028, +0.0752]. Every point of the margin over the trivial rule is the
opponent term. The champion-level components are the trivial rule: form with shrinkage scores 0.5078
where the plain highest-win-rate rule scores 0.5070.

## What the margin actually is

The counter term is the opponent's own record, so the next question is whether it says anything about
*which champion to pick* or only about *how strong the opponent has been*.

- The opponent's training weakness on its own, with no champion involved at all, scores AUC 0.6003. It
  beats our counter term (0.5608) at predicting the same picks.
- Holding the opponent fixed, the counter term has no signal. Within one opponent's test picks: Cloud9
  as opponent 0.4997 over 910 picks, FlyQuest 0.5314 over 165, Lyon 0.5000 over 150, Team Liquid 0.5073
  over 130. At the 2026 cutoff Cloud9 is 0.5336 over 535 picks; at 2024 it is 0.4793 over 1,145.

So the honest statement of the result is the pitch, measured: **the opponent's record predicts the
outcome, and our champion ranking against a fixed opponent does not.** The score earns its margin by
knowing who the opponent is, not by choosing between champions better than the win-rate rule does.

## What this does not show

- **No per-pick counterfactual.** The champion we recommended instead of the one the team picked was
  never played, so its result is not in the data. Nothing here supports a claim of the form "following
  the advice would have won N more games". No such claim is made, and none was manufactured by
  imputing an outcome.
- **A degenerate head-to-head.** Asking which rule's top-ranked champion actually won is not usable
  here: the highest-win-rate champion in training is usually an obscure champion with a tiny sample
  that nobody plays again in the test window, so it has no test games to score. The app's top-ranked
  champions won 13 of 25 and 11 of 22 picks at the two cutoffs. That is too few to mean anything and it
  is not presented as evidence.
- **Small sample, one league family.** 182 test matches at the main cutoff, and Cloud9 plays in every
  match, so opponent strength is not independent of who is being measured.
- **Patch drift is uncontrolled.** Form is fitted on up to eleven years of history and applied to
  2025-2026 games. A recent-form variant (365-day window before each cutoff) scores 0.5315 at the main
  cutoff, 0.5335 at 2024 and 0.5234 at 2026: no better than the shipped all-time form.
- **Synergy is a defect in the data, not a footnote.** The shipped champion catalog carries no tags for
  any of its 171 champions, so a 20-point component of the score is inert on the REAL slice. It
  contributes zero here and the app already says so in each recommendation's caveats.

## What we tried next, and why it did not ship

Gate, set before the experiment ran: a replacement score ships only if it beats the shipped score's
out-of-sample AUC of 0.5470 at the 2025 cutoff with a bootstrap interval that excludes zero, and the
improvement holds with the opponent held fixed.

Candidate v2 replaced the shipped signals with three champion-level ones, each computed only from
matches strictly before the match being scored:

- **patch-windowed form**: the champion's win share inside a window before the match;
- **opponent-adjusted form**: that win share corrected for the strength of the teams the champion was
  picked against (mean of won minus expected over its window games, expected from each team's window
  win rate);
- **matchup**: the champion's record in that role against the enemy laner's champion.

Window sensitivity, 2025 cutoff, 1,820 test picks. The shipped score is 0.5470 for reference.

| window | v2 | form alone | opponent-adjusted form alone | matchup alone | v2, Cloud9-opponent picks (910) |
| --- | --- | --- | --- | --- | --- |
| 180 d | 0.4989 | 0.4973 | 0.4990 | 0.4989 | 0.5022 |
| 365 d | 0.5000 | 0.5056 | 0.5062 | 0.4977 | 0.4914 |
| 540 d | 0.5089 | 0.5113 | 0.5140 | 0.5013 | 0.5001 |
| 730 d | 0.5120 | 0.5232 | 0.4987 | 0.5070 | 0.5051 |
| 2000 d | 0.5058 | 0.5126 | 0.5040 | 0.4952 | 0.4891 |

Best case, the 730-day window: v2 scores 0.5120 [0.4837, 0.5378], paired against the shipped score
-0.0350 [-0.0816, +0.0148], and 0.5051 with the opponent held fixed. Nothing clears the gate. At the
180-day window the paired difference against the shipped score is -0.0480 [-0.0882, -0.0043] at the
2025 cutoff, -0.0230 [-0.0617, +0.0148] at 2024 and -0.0483 [-0.1141, +0.0112] at 2026.

Short windows starve the champion signals in this data: the median champion has 40 recorded games
across eleven years, roughly four per 180 days. The window was widened to 2,000 days before the idea
was called, and it did not help.

What this means: on this slice, champion-level information (recent form, strength-adjusted form, and
champion-versus-champion history) does not predict the outcome above chance once the opponent's
identity is removed. The recommendation therefore ships unchanged, and this section is the record that
the alternative was tried and measured rather than assumed.

Reproduction: `python3 scripts/backtest_v2.py 2025-01-01 2024-01-01 2026-01-01`, with the window
passed to `score_all`.

## Reproduction

```
python3 scripts/backtest_advice.py 2025-01-01 2024-01-01 2026-01-01
```

Standard library only, reads `data/real/c9_2014_2026/` (rebuilt locally from your own Oracle's Elixir download, as above), about 30 seconds for all three cutoffs. The
script prints the tables above, the bootstrap intervals, the component decomposition and the controls.
`scripts/backtest_advice.py` also exposes `run_extra` and `run_controls` for the component and
within-opponent sections.

## Raw output

```
===== cutoff 2025-01-01 =====
train picks 8860 over 886 matches; test picks 1820 over 182 matches
test win rate 50.0%
champions with >=5 training games: 145 of 163
median training games per champion: 40
test picks where the opponent-specific counter record exists: 1181 of 1820 (64.9%)

-- AUC (probability a winning pick scores above a losing pick) --
  app            0.5470
  winrate        0.5070
  winrate_min5   0.5047
  mostplayed     0.5038

-- quintile realized win rates --
  app            bottom fifth 168/369 = 45.5%   top fifth 206/365 = 56.4%   spread +10.9 pp
  winrate        bottom fifth 180/373 = 48.3%   top fifth 200/381 = 52.5%   spread +4.2 pp
  winrate_min5   bottom fifth 186/386 = 48.2%   top fifth 200/380 = 52.6%   spread +4.4 pp
  mostplayed     bottom fifth 184/365 = 50.4%   top fifth 185/375 = 49.3%   spread -1.1 pp

-- 95% interval of each AUC over 1,000 match-level bootstrap resamples --
  app            0.5470  [0.5058, 0.5892]
  winrate        0.5070  [0.4781, 0.5367]
  winrate_min5   0.5047  [0.4778, 0.5335]
  mostplayed     0.5038  [0.4776, 0.5325]

-- paired AUC difference (app minus baseline) over the same resamples --
  app - winrate        +0.0400  [+0.0017, +0.0738]
  app - winrate_min5   +0.0422  [+0.0038, +0.0765]
  app - mostplayed     +0.0432  [-0.0068, +0.0922]

-- what each rule would recommend (test decisions with an available pool: 1820) --
  app's top pick equals the highest-win-rate pick:  54.1%
  app's top pick equals the most-played pick:       0.0%
  highest-win-rate pick equals most-played pick:    0.0%
  all three the same champion:                      0.0%

===== cutoff 2024-01-01 =====
train picks 8390 over 839 matches; test picks 2290 over 229 matches
test win rate 50.0%
champions with >=5 training games: 143 of 161
median training games per champion: 38
test picks where the opponent-specific counter record exists: 1523 of 2290 (66.5%)

-- AUC (probability a winning pick scores above a losing pick) --
  app            0.5235
  winrate        0.4855
  winrate_min5   0.4862
  mostplayed     0.5099

-- quintile realized win rates --
  app            bottom fifth 234/475 = 49.3%   top fifth 241/461 = 52.3%   spread +3.0 pp
  winrate        bottom fifth 257/477 = 53.9%   top fifth 248/506 = 49.0%   spread -4.9 pp
  winrate_min5   bottom fifth 249/462 = 53.9%   top fifth 248/505 = 49.1%   spread -4.8 pp
  mostplayed     bottom fifth 237/463 = 51.2%   top fifth 283/540 = 52.4%   spread +1.2 pp

-- 95% interval of each AUC over 1,000 match-level bootstrap resamples --
  app            0.5235  [0.4865, 0.5645]
  winrate        0.4855  [0.4626, 0.5104]
  winrate_min5   0.4862  [0.4625, 0.5106]
  mostplayed     0.5099  [0.4862, 0.5319]

-- paired AUC difference (app minus baseline) over the same resamples --
  app - winrate        +0.0379  [+0.0053, +0.0697]
  app - winrate_min5   +0.0373  [+0.0052, +0.0685]
  app - mostplayed     +0.0135  [-0.0342, +0.0560]

-- what each rule would recommend (test decisions with an available pool: 2290) --
  app's top pick equals the highest-win-rate pick:  52.8%
  app's top pick equals the most-played pick:       0.0%
  highest-win-rate pick equals most-played pick:    0.0%
  all three the same champion:                      0.0%

===== cutoff 2026-01-01 =====
train picks 9610 over 961 matches; test picks 1070 over 107 matches
test win rate 50.0%
champions with >=5 training games: 152 of 168
median training games per champion: 41
test picks where the opponent-specific counter record exists: 779 of 1070 (72.8%)

-- AUC (probability a winning pick scores above a losing pick) --
  app            0.5457
  winrate        0.5122
  winrate_min5   0.5132
  mostplayed     0.4926

-- quintile realized win rates --
  app            bottom fifth 98/216 = 45.4%   top fifth 122/223 = 54.7%   spread +9.3 pp
  winrate        bottom fifth 112/223 = 50.2%   top fifth 120/233 = 51.5%   spread +1.3 pp
  winrate_min5   bottom fifth 111/221 = 50.2%   top fifth 120/232 = 51.7%   spread +1.5 pp
  mostplayed     bottom fifth 117/222 = 52.7%   top fifth 113/226 = 50.0%   spread -2.7 pp

-- 95% interval of each AUC over 1,000 match-level bootstrap resamples --
  app            0.5457  [0.4883, 0.6008]
  winrate        0.5122  [0.4767, 0.5490]
  winrate_min5   0.5132  [0.4774, 0.5493]
  mostplayed     0.4926  [0.4562, 0.5242]

-- paired AUC difference (app minus baseline) over the same resamples --
  app - winrate        +0.0334  [-0.0114, +0.0822]
  app - winrate_min5   +0.0324  [-0.0136, +0.0818]
  app - mostplayed     +0.0531  [-0.0113, +0.1168]

-- what each rule would recommend (test decisions with an available pool: 1070) --
  app's top pick equals the highest-win-rate pick:  55.9%
  app's top pick equals the most-played pick:       0.0%
  highest-win-rate pick equals most-played pick:    0.0%
  all three the same champion:                      0.0%

===== extra: cutoff 2025-01-01 (test picks 1820) =====
  AUC app          0.5470
  AUC app_recent   0.5315
  AUC form_only    0.5078
  AUC counter_only 0.5608
  AUC role_only    0.5000
  -- AUC of the app score, by test year and by counter availability --
     2025: 750 picks, AUC 0.5532
     2026: 1070 picks, AUC 0.5423
     counter record exists: 1181 picks, AUC 0.5366
     no counter record: 639 picks, AUC 0.5151

===== controls: cutoff 2025-01-01, test picks 1820 =====
  AUC app          0.5470
  AUC no_counter   0.5078
  AUC counter_only 0.5608
  AUC opp_weak     0.6003
  within-opponent AUC of the counter component (opponents with >=100 test picks):
     C9                      910 picks  counter AUC 0.4997  app AUC 0.4933
     FLY                     165 picks  counter AUC 0.5314  app AUC 0.5600
     LYON                    150 picks  counter AUC 0.5000  app AUC 0.5222
     TL                      130 picks  counter AUC 0.5073  app AUC 0.5282
  AUC of counter component net of opponent strength: 0.5923
  paired bootstrap (app minus the same score with a neutral counter):
     +0.0392  [+0.0028, +0.0752]

===== extra: cutoff 2024-01-01 (test picks 2290) =====
  AUC app          0.5235
  AUC app_recent   0.5335
  AUC form_only    0.4862
  AUC counter_only 0.5449
  AUC role_only    0.5000
  -- AUC of the app score, by test year and by counter availability --
     2024: 470 picks, AUC 0.4659
     2025: 750 picks, AUC 0.5345
     2026: 1070 picks, AUC 0.5442
     counter record exists: 1523 picks, AUC 0.5141
     no counter record: 767 picks, AUC 0.5002

===== controls: cutoff 2024-01-01, test picks 2290 =====
  AUC app          0.5235
  AUC no_counter   0.4862
  AUC counter_only 0.5449
  AUC opp_weak     0.5809
  within-opponent AUC of the counter component (opponents with >=100 test picks):
     C9                     1145 picks  counter AUC 0.4793  app AUC 0.4752
     FLY                     220 picks  counter AUC 0.5055  app AUC 0.4899
     TL                      170 picks  counter AUC 0.4465  app AUC 0.4506
     LYON                    150 picks  counter AUC 0.5000  app AUC 0.5312
     SR                      105 picks  counter AUC 0.5000  app AUC 0.5288
  AUC of counter component net of opponent strength: 0.5697
  paired bootstrap (app minus the same score with a neutral counter):
     +0.0373  [+0.0034, +0.0691]

===== extra: cutoff 2026-01-01 (test picks 1070) =====
  AUC app          0.5457
  AUC app_recent   0.5234
  AUC form_only    0.5127
  AUC counter_only 0.5503
  AUC role_only    0.5000
  -- AUC of the app score, by test year and by counter availability --
     2026: 1070 picks, AUC 0.5457
     counter record exists: 779 picks, AUC 0.5440
     no counter record: 291 picks, AUC 0.5366

===== controls: cutoff 2026-01-01, test picks 1070 =====
  AUC app          0.5457
  AUC no_counter   0.5127
  AUC counter_only 0.5503
  AUC opp_weak     0.5939
  within-opponent AUC of the counter component (opponents with >=100 test picks):
     C9                      535 picks  counter AUC 0.5336  app AUC 0.5166
     LYON                    110 picks  counter AUC 0.4549  app AUC 0.5092
  AUC of counter component net of opponent strength: 0.6015
  paired bootstrap (app minus the same score with a neutral counter):
     +0.0330  [-0.0142, +0.0795]
```
