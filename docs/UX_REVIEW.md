# UX review

Scope: all four routes (Dashboard, Team Radar, Draft Lab, Evidence) at the current head, in live-API mode, plus the offline precomputed fallback. Method: full-page screenshots from the built UI (`apps/web/scripts/screenshot.mjs`, no console or page errors), axe-core WCAG 2.0/2.1 A+AA scan of all four routes, and visual inspection.

## Automated results

- axe: no violations on `#/`, `#/radar`, `#/draft`, `#/evidence`.
- Console/page errors: none during the scripted walk (dashboard, radar, draft session create + mark used + save, evidence).
- Offline check (`offline_panels_check.mjs`, CDN blocked): briefing, weaknesses and analyst panels render from the precomputed bundle with the API down.

## What works

- Honesty labelling is consistent everywhere: SYNTHETIC badge in the header on every route, per-panel synthetic tags, "heuristic, not probability" on every score, non-endorsement footer on every page.
- Every claim carries sample size and evidence ids, and evidence ids drill into the match record. This is the product's strongest judging surface.
- Draft Lab covers the full loop: session create, used-champion grid with search, save, undo/redo, "Try a pick" legality check with reasons and alternatives, recommendations with caveats, coach rationale, decision log.
- Quality gate and dataset stats are the first thing on the Dashboard; unsupported metrics are shown disabled with reasons instead of hidden.

## Fixed in this commit

1. Evidence page: the scouting report's evidence-id chip list rendered one chip per finding, so the same match appeared many times (391 chips, heavy repetition). Now deduped by match: "Evidence ids (391 total, 21 unique)" with one chip per match. Verified visually.
2. Draft Lab: the used-champion grid sorted champion names lexicographically (Champion 10 and 100 between 09 and 11). Now numeric-aware ordering. Verified visually.

## Parked (nice-to-have, deliberately not done)

- Team Radar is a very long page; a sticky in-page section nav would help judges jump between fingerprint, macro, fit, brief, analyst and weaknesses.
- Recommendation cards repeat the same caveat block on every card; it could collapse into one shared note. Kept as-is because the repetition makes the "not a probability" stance unmissable.
- Tactical map and match explorer: not built; out of scope for the demo.
- Weight-sensitivity view and report charts: analytics extras, parked.

## Verdict

Demo-ready as it stands. The two fixes above are cosmetic; nothing found blocks recording or judging.
