import type { DraftRecommendation } from "@draftdna/contracts";

/**
 * In-browser engine (Pyodide). Runs the repo's real Python analytics code on the
 * synthetic dataset when the live API is unreachable. Loads lazily; resolves to
 * null-safe errors so callers can fall back to a labelled mock.
 */
let worker: Worker | null = null;
let initPromise: Promise<void> | null = null;
let seq = 0;
const pending = new Map<number, { res: (v: unknown) => void; rej: (e: Error) => void }>();

function call(msg: Record<string, unknown>): Promise<unknown> {
  return new Promise((res, rej) => {
    const id = ++seq;
    pending.set(id, { res, rej });
    worker!.postMessage({ ...msg, id });
  });
}

let currentKind: string | null = null;

export function initEngine(kind: string = "synthetic"): Promise<void> {
  if (initPromise && currentKind === kind) return initPromise;
  if (worker) {
    worker.terminate();
    worker = null;
    initPromise = null;
    pending.clear();
  }
  currentKind = kind;
  const base = import.meta.env.BASE_URL;
  initPromise = new Promise<void>((resolve, reject) => {
    try {
      worker = new Worker(`${base}engine/worker.js`);
    } catch (e) {
      reject(e as Error);
      return;
    }
    worker.onmessage = (e: MessageEvent) => {
      const { id, ok, result, error } = e.data as { id: number; ok: boolean; result?: unknown; error?: string };
      const p = pending.get(id);
      if (!p) return;
      pending.delete(id);
      ok ? p.res(result) : p.rej(new Error(error));
    };
    worker.onerror = (e) => reject(new Error(e.message || "engine worker failed"));
    call({ type: "init", base, kind }).then(() => resolve(), reject);
  });
  initPromise.catch(() => {
    initPromise = null;
  });
  return initPromise;
}

export async function enginePrep(args: {
  sessionId: string;
  seriesId: string;
  fearless: boolean;
  used: string[];
  role?: string | null;
  k: number;
  kind?: string;
}): Promise<unknown> {
  await initEngine(args.kind ?? "synthetic");
  return call({
    type: "prep",
    session_id: args.sessionId,
    series_id: args.seriesId,
    fearless: args.fearless,
    used: args.used,
    role: args.role ?? null,
    k: args.k,
  });
}

export async function engineRecommend(args: {
  sessionId: string;
  seriesId: string;
  fearless: boolean;
  used: string[];
  action: string;
  k: number;
  kind?: string;
}): Promise<DraftRecommendation[]> {
  await initEngine(args.kind ?? "synthetic");
  return (await call({
    type: "recommend",
    session_id: args.sessionId,
    series_id: args.seriesId,
    fearless: args.fearless,
    used: args.used,
    action: args.action,
    k: args.k,
  })) as DraftRecommendation[];
}

interface PrecomputedState {
  series_id: string;
  game_number: number;
  fearless: boolean;
  used: string[];
  recs: DraftRecommendation[];
}
let pre: Promise<PrecomputedState[]> | null = null;

/** Static fallback: real engine output for the series' recorded game states. Exact match on the used set only. */
export async function precomputedRecommend(seriesId: string, fearless: boolean, used: string[], k: number) {
  pre = pre ?? fetch(`${import.meta.env.BASE_URL}data/draft-precomputed.json`).then((r) => r.json()).then((d) => d.states);
  const states = await pre;
  const key = [...used].sort().join(",");
  const hit = states.find((s) => s.series_id === seriesId && s.fearless === fearless && [...s.used].sort().join(",") === key);
  if (!hit) throw new Error("no precomputed state for this combination");
  return hit.recs.slice(0, k).map((r) => ({
    ...r,
    caveats: ["PRECOMPUTED output of the real engine (not live, fixed game states).", ...(r.caveats ?? [])],
  }));
}

export type OfflineSource = "in-browser engine" | "precomputed";
export interface Offline<T> { data: T; source: OfflineSource }

let staticAnalysis: Promise<any> | null = null;
function loadStatic() {
  staticAnalysis = staticAnalysis ?? fetch(`${import.meta.env.BASE_URL}data/static-analysis.json`).then((r) => {
    if (!r.ok) throw new Error(`static-analysis.json HTTP ${r.status}`);
    return r.json();
  });
  return staticAnalysis;
}

/** Offline path for briefing / analyst / champion fit: real Python in the browser, else precomputed output of the same code. */
async function offline<T>(msg: Record<string, unknown>, pick: (s: any) => T): Promise<Offline<T>> {
  try {
    await initEngine();
    return { data: (await call(msg)) as T, source: "in-browser engine" };
  } catch {
    return { data: pick(await loadStatic()), source: "precomputed" };
  }
}

export const offlineBriefing = (teamId: string) =>
  offline<any>({ type: "brief", team_id: teamId }, (s) => s.briefing[teamId]);
export const offlineAnalyst = (teamId: string) =>
  offline<any>({ type: "analyst", team_id: teamId }, (s) => s.analyst[teamId]);
export const offlineChampionFit = (teamId: string, championId: string) =>
  offline<any[]>({ type: "champfit", team_id: teamId, champion_id: championId }, (s) => s.champion_fit[teamId][championId]);

export interface PickCheck {
  champion_id: string; allowed: boolean; reason: string | null; rule: string; caveats: string[];
  alternatives: { champion_id: string; score: number; evidence_ids: string[] }[];
}
export async function engineCheckPick(a: { sessionId: string; seriesId: string; fearless: boolean; used: string[]; championId: string; kind?: string }) {
  await initEngine(a.kind ?? "synthetic");
  return (await call({ type: "checkpick", session_id: a.sessionId, series_id: a.seriesId, fearless: a.fearless, used: a.used, champion_id: a.championId })) as PickCheck;
}
