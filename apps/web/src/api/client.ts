import type {
  CoachDecision,
  DatasetInfo,
  DraftRecommendation,
  DraftSession,
  Health,
  ScoutingReport,
  Team,
} from "@draftdna/contracts";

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

export const API_BASE: string =
  window.__DRAFTDNA_API_URL__ ??
  import.meta.env.VITE_API_URL ??
  import.meta.env.VITE_API_BASE ??
  "/api";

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

/** GET /teams/{id}/briefing?format=json returns an untyped JSON object (openapi.json schema {}). */
export interface BriefingClaim {
  claim_id: string;
  section: string;
  text: string;
  label: string;
  evidence_ids: string[];
}

export interface Briefing {
  briefing_id: string;
  team_id: string;
  team_name: string;
  opponent_id?: string | null;
  source_type: string;
  synthetic: boolean;
  dataset_fingerprint: string;
  analytics_version: string;
  scouting_report_id?: string;
  claims: BriefingClaim[];
  [k: string]: unknown;
}

/** GET /teams/{id}/analyst - rule-based explainer output (untyped schema {}). */
export interface AnalystClaim {
  text: string;
  evidence_ids: string[];
  caveats: string[];
}

export interface AnalystResponse {
  mode: string;
  team_id: string;
  is_synthetic: boolean;
  claims: AnalystClaim[];
  [k: string]: unknown;
}

/** Untyped quality report - /quality returns a free-form dict (see openapi.json). */
export interface QualityIssue {
  severity: string;
  code: string;
  message: string;
  ref?: string;
}

export interface QualityReport {
  analytics_version?: string;
  dataset_fingerprint?: string;
  source_type?: string;
  counts?: Record<string, number>;
  errors: number;
  warnings: number;
  status: string;
  issues?: QualityIssue[];
  unsupported_metrics?: string[];
  rows_rejected?: number;
  [k: string]: unknown;
}

export const endpoints = {
  health: () => api.get<Health>("/health"),
  dataset: () => api.get<DatasetInfo>("/dataset"),
  quality: () => api.get<QualityReport>("/quality"),
  teams: () => api.get<Team[]>("/teams"),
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
  analyst: (teamId: string) =>
    api.get<AnalystResponse>(`/teams/${encodeURIComponent(teamId)}/analyst`),
  decisions: (sessionId: string) =>
    api.get<CoachDecision[]>(
      `/draft/sessions/${encodeURIComponent(sessionId)}/decisions`,
    ),
};
