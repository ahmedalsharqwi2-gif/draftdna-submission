import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import type { WeaknessReport } from "@draftdna/contracts";
import { useAppData } from "../api/AppDataContext";
import { endpoints } from "../api/client";
import { DataTag, Empty, Notice, Panel, SampleNote, Spinner } from "./ui";

/**
 * Weakness detector (GET /teams/{id}/weaknesses). Fixed-threshold flags over recorded
 * games; every finding links the matches behind it. Heuristic, never a win probability.
 * Live API first; offline it reads the engine-computed bundle and says so.
 */
export function WeaknessPanel({ teamId, label }: { teamId: string; label: string }) {
  const { status, bundle } = useAppData();
  const live = status === "live";
  const [report, setReport] = useState<WeaknessReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setError(null);
    if (!teamId) {
      setReport(null);
      return;
    }
    if (!live) {
      setReport(bundle?.weaknesses?.[teamId] ?? null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    endpoints
      .weaknesses(teamId)
      .then((r) => !cancelled && setReport(r))
      .catch((e) => !cancelled && setError(e instanceof Error ? e.message : String(e)))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [live, teamId, bundle]);

  return (
    <Panel
      title="Weakness detector"
      subtitle="GET /teams/{id}/weaknesses - fixed-threshold flags over recorded games, each linked to the matches behind it. Heuristic, not a prediction."
      actions={<DataTag label={label} extra={live ? "live API" : "engine bundle"} />}
    >
      {loading ? (
        <Spinner label="Checking recorded games" />
      ) : error ? (
        <Notice kind="danger">{error}</Notice>
      ) : !report ? (
        <Empty>No weakness data for this team.</Empty>
      ) : (
        <div className="space-y-3">
          {report.notices.map((n) => (
            <Notice key={n} kind="warn">{n}</Notice>
          ))}
          {report.findings.length === 0 ? (
            <Empty>No rule fired for this team on the recorded games. That is not a statement that it has no weaknesses.</Empty>
          ) : (
            <ul className="space-y-2">
              {report.findings.map((f) => (
                <li key={f.finding_id} className="rounded-lg border border-edge bg-bg/60 px-3 py-2 text-sm">
                  <div className="flex flex-wrap items-baseline gap-2">
                    <span className="rounded border border-violet/50 bg-violet/10 px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-violet-dim">
                      {f.label}
                    </span>
                    <span className="font-medium">{f.title}</span>
                    <SampleNote n={f.sample_size} />
                  </div>
                  <p className="mt-1">{f.text}</p>
                  <p className="mt-1 text-xs text-ink-faint">
                    Severity index {f.severity.toFixed(2)} (gap size, 0 to 1; not a probability). Rule: {f.threshold}.
                  </p>
                  {(f.caveats ?? []).length > 0 && (
                    <ul className="mt-1 list-disc pl-5 text-xs text-warn">
                      {(f.caveats ?? []).map((c) => (
                        <li key={c}>{c}</li>
                      ))}
                    </ul>
                  )}
                  <p className="mt-1 text-xs text-ink-faint">
                    {f.evidence_ids.length} evidence id{f.evidence_ids.length === 1 ? "" : "s"}
                    {" · matches: "}
                    {f.match_ids.map((m, i) => (
                      <span key={m}>
                        {i > 0 && ", "}
                        <Link
                          to={`/evidence?match=${encodeURIComponent(m)}`}
                          className="text-cyan-dim underline underline-offset-2 hover:text-cyan"
                        >
                          {m}
                        </Link>
                      </span>
                    ))}
                  </p>
                </li>
              ))}
            </ul>
          )}
          {report.not_computable.length > 0 && (
            <details className="text-xs text-ink-mute">
              <summary className="cursor-pointer hover:text-ink">
                Not computable ({report.not_computable.length})
              </summary>
              <ul className="mt-1 list-disc pl-5">
                {report.not_computable.map((n) => (
                  <li key={n}>{n}</li>
                ))}
              </ul>
            </details>
          )}
          <p className="font-mono text-xs text-ink-faint">
            {report.report_id} · analytics {report.analytics_version} · weakness {report.weakness_version} · fp{" "}
            {report.dataset_fingerprint.slice(0, 12)}
          </p>
        </div>
      )}
    </Panel>
  );
}
