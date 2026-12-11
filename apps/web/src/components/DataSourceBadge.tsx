import { useAppData } from "../api/AppDataContext";

/**
 * Data-source badge, visible on every page via the global header.
 * Label comes from GET /dataset (SYNTHETIC or USER_FILE); when the API is
 * unreachable the bundled engine data is SYNTHETIC and the badge says the
 * API is offline.
 *
 * Until the bundle arrives the badge reads LOADING rather than defaulting to
 * SYNTHETIC: the public demo serves the synthetic dataset, but a local build can
 * serve the real Oracle's Elixir slice (VITE_REAL_DEMO=1), and a visitor's first
 * glance must never show the wrong dataset label.
 */
export function DataSourceBadge() {
  const { status, dataset, bundle } = useAppData();
  const pending = status !== "live" && !bundle;
  const label = pending
    ? "LOADING"
    : (status === "live" && dataset
        ? dataset.label
        : (bundle?.meta.label ?? "SYNTHETIC")
      ).toUpperCase();
  const synthetic = !pending && label.includes("SYNTHETIC");

  const tone = pending
    ? "border-ink-faint/60 bg-ink-faint/10 text-ink-mute"
    : synthetic
      ? "border-warn/60 bg-warn/15 text-warn"
      : "border-ok/60 bg-ok/15 text-ok";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-xs font-bold uppercase tracking-wider ${tone}`}
      title={
        pending
          ? "Loading the bundled dataset"
          : status === "live"
            ? `Live API dataset label: ${label}`
            : `Static demo build - bundled ${label} engine data`
      }
    >
      <span aria-hidden="true">{pending ? "\u25CB" : synthetic ? "\u25B2" : "\u25CF"}</span>
      <span>Data: {label}</span>
      <span
        aria-hidden="true"
        className={`ml-1 inline-block h-1.5 w-1.5 rounded-full ${
          status === "live" ? "bg-ok" : status === "connecting" ? "bg-ink-faint" : "bg-warn"
        }`}
      />
      <span className="font-medium normal-case text-ink-mute">
        {status === "live" ? "live API" : status === "connecting" ? "connecting" : "static demo"}
      </span>
      <span className="sr-only">
        {pending
          ? "Loading the bundled dataset."
          : status === "live"
            ? `Connected to live API. Dataset label ${label}.`
            : status === "connecting"
              ? "Connecting to API."
              : `Static demo build. Showing bundled engine data labelled ${label}.`}
      </span>
    </span>
  );
}
