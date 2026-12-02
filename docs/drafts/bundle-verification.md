# DraftDNA bundle verification (Dec 2, 2026)
Bundle: 00-draftdna-phase1-f1c98641.bundle. `git bundle verify` OK. One ref: refs/heads/main = 28d13c821a46f57cb6c005d178c350d3e8f8dc93. One commit, "Phase 1: schemas, provider interface, synthetic data, quality checks, docs", author "DraftDNA Builder", Dec 2 2026 18:09 +0200. Head matches Awn's claim (28d13c8).

## What I did
Cloned from the bundle, read every source, doc and script (they are plain Python, no network calls, no shell calls, nothing suspicious), then ran in a fresh virtualenv with pydantic and pytest.
- pytest: 6 passed (0.39 s). Matches claim.
- scripts/generate_demo.py regenerated the demo data: output identical to the committed data/demo (byte for byte). Status pass, 66 matches, 660 stats, 1056 drafts, 392 objectives, fingerprint 84e8d95ca0bfc6ba... Deterministic reproducibility BUILT.

## Contents (tracked files)
Source: analytics/schemas.py (175 lines), analytics/validation.py (70), analytics/providers/base.py (33), analytics/providers/synthetic.py (96), scripts/generate_demo.py, tests/test_phase1.py (48, 6 tests).
Docs: README.md, LICENSE (MIT), DATA_LICENSES.md, DATA_PROVENANCE.md, docs/RULES_CHECK.md, docs/COMPLETION_MATRIX.md, data/demo/SYNTHETIC_DATA_NOTICE.txt.
Data: data/demo/*.json (teams 6, players 30, champions 120, patches 3, series 24, matches 66, stats, drafts, objectives, golds) and quality_report.json.
Not present: any frontend, API, ingestion code, Draft Lab, Fearless engine, recommender, fingerprint, macro analytics, reports, Docker, CI. apps/web, apps/api, packages, docs dirs for those are empty or absent (empty dirs cannot be in git; COMPLETION_MATRIX says "Implemented (empty web/api)", which is only a plan).

## Claim vs reality
| Awn claim | Observed |
|---|---|
| schemas | TRUE: Pydantic models for Tournament, Series, Team, Player, Champion, PatchMetadata, Match, PlayerMatchStats, DraftEvent, ObjectiveEvent, PositionEvent, GoldSnapshot, VisionEvent, EvidenceReference, ScoutingReport, DraftSession, DraftRecommendation, CoachDecision. 18 model classes. Models only, no logic. |
| synthetic generator | TRUE, deterministic, seed 20270112, fictional team names, "Champion NN" champions (not Riot champions). |
| data-quality checker | TRUE: checks duplicate match, unknown team/patch/series, same team both sides, winner not participant, missing duration/outcome, invalid champion, duplicate pick, picked-banned, Fearless re-pick, event after game end, objective not in patch, missing K/D. |
| 6 tests passing | TRUE, 6 passed. |
| docs DATA_LICENSES, DATA_PROVENANCE, COMPLETION_MATRIX, RULES_CHECK | TRUE, all present, short. |

## Mismatches and issues to flag
1. Hygiene: 7 compiled .pyc files and __pycache__ dirs are committed (no .gitignore). Remove before going public.
2. LICENSE copyright line says "DraftDNA contributors (owner name to be confirmed by owner)". Placeholder. MIT choice needs Ahmed's approval (brief says so).
3. Fearless is only a data-validation check, not an engine. It models "picks locked for the series" (all picks from both teams). Real leagues differ; docs/RULES_CHECK.md does not verify any Fearless ruleset. No ruleset may be called official yet.
4. Demo data is clean: 0 errors, 0 warnings. The brief wants contradictory records, missing information and a planted recurring pattern for the demo. Not there yet. Only latent signal: a per-team "early aggression" value affecting gold, first blood and win odds. No planted draft or objective-priority pattern. Draft picks and bans are random choices, so draft-tendency analysis on this data would find noise. Needs a generator change before the demo story is honest.
5. Simplified draft: 6 bans total (alternating) then 10 picks, order 1-16. Not the real ban/pick sequence. Must be disclosed.
6. Dataset fingerprint does not include tournaments. Minor.
7. No position or vision data, so tactical map and ward analytics are unsupported (quality report says so correctly).
8. docs/RULES_CHECK.md claims "Each registrant gets 1 All Products Pack code + 1 AI Ultimate code". I could NOT find this on the resources page (cloud9.devpost.com/resources) or rules summary I read. The rules prize table mentions a JetBrains All Products Pack only as a prize. UNVERIFIED claim, check where it came from before relying on it.
9. DATA_LICENSES says Riot policy requires registering the product and audit. I did not verify that text. UNVERIFIED by us.
10. JetBrains usage: none. COMPLETION_MATRIX marks it Blocked (gate open). Correct.

Resources page (read by us): https://cloud9.devpost.com/resources lists JetBrains Air, Junie, PyCharm, WebStorm, optional GRID data docs and "Official Esports Data GRID Hackathon Data Access". The page also says: "Use original artwork, names, sounds, and other assets" for Riot-inspired projects.
