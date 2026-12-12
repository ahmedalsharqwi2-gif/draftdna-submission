# JetBrains usage - what we actually did (AI_SHOWCASE)

This file records the genuine JetBrains usage on DraftDNA for the Cloud9 x JetBrains hackathon. Two real sessions are documented: a PyCharm session on the project owner's laptop on Dec 2-3, 2026 (Cairo), and a Junie CLI session on Dec 7, 2026. Nothing here is simulated.

## Setup (real)

- PyCharm Professional 2026.3.0.2 on Windows, licensed through the hackathon promo codes: All Products Pack and JetBrains AI Ultimate, both redeemed on the owner's JetBrains account and valid to Feb 1, 2027. License IDs are kept private (not published).
- The project was opened from the distributed source zip, with a fresh virtualenv interpreter (Python 3.14.4) created by PyCharm, then `pip install -r requirements.txt` in PyCharm's terminal.

## What was done in PyCharm

1. **Full test suite**: `python -m pytest` at the project root in PyCharm's built-in terminal - **183 passed, 1 warning in 120.23s** ([screenshot 1](../audit_evidence/jetbrains-1-tests-green.jpg)). This is a historical record of that session on that commit; the suite has grown since, and the canonical count for the submitted commit is stated at the end of this file.
2. **Breakpoint debugging**: a line breakpoint at `analytics/draft/engine.py:87` inside `unavailable_reason`, then Debug on `tests/test_check_pick.py::test_fearless_blocks_used_champion_with_reason_and_alternatives`. Execution stopped at the breakpoint; the frame stack (`check_pick` -> `unavailable_reason`) and variables (`self` = DraftEngine, `champion_id = 'C01'`) were inspected ([screenshot 2](../audit_evidence/jetbrains-2-breakpoint.jpg)).
3. **Code Inspection**: Code > Inspect Code > Whole project (Project Default profile) - 401 items ([screenshot 3](../audit_evidence/jetbrains-3-code-inspection.jpg)). Honest read of the 3 "errors":
   - 2 JSON parser errors in `data/demo/bad_fixtures/drafts.json`: **by design** - that folder holds deliberately malformed negative fixtures, and tests (`test_bad_fixtures_caught_and_originals_preserved`, `test_bad_fixtures_are_reported_not_repaired`) assert the ingest pipeline catches them. Not fixed, on purpose.
   - 1 Python "error" (`No module named 'build_engine_bundle'` in `tests/test_web_engine_bundle.py`): an IDE-only false positive - the test inserts `apps/web/scripts` into `sys.path` at runtime, which static analysis does not follow; pytest passes 183/183. Documented with a `# noinspection PyUnresolvedReferences` comment. The remaining items (warnings, proofreading typos) are logged but not yet triaged.

## What the session caught (the useful part)

Running the suite on Windows for the first time exposed a real cross-platform defect Linux development had missed: `tests/test_web_engine_bundle.py` and `apps/web/scripts/build_engine_bundle.py` compared zip entry names against `str(pathlib.Path)` values, which are backslash-separated on Windows - a false test failure on Windows, and the script would have written a browser-breaking backslash-named `analytics.zip` if run there. Both were fixed during the session (`rel.as_posix()`, commits b0f71df / fe4980c / 59bb773 / cf83ac7) and the suite re-ran green. This is the honest value story: the PyCharm/Windows run found and fixed a portability bug; nothing more is claimed.

## Evidence handling

- The three screenshots are the public evidence: [terminal test run](../audit_evidence/jetbrains-1-tests-green.jpg), [debugger stopped at the breakpoint](../audit_evidence/jetbrains-2-breakpoint.jpg), [inspection results](../audit_evidence/jetbrains-3-code-inspection.jpg).
- The session's `.idea` folder was zipped and reviewed: no credentials or secrets; one Windows username appears in a local path inside `workspace.xml`. It is archived privately as verification backup and is **not** committed to the repository (PyCharm's default `.gitignore` already excludes `workspace.xml`). It can be shared privately with judges on the owner's approval.

## Junie (JetBrains AI) - used, for real (Dec 7, 2026)

