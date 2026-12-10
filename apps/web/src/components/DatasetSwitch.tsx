import { useAppData } from "../api/AppDataContext";
import type { DatasetKind } from "../api/bundle";

/**
 * Global dataset switch. The public build ships the SYNTHETIC demo set only: the
 * public demo carries no third-party data. A local build that has the Oracle's
 * Elixir slice can add the real dataset with VITE_REAL_DEMO=1, and the GRID
 * overlay with VITE_GRID_DEMO=1 (never deployed). Applies to every engine-driven
 * view; pages remount on change (Layout keys the outlet by datasetKind).
 */
export function DatasetSwitch() {
  const { datasetKind, setDatasetKind } = useAppData();
  const options: Array<[DatasetKind, string, string]> = [
    ["synthetic", "SYNTHETIC demo", "Synthetic demo dataset (fictional teams)"],
  ];
  // Local real-data builds only (VITE_REAL_DEMO=1): the Oracle's Elixir slice the
  // owner imported locally. Public builds never set this flag and never ship the data.
  if (import.meta.env.VITE_REAL_DEMO === "1") {
    options.unshift([
      "real",
      "REAL · OE 2014-2026",
      "Real Oracle's Elixir pro games involving Cloud9, 2014-2026 (local build only)",
    ]);
  }
  // Local demo builds only (VITE_GRID_DEMO=1): adds the local GRID slice.
  // Public builds never set this flag, so GRID data can never ship publicly.
  if (import.meta.env.VITE_GRID_DEMO === "1") {
    options.push(["grid", "REAL · GRID local", "Local GRID hackathon slice (licensed, local demo only - never deployed)"]);
  }
  return (
    <span
      role="group"
      aria-label="Choose dataset"
      className="inline-flex items-center gap-0.5 rounded-md border border-edge bg-panel p-0.5 text-xs"
    >
      {options.map(([kind, text, title]) => (
        <button
          key={kind}
          type="button"
          aria-pressed={datasetKind === kind}
          title={title}
          onClick={() => setDatasetKind(kind)}
          className={`tap-target rounded px-2 py-1 font-semibold tracking-wide ${
            datasetKind === kind
              ? kind === "real"
                ? "bg-ok/20 text-ok"
                : "bg-warn/20 text-warn"
              : "text-ink-mute hover:text-ink"
          }`}
        >
          {text}
        </button>
      ))}
    </span>
  );
}
