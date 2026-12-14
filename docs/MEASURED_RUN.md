# Measured run: the same ten questions, both routes, timed

`docs/TIME_TO_ANSWER.md` counts the work each route needs. This document measures the wall clock
for the same ten questions on the same data, and states plainly who did the measuring.

**The operator was an agent, not a coach.** The person who ran both arms is the build agent that
wrote the product. No human was timed. That matters in both directions: the agent knew the schema,
so the raw-arm queries were easier for it than for a coach meeting the files cold, and it drove the
UI with scripted clicks, which is faster and more even than a person hunting for a panel. Treat
these numbers as a floor on what a coach would spend, not as a coach's time.

## Protocol

- **Data.** The shipped synthetic demo set (`data/demo/`), the same set the public demo serves.
- **Build.** A local static build of commit `62ffb7c`, served over HTTP on the same machine. That
  commit is the first build that carries the opponent draft tendency panel (added in `591eaf1`, its
  parent), so all ten questions, including 2, 3, 5 and 6, were timed on a build that has the panel.
  The *deployed* site lagged one build behind at that moment (the panel reached it in `d4ec5d5`), so
  none of the timings below is a timing of the deployed site: they are timings of this local build.
- **Machine.** Linux container, Chromium 1440x900, no network throttling, local server.
- **Product arm.** Cold page load, then the app's own navigation (the nav links a coach clicks).
  Three repetitions per question; the timer starts at the click, or at navigation for question 1,
  and stops when the answer block is scrolled into view. Clicks and scrolls are counted.
- **Raw arm.** One Python function per question reading only `data/demo/*.json`, the shape a coach
  has after exporting from a stats site. Three repetitions; `perf_counter` wraps the whole query,
  including file loading. Lines counted are the query body, excluding the `def` line and docstring.
- **Stop condition, both arms.** The number and its denominator (games or rows behind it) are on
  screen or returned.

## Results

| # | Question | Product: median ms | Clicks | Raw: lines of code | Raw: files / rows scanned | Raw: median ms |
|---|---|---|---|---|---|---|
| 1 | Win rate, over how many games | 207 | 0 | 7 | 1 / 59 | 0.1 |
| 2 | Game-1 picks | 203 | 1 | 12 | 2 / 1,003 | 0.7 |
| 3 | Answer to an opposing ban | 49 | 0 | 17 | 2 / 1,003 | 0.8 |
| 4 | Blue side vs red side | 35 | 0 | 8 | 1 / 59 | 0.1 |
| 5 | Game length, over how many games | 49 | 0 | 6 | 1 / 59 | 0.1 |
| 6 | Game-3 picks after a 2-0 lead | 46 | 0 | 19 | 2 / 1,003 | 1.3 |
| 7 | First objective, how often | 34 | 0 | 12 | 2 / 411 | 0.4 |
| 8 | Vision per game, over how many games | 331 | 2 | 9 | 2 / 620 | 1.1 |
| 9 | Gold difference at a point in the game | 53 | 1 | 14 | 2 / 531 | 0.3 |
| 10 | Champion pool with games per champion | 381 | 1 | 8 | 3 / 740 | 1.1 |
| | **Total** | **1,388** | **5** | **112** | **24 loads / 5,488 rows** | **5.7** |

Cold start to the first answer (fresh browser context, no cache): 206 ms median on the local build,
205 ms median on the deployed site, three repetitions each.

## What the numbers say

- **The product answered all ten questions in 1.39 s of interaction** on the local build of `62ffb7c`
  (the build with the tendencies panel), five clicks and ten scrolls, after a 206 ms cold start.
- **The raw arm is not slower in machine time: 5.7 ms in total.** A machine reading JSON beats a
  browser rendering panels. Any claim that the product is "faster" in milliseconds is measuring the
  wrong thing, and this document does not make it.
- **The difference is in what has to exist before the number appears.** The raw arm needed 112 lines
  of query code, 24 file loads and 5,488 rows read. The product needed no query at all, and every
  answer arrived with its denominator and a link to the matches behind it. The raw queries carry
  denominators only because whoever writes them adds them by hand.
- **Authoring time was not measured in either arm.** For the raw arm that is the larger cost and it
  is the cost the product removes. Leaving it out makes this comparison conservative against the
  product, not in its favour.
- **Cross-checks, done for this document.** The raw functions were compared with the engine on
  three numbers: question 3 (all 59 matches and 944 draft actions) finds 59 turns where a team
  picked straight after an opposing ban and zero pairs that repeat, which is what the engine
  reports for every team; question 1 gives Aurora Vale 6 wins in 21 games (28.6%) against the
  Dashboard's 29% on 21 games; question 5 gives a mean of 2,022.7 s over 21 games, the same figure
  the engine prints. The two routes agree on the answers, which is the point of publishing both.

## What this does not claim

- No coach time saving. No human was timed, and none of these numbers is a human's time.
- No CPU or performance claim: on machine time the raw route wins.
- One dataset, one machine, one operator, one afternoon. A second operator would move these numbers.
- **CI is verified on the commit this document describes.** Commit `84a35ad2efc512fe8e571beed7c1efcce4f5820b`, run `49355612022`: all four jobs succeeded (tests, training, web, docker), and the tests job log ends `304 passed, 1 skipped, 1 warning`.
- **No CI coverage of the GRID hackathon slice, and none is claimed.** The suite that runs on a clean
  clone collects every test and one of them skips. Two of the skips are the GRID tests, because the
  GRID hackathon slice is git-ignored and never redistributed, so CI cannot and does not exercise GRID
  with its real data; the third needs the Oracle's Elixir slice, removed from the repository on
  2026-12-11. The GRID conversion and reconciliation were run locally on the owner's machine and are
  written up in `docs/GRID_DATA.md`; that is a local run, not something the test suite proves.
- **The product arm is not reproducible from this repository alone.** Those timings came from a
  Playwright script that drove the build and lives outside the repository (it needs a browser). The
  raw arm is reproducible: `docs/measure/raw_arm.py` prints its own table.

## Reproducing it

```
python3 scripts/generate_demo.py                      # writes data/demo/*.json
cd apps/web && npm ci && npm run build                # the build that was timed
python3 -m http.server 8123 -d apps/web/dist          # serve it (base path /draftdna-submission/)
python3 docs/measure/raw_arm.py                       # the raw arm, timed, prints the table
```

The product-arm timings were taken with Playwright driving the same build: cold load, nav click,
scroll to the answer block, three repetitions per question. The script lives outside the repository
because it needs a browser; the method above is the whole of it.
