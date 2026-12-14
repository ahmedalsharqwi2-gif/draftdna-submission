# Ten coach questions: what the product answers, and what the raw export costs

This is a measurement of work, not a stopwatch claim. It exists because the submission used to
advertise a win forecast that its own held-out measurement did not support. The forecast panel is
gone (2026-12-13); this document replaces the claim with something a reader can check.

## Method

**One dataset.** The shipped SYNTHETIC demo set (`data/demo/`, produced by `scripts/generate_demo.py`,
fictional teams, players and champions named "Champion NN"): 6 teams, 30 players, 120 champions,
24 series, 59 matches, 944 draft actions, 352 objective events, 472 gold snapshots, 590 player-game
stat lines. It is the same set the public demo serves.

**Two arms, same data.**

- *Product arm*: the deployed demo, https://ahmedalsharqwi2-gif.github.io/draftdna-submission/,
  starting from the Dashboard.
- *Raw-export arm*: the same set as flat files - `matches`, `drafts`, `stats`, `objectives`, `golds`,
  `series`, `players`, `champions` - which is the shape a coach has after exporting from a stats site
  into a spreadsheet.

**What is measured.**

1. Which panel answers the question in the product, and whether the number arrives with its
   denominator and a link to the matches behind it.
2. For the raw export: which files must be joined and how many rows must be scanned. These are
   counted from the data itself, not estimated.

**What is not measured.** Human wall-clock time. No coach was timed, and no spreadsheet session was
timed; a coach's time depends on their skill and on their spreadsheet, and inventing a number for it
would repeat the mistake this document exists to fix. The claim below is the narrower, checkable one:
how much work each route requires, and whether the number comes with its sample.

**Wall clock, measured separately.** `docs/MEASURED_RUN.md` times both routes on these ten questions
and states who ran them: an agent, not a coach. The product answered all ten in 1.39 s of interaction
across five clicks; the raw route ran in 5.7 ms of machine time but needed 112 lines of query code,
24 file loads and 5,488 rows read. On machine time the raw route wins, and that document says so.

## The ten questions

| # | Question a coach asks before a series | Product route | Printed with denominator and evidence link | Raw export: files joined / rows scanned |
|---|---|---|---|---|
| 1 | What is this team's win rate, over how many games? | Dashboard -> Team win rates | yes ("58% - 26 games" on the bar) | matches (59 rows), 1 filter |
| 2 | What does the opponent pick in game 1 of a series? | Team Radar -> opponent draft tendencies -> "Opens with" | yes ("2 / 21", each row linking its matches) | drafts + matches (1,003 rows), join on match_id, filter game_number = 1 |
| 3 | How does the opponent answer a specific ban? | Team Radar -> opponent draft tendencies -> "Answer to an opposing ban" | yes (pairs that repeat, with the turns examined) | drafts + series (968 rows), series-level logic |
| 4 | How does the opponent do on blue side vs red side? | Team Radar -> macro tendencies (preferred side, with the wins and games behind each side) | yes ("blue 40% on 3 of 11 games, red ...") | matches (59 rows), 2 filters |
| 5 | How long are this opponent's games, and over how many? | Team Radar -> opponent draft tendencies -> "Game length" | yes (mean, median, range, games) | matches (59 rows), mean of duration_s |
| 6 | What does the opponent pick in game 3 when the series is 2-0? | Team Radar -> opponent draft tendencies -> "Game 3 after a 2-0 series lead" | yes (names the series; empty when no such series exists) | drafts + matches + series (1,027 rows), join, then compute the series score per game first |
| 7 | Who takes the first objective, and how often? | Team Radar -> tactical fingerprint, macro tendencies | yes (counts and games per row) | objectives + matches (411 rows), first-per-match logic |
| 8 | Which player has the best vision per game, over how many games? | Team Radar -> player and role fit; Evidence -> player stat lines | yes (games per player) | stats + players (620 rows), mean per player |
| 9 | What is the gold difference at a point in the game? | Evidence -> gold difference | yes (per match, snapshot by snapshot) | golds + matches (531 rows), pair both teams per match |
| 10 | What is this player's champion pool, with games per champion? | Team Radar -> player and role fit | yes (games per champion) | stats + players + champions (740 rows), join on both ids |

## What the measurement says

- **All ten questions are now answered in the product**, each with the sample behind the number and a
  route to the matches. The four opponent-tendency questions (game-1 picks, ban response,
  series-score-aware game-3 picks, game length) were the gap in the 2026-12-13 measurement; the
  opponent draft tendency panel (`analytics/drafttendency`, Team Radar) closes it on 2026-12-13.
- **What that panel shows on this dataset is thin, and it says so.** The synthetic generator picks
  close to uniformly, so for five of the six teams no opening pick repeats more than twice and no
  answer to an opposing ban repeats at all. The measured values, per team, computed from the shipped
  files:

| Team | Games with draft actions | Most frequent opening pick | Most frequent ban | Repeated ban answers | Series entered 2-0 | Mean game length |
|---|---|---|---|---|---|---|
| Aurora Vale | 21 | Champion 95, 2/21 | Champion 61, 5/21 | 0 of 11 turns | 1 | 33.7 min |
| Ironfen | 28 | Champion 06, 2/28 | Champion 69, 3/28 | 0 of 12 turns | 1 | 32.0 min |
| Skyhollow | 14 | Champion 46, 2/14 | Champion 55, 2/14 | 0 of 7 turns | 0 | 31.8 min |
| Redmarsh | 17 | Champion 46, 2/17 | Champion 24, 3/17 | 0 of 10 turns | 0 | 32.4 min |
| Tidebreak | 26 | Champion 01, 9/26 | Champion 46, 3/26 | 0 of 14 turns | 0 | 32.1 min |
| Quillstone | 12 | Champion 06, 2/12 | Champion 97, 2/12 | 0 of 5 turns | 0 | 33.9 min |

  Only Tidebreak's opening pick is a repeated habit (9 of 26 games). The panel prints the counts and
  says in place that a list with a maximum of two repeats is frequency in this dataset, not a habit;
  it does not dress that up as scouting. The same code runs on any dataset the engine loads, but the
  numbers above are the only ones measured, and they come from the synthetic set.
- **Consistency check, done for this document**: the Dashboard's team win rates were recomputed
  independently from `matches.json` and match exactly - Tidebreak 15/26 = 58%, Ironfen 16/28 = 57%,
  Aurora Vale 6/21 = 29%.
- The raw-export column is the honest counterweight to the product column: every one of the ten
  questions is answerable from the files, but four of them need two or three files joined and the
  series score derived first, and none of them arrives with its denominator unless the reader builds
  it.

## What this does not claim

- No coach time-saving figure. None was measured; the earlier text said so and it still does.
- No accuracy or predictive claim of any kind: nothing here predicts a match outcome.
- One dataset, one operator, one machine. The product routes were exercised on the deployed build on
  2026-12-13; the row counts come from the shipped data files.

## Reproducing it

```
python3 scripts/generate_demo.py            # writes data/demo/*.json
python3 -m pytest -q                        # green on a clean clone; 1 skip needs the Oracle's Elixir slice
```

The row counts in the table are the lengths of those JSON files; the product routes are the panel
titles in `apps/web/src/pages/`.
