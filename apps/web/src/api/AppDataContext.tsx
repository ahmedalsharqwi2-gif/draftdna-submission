import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import type { DatasetInfo, Health, Team } from "@draftdna/contracts";
import { endpoints, type QualityReport } from "./client";
import { loadBundle, type DatasetKind, type WebBundle } from "./bundle";

export type ApiStatus = "connecting" | "live" | "fallback";

export interface AppData {
  status: ApiStatus;
  /** Engine-computed bundle (radar metrics, macro, match evidence) for the active dataset. */
  bundle: WebBundle | null;
  /** Which bundled dataset is active: the synthetic demo by default; a local real-data build can switch to it. */
  datasetKind: DatasetKind;
  setDatasetKind: (kind: DatasetKind) => void;
  dataset: DatasetInfo | null;
  health: Health | null;
  quality: QualityReport | null;
  teams: Team[] | null;
  /** Short reason the live API is not in use, when status === "fallback". */
  apiError: string | null;
  refresh: () => void;
}

const Ctx = createContext<AppData | null>(null);

export function AppDataProvider({ children }: { children: ReactNode }) {
  // Public builds start on the SYNTHETIC dataset: the public demo carries no
  // third-party data. A local build with the Oracle's Elixir slice present can opt in
  // to the real dataset with VITE_REAL_DEMO=1.
  const [datasetKind, setDatasetKind] = useState<DatasetKind>(
    import.meta.env.VITE_GRID_DEMO === "1" ? "grid" : "synthetic",
  );
  const [bundles, setBundles] = useState<Partial<Record<DatasetKind, WebBundle>>>({});
  const [dataset, setDataset] = useState<DatasetInfo | null>(null);
  const [health, setHealth] = useState<Health | null>(null);
  const [quality, setQuality] = useState<QualityReport | null>(null);
  const [teams, setTeams] = useState<Team[] | null>(null);
  const [status, setStatus] = useState<ApiStatus>("connecting");
  const [apiError, setApiError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    const ctrl = new AbortController();
    ((import.meta.env.VITE_GRID_DEMO === "1"
        ? ["synthetic", "grid"]
        : import.meta.env.VITE_REAL_DEMO === "1"
          ? ["synthetic", "real"]
          : ["synthetic"]) as DatasetKind[]).forEach((kind) => {
      loadBundle(ctrl.signal, kind)
        .then((b) => setBundles((prev) => ({ ...prev, [kind]: b })))
        .catch(() => undefined);
    });
    return () => ctrl.abort();
  }, []);

  const bundle = bundles[datasetKind] ?? null;

  useEffect(() => {
    let cancelled = false;
    setStatus("connecting");
    Promise.all([
      endpoints.dataset(),
      endpoints.health(),
      endpoints.quality(),
      endpoints.teams(),
    ])
      .then(([ds, h, q, t]) => {
        if (cancelled) return;
        setDataset(ds);
        setHealth(h);
        setQuality(q);
        setTeams(t);
        setApiError(null);
        setStatus("live");
      })
      .catch((e: unknown) => {
        if (cancelled) return;
        setDataset(null);
        setHealth(null);
        setQuality(null);
        setTeams(null);
        setApiError(e instanceof Error ? e.message : String(e));
        setStatus("fallback");
      });
    return () => {
      cancelled = true;
    };
  }, [tick]);

  const refresh = useCallback(() => setTick((t) => t + 1), []);

  const value = useMemo<AppData>(
    () => ({ status, bundle, datasetKind, setDatasetKind, dataset, health, quality, teams, apiError, refresh }),
    [status, bundle, datasetKind, setDatasetKind, dataset, health, quality, teams, apiError, refresh],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAppData(): AppData {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAppData outside AppDataProvider");
  return v;
}
