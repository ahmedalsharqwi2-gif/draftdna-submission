import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import type { EChartsOption } from "../components/Chart";
import { useAppData } from "../api/AppDataContext";
import { endpoints } from "../api/client";
import { matchIdFromEvidence } from "../api/bundle";
import type { ScoutingReport } from "@draftdna/contracts";
import { Chart, baseGrid, chartText } from "../components/Chart";
import { DataTag, Empty, Notice, Panel, Spinner, btnGhost } from "../components/ui";

function mmss(s: number): string {
  return `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
}

/**
 * Evidence drill-down: every number in DraftDNA links back to match records.
 * Left: team scouting report (live API GET /teams/{id}/scouting when online).
 * Right: match-level drill-down from the engine bundle - draft sequence,
 * objective timeline, gold curve and player stat lines.
 */
export function Evidence() {
  const { status, bundle } = useAppData();
  const live = status === "live";
  const [params, setParams] = useSearchParams();

  const teams = bundle?.teams ?? [];
  const [teamId, setTeamId] = useState(params.get("team") ?? "");
  const [report, setReport] = useState<ScoutingReport | null>(null);
  const [reportError, setReportError] = useState<string | null>(null);
  const [loadingReport, setLoadingReport] = useState(false);

  const [evInput, setEvInput] = useState("");
  const [matchId, setMatchId] = useState(params.get("match") ?? "");
  const [matchQuery, setMatchQuery] = useState("");

  const selectedTeam = teamId || teams[0]?.team_id || "";
  const label = (bundle?.meta.label ?? "LOADING").toUpperCase();
  const matchBundle = matchId && bundle ? bundle.matches[matchId] : undefined;

  // The report carries one evidence id per finding, so the same match can
  // back several findings and appear many times. Dedupe by match for the
  // chip list; the heading keeps the full evidence-id count.
  const evidenceChips = useMemo(() => {
    if (!report) return [];
    const seen = new Set<string>();
    const items: { key: string; mid: string | null; ev: string }[] = [];
    for (const ev of report.evidence_ids) {
      const mid = matchIdFromEvidence(ev);
      const k = mid ?? ev;
      if (seen.has(k)) continue;
      seen.add(k);
      items.push({ key: k, mid, ev });
    }
    return items;
  }, [report]);

  useEffect(() => {
    if (!live || !selectedTeam) {
      setReport(null);
      return;
    }
    let cancelled = false;
    setLoadingReport(true);
    setReportError(null);
    endpoints
      .scouting(selectedTeam)
      .then((r) => !cancelled && setReport(r))
      .catch((e) => !cancelled && setReportError(e instanceof Error ? e.message : String(e)))
      .finally(() => !cancelled && setLoadingReport(false));
    return () => {
      cancelled = true;
    };
  }, [live, selectedTeam]);

  function jumpToMatch(id: string | null) {
    if (!id) return;
    setMatchId(id);
    setParams((p) => {
      p.set("match", id);
      return p;
    });
  }

  const champName = useMemo(() => {
    const map = new Map((bundle?.champions ?? []).map((c) => [c.champion_id, c.name]));
    return (id: string) => map.get(id) ?? id;
  }, [bundle]);

  const teamName = useMemo(() => {
    const map = new Map(teams.map((t) => [t.team_id, t.name]));
    return (id: string) => map.get(id) ?? id;
  }, [teams]);

  const objectiveOption: EChartsOption | null = useMemo(() => {
    if (!matchBundle) return null;
    const { match, objectives } = matchBundle;
    const sides = [match.blue_team_id, match.red_team_id];
    return {
      backgroundColor: "transparent",
      textStyle: chartText,
      tooltip: {
        backgroundColor: "#121B2E",
        borderColor: "#1F2C46",
        textStyle: { color: "#E6EDF7" },
        formatter: (p: unknown) => {
          const d = (p as unknown as { data: [number, number, string, string] }).data;
          return `${mmss(d[0])} · ${teamName(d[3])}<br/>${d[2].replace(/_/g, " ")}`;
        },
      },
      legend: { data: sides.map(teamName), textStyle: { color: "#94A3B8" }, top: 0 },
      grid: { ...baseGrid, top: 36 },
      xAxis: {
        type: "value",
        axisLabel: { color: "#94A3B8", formatter: (v: number) => mmss(v) },
        splitLine: { lineStyle: { color: "#1F2C46" } },
        name: "game time",
        nameLocation: "middle",
        nameGap: 28,
      },
      yAxis: { show: false, min: 0, max: 1 },
      series: sides.map((side, i) => ({
        name: teamName(side),
        type: "scatter",
        symbolSize: 14,
        itemStyle: { color: i === 0 ? "#22D3EE" : "#8B5CF6" },
        data: objectives
          .filter((o) => o.team_id === side)
          .map((o) => [o.t_s, i === 0 ? 0.35 : 0.65, o.objective, o.team_id]),
      })),
    };
  }, [matchBundle, teamName]);

  const goldOption: EChartsOption | null = useMemo(() => {
    if (!matchBundle) return null;
    const { match, golds } = matchBundle;
    const times = [...new Set(golds.map((g) => g.t_s))].sort((a, b) => a - b);
    const byTeam = (tid: string) =>
      times.map((t) => golds.find((g) => g.t_s === t && g.team_id === tid)?.gold ?? null);
    const blue = byTeam(match.blue_team_id);
    const red = byTeam(match.red_team_id);
    const diff = times.map((_, i) =>
      blue[i] !== null && red[i] !== null ? (blue[i] as number) - (red[i] as number) : null,
    );
    return {
      backgroundColor: "transparent",
      textStyle: chartText,
      tooltip: {
        trigger: "axis",
        backgroundColor: "#121B2E",
        borderColor: "#1F2C46",
        textStyle: { color: "#E6EDF7" },
        formatter: (ps: unknown) => {
          const p = (ps as unknown as { axisValue: number; data: number | null }[])[0];
          const v = p.data;
          return `${mmss(p.axisValue)}<br/>${teamName(match.blue_team_id)} ${
            v === null ? "n/a" : v >= 0 ? `+${v.toLocaleString()}` : v.toLocaleString()
          } gold`;
        },
      },
      grid: baseGrid,
      xAxis: {
        type: "category",
        data: times,
        axisLabel: { color: "#94A3B8", formatter: (v: number) => mmss(v) },
        axisLine: { lineStyle: { color: "#1F2C46" } },
      },
      yAxis: {
        type: "value",
        axisLabel: { color: "#94A3B8" },
        splitLine: { lineStyle: { color: "#1F2C46" } },
        name: "gold diff (blue)",
      },
      series: [
        {
          type: "line",
          data: diff,
          connectNulls: true,
          showSymbol: false,
          lineStyle: { color: "#22D3EE", width: 2 },
          areaStyle: { color: "rgba(34,211,238,0.12)" },
          markLine: {
            silent: true,
            symbol: "none",
            label: { show: false },
            lineStyle: { color: "#64748B", type: "dashed" },
            data: [{ yAxis: 0 }],
          },
        },
      ],
    };
  }, [matchBundle, teamName]);

  // Hooks must run in the same order on every render, so the match list and its filter
  // are computed before the loading return. Computing them after it made a cold load
  // render fewer hooks than the loaded render and threw React error #310.
  const matchList = useMemo(
    () =>
      bundle
        ? Object.values(bundle.matches)
            .map((m) => m.match)
            .sort((a, b) => a.match_id.localeCompare(b.match_id))
        : [],
    [bundle],
  );

  const filteredMatches = useMemo(() => {
    const q = matchQuery.trim().toLowerCase();
    if (!q) return matchList;
    return matchList.filter(
      (m) =>
        m.match_id.toLowerCase().includes(q) ||
        teamName(m.blue_team_id).toLowerCase().includes(q) ||
        teamName(m.red_team_id).toLowerCase().includes(q) ||
        String(m.patch).toLowerCase().includes(q),
    );
  }, [matchList, matchQuery]);

  if (!bundle) return <Spinner label="Loading engine data" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">Evidence drill-down</h1>
          <p className="mt-1 text-sm text-ink-mute">
            From a finding to the match records behind it. Sources, sample sizes and exclusions
            stay visible.
          </p>
        </div>
        <DataTag label={label} extra={live ? "live API + engine bundle" : "engine bundle"} />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel
          title="Scouting report"
          subtitle={
            live
              ? "GET /teams/{id}/scouting on the live API."
              : "Scouting endpoint needs the live API; offline, open a match directly on the right."
          }
          actions={<DataTag label={label} />}
        >
          <div className="mb-3 flex items-center gap-3">
            <label htmlFor="scout-team" className="text-sm text-ink-mute">
              Team
            </label>
            <select
              id="scout-team"
              value={selectedTeam}
              onChange={(e) => setTeamId(e.target.value)}
              className="min-w-0 max-w-full rounded-lg border border-edge bg-bg px-3 py-1.5 text-sm"
            >
              {teams.map((t) => (
                <option key={t.team_id} value={t.team_id}>
                  {t.name}
                </option>
              ))}
            </select>
          </div>
          {!live ? (
            <Empty>
              Static demo build - the scouting report needs the optional API server. Match evidence
              below remains fully browsable from the engine bundle.
            </Empty>
          ) : loadingReport ? (
            <Spinner label="Building scouting report" />
          ) : reportError ? (
            <Notice kind="danger">{reportError}</Notice>
          ) : report ? (
            <div className="space-y-3 text-sm">
              <ul className="list-disc space-y-1.5 pl-5">
                {report.findings.map((f, i) => (
                  <li key={i}>{f}</li>
                ))}
              </ul>
              <div>
                <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-ink-mute">
                  Evidence ids ({report.evidence_ids.length} total, {evidenceChips.length} unique) - click to open the match
                </h3>
                <div className="flex max-h-40 flex-wrap gap-1.5 overflow-y-auto">
                  {evidenceChips.map(({ key, mid, ev }) => {
                    const known = mid && bundle.matches[mid];
                    return (
                      <button
                        key={key}
                        onClick={() => jumpToMatch(mid)}
                        disabled={!known}
                        title={ev}
                        className={`rounded border px-1.5 py-0.5 font-mono text-[10px] ${
                          known
                            ? "border-cyan/40 bg-cyan/10 text-cyan-dim hover:bg-cyan/20"
                            : "cursor-not-allowed border-edge text-ink-faint"
                        }`}
                      >
                        {mid ?? ev.slice(0, 18)}
                      </button>
                    );
                  })}
                </div>
              </div>
              <p className="font-mono text-xs text-ink-faint">
                {report.report_id} · analytics {report.analytics_version} · fp{" "}
                {report.dataset_fingerprint.slice(0, 12)}
              </p>
            </div>
          ) : null}
        </Panel>

        <Panel
          title="Match selector"
          subtitle="Open any match, or paste an evidence id (metric:team:match:ref) to resolve it."
          actions={<DataTag label={label} />}
        >
          <div className="space-y-3">
            <div className="flex flex-wrap gap-2">
              <label htmlFor="match-filter" className="sr-only">
                Filter matches
              </label>
              <input
                id="match-filter"
                type="search"
                value={matchQuery}
                onChange={(e) => setMatchQuery(e.target.value)}
                placeholder="Filter by match id, team or patch"
                className="w-full min-w-0 max-w-full flex-1 rounded-lg border border-edge bg-bg px-3 py-1.5 text-sm sm:w-auto"
              />
              <label htmlFor="match-select" className="sr-only">
                Match
              </label>
              <select
                id="match-select"
                value={matchId}
                onChange={(e) => jumpToMatch(e.target.value)}
                title={matchList.find((m) => m.match_id === matchId)?.match_id}
                className="w-full min-w-0 max-w-full flex-1 rounded-lg border border-edge bg-bg px-3 py-1.5 text-sm sm:w-auto sm:min-w-64"
              >
                <option value="">Choose a match...</option>
                {filteredMatches.map((m) => (
                  <option key={m.match_id} value={m.match_id}>
                    {m.match_id} · {teamName(m.blue_team_id)} vs {teamName(m.red_team_id)} ·{" "}
                    {m.patch}
                  </option>
                ))}
              </select>
            </div>
            <p className="text-xs text-ink-faint">
              {filteredMatches.length} of {matchList.length} matches
            </p>
            <form
              className="flex gap-2"
              onSubmit={(e) => {
                e.preventDefault();
                jumpToMatch(matchIdFromEvidence(evInput.trim()));
              }}
            >
              <label htmlFor="ev-input" className="sr-only">
                Evidence id
              </label>
              <input
                id="ev-input"
                value={evInput}
                onChange={(e) => setEvInput(e.target.value)}
                placeholder="win_rate:TM1:M0001:games"
                className="flex-1 rounded-lg border border-edge bg-bg px-3 py-1.5 font-mono text-xs placeholder:text-ink-faint"
              />
              <button type="submit" className={btnGhost}>
                Resolve
              </button>
            </form>
            {matchId && !matchBundle && (
              <Notice kind="warn">No match record found for {matchId} in this dataset.</Notice>
            )}
          </div>
        </Panel>
      </div>

      {matchBundle && (
        <MatchDetail
          bundle={matchBundle}
          champName={champName}
          teamName={teamName}
          objectiveOption={objectiveOption}
          goldOption={goldOption}
          label={label}
        />
      )}
    </div>
  );
}

function MatchDetail({
  bundle: mb,
  champName,
  teamName,
  objectiveOption,
  goldOption,
  label,
}: {
  bundle: import("../api/bundle").MatchBundle;
  champName: (id: string) => string;
  teamName: (id: string) => string;
  objectiveOption: EChartsOption | null;
  goldOption: EChartsOption | null;
  label: string;
}) {
  const { match } = mb;
  const winner = match.winner_team_id ? teamName(match.winner_team_id) : "no winner recorded";
  return (
    <div className="space-y-4">
      <Panel
        title={`Match ${match.match_id}`}
        subtitle={`Series ${match.series_id}, game ${match.game_number} · patch ${match.patch} · played ${match.played_at}`}
        actions={<DataTag label={label} extra={`source: ${match.source_type}`} />}
      >
        <dl className="grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <dt className="text-xs uppercase tracking-wide text-ink-mute">Blue side</dt>
            <dd className="mt-0.5 font-medium text-cyan-dim">{teamName(match.blue_team_id)}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase tracking-wide text-ink-mute">Red side</dt>
            <dd className="mt-0.5 font-medium text-violet-dim">{teamName(match.red_team_id)}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase tracking-wide text-ink-mute">Winner</dt>
            <dd className="mt-0.5 font-medium">{winner}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase tracking-wide text-ink-mute">Duration</dt>
            <dd className="mt-0.5 tabular-nums">
              {match.duration_s != null ? mmss(match.duration_s) : "n/a"}
            </dd>
          </div>
        </dl>
      </Panel>

      <div className="grid gap-4 lg:grid-cols-2">
        {mb.objectives.length > 0 && <Panel title="Objective timeline" subtitle="Every recorded objective event, by team." actions={<DataTag label={label} />}>
          {objectiveOption && mb.objectives.length > 0 ? (
            <Chart
              option={objectiveOption}
              height={220}
              ariaLabel={`Objective timeline for match ${match.match_id}. ${mb.objectives.length} events.`}
            />
          ) : (
            <Empty>No objective events recorded.</Empty>
          )}
        </Panel>}
        {mb.golds.length > 0 && <Panel title="Gold difference" subtitle="Blue team gold minus red team gold at each snapshot." actions={<DataTag label={label} />}>
          {goldOption && mb.golds.length > 0 ? (
            <Chart
              option={goldOption}
              height={220}
              ariaLabel={`Gold difference curve for match ${match.match_id}.`}
            />
          ) : (
            <Empty>No gold snapshots recorded.</Empty>
          )}
        </Panel>}
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Draft sequence" subtitle="Each team's bans and picks in that team's own recorded order. The step numbers follow the standard competitive sequence: Oracle's Elixir records each team's own order, not the interleaved global order." actions={<DataTag label={label} />}>
          {mb.drafts.length ? (
            <div>
            <div className="max-h-72 overflow-y-auto">
              <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="sticky top-0 bg-panel">
                  <tr className="border-b border-edge text-xs uppercase tracking-wide text-ink-mute">
                    <th scope="col" className="py-1.5 pr-3">Step</th>
                    <th scope="col" className="py-1.5 pr-3">Team</th>
                    <th scope="col" className="py-1.5 pr-3">Action</th>
                    <th scope="col" className="py-1.5">Champion</th>
                  </tr>
                </thead>
                <tbody>
                  {mb.drafts.map((d) => (
                    <tr key={d.order} className="border-b border-edge/50">
                      <td className="py-1.5 pr-3 font-mono text-xs text-ink-faint">{d.order}</td>
                      <td className="py-1.5 pr-3">{teamName(d.team_id)}</td>
                      <td
                        className={`py-1.5 pr-3 font-semibold uppercase text-[11px] ${
                          d.action === "ban" ? "text-danger" : "text-ok"
                        }`}
                      >
                        {d.action}
                      </td>
                      <td className="py-1.5">{champName(d.champion_id)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              </div>
            </div>
            <p className="mt-2 text-xs text-ink-mute">
              The source records each team&apos;s own ban1&ndash;ban5 and pick1&ndash;pick5, not the
              interleaved global order, so the step numbers follow the standard competitive sequence
              (assumed). Team and champion on each row are recorded.
            </p>
            </div>
          ) : (
            <Empty>No draft events recorded.</Empty>
          )}
        </Panel>

        <Panel title="Player stat lines" subtitle="Kills / deaths / assists, gold, damage, vision." actions={<DataTag label={label} />}>
          {mb.stats.length ? (
            <div className="max-h-72 overflow-y-auto">
              <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="sticky top-0 bg-panel">
                  <tr className="border-b border-edge text-xs uppercase tracking-wide text-ink-mute">
                    <th scope="col" className="py-1.5 pr-3">Player</th>
                    <th scope="col" className="py-1.5 pr-3">Role</th>
                    <th scope="col" className="py-1.5 pr-3">Champion</th>
                    <th scope="col" className="py-1.5 pr-3">KDA</th>
                    <th scope="col" className="py-1.5 pr-3">Gold</th>
                    <th scope="col" className="py-1.5">Vision</th>
                  </tr>
                </thead>
                <tbody>
                  {[...mb.stats]
                    .sort((a, b) => a.team_id.localeCompare(b.team_id))
                    .map((s) => (
                      <tr key={s.player_id} className="border-b border-edge/50">
                        <td className="py-1.5 pr-3 font-mono text-xs">{s.player_id}</td>
                        <td className="py-1.5 pr-3 text-ink-mute">{s.role}</td>
                        <td className="py-1.5 pr-3">{champName(s.champion_id)}</td>
                        <td className="py-1.5 pr-3 tabular-nums">
                          {s.kills}/{s.deaths}/{s.assists}
                        </td>
                        <td className="py-1.5 pr-3 tabular-nums">{s.gold.toLocaleString()}</td>
                        <td className="py-1.5 tabular-nums">{s.vision_score}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
              </div>
            </div>
          ) : (
            <Empty>No stat lines recorded.</Empty>
          )}
        </Panel>
      </div>
    </div>
  );
}
