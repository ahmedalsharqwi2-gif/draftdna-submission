import type { DraftRecommendation } from "@draftdna/contracts";

/**
 * A precomputed snapshot of the REAL slice: the repo's own Python engine, run offline by
 * apps/web/scripts/build_precomputed_real.py. It exists so a cold visitor sees a full
 * recommendation immediately instead of waiting for Pyodide to build the dataset, which
 * takes over a minute. It is a snapshot, not live output, and the UI says so.
 */
type State = {
  series_id: string;
  fearless: boolean;
  used: string[];
  action: string;
  k: number;
  recs: DraftRecommendation[];
};

let load: Promise<State[] | null> | null = null;

function loadAll(): Promise<State[] | null> {
  if (!load) {
    const base = import.meta.env.BASE_URL;
    load = fetch(`${base}data/draft-precomputed-real.json`)
      .then((r) => (r.ok ? (r.json() as Promise<{ states: State[] }>) : null))
      .then((d) => d?.states ?? null)
      .catch(() => null);
  }
  return load;
}

export async function precomputedRealRecs(args: {
  kind: string;
  seriesId: string;
  fearless: boolean;
  used: string[];
  action: string;
  k: number;
}): Promise<DraftRecommendation[] | null> {
  if (args.kind !== "real") return null;
  const states = await loadAll();
  if (!states) return null;
  const usedKey = [...args.used].sort().join(",");
  const hit = states.find(
    (s) =>
      s.series_id === args.seriesId &&
      s.fearless === args.fearless &&
      [...s.used].sort().join(",") === usedKey &&
      s.action === args.action,
  );
  if (!hit) return null;
  return hit.recs.slice(0, args.k);
}
