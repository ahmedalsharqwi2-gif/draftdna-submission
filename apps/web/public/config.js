// Runtime configuration placeholder. In Docker, docker-entrypoint.sh
// overwrites this file at container start with the value of VITE_API_URL.
// In dev, the Vite proxy handles "/api" and nothing is needed here.
window.__DRAFTDNA_API_URL__ = window.__DRAFTDNA_API_URL__ || undefined;
