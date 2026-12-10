import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import type { ChampionFit } from "@draftdna/contracts";
import { useAppData } from "../api/AppDataContext";
import { endpoints } from "../api/client";
import { matchIdFromEvidence } from "../api/bundle";
import { offlineChampionFit } from "../api/engine";
import { DataTag, Empty, Notice, Panel, formatNum, formatPct } from "./ui";

const OBSERVED = "border-cyan/50 bg-cyan/10 text-cyan-dim";
const HEURISTIC = "border-violet/50 bg-violet/10 text-violet-dim";

function Tag({ kind }: { kind: "OBSERVED" | "HEURISTIC" }) {
  return (
    <span
      className={`rounded border px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
        kind === "OBSERVED" ? OBSERVED : HEURISTIC
      }`}
    >
      {kind}
    </span>
  );
}

function EvidenceLink({ ids }: { ids: string[] }) {
  const m = ids.map(matchIdFromEvidence).find((x): x is string => !!x);
  return (
    <span className="text-xs text-ink-faint">
      {ids.length} evidence id{ids.length === 1 ? "" : "s"}
      {m && (
        <>
          {" · "}
          <Link
            to={`/evidence?match=${encodeURIComponent(m)}`}
            className="text-cyan-dim underline underline-offset-2 hover:text-cyan"
          >
            open {m}
          </Link>
        </>
      )}
    </span>
  );
}

/**
 * Player / roster fit. Roster profile comes from the engine bundle (same offline and online).
 * The per-champion fit ranking uses the live API, else the in-browser engine, else precomputed output (labelled).
 */
export function RosterFitPanel({ teamId, label }: { teamId: string; label: string }) {
  const { status, bundle } = useAppData();
  const rf = bundle?.roster_fit?.[teamId];
  const champs = bundle?.champions ?? [];
  const champName = (id: string) => champs.find((c) => c.champion_id === id)?.name ?? id;
  const [championId, setChampionId] = useState("");
  const [fits, setFits] = useState<ChampionFit[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [fitSrc, setFitSrc] = useState<string | undefined>(undefined);
  const live = status === "live";

  useEffect(() => {
    setFits(null);
    setError(null);
    setFitSrc(undefined);
    if (status === "connecting" || !championId) return;
    let cancelled = false;
    const run = live
      ? endpoints.championFit(teamId, championId).then((r) => ({ r, s: "live API" }))
      : offlineChampionFit(teamId, championId).then((o) => ({ r: o.data as ChampionFit[], s: o.source }));
    run
      .then(({ r, s }) => { if (!cancelled) { setFits(r); setFitSrc(s); } })
      .catch((e) => !cancelled && setError(e instanceof Error ? e.message : String(e)));
    return () => {
      cancelled = true;
    };
  }, [live, status, teamId, championId]);

  return (
    <Panel
      title="Player and role fit"
      subtitle="Observed role, champion pool and tag profile per player. Fit index is a heuristic ranking, not a win probability."
      actions={<DataTag label={label} extra={`fit v${rf?.rosterfit_version ?? "?"}`} />}
    >
      {!rf ? (
        <Empty>No roster fit computed for this team.</Empty>
      ) : (
        <div className="space-y-4">
          <div className="overflow-x-auto">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-edge text-xs uppercase tracking-wide text-ink-mute">
                  <th scope="col" className="py-2 pr-4">Player</th>
                  <th scope="col" className="py-2 pr-4">Role consistency <Tag kind="OBSERVED" /></th>
                  <th scope="col" className="py-2 pr-4">Top champions (games, win rate) <Tag kind="OBSERVED" /></th>
                  <th scope="col" className="py-2 pr-4">Effective pool <Tag kind="HEURISTIC" /></th>
                  <th scope="col" className="py-2 pr-4">Top tags <Tag kind="OBSERVED" /></th>
                  <th scope="col" className="py-2">Evidence</th>
                </tr>
              </thead>
              <tbody>
                {rf.players.map((p) => (
                  <tr key={p.player_id} className="border-b border-edge/50 align-top">
                    <td className="py-2 pr-4">
                      <div className="font-medium">{p.handle}</div>
                      <div className="text-xs text-ink-mute">
                        {p.primary_role} · n={p.games}
                        {p.exploratory && (
                          <span className="ml-1 rounded border border-warn/50 bg-warn/10 px-1 text-[10px] font-semibold uppercase text-warn">
                            exploratory
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="py-2 pr-4 tabular-nums">{formatPct(p.role_consistency)}</td>
                    <td className="py-2 pr-4 tabular-nums">
                      {(p.pool ?? []).slice(0, 3).map((e) => (
                        <div key={e.champion_id}>
                          {champName(e.champion_id)} ({e.games}, {formatPct(e.win_rate)})
                        </div>
                      ))}
                    </td>
                    <td className="py-2 pr-4 tabular-nums">{formatNum(p.effective_pool_size, 1)}</td>
                    <td className="py-2 pr-4 text-ink-mute">
                      {Object.entries(p.tag_affinity ?? {})
                        .slice(0, 2)
                        .map(([t, v]) => `${t} ${formatPct(v)}`)
                        .join(", ") || "n/a"}
                    </td>
                    <td className="py-2">
                      <EvidenceLink ids={p.evidence_ids ?? []} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
              </div>
          </div>
          {rf.caveats.map((c) => (
            <p key={c} className="text-xs text-ink-faint">{c}</p>
          ))}

          <div className="border-t border-edge pt-3">
            <div className="flex flex-wrap items-center gap-3">
              <label htmlFor="fit-champion" className="text-sm font-medium text-ink-mute">
                Rank players for champion
              </label>
              <select
                id="fit-champion"
                value={championId}
                onChange={(e) => setChampionId(e.target.value)}
                className="rounded-lg border border-edge bg-panel px-3 py-1.5 text-sm text-ink"
              >
                <option value="">Select a champion</option>
                {champs.map((c) => (
                  <option key={c.champion_id} value={c.champion_id}>
                    {c.name}
                  </option>
                ))}
              </select>
              <Tag kind="HEURISTIC" />
              {fitSrc && <span className="text-xs text-ink-faint">source: {fitSrc}</span>}
            </div>
            {error ? (
              <div className="mt-2"><Notice kind="danger">{error}</Notice></div>
            ) : fits ? (
              <ul className="mt-3 space-y-2">
                {fits.map((f) => (
                  <li key={f.player_id} className="rounded-lg border border-edge bg-bg/60 px-3 py-2 text-sm">
                    <div className="flex flex-wrap items-baseline gap-2">
                      <span className="font-medium">{f.handle}</span>
                      <span className="tabular-nums">fit index {f.fit_index.toFixed(2)}</span>
                      <span className="text-xs text-ink-mute">
                        {f.components.map((c) => `${c.name} ${c.value == null ? "n/a" : c.value.toFixed(2)}`).join(" · ")}
                        {" · "}
                        {f.games_on_champion} games on champion
                      </span>
                    </div>
                    {(f.caveats ?? []).slice(-1).map((c) => (
                      <p key={c} className="text-xs text-ink-faint">{c}</p>
                    ))}
                    <EvidenceLink ids={f.evidence_ids ?? []} />
                  </li>
                ))}
                <li className="text-xs text-ink-faint">{fits[0]?.note}</li>
              </ul>
            ) : null}
          </div>
        </div>
      )}
    </Panel>
  );
}
