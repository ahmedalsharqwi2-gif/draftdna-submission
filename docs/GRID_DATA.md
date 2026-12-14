# GRID hackathon data (local-only)

The official Cloud9 x GRID starter data (github.com/cloud9esports/stl-hackathon-2026-grid-starter)
is proprietary and licensed ONLY for building this hackathon project during the
hackathon period. Summary of the binding terms (read its LICENSE.md; it wins over this note):

- Never commit the data or any extract/cache/database derived from it - committing
  IS redistribution, even in a private repo. The pre-commit guard
  (scripts/check_no_grid_data.sh, installed into .git/hooks) blocks known shapes.
- Never upload or publish the data or derived datasets anywhere outside this machine:
  the public GitHub repo and the GitHub Pages demo carry no GRID data or weights, and no Oracle's Elixir
  data or weights either; the demo serves the synthetic set only and the public model is fitted on it.
- Judges and organizers may be shown derived outputs (screens, stats, charts), and
  small excerpts may be included in the submission to demonstrate the project.
- No commercial use. Models trained on GRID data must not be used after the hackathon
  or outside the project (our public winprob model is fitted on the synthetic demo set only).

Layout:
- The data repo is cloned OUTSIDE this repo (default ../stl-hackathon-2026-grid-starter,
  override with STL_DATA_DIR).
- Derived entity JSONs from scripts/import_grid.py go to data/local/grid_lol/ (git-ignored).
- Load them with the existing JsonDirProvider; engine, tests and UI are unchanged.
- Every import writes `_provenance.json` next to the JSONs: tool, repository commit, source directory,
  UTC timestamp and row counts. It is the only link between a local artifact and the code that made it,
  and it stays local with the data (removal and expiry plan: DATA_LICENSES.md).

## Known limitations of the GRID slice (read before quoting any number)

- **Series format unknown.** GRID publishes no best-of metadata. `series.best_of`
  in the converted slice is GAMES PLAYED (a 2-0 Bo3 shows 2). Never state a
  series format from this value.
- **Fearless unknown.** `series.fearless` is `null` for every GRID series. No
  repeated picks across games does not prove Fearless rules (and cannot in a
  Bo1). Fearless-era analysis keys off match year instead (2025+), which is an
  era proxy, not a per-series ruling.
- **Player roles unknown.** GRID meta provides no role/position field, so every
  converted player and stat row carries role "unknown". No role-fit or
  per-position claim may be made from GRID data.
- **Patch objective availability is approximated.** Atakhan is gated to major
  patch >= 15 (season 2025 introduced it); per-patch release dates are not in
  GRID. Other objectives are listed for all patches.
- **Roster attribution is per series.** A transferred player is attributed to
  the team they played for in that series (rosters.csv), never a global latest
  team. Mid-series substitutions resolve to the last roster row of that series.
- **Invalid games excluded.** Only games with session_valid=True and
  finished=True in GRID's own meta/games.csv are converted (AGENTS.md data
  contract). Objective events are deduplicated on (game, timestamp, actor,
  objective) because feed reconnects replay events.
- Run `python3 scripts/reconcile_grid.py --dir data/local/grid_lol_full` for the
  local reconciliation report (referential integrity, duplicates, draft-action
  counts, remake durations).

## Evidence from a real run

The committed tests for this converter run on fabricated mini GRID envelopes (`tests/test_import_grid.py`), not on
the Oracle's Elixir data: committing anything derived from the GRID slice is redistribution, so a real-data fixture cannot
live in this repository. What follows was measured by running the converter on the starter repository itself.

**Run of 2026-12-12** - `scripts/import_grid.py` at commit `1991c53`, working tree clean according to the run's own
`_provenance.json`, on a fresh clone of the public starter.

The run's counts are deliberately not printed here. The licence forbids publishing the data or any derived
dataset, and a table of series, match, draft-action, objective-event, team, player and tournament counts
derived from that run is a derived dataset. The figures live in a separate evidence sheet that goes to
judges and organizers only, outside this repository, together with the run's `_provenance.json`. What this
document keeps is the method: which script ran, at which commit, on what input, and what the reconciliation
step checks.

The reconciliation invariants themselves are method, not data: referential integrity across teams, players
and champions; no duplicate draft or objective rows; no duplicate draft order within a match; draft-action
counts that are not the full sequence flagged as paused or remade drafts; matches with no duration flagged as
remakes. A run that violates any of them fails.

The first run of the slice failed that check: objective rows could share `(match_id, whole second, team, objective)`
because GRID timestamps carry milliseconds while the rows kept only whole seconds, so two distinct events inside one
second looked like a feed-rollback replay. Rows now carry `t_ms` beside `t_s` and the duplicate check keys on it
(commit `1991c53`); a genuine replay is still deduped on its source identity.

Every run writes `_provenance.json` beside its output - tool, repository commit, whether the working tree was dirty,
source directory, UTC timestamp, series converted and row counts - so a real run is tied to the code that produced
it, and a stamp that names a commit cannot hide uncommitted changes.
