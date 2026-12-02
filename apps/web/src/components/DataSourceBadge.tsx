import { useAppData } from "../api/AppDataContext";

/**
 * Data-source badge, visible on every page via the global header.
 * Label comes from GET /dataset (SYNTHETIC or USER_FILE); when the API is
 * unreachable the bundled engine data is SYNTHETIC and the badge says the
 * API is offline. Text + symbol, never color alone.
 */
export function DataSourceBadge() {
  const { status, dataset, bundle } = useAppData();
  const label =
    status === "live" && dataset
      ? dataset.label.toUpperCase()
      : (bundle?.meta.label ?? "SYNTHETIC").toUpperCase();
  const synthetic = label.includes("SYNTHETIC");

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-xs font-bold uppercase tracking-wider ${
        synthetic
          ? "border-warn/60 bg-warn/15 text-warn"
          : "border-ok/60 bg-ok/15 text-ok"
      }`}
      title={
        status === "live"
          ? `Live API dataset label: ${label}`
          : `API offline - showing bundled ${label} engine data`
      }
    >
      <span aria-hidden="true">{synthetic ? "\u25B2" : "\u25CF"}</span>
      <span>Data: {label}</span>
      <span
        aria-hidden="true"
        className={`ml-1 inline-block h-1.5 w-1.5 rounded-full ${
          status === "live" ? "bg-ok" : status === "connecting" ? "bg-ink-faint" : "bg-warn"
        }`}
      />
      <span className="font-medium normal-case text-ink-mute">
        {status === "live" ? "live API" : status === "connecting" ? "connecting" : "offline fallback"}
      </span>
      <span className="sr-only">
        {status === "live"
          ? `Connected to live API. Dataset label ${label}.`
          : status === "connecting"
            ? "Connecting to API."
            : `API offline. Showing bundled engine data labelled ${label}.`}
      </span>
    </span>
  );
}
