# A future-leakage defect we found and fixed (2026-12-12)

This is a record of a real defect in the shipped recommendation, how it was found, what it did to the
output, and the test that now prevents it. It is written down because a reviewer should be able to
check the claim rather than take a promise of cleanliness.

## What was wrong

`analytics/service.py` built every draft recommendation from the whole imported dataset. The scoring
functions (`analytics/draft/recommender.py`: `champion_histories`, `opponent_records`) and the prep
board (`analytics/draft/opponent_prep.py`) read every match in the dataset with no date filter, and
`recommend_for_session` had no notion of "as of" at all.

So the Draft Lab, which presents itself as pre-match preparation, was scoring a series with results
from that series and from every game played after it. That is look-ahead leakage: the score could not
have been produced by anyone standing at the draft.

## How it was found

By asking the question the app's own copy implies: change only the future, and see whether the past
answer moves. On the committed SYNTHETIC demo set, series `S013` (first game dated 2026-10-13):

- the dataset holds 59 matches, 27 of them dated at or after 2026-10-13;
- flipping the winner of those 27 future matches and nothing else changed **the entire top ten**;
- **all ten** champions' scores changed.

Measured before the fix:

```
before: C17, C59, C117, C31, C75, C16, C52, C86, C116, C66
after : C53, C110, C35, C74, C97, C80, C92, C28, C21, C115
```

## The fix

- `analytics/service.py` gained `series_first_game_date`, `dataset_as_of`, `resolve_as_of` and
  `history_window_note`. `dataset_as_of` returns the dataset as it stood strictly before a date:
  matches, drafts, stats, team stats, objectives, golds, positions and visions all filtered to those
  earlier matches, so every downstream function inherits the window instead of having to remember it.
- `recommend_for_session`, `check_pick` and `prep_for_session` take `as_of`, defaulting to `"auto"`,
  which resolves to the series' own first game date. `as_of=None` is the only way back to the
  whole-import view, and the returned caveats then say it is not a pre-match view.
- Every returned recommendation and the prep payload carry one sentence naming the window, for example
  "History window: scored from the 32 recorded games dated before 2026-10-13, the date of this series'
  first game. Games from this series onward are excluded." The Draft Lab shows that sentence once,
  above the list.
- A series with no earlier games says so instead of borrowing later ones: "no game in this import is
  dated before 2026-09-01 (this series' first game), so every score here is a prior with no recorded
  game behind it." Four of the 24 demo series are in that position and they are shown as they are.
- `apps/web/public/data/draft-precomputed.json` was regenerated from the fixed engine, so the static
  fallback and the in-browser engine agree.

## The test that prevents it

`tests/test_no_future_leakage.py`, run by the ordinary `tests` CI job on the synthetic fixture, with no
Oracle's Elixir data:

- flipping every match dated at or after a series' first game leaves that series' recommendations
  identical, order and scores;
- flipping the earlier matches does change them, so the first assertion has power rather than being
  trivially true of a function that ignores history;
- the window sentence is present and names the cutoff;
- a series with no earlier games reports that, and does not reach forward;
- the whole-import view is still reachable but labelled as not a pre-match view;
- the prep board and the ban list use the same window as the pick list.

## The briefing and the counterfactual panel (same day)

Both read the full dataset at first, so both were fixed the same way rather than left as an exception:

- `analytics/briefing/generator.py`: `build_briefing(..., as_of=None)` cuts the records to games dated
  strictly before the date, and the scouting and draft claims carry the same "History window" sentence.
  With no date the briefing is about the whole imported dataset and says so; that is a legitimate view
  for a team-level briefing, and it is labelled instead of being presented as pre-match.
- `analytics/draft/counterfactual.py`: `counterfactuals(..., as_of=None)` does the same for the what-if
  panel, and the briefing's own counterfactual call passes its window through.
- `apps/api/main.py`: `GET /teams/{id}/briefing?as_of=YYYY-MM-DD` exposes the cut.
- The window helpers now live in `analytics/window.py` so the service, the briefing and the
  counterfactual path cannot drift apart; `analytics/service.py` imports them from there.

`tests/test_no_future_leakage.py` covers all of it: the briefing and the counterfactuals are unchanged
when only future results change, and the briefing with no date reports the whole-import window.

What is still not windowed: the aggregate panels that describe the imported dataset as a whole (the
dataset-level dashboard counts, the evidence browser). Those describe what was imported rather than a
decision at a point in time, and they carry the dataset label on screen.
