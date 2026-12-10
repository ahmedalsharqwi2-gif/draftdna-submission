import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useAppData } from "../api/AppDataContext";
import { API_BASE, endpoints, type AnalystResponse, type Briefing } from "../api/client";
import { matchIdFromEvidence } from "../api/bundle";
import { offlineAnalyst, offlineBriefing } from "../api/engine";
import { DataTag, Empty, Notice, Panel, Spinner } from "./ui";

const LABEL_STYLES: Record<string, string> = {
  HEURISTIC: "border-violet/50 bg-violet/10 text-violet-dim",
  OBSERVED: "border-cyan/50 bg-cyan/10 text-cyan-dim",
  FACT: "border-cyan/50 bg-cyan/10 text-cyan-dim",
  CAVEAT: "border-warn/50 bg-warn/10 text-warn",
};

function labelStyle(label: string): string {
  return LABEL_STYLES[label.toUpperCase()] ?? "border-edge bg-bg text-ink-mute";
}

function EvidenceCount({ ids }: { ids: string[] }) {
  const firstMatch = ids.map(matchIdFromEvidence).find((m): m is string => !!m);
  return (
    <span className="text-xs text-ink-faint">
      {ids.length} evidence id{ids.length === 1 ? "" : "s"}
      {firstMatch && (
        <>
          {" · "}
          <Link
            to={`/evidence?match=${encodeURIComponent(firstMatch)}`}
            className="text-cyan-dim underline underline-offset-2 hover:text-cyan"
          >
            open {firstMatch}
          </Link>
        </>
      )}
    </span>
  );
}

/**
 * Coaching brief (GET /teams/{id}/briefing) and rule-based analyst
 * (GET /teams/{id}/analyst). Offline they run in the browser engine, or show precomputed output of the same code, and say which.
 */
export function BriefingPanels({ teamId, label }: { teamId: string; label: string }) {
  const { status } = useAppData();
  const live = status === "live";
  const [briefing, setBriefing] = useState<Briefing | null>(null);
  const [analyst, setAnalyst] = useState<AnalystResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [src, setSrc] = useState<string | undefined>(undefined);

  useEffect(() => {
    if (!teamId || status === "connecting") {
      setBriefing(null);
      setAnalyst(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    const run = live
      ? Promise.all([endpoints.briefing(teamId), endpoints.analyst(teamId)]).then(([b, a]) => ({ b, a, s: "live API" }))
      : Promise.all([offlineBriefing(teamId), offlineAnalyst(teamId)]).then(([b, a]) => ({ b: b.data as Briefing, a: a.data as AnalystResponse, s: b.source }));
    run
      .then(({ b, a, s }) => {
        if (cancelled) return;
        setBriefing(b);
        setAnalyst(a);
        setSrc(s);
      })
      .catch((e) => !cancelled && setError(e instanceof Error ? e.message : String(e)))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [live, status, teamId]);

  const sections = useMemo(() => {
    const map = new Map<string, Briefing["claims"]>();
    for (const c of briefing?.claims ?? []) {
      map.set(c.section, [...(map.get(c.section) ?? []), c]);
    }
    return [...map.entries()];
  }, [briefing]);

  return (
    <>
      <Panel
        title="Coaching brief"
        subtitle="GET /teams/{id}/briefing - claims carry labels and evidence ids; heuristics are marked, never presented as probabilities."
        actions={<DataTag label={label} extra={src} />}
      >
        {loading ? (
          <Spinner label="Composing brief" />
        ) : error ? (
          <Notice kind="danger">{error}</Notice>
        ) : briefing && (briefing.claims?.length ?? 0) === 0 ? (
          <Notice kind="info">
            No precomputed briefing for {teamId} in the static demo. The bundled briefings cover the SYNTHETIC teams;
            the REAL Oracle&apos;s Elixir slice carries recommendations and evidence but no coaching brief, so nothing is
            shown rather than an empty panel. The live API serves a briefing for every team.
          </Notice>
        ) : briefing ? (
          <div className="space-y-4">
            <p className="text-sm text-ink-mute">
              {live ? (
                <>
                  12-section report:{" "}
                  {([["html", "printable (Print, Save as PDF)"], ["md", "Markdown"], ["csv", "CSV"], ["evidence-csv", "evidence CSV"]] as const).map(([f, t], i) => (
                    <span key={f}>
                      {i > 0 && " · "}
                      <a className="text-cyan-dim underline underline-offset-2 hover:text-cyan" href={`${API_BASE}/teams/${encodeURIComponent(teamId)}/report?format=${f}`} target="_blank" rel="noreferrer">{t}</a>
                    </span>
                  ))}
                </>
              ) : (
                "The 12-section printable report and CSV exports need the live API (this offline brief has 5 sections)."
              )}
            </p>
            {sections.map(([section, claims]) => (
              <div key={section}>
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-ink-mute">
                  {section}
                </h3>
                <ul className="space-y-2">
                  {claims.map((c) => (
                    <li key={c.claim_id} className="rounded-lg border border-edge bg-bg/60 px-3 py-2 text-sm">
                      <div className="flex flex-wrap items-baseline gap-2">
                        <span
                          className={`rounded border px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider ${labelStyle(c.label)}`}
                        >
                          {c.label}
                        </span>
                        <span className="flex-1">{c.text}</span>
                      </div>
                      <div className="mt-1">
                        <EvidenceCount ids={c.evidence_ids ?? []} />
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
            <p className="font-mono text-xs text-ink-faint">
              {briefing.briefing_id} · analytics {briefing.analytics_version} · fp{" "}
              {briefing.dataset_fingerprint.slice(0, 12)}
            </p>
          </div>
        ) : (
          <Notice kind="info">
            No precomputed briefing for {teamId} in the static demo. The bundled briefings cover the SYNTHETIC teams;
            the REAL Oracle&apos;s Elixir slice carries recommendations and evidence but no coaching brief, so nothing is
            shown rather than an empty panel. The live API serves a briefing for every team.
          </Notice>
        )}
      </Panel>

      <Panel
        title="Analyst (rule-based)"
        subtitle="GET /teams/{id}/analyst - deterministic rule-based explanations with citations and caveats. No external AI service."
        actions={<DataTag label={label} extra={[src, analyst?.mode].filter(Boolean).join(" · ") || undefined} />}
      >
        {loading ? (
          <Spinner label="Running rule-based analyst" />
        ) : error ? (
          <Notice kind="danger">{error}</Notice>
        ) : analyst && (analyst.claims ?? []).length ? (
          <ul className="space-y-2">
            {(analyst.claims ?? []).map((c, i) => (
              <li key={i} className="rounded-lg border border-edge bg-bg/60 px-3 py-2 text-sm">
                <p>{c.text}</p>
                {(c.caveats ?? []).length > 0 && (
                  <ul className="mt-1 list-disc pl-5 text-xs text-warn">
                    {(c.caveats ?? []).map((cv, ci) => (
                      <li key={ci}>{cv}</li>
                    ))}
                  </ul>
                )}
                <div className="mt-1">
                  <EvidenceCount ids={c.evidence_ids ?? []} />
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <Empty>No analyst claims for this team.</Empty>
        )}
      </Panel>
    </>
  );
}
