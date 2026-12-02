# DRAFT: Methodology write-up and Tooling explanation (both REQUIRED fields)
> GATES: DRAFT. Nothing submitted. Ahmed must explicitly approve final text. No JetBrains usage is claimed (none exists yet). No Riot, Cloud9 or JetBrains marks in video. Tags: BUILT = observed in repo at commit 28d13c8 by us. PLANNED = not built. PENDING = needs input or evidence.

## Methodology write-up
Basis: BUILT at 28d13c8 unless tagged PLANNED.

Problem: pre-match preparation for a League of Legends team needs opponent pick/ban history, objective habits and Fearless Draft availability, which coaches often track by hand in spreadsheets (category framing from the official page).

Approach:
1. One canonical data model for matches, drafts, objectives, gold and player stats (BUILT, 18 entities). Missing values stay empty, never zero (BUILT).
2. A provider interface so analysis does not depend on one data source (BUILT). Only a synthetic provider exists today.
3. Data quality first (BUILT): every dataset gets a report of duplicates, unknown references, impossible event times, patch-inconsistent objectives and Fearless re-picks before analysis. Unsupported metrics are listed, not faked.
4. Reproducibility (BUILT): deterministic generator, SHA-256 dataset fingerprint, analytics version string.
5. Tendency analysis, fingerprint, Draft Lab and recommendations (PLANNED): interpretable counts with denominators, sample-size-aware smoothing, evidence references on every claim, thin samples marked exploratory, heuristic scores never presented as probabilities, no causal claims.
6. Fearless engine (PLANNED): versioned rulesets; none called official until matched to a cited league document.

Validation so far: 6 unit tests, including injected defects (duplicate match, missing duration, invalid champion, late event, Fearless re-pick) that the checker catches. No analytical result has been validated because none exists yet.

Data caveat: all data is synthetic. Findings on it demonstrate the method, not real team behavior. [PENDING: planted patterns must be disclosed as planted.]

## Tooling explanation
| Tool | Role | Status |
|---|---|---|
| [PENDING: PyCharm / WebStorm / Junie / Air] | [PENDING: real tasks, e.g. project setup, debugging, test runs, refactors] | OPEN SLOT, NOT STARTED |
Other tools used so far (not JetBrains): Python, Pydantic, pytest, git. [PENDING: builder to state which AI assistants actually wrote the code, to be honest in AI_SHOWCASE.md.]
PLANNED usage: Air or Junie for AI-assisted implementation, PyCharm for Python analytics and test runs, WebStorm for the frontend. This is a plan, not a record. Required evidence before any claim: real screenshots or logs, .idea/.junie/.air artifacts without personal paths, and dated examples of tasks, bugs found and fixes.
Rule from the hackathon: at least one JetBrains tool must really be applied; Stage One is pass/fail on that (https://cloud9.devpost.com/rules).
