import type { ReactNode } from "react";

export function Panel({
  title,
  subtitle,
  children,
  actions,
  labelledBy,
}: {
  title?: string;
  subtitle?: string;
  children: ReactNode;
  actions?: ReactNode;
  labelledBy?: string;
}) {
  const id = labelledBy ?? (title ? `panel-${title.replace(/\W+/g, "-").toLowerCase()}` : undefined);
  return (
    <section aria-labelledby={id} className="rounded-xl border border-edge bg-panel p-5 shadow-sm">
      {(title || actions) && (
        <header className="mb-4 flex flex-wrap items-start justify-between gap-2">
          <div>
            {title && (
              <h2 id={id} className="text-sm font-semibold uppercase tracking-wide text-ink-mute">
                {title}
              </h2>
            )}
            {subtitle && <p className="mt-1 text-xs text-ink-faint">{subtitle}</p>}
          </div>
          {actions}
        </header>
      )}
      {children}
    </section>
  );
}

export function StatCard({ label, value, hint }: { label: string; value: ReactNode; hint?: ReactNode }) {
  return (
    <div className="rounded-xl border border-edge bg-panel p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-ink-mute">{label}</p>
      <p className="mt-1 text-2xl font-semibold tabular-nums text-ink">{value}</p>
      {hint && <p className="mt-1 text-xs text-ink-faint">{hint}</p>}
    </div>
  );
}

/** Small provenance tag shown on every chart/data panel. Text, never color-only. */
export function DataTag({ label, extra }: { label: string; extra?: string }) {
  // LOADING is neutral: a local build can serve the real slice, so the tag must not read as
  // either REAL or SYNTHETIC until the bundle meta says which it is.
  const pending = label.toUpperCase() === "LOADING";
  const synthetic = !pending && label.toUpperCase().includes("SYNTHETIC");
  return (
    <span
      className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${
        pending
          ? "border-ink-faint/50 bg-ink-faint/10 text-ink-mute"
          : synthetic
            ? "border-warn/50 bg-warn/10 text-warn"
            : "border-ok/50 bg-ok/10 text-ok"
      }`}
    >
      <span aria-hidden="true">{pending ? "\u25CB" : synthetic ? "\u25B2" : "\u25CF"}</span>
      {label}
      {extra ? ` \u00B7 ${extra}` : ""}
    </span>
  );
}

export function Notice({
  kind,
  children,
}: {
  kind: "info" | "warn" | "danger";
  children: ReactNode;
}) {
  const styles = {
    info: "border-cyan/40 bg-cyan/10 text-cyan-dim",
    warn: "border-warn/40 bg-warn/10 text-warn",
    danger: "border-danger/40 bg-danger/10 text-danger",
  }[kind];
  const icon = { info: "\u2139", warn: "\u26A0", danger: "\u2716" }[kind];
  return (
    <div role={kind === "danger" ? "alert" : "status"} className={`rounded-lg border px-3 py-2 text-sm ${styles}`}>
      <span aria-hidden="true" className="mr-2">{icon}</span>
      {children}
    </div>
  );
}

export function Spinner({ label = "Loading" }: { label?: string }) {
  return (
    <div role="status" className="flex items-center gap-2 py-8 text-sm text-ink-mute">
      <span
        aria-hidden="true"
        className="h-4 w-4 animate-spin rounded-full border-2 border-edge border-t-cyan"
      />
      {label}
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="py-6 text-sm text-ink-faint">{children}</p>;
}

export const btnBase =
  "inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50";
export const btnPrimary = `${btnBase} border-cyan/60 bg-cyan/15 text-cyan-dim hover:bg-cyan/25`;
export const btnGhost = `${btnBase} border-edge bg-transparent text-ink-mute hover:border-cyan/50 hover:text-ink`;
export const btnDanger = `${btnBase} border-danger/50 bg-danger/10 text-danger hover:bg-danger/20`;

export function formatPct(v: number | null | undefined): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "n/a";
  return `${(v * 100).toFixed(1)}%`;
}

export function formatNum(v: number | null | undefined, digits = 0): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "n/a";
  return v.toLocaleString(undefined, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

/** "exploratory" tag for thin samples (honesty rule: small n is called out). */
export function SampleNote({ n }: { n: number }) {
  if (n >= 10) return <span className="text-xs text-ink-faint">n={n}</span>;
  return (
    <span className="inline-flex items-center gap-1 rounded border border-warn/50 bg-warn/10 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-warn">
      {"exploratory · n="}{n}
    </span>
  );
}
