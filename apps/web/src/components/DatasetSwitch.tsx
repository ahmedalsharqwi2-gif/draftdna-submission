import { useAppData } from "../api/AppDataContext";
import type { DatasetKind } from "../api/bundle";

/**
 * Global dataset switch: the real Oracle's Elixir Cloud9 2026 slice or the
 * synthetic demo set. Applies to every engine-driven view; pages remount on
 * change (Layout keys the outlet by datasetKind).
 */
export function DatasetSwitch() {
  const { datasetKind, setDatasetKind } = useAppData();
  const options: Array<[DatasetKind, string, string]> = [
    ["real", "REAL · OE 2014-2026", "Real Oracle's Elixir pro games involving Cloud9, 2014-2026"],
    ["synthetic", "SYNTHETIC demo", "Synthetic demo dataset (fictional teams)"],
  ];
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
          className={`rounded px-2 py-1 font-semibold tracking-wide ${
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