- Tool: Junie CLI 26.11.4 (JetBrains' coding agent), model `junie-lite` (Junie Lite, JetBrains' free tier; no paid plan, no card), authenticated with the owner's JetBrains account through the official OAuth flow.
- Exactly what Junie was asked (full prompt in `audit_evidence/junie/task-prompt.txt`): read `analytics/validation.py`, `analytics/schemas.py` and `tests/conftest.py`, then write a pytest suite for `analytics/validation.py` as a new file `tests/test_validation_junie.py` covering every public function - typical cases, edge cases (empty input, missing fields, malformed rows, boundary values) and error handling - without modifying any existing file, and make the full suite pass.
- Exactly what Junie produced: `tests/test_validation_junie.py` (351 lines, 18 test functions, 36 cases). No other file was created or modified (verified with git status). Session id `junie://sessions/session-261207-023829-uaat`.
- Result: the full suite went from 183 to 219 tests, all passing.
- Human review before merging: (1) full suite green; (2) the new tests were read by hand - real assertions (determinism, sha256 of the empty dataset, parametrized rejection cases), not trivial passes; (3) mutation check: deliberately breaking `analytics/validation.py`'s `fingerprint()` made 12 of the 36 new tests fail; the break was reverted and everything passed again.
- Honesty note: the first attempts hit Junie Lite's free-tier capacity ceiling ("model provider is not available right now: overloaded") and were retried; the successful run started 02:38 EET. Junie Lite is a free tier JetBrains lists as available until December 31, 2026.
- Verifiable evidence (committed in this repo): `audit_evidence/junie/` - the verbatim task prompt, the session output log, Junie's internal log and a README summarizing the run.

### Second Junie session (same day): a real feature, not just tests

- Task (verbatim in `audit_evidence/junie2/task-prompt.txt`): implement team-level per-match statistics (`TeamMatchStats`) end to end - schema, Dataset/provider plumbing, Oracle's Elixir importer mapping, metrics and macro fallbacks used only when timeline events are absent, the fingerprint `gold_diff_10` fallback with honest component naming and a `gold_diff_at_10` caveat, tests, and provenance docs. Session id `junie://sessions/session-261207-030558-9md8`.
- Exactly what Junie produced: 11 changed files plus new tests (`tests/test_teamstats_fallback.py`, a 2-row OE fixture) and the regenerated `data/real/c9_2026/teamstats.json` (214 rows). Suite 219 -> 225, all passing.
- Human review before merging: the full diff was read (per-game fallbacks, event data takes precedence, every fallback evidence id labelled `team_stats:*`, no invented values); 3 random `teamstats` rows were independently re-derived from the raw Oracle's Elixir CSV (9/9 values matched); a mutation check (inverting the `first_blood` fallback) made the new tests fail; reverted, all pass. The review also found one gap Junie left: the dataset fingerprint did not hash the new entity. That one-line fix (`analytics/validation.py`) was made by the reviewer, not by Junie, and is disclosed in `audit_evidence/junie2/README.md`.
- Effect: on the real Oracle's Elixir slice, the four previously empty fingerprint axes now compute from real team-level aggregates.

### Counterfactual draft tests (Dec 10, 2026)

`tests/test_counterfactual.py` holds four tests that check the counterfactual draft scorer against hand-built cases: the same champion pool with a different opponent produces a different ranking, the recorded per-team order is respected, the fearless lock removes used champions, and an opponent with no recorded games falls back to the opponent-blind list instead of inventing evidence.

