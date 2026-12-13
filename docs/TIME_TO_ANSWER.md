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

## The ten questions

| # | Question a coach asks before a series | Product route | Printed with denominator and evidence link | Raw export: files joined / rows scanned |
|---|---|---|---|---|
| 1 | What is this team's win rate, over how many games? | Dashboard -> Team win rates | yes ("58% - 26 games" on the bar) | matches (59 rows), 1 filter |
| 2 | What does the opponent pick in game 1 of a series? | **not offered in the public build** | - | drafts + matches (1,003 rows), join on match_id, filter game_number = 1 |
| 3 | How does the opponent answer a specific ban? | **not offered in the public build** | - | drafts + series (968 rows), series-level logic |
| 4 | How does the opponent do on blue side vs red side? | Team Radar -> macro tendencies (preferred side, with the wins and games behind each side) | yes ("blue 40% on 3 of 11 games, red ...") | matches (59 rows), 2 filters |
| 5 | How long are this opponent's games, and over how many? | **not offered** | - | matches (59 rows), mean of duration_s |
| 6 | What does the opponent pick in game 3 when the series is 2-0? | **not offered** | - | drafts + matches + series (1,027 rows), join, then compute the series score per game first |
| 7 | Who takes the first objective, and how often? | Team Radar -> tactical fingerprint, macro tendencies | yes (counts and games per row) | objectives + matches (411 rows), first-per-match logic |
| 8 | Which player has the best vision per game, over how many games? | Team Radar -> player and role fit; Evidence -> player stat lines | yes (games per player) | stats + players (620 rows), mean per player |
| 9 | What is the gold difference at a point in the game? | Evidence -> gold difference | yes (per match, snapshot by snapshot) | golds + matches (531 rows), pair both teams per match |
| 10 | What is this player's champion pool, with games per champion? | Team Radar -> player and role fit | yes (games per champion) | stats + players + champions (740 rows), join on both ids |

## What the measurement says

- **Six of the ten questions are answered in the product**, each with the sample behind the number and
  a route to the matches; four are not answered at all.
- The four that are not answered are the opponent-tendency questions (game-1 picks, ban response,
  series-score-aware game-3 picks, game length). Those used to come from a panel that read the
  Oracle's Elixir slice; that panel is now gated to a local real-data build, so the public demo does
  not answer them. **This is a product gap, and the submission text does not claim otherwise.**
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
python3 -m pytest -q                        # 285 collected, 282 pass, 3 skip on a clean clone
```

The row counts in the table are the lengths of those JSON files; the product routes are the panel
titles in `apps/web/src/pages/`.
