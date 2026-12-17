# JetBrains tooling: what was used, and where the evidence is

This file exists so a judge does not have to dig through `audit_evidence/` to find the JetBrains
usage. Every item below is a real artifact from this project; nothing is reconstructed.

## PyCharm Professional 2026.3.0.2 (Windows)

Licensed through the hackathon promo codes on the owner's JetBrains account (All Products Pack and
JetBrains AI Ultimate, valid to February 2027). Used as the working IDE for the Python analytics
engine and the test suite.

| Artifact | What it shows |
|---|---|
| `audit_evidence/jetbrains-1-tests-green.jpg` | The full pytest suite run from inside PyCharm, green, in the IDE's own test runner. |
| `audit_evidence/jetbrains-2-breakpoint.jpg` | A breakpoint hit in the debugger on analytics code, with the call stack and variables visible. |
| `audit_evidence/jetbrains-3-code-inspection.jpg` | PyCharm's code inspection running over the project and reporting findings. |

The narrative, including the Windows portability defect the IDE run found and the fix it produced, is
in `docs/AI_SHOWCASE.md`.

## Junie CLI 26.11.4 (Junie Lite, JetBrains' free tier)

Three real sessions - two on 2026-12-07 and one on 2026-12-11 - authenticated with the owner's JetBrains
account through the official OAuth flow. No paid plan and no card were used. Each session keeps its verbatim prompt and
its log:

| Session | Prompt | Log | Result |
|---|---|---|---|
| `audit_evidence/junie/` | Write a pytest suite for `analytics/validation.py` | `junie-internal.log`, `session-output.log` | `tests/test_validation_junie.py`, 351 lines, 18 tests |
| `audit_evidence/junie2/` | Implement team-level per-match aggregation | `session-output.log` | merged into the analytics engine |
| `audit_evidence/junie3/` | Implement `analytics/draft/opponent_prep.py`, the opponent prep index, plus its tests | `session-output.log` | both files created; the module ships in `analytics/draft/` |

`tests/test_validation_junie.py` is still in the suite and still runs.

## JetBrains Air: attempted, no session claimed

`audit_evidence/air/` records a real attempt on 2026-12-11 and why it produced no session: Air ships
as a bundled plugin in PyCharm 2026.3 rather than a separate application, and the session window was
not reachable in that environment. **No Air session is claimed anywhere in this submission.** The two
screenshots in that folder show the IDE opened and the Air entry point as it appeared.

## What is deliberately not committed

`.idea/`, `.junie/` and `.air/` project directories are not in this repository. They carry machine
paths, IDE indexes and local session state, and committing them would publish the owner's machine
layout without adding evidence a reader can verify. What is committed is the evidence itself: the
screenshots, the session logs and the verbatim prompts above.
