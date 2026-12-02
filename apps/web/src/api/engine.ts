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

export function initEngine(): Promise<void> {
  if (initPromise) return initPromise;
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
    call({ type: "init", base }).then(() => resolve(), reject);
  });
  initPromise.catch(() => {
    initPromise = null;
  });
  return initPromise;
}

export async function engineRecommend(args: {
  sessionId: string;
  seriesId: string;
  fearless: boolean;
  used: string[];
  action: string;
  k: number;
}): Promise<DraftRecommendation[]> {
  await initEngine();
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
