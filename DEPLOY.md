# Deploying DraftDNA (local, free)

DraftDNA runs locally with Docker. There is no hosted API and no paid host.
The only public deployment is the static GitHub Pages demo
(https://ahmedalsharqwi2-gif.github.io/draftdna-submission/), which runs the engine in the
browser. The container's synthetic dataset is generated in-process and the
container fetches nothing at runtime.

## Prereqs

- Docker (or Docker Desktop) with the Compose plugin.

## Run the API

```sh
docker compose up --build api
```

- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- Health: http://localhost:8000/health (`scouting_mock`/`draft_mock` tell you
  whether real analytics or labeled mocks answered)
- Default dataset is SYNTHETIC. Upload your own match files with
  `POST /ingest`; originals are preserved and bad rows are reported, not repaired.

## Run the web UI

The web app lives in `apps/web` (built by a separate stream). Once that folder
and its Dockerfile exist:

```sh
docker compose --profile web up --build
```

Web: http://localhost:3000 (talks to the API at `VITE_API_URL`).

## Stop

```sh
docker compose down
```

## Notes

- Session and decision state is in memory; restarting the API container clears it.
- Uploaded files land in the container's temp dir under `draftdna_api/` and are
  not persisted across `docker compose down`.
- To regenerate the OpenAPI spec inside the container:
  `docker compose run --rm api python -m apps.api.export_openapi`
