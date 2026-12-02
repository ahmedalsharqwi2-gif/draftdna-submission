# Player / roster fit

Descriptive per-player role, champion-pool and tag-affinity profile, plus a heuristic
player-for-champion fit index. Uses only the dataset's players, stats, champions and matches
(SYNTHETIC by default; no data added). Values are tagged OBSERVED (counts and rates) or HEURISTIC
(formula index). No win probability. Evidence ids are `roster_fit:<player>:<match>:<champion>`.
API: `GET /teams/{id}/roster-fit` and `GET /teams/{id}/roster-fit/champions/{champion_id}`.
