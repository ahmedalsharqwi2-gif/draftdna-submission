# JetBrains usage - what we actually did (AI_SHOWCASE)

This file records the genuine JetBrains usage on DraftDNA for the Cloud9 x JetBrains hackathon. Everything below happened in a real PyCharm session on the project owner's laptop on Dec 2-3, 2026 (Cairo). Nothing here is simulated, and no JetBrains AI feature is claimed: Junie / JetBrains AI was not used in this session (deferred; see bottom).

## Setup (real)

- PyCharm Professional 2026.3.0.2 on Windows, licensed through the hackathon promo codes: All Products Pack (License ID J95E..., valid to Feb 1, 2027) and JetBrains AI Ultimate (License ID JD4D...), both redeemed on the owner's JetBrains account. Full license IDs are in the private audit package, not in the public repo.
- The project was opened from the distributed source zip, with a fresh virtualenv interpreter (Python 3.14.4) created by PyCharm, then `pip install -r requirements.txt` in PyCharm's terminal.

## What was done in PyCharm

1. **Full test suite**: `python -m pytest` at the project root in PyCharm's built-in terminal - **183 passed, 1 warning in 120.23s** (screenshot 1).
2. **Breakpoint debugging**: a line breakpoint at `analytics/draft/engine.py:87` inside `unavailable_reason`, then Debug on `tests/test_check_pick.py::test_fearless_blocks_used_champion_with_reason_and_alternatives`. Execution stopped at the breakpoint; the frame stack (`check_pick` -> `unavailable_reason`) and variables (`self` = DraftEngine, `champion_id = 'C01'`) were inspected (screenshot 2).
3. **Code Inspection**: Code > Inspect Code > Whole project (Project Default profile) - 401 items (screenshot 3). Honest read of the 3 "errors":
   - 2 JSON parser errors in `data/demo/bad_fixtures/drafts.json`: **by design** - that folder holds deliberately malformed negative fixtures, and tests (`test_bad_fixtures_caught_and_originals_preserved`, `test_bad_fixtures_are_reported_not_repaired`) assert the ingest pipeline catches them. Not fixed, on purpose.
   - 1 Python "error" (`No module named 'build_engine_bundle'` in `tests/test_web_engine_bundle.py`): an IDE-only false positive - the test inserts `apps/web/scripts` into `sys.path` at runtime, which static analysis does not follow; pytest passes 183/183. Documented with a `# noinspection PyUnresolvedReferences` comment. The remaining items (warnings, proofreading typos) are logged but not yet triaged.

## What the session caught (the useful part)

Running the suite on Windows for the first time exposed a real cross-platform defect Linux development had missed: `tests/test_web_engine_bundle.py` and `apps/web/scripts/build_engine_bundle.py` compared zip entry names against `str(pathlib.Path)` values, which are backslash-separated on Windows - a false test failure on Windows, and the script would have written a browser-breaking backslash-named `analytics.zip` if run there. Both were fixed during the session (`rel.as_posix()`, commits b0f71df / fe4980c / 59bb773 / cf83ac7) and the suite re-ran green. This is the honest value story: the PyCharm/Windows run found and fixed a portability bug; nothing more is claimed.

## Evidence handling

- The three screenshots (terminal test run, debugger, inspection results) are the public evidence.
- The session's `.idea` folder was zipped and reviewed: no credentials or secrets; one Windows username appears in a local path inside `workspace.xml`. It is archived privately as verification backup and is **not** committed to the repository (PyCharm's default `.gitignore` already excludes `workspace.xml`). It can be shared privately with judges on the owner's approval.

## Not claimed

- No Junie, JetBrains AI Assistant, or AI Ultimate feature has been used on this project yet. The AI Ultimate license is active; a genuine session may happen before submission and, if it does, this file will be updated with exactly what was asked and what resulted. Until then this section stands as a negative statement.
- No endorsement by JetBrains is implied; the licenses are hackathon promo licenses.