They were developed on branch `junie/counterfactual-tests` (commit `a6b9c56`) and merged into `main` as merge commit `7e24b9e` with a Junie co-author trailer. The full suite on `main` after the merge was 260 passed, 0 skipped on a machine that holds the licensed GRID slice, and 258 passed and 2 skipped on a clean clone, which does not carry that slice. Canonical count for the current head, re-run on 2026-12-11 on the tree at commit 05baf7f: 273 collected, 272 passed and 1 skipped with the slice present, 270 passed and 3 skipped on a clean clone (the third skip needs the Oracle's Elixir slice, which was removed from the repository on 2026-12-11).

### Third Junie session (Dec 11, 2026): the opponent-prep module

- Tool: Junie CLI 26.11.4 (4231.3), authenticated with the owner's JetBrains account; Junie's own log for the run is `~/.junie/logs/log-2026-12-11_000145-pid-1925.log`, and the session's console output is committed at `audit_evidence/junie3/session-output.log`.
- Task (verbatim in `audit_evidence/junie3/task-prompt.txt`): implement one new module, `analytics/draft/opponent_prep.py`, that turns the opponent's recorded draft behaviour into the headline recommendation signal, plus `tests/test_opponent_prep.py` - an `OpponentProfile` built only from games with a recorded winner, a `PrepSignal` scored on three documented components (50 exploit / 30 contest / 20 comfort) summing to 100, a role filter, deterministic ordering, evidence references per signal, and `opponent_state()`. The prompt's hard rules: never invent a number, every rate travels with its denominator, no randomness, no network, no new dependencies, and do not modify any other file.
- Exactly what Junie produced: `analytics/draft/opponent_prep.py` (173 lines) and `tests/test_opponent_prep.py` (163 lines, 6 tests). No other source file was touched (commit `4fea9dd`). Its own targeted run was 6 passed in 0.20s.
- Honesty note: Junie's full-suite run ended **265 passed, 1 failed**, and it reported the failure instead of working around it. The failing test was `test_engine_zip_matches_sources`: the browser engine bundle `analytics.zip` did not yet contain the new module. That was the correct failure - the bundle really was stale - and rebuilding it was the reviewer's job, not Junie's. After the rebuild the suite was green.
- Human review before merging: the module was read line by line against the prompt (neutral values where the opponent has no record rather than a default 0.5, every note carrying counts and denominator, availability filtered through `engine.available`); the six tests were read for real assertions rather than trivial passes; and the claim the module supports was tested rather than assumed, in `scripts/backtest_advice.py` at three cutoffs. That backtest is where the honest limit comes from: the prep index alone scored above the shipped champion score, but **opponent strength alone scored higher than both**, so the prep index does not beat the opponent's own record - it explains what that record says to prepare for. `docs/BACKTEST.md` states that, including the two cutoffs where `prep_full` minus opponent strength is slightly negative. The measured figures themselves are not republished: they were taken on the licensed slice.
- Effect on the product: the prep board is the Draft Lab's headline (`GET /draft/sessions/{id}/prep`, panel "Opponent prep - the headline"), with the champion score shown as the visible tie-break. `tests/test_opponent_prep_api.py` covers the API route; 12 tests in total across the two prep test files.

## Air in PyCharm 2026.3 - the bundled plugin, attempted, not obtained

Air is not a separate application. In PyCharm 2026.3 it ships as a bundled plugin, listed by the IDE's own startup log as `Air (com.intellij.air, 263.7307.206-linux-x86_64)`; there is no separate Air download, installer or account. You enable it in the IDE and open its Agent Sessions window from the toolbar ("New Session").

On Dec 11, 2026 the owner's agent attempted a real Air session on a free PyCharm 2026.3 install (build 263.7307.206, unpacked from download.jetbrains.com, free mode, no subscription, no trial). It did not produce a session, for two independent reasons, both recorded in `audit_evidence/air/README.md`:

1. **Memory.** Opening the Agent Sessions window spawns Air's CEF subprocesses next to the IDE JVM; on a 1,993 MB machine with no swap the kernel OOM-killer terminated the IDE (`Out of memory: Killed process ... (java) total-vm:6276908kB, anon-rss:1481152kB`). Reproduced three times, including with the IDE heap lowered to 512 MB. There is no Java `OutOfMemoryError` and no `hs_err` file: the machine ran out of RAM, not the JVM of heap.
2. **Account entitlement.** Air's built-in agent needs a JetBrains Account sign-in with an AI entitlement. The log records `No JetBrains Account sign-in. Cannot load the AI terms document: aiEua`, and Air's own telemetry settles the login state as `JBA_AUTH_REQUIRED`. Under this project's rules (free only, no trial, no paid plan) that path was closed by the project's constraints, not by the tool. Air's free route around it - hosting a third-party ACP agent, and its registry does list Junie - also runs through the Agent Sessions window, so it hit the same memory wall.

**No Air session is claimed.** The JetBrains evidence in this file is the PyCharm and Junie CLI sessions that actually ran.

## Not claimed

- Junie was used for exactly the documented tasks above (the validation test suite, the TeamMatchStats feature, the counterfactual tests and the opponent-prep module), each behind a human review gate. It did not design the product, and nothing else in the repo is attributed to it.
- No Air agent session is claimed; the attempt and its two blockers are documented in `audit_evidence/air/`.
- No endorsement by JetBrains is implied; the IDE licenses are hackathon promo licenses and Junie Lite is JetBrains' free tier.
