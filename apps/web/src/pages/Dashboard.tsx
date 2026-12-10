import { useMemo } from "react";
import type { EChartsOption } from "../components/Chart";
import { useAppData } from "../api/AppDataContext";
import { Chart, baseGrid, chartText } from "../components/Chart";
import { DataTag, Empty, Notice, Panel, Spinner, StatCard, formatPct } from "../components/ui";

export function Skeleton({ w = "w-10" }: { w?: string }) {
  return <span className={`inline-block h-5 ${w} animate-pulse rounded bg-edge/60 align-middle`} aria-label="loading" />;
}

export function Dashboard() {
  const { status, bundle, dataset, health, quality, datasetKind } = useAppData();

  const label =
    status === "live" && dataset ? dataset.label.toUpperCase() : (bundle?.meta.label ?? "LOADING").toUpperCase();

  const counts: Record<string, number> | undefined =
    status === "live" && dataset
      ? dataset.counts
      : bundle
        ? {
            teams: bundle.teams.length,
            players: bundle.players.length,
            champions: bundle.champions.length,
            series: bundle.series.length,
            matches: Object.keys(bundle.matches).length,
          }
        : undefined;

  // Team win rates from engine-computed metrics in the bundle (the API does
  // not expose metrics yet). Each value carries its sample size.
  const winRates = useMemo(() => {
    if (!bundle) return [];
    return bundle.teams
      .map((t) => {
        const metrics = bundle.team_metrics[t.team_id] ?? [];
        const wr = metrics.find((m) => m.metric_id === "win_rate");
        const gp = metrics.find((m) => m.metric_id === "games_played");
        return {
          name: t.name,
          winRate: wr?.value ?? null,
          games: gp?.value ?? 0,
        };
      })
      .sort((a, b) => (b.winRate ?? -1) - (a.winRate ?? -1));
  }, [bundle]);

  // A vertical bar per team crammed 81 rotated names onto one axis and none of them
  // could be read. The chart shows the top 15 as horizontal bars; every team stays in
  // the data table below, and the caption says so.
  // A win rate on one game is arithmetic, not strength, and a descending sort puts those
  // at the top, which made the opening chart read as "everyone wins everything". The chart
  // shows teams with at least MIN_GAMES recorded games, each label carries its game count,
  // and the table below still lists every team with its own denominator.
  const TOP_N = 15;
  const MIN_GAMES = 20;
  const topRates = useMemo(
    () => winRates.filter((r) => r.games >= MIN_GAMES).slice(0, TOP_N),
    [winRates],
  );
  const thinSamples = useMemo(
    () => winRates.filter((r) => r.games < MIN_GAMES).length,
    [winRates],
  );

  const winRateOption: EChartsOption = useMemo(
    () => ({
      backgroundColor: "transparent",
      textStyle: chartText,
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        backgroundColor: "#121B2E",
        borderColor: "#1F2C46",
        textStyle: { color: "#E6EDF7" },
        formatter: (params: unknown) => {
          const p = (params as { dataIndex: number }[])[0];
          const row = topRates[p.dataIndex];
          return `${row.name}<br/>Win rate: ${formatPct(row.winRate)}<br/>Games: ${row.games}`;
        },
      },
      grid: { ...baseGrid, left: 8, right: 56, top: 8, bottom: 8, containLabel: true },
      xAxis: {
        type: "value",
        max: 1,
        axisLabel: { color: "#94A3B8", formatter: (v: number) => `${Math.round(v * 100)}%` },
        splitLine: { lineStyle: { color: "#1F2C46" } },
      },
      yAxis: {
        type: "category",
        inverse: true,
        data: topRates.map((r) => r.name),
        axisLabel: { color: "#94A3B8", width: 150, overflow: "truncate" },
        axisLine: { lineStyle: { color: "#1F2C46" } },
      },
      series: [
        {
          name: "Win rate",
          type: "bar",
          data: topRates.map((r) => (r.winRate === null ? null : +r.winRate.toFixed(4))),
          itemStyle: { color: "#22D3EE", borderRadius: [0, 4, 4, 0] },
          barMaxWidth: 20,
          label: {
            show: true,
            position: "right",
            color: "#E6EDF7",
            fontSize: 11,
            formatter: (o: { dataIndex: number; value: number | null }) =>
              o.value === null
                ? "n/a"
                : `${Math.round(o.value * 100)}% · ${topRates[o.dataIndex]?.games ?? 0} games`,
          },
        },
      ],
    }),
    [topRates],
  );

  if (!bundle && status === "connecting") return <Spinner label="Loading dataset" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">Dashboard</h1>
          <p className="mt-1 text-sm text-ink-mute">
            Data Center: dataset health, quality report and team overview.
          </p>
        </div>
        <DataTag label={label} extra={status === "live" ? "live API" : "static demo"} />
      </div>

      {status === "fallback" && (
        <Notice kind="info">
          Static demo build: running on the bundled in-browser engine, no server needed.{" "}
          {datasetKind === "real"
            ? "Showing the REAL Oracle's Elixir slice: 1,068 pro games involving Cloud9 across 13 seasons, 2014-2026 (source in repo). Switch datasets in the header."
            : datasetKind === "grid"
              ? "LOCAL DEMO: showing the licensed GRID hackathon slice (728 series). Never deployed publicly."
              : "All data is SYNTHETIC demo data."}
        </Notice>
      )}

      {/* Data Center: real quality report. */}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Quality status"
          value={
            quality ? (
              <span className={quality.status === "pass" ? "text-ok" : "text-warn"}>
                {quality.status === "pass" ? "\u2713 " : "\u26A0 "}
                {quality.status}
              </span>
            ) : status === "live" ? (
              "n/a"
            ) : (
              <span className="text-ok">{"\u2713"} pass</span>
            )
          }
          hint={quality ? `${quality.errors} errors, ${quality.warnings} warnings` : bundle?.meta.quality ? `bundled report: ${bundle.meta.quality.errors} errors, ${bundle.meta.quality.warnings} warnings` : undefined}
        />
        <StatCard
          label="Matches"
          value={counts?.matches ?? (bundle ? "n/a" : <Skeleton />)}
          hint={counts?.series != null ? `${counts.series} series` : bundle ? "n/a" : <Skeleton w="w-16" />}
        />
        <StatCard
          label="Teams"
          value={counts?.teams ?? (bundle ? "n/a" : <Skeleton />)}
          hint={counts?.players != null ? `${counts.players} players` : bundle ? "n/a" : <Skeleton w="w-20" />}
        />
        <StatCard
          label="Champions"
          value={counts?.champions ?? (bundle ? "n/a" : <Skeleton />)}
          hint={datasetKind === "synthetic" ? "Named 'Champion NN' - fictional demo set" : "Real champion names from pro play"}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel
          title="Team win rates"
          subtitle="Engine-computed from recorded matches (analytics metrics, win_rate). Index from observed results, not a prediction."
          actions={<DataTag label={label} extra="engine metrics" />}
        >
          {winRates.length ? (
            <>
              <Chart
                option={winRateOption}
                height={Math.max(260, topRates.length * 26 + 40)}
                ariaLabel={`Bar chart of win rate for the top ${topRates.length} of ${winRates.length} teams with at least ${MIN_GAMES} recorded games. ${topRates
                  .map((r) => `${r.name} ${formatPct(r.winRate)}`)
                  .join(", ")}`}
              />
              <p className="mt-2 text-xs text-ink-faint">
                Top {topRates.length} of {winRates.length} teams by win rate, best first, among the{" "}
                {winRates.length - thinSamples} teams with at least {MIN_GAMES} recorded games. Each label carries its
                game count: 100% on 7 games and 100% on 70 games are not the same claim. The data table below has every
                team, including the {thinSamples} with fewer than {MIN_GAMES} games.
              </p>
              <details className="mt-3">
                <summary className="cursor-pointer text-xs text-ink-mute hover:text-ink">
                  Data table
                </summary>
                <div className="overflow-x-auto">
              <table className="mt-2 w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-edge text-xs uppercase tracking-wide text-ink-mute">
                      <th scope="col" className="py-1.5 pr-4">Team</th>
                      <th scope="col" className="py-1.5 pr-4">Win rate</th>
                      <th scope="col" className="py-1.5">Games</th>
                    </tr>
                  </thead>
                  <tbody>
                    {winRates.map((r) => (
                      <tr key={r.name} className="border-b border-edge/50">
                        <td className="py-1.5 pr-4">{r.name}</td>
                        <td className="py-1.5 pr-4 tabular-nums">{formatPct(r.winRate)}</td>
                        <td className="py-1.5 tabular-nums">{r.games}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              </details>
            </>
          ) : (
            <Empty>No team metrics available.</Empty>
          )}
        </Panel>

        <Panel
          title="Quality report"
          subtitle={
            status === "live"
              ? "From GET /quality on the live API."
              : "From the bundled dataset report (static demo build)."
          }
          actions={<DataTag label={label} />}
        >
          <QualityPanel />
        </Panel>
      </div>

      <Panel title="Service" subtitle="Live API health (GET /health).">
        {status === "live" && health ? (
          <dl className="grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <dt className="text-xs uppercase tracking-wide text-ink-mute">Status</dt>
              <dd className="mt-0.5 font-medium text-ok">{health.status}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase tracking-wide text-ink-mute">Analytics version</dt>
              <dd className="mt-0.5 font-mono">{health.analytics_version}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase tracking-wide text-ink-mute">Scouting engine</dt>
              <dd className="mt-0.5">{health.scouting_mock ? "mock (labelled)" : "real"}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase tracking-wide text-ink-mute">Draft engine</dt>
              <dd className="mt-0.5">{health.draft_mock ? "mock (labelled)" : "real"}</dd>
            </div>
          </dl>
        ) : (
          <Empty>
            {status === "connecting"
              ? "Checking API health..."
              : "Static demo build (no server). The bundled data above is unaffected."}
          </Empty>
        )}
      </Panel>
    </div>
  );
}

function QualityPanel() {
  const { status, quality, bundle } = useAppData();

  // Offline: use the quality report the generator computed over the active bundle.
  const report = status === "live" ? quality : null;
  const bundledQ = bundle?.meta.quality;
  const unsupported =
    report?.unsupported_metrics ??
    bundledQ?.unsupported_metrics ??
    (bundle
      ? [
          "position heatmaps (no PositionEvent in dataset)",
          "ward clears (no VisionEvent in dataset)",
        ]
      : []);
  const issues = report?.issues ?? bundledQ?.issues ?? [];

  return (
    <div className="space-y-4 text-sm">
      <div>
        <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-ink-mute">
          Unsupported metrics (shown disabled, with reason)
        </h3>
        <ul className="space-y-1.5">
          {unsupported.map((u) => (
            <li
              key={u}
              className="flex items-center gap-2 rounded-lg border border-edge bg-bg/60 px-3 py-2 text-ink-faint"
              aria-disabled="true"
            >
              <span aria-hidden="true">{"\u26D4"}</span>
              <span className="line-through decoration-ink-faint/60">{u.split(" (")[0]}</span>
              <span className="text-xs">({u.split(" (")[1]?.replace(/\)$/, "") ?? "not in dataset"})</span>
            </li>
          ))}
        </ul>
      </div>
      {issues.length > 0 ? (
        <div>
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-ink-mute">
            Issues ({issues.length})
          </h3>
          <ul className="max-h-56 space-y-1.5 overflow-y-auto">
            {issues.map((i, idx) => (
              <li key={idx} className="rounded-lg border border-edge bg-bg/60 px-3 py-2">
                <span
                  className={`mr-2 inline-block rounded px-1.5 text-[10px] font-bold uppercase ${
                    i.severity === "error" ? "bg-danger/15 text-danger" : "bg-warn/15 text-warn"
                  }`}
                >
                  {i.severity}
                </span>
                <span className="font-mono text-xs text-ink-mute">{i.code}</span>{" "}
                {i.message}
                {i.ref && <span className="ml-1 font-mono text-xs text-ink-faint">[{i.ref}]</span>}
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <p className="text-ink-faint">No issues reported. All quality checks passed.</p>
      )}
      {report?.dataset_fingerprint && (
        <p className="font-mono text-xs text-ink-faint">
          fingerprint {report.dataset_fingerprint.slice(0, 16)}... · analytics{" "}
          {report.analytics_version}
        </p>
      )}
    </div>
  );
}
