# Draft engine (brief sections 15-18)

Three pieces, all working on the canonical schemas and the `Dataset` provider
contract. The synthetic demo set is fictional. A labelled real Oracle's Elixir Cloud9 slice is not bundled any more: it was removed from the repository on 2026-12-11 (see DATA_LICENSES.md) and can be rebuilt locally from your own download.

- `engine.py` — `DraftEngine`: Fearless constraint engine. Tracks a series
  draft game by game and rejects illegal actions with stable codes:
  `UNKNOWN_CHAMPION`, `ALREADY_BANNED`, `ALREADY_PICKED`, `PICKED_BANNED`,
  `FEARLESS_LOCKED`, `WRONG_TEAM`, `DRAFT_COMPLETE`. Fearless rule: a
  champion picked in any earlier game of the series is locked out of later
  games; bans do not carry. `DraftEngine.from_drafts(...)` rebuilds state
  from recorded `DraftEvent`s and raises on illegal records.
- `recommender.py` — `recommend(...)`: scores only currently-pickable
  champions on a 0-100 heuristic scale (role fit 30 + recorded results 50 +
  tag synergy 20). Scores are heuristics, never probabilities: every
  `DraftRecommendation` has `is_heuristic_not_probability=True`, caveats
  (including small-sample and SYNTHETIC-data caveats), and
  `EvidenceReference` links to the recorded games behind the signal.
- `counterfactual.py` — `counterfactuals(...)`: for banned/picked/
  Fearless-locked champions, the hypothetical score if available, the gap
  to the best available pick, and the nearest available substitute (role
  match, tag overlap, heuristic score). Flagged hypothetical in caveats.

Tests: `python3 -m pytest -q analytics/draft/tests`
