import type {
  Briefing,
  ChampionFit,
  CoachDecision,
  DatasetInfo,
  DraftRecommendation,
  DraftSession,
  Explanation,
  Health,
  QualityReport,
  ScoutingReport,
  Team,
  WeaknessReport,
} from "@draftdna/contracts";

// The briefing, analyst and quality responses are typed in openapi.json via
// response_model; the generated contracts are the single source of truth.
export type AnalystResponse = Explanation;
export type { Briefing, QualityReport };

/**
 * API client. The UI always tries the live API first (paths from
 * apps/api/openapi.json); when it is unreachable the caller falls back to the
 * engine-computed web bundle and the UI labels that state.
 */

// Deployment note: docker-compose injects VITE_API_URL at container start via
// /config.js (see docker-entrypoint.sh); Vite env vars cover build-time
// overrides; default "/api" relies on the dev/preview proxy.
declare global {
  interface Window {
    __DRAFTDNA_API_URL__?: string;
  }
}

const CONFIGURED_API_BASE: string | undefined =
  window.__DRAFTDNA_API_URL__ ?? import.meta.env.VITE_API_URL ?? import.meta.env.VITE_API_BASE;

// A static deployment with no API configured has nothing to call: the bundled engine data is what
// renders. Probing "/api" anyway put four 404s in a first-time visitor's console on GitHub Pages.
// Local dev and `vite preview` proxy "/api" (see vite.config.ts), so they keep probing.
const LOCAL_HOST =
  typeof window !== "undefined" &&
  ["localhost", "127.0.0.1", "[::1]"].includes(window.location.hostname);

export const API_ENABLED: boolean = CONFIGURED_API_BASE !== undefined || LOCAL_HOST;

export const API_BASE: string = CONFIGURED_API_BASE ?? "/api";

const TIMEOUT_MS = 5000;

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status?: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  if (!API_ENABLED) {
    throw new ApiError("No API is configured on this deployment; the bundled engine data is in use.");
  }
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  try {
    const res = await fetch(`${API_BASE}${path}`, {
      method,
      headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal: ctrl.signal,
    });
    if (!res.ok) {
      let detail = `HTTP ${res.status}`;
      try {
        const j = (await res.json()) as { detail?: unknown };
        if (typeof j.detail === "string") detail = j.detail;
        else if (j.detail) detail = JSON.stringify(j.detail);
      } catch {
        /* keep default */
      }
      throw new ApiError(detail, res.status);
    }
    return (await res.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}

export const api = {
  get: <T>(path: string) => request<T>("GET", path),
  post: <T>(path: string, body?: unknown) => request<T>("POST", path, body),
  put: <T>(path: string, body?: unknown) => request<T>("PUT", path, body),
};

/** GET /teams/{id}/briefing returns a typed Briefing (see @draftdna/contracts). */

export const endpoints = {
  checkPick: (sessionId: string, championId: string, used: string[]) =>
    api.get<import("./engine").PickCheck>(`/draft/sessions/${encodeURIComponent(sessionId)}/check-pick?champion_id=${encodeURIComponent(championId)}&used=${encodeURIComponent(used.join(","))}`),
  health: () => api.get<Health>("/health"),
  dataset: () => api.get<DatasetInfo>("/dataset"),
  quality: () => api.get<QualityReport>("/quality"),
  teams: () => api.get<Team[]>("/teams"),
  championFit: (teamId: string, championId: string) =>
    api.get<ChampionFit[]>(
      `/teams/${encodeURIComponent(teamId)}/roster-fit/champions/${encodeURIComponent(championId)}`,
    ),
  scouting: (teamId: string) =>
    api.get<ScoutingReport>(`/teams/${encodeURIComponent(teamId)}/scouting`),
  createSession: (seriesId: string, fearless: boolean) =>
    api.post<DraftSession>("/draft/sessions", {
      series_id: seriesId,
      fearless,
    }),
  updateSession: (sessionId: string, usedChampions: string[]) =>
    api.put<DraftSession>(
      `/draft/sessions/${encodeURIComponent(sessionId)}`,
      { used_champions: usedChampions },
    ),
  recommendations: (sessionId: string, action: "pick" | "ban", k: number) =>
    api.get<DraftRecommendation[]>(
      `/draft/sessions/${encodeURIComponent(sessionId)}/recommendations?action=${action}&k=${k}`,
    ),
  recordDecision: (
    sessionId: string,
    body: { decision: string; rationale: string; recommendation_ref?: string | null },
  ) =>
    api.post<CoachDecision>(
      `/draft/sessions/${encodeURIComponent(sessionId)}/decisions`,
      body,
    ),
  briefing: (teamId: string, opponentId?: string) =>
    api.get<Briefing>(
      `/teams/${encodeURIComponent(teamId)}/briefing?format=json${
        opponentId ? `&opponent_id=${encodeURIComponent(opponentId)}` : ""
      }`,
    ),
  weaknesses: (teamId: string) =>
    api.get<WeaknessReport>(`/teams/${encodeURIComponent(teamId)}/weaknesses`),
  analyst: (teamId: string) =>
    api.get<AnalystResponse>(`/teams/${encodeURIComponent(teamId)}/analyst`),
  decisions: (sessionId: string) =>
    api.get<CoachDecision[]>(
      `/draft/sessions/${encodeURIComponent(sessionId)}/decisions`,
    ),
};
