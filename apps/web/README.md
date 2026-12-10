# DraftDNA web UI (apps/web)

React 18 + TypeScript + Vite + Tailwind + ECharts. Evidence-linked LoL macro
scouting and Fearless draft planning for coaches.

Independent hackathon project. Not affiliated with or endorsed by Cloud9,
JetBrains or Riot Games. Bundled data is one labelled set: a SYNTHETIC fictional demo set. The Oracle's Elixir slice was removed from the repository on 2026-12-11 (see DATA_LICENSES.md); a local build with `VITE_REAL_DEMO=1` can show it once you import it yourself with `scripts/import_oracles_elixir.py`.

## Pages

| Route        | Page                                                                 |
| ------------ | -------------------------------------------------------------------- |
| `/`          | Dashboard / Data Center: dataset info, real quality report, service health, team win rates |
| `/#/radar`   | Team Radar: tactical fingerprint radar, pick style, macro tendencies, coaching brief (`/teams/{id}/briefing`), rule-based analyst (`/teams/{id}/analyst`) |
| `/#/draft`   | Draft Lab: Fearless sessions, used champions, recommendations, coach decision log |
| `/#/evidence`| Evidence drill-down: scouting report, match timeline, gold curve, draft sequence, stat lines |

## Data sources and honesty rules

- Every page shows the data-source badge (`SYNTHETIC` / `USER_FILE`) from
  `GET /dataset`, plus connection state (live API vs offline fallback),
  quality status, dataset fingerprint and analytics version in the header.
- The UI always calls the live API first (endpoints from
  `apps/api/openapi.json`). When the API is unreachable it falls back to the
  bundled engine output and labels that state in the UI.
- `public/data/web-bundle.json` is computed by the real analytics engine
  (`analytics.metrics`, `analytics.fingerprint`, `analytics.macro`) over the
  bundled dataset - regenerate from the repo root with
  `python3 apps/web/scripts/generate_web_bundle.py`. Never hand-edit numbers.
- Heuristic indices are labelled "index, not probability"; thin samples
  (n < 10) are tagged "exploratory"; unsupported metrics are shown disabled
  with the reason; status is never conveyed by color alone.
- Charts ship with data tables as a screen-reader alternative.

## TypeScript contracts

Domain/API types come from `@draftdna/contracts`
(`packages/contracts/src/index.ts`, generated from the Pydantic schemas by
`packages/contracts/generate_ts.py`), wired via a tsconfig + Vite alias.
`/quality`, `/briefing` and `/analyst` return free-form JSON in the OpenAPI
spec; their response interfaces live in `src/api/client.ts`.

## Develop

```bash
npm ci
npm run dev        # proxies /api -> http://localhost:8000
```

Run the API alongside: `uvicorn apps.api.main:app` from the repo root.

Build: `npm run build` (tsc + vite). Preview: `npm run preview`.

API base resolution order: runtime `window.__DRAFTDNA_API_URL__` (Docker),
build-time `VITE_API_URL` / `VITE_API_BASE`, else the `/api` proxy.

## Screenshots (dev verification)

With the API on :8000 and `npm run preview` on :4173:

```bash
node scripts/screenshot.mjs /tmp/shots   # needs system Chrome
```

## Docker

Build from the REPO ROOT (the build needs `packages/contracts`):

```bash
docker build -f apps/web/Dockerfile -t draftdna-web:local .
docker run -p 3000:3000 -e VITE_API_URL=http://localhost:8000 draftdna-web:local
```

`docker-entrypoint.sh` writes the runtime `VITE_API_URL` into `config.js` at
container start, so no rebuild is needed per environment.

Note for the integrator: root `docker-compose.yml`'s web service currently
declares `build: ./apps/web`. Change it to:

```yaml
    build:
      context: .
      dockerfile: apps/web/Dockerfile
```

(compose is outside the UI stream's folder, so the change is left to you.)

## Static build for a sub-path host (e.g. GitHub Pages)
`npx vite build --base /<repo>/ --outDir <dir>`. Uses HashRouter, relative config.js/favicon, BASE_URL for data/web-bundle.json.
Verified locally under /draftdna/ with the API offline: pages load with the SYNTHETIC badge and "offline fallback" label.
LIMITATION: with the API offline, Draft Lab shows a labelled MOCK fallback, not real draft analysis. Judges need either a live API or a precomputed/in-browser engine for the flagship feature.
