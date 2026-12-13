import { useMemo, useState } from "react";
import type { EChartsOption } from "../components/Chart";
import { Link } from "react-router-dom";
import { useAppData } from "../api/AppDataContext";
import { RosterFitPanel } from "../components/RosterFitPanel";
import { CounterStrategyPanel } from "../components/CounterStrategyPanel";
import { BriefingPanels } from "../components/BriefingPanels";
import { WeaknessPanel } from "../components/WeaknessPanel";
import { DraftTendenciesPanel } from "../components/DraftTendenciesPanel";
import { Chart, baseGrid, chartText } from "../components/Chart";
import { DataTag, Empty, Notice, Panel, Spinner, formatPct } from "../components/ui";
import { useNarrow } from "../lib/useNarrow";

const AXIS_LABELS: Record<string, string> = {
  early_aggression: "Early aggression",
  objective_control: "Objective control",
  tempo: "Tempo",
  side_bias: "Side bias (blue-leaning)",
  form: "Form (win rate)",
  first_move: "First to objectives",
  conversion: "Objective conversion",
};

/** Narrow screens: the same axis names, wrapped so the canvas never clips them.
 *  The full name still reaches the tooltip, the data table and the aria-label. */
function wrapAxisName(name: string): string {
  const [head, ...tail] = name.split(" (");
  const paren = tail.length ? `\n(${tail.join(" (")}` : "";
  const words = head.split(" ");
  const wrappedHead = words.length > 1 ? `${words[0]}\n${words.slice(1).join(" ")}` : head;
  return wrappedHead + paren;
}

/** Axes are 0..1 heuristic indices except side_bias (-1..1); normalize for display. */
function displayValue(axis: string, v: number | null): number | null {
  if (v === null) return null;
  return axis === "side_bias" ? (v + 1) / 2 : v;
}

/** Tooltip/table text: side_bias shows its raw signed value, other axes read as 0-1 indices. */
function rawLabel(axis: string, v: number | null): string {
  if (v === null) return "n/a";
  return axis === "side_bias" ? v.toFixed(2) : formatPct(v);
}

export function TeamRadar() {
  const { status, bundle } = useAppData();
  const teams = bundle?.teams ?? [];
  const [teamId, setTeamId] = useState<string>("");

  const selected = teamId || teams.find((t) => t.team_id === "C9")?.team_id || teams[0]?.team_id || "";
  const fp = bundle?.fingerprints[selected];
  // Counts behind the side split, so the percentage can be read against its sample.
  const sideCounts = useMemo(() => {
    const ms = bundle ? Object.values(bundle.matches).map((x) => x.match) : [];
    const mine = ms.filter((m) => m.blue_team_id === selected || m.red_team_id === selected);
    const blue = mine.filter((m) => m.blue_team_id === selected);
    const red = mine.filter((m) => m.red_team_id === selected);
    return {
      blueGames: blue.length,
      blueWins: blue.filter((m) => m.winner_team_id === selected).length,
      redGames: red.length,
      redWins: red.filter((m) => m.winner_team_id === selected).length,
      total: mine.length,
    };
  }, [bundle, selected]);

  const macro = bundle?.macro[selected];
  const team = teams.find((t) => t.team_id === selected);
  const label = (bundle?.meta.label ?? "LOADING").toUpperCase();

  const gamesPlayed = useMemo(() => {
    if (!bundle || !selected) return 0;
    const gp = (bundle.team_metrics[selected] ?? []).find((m) => m.metric_id === "games_played");
    return gp?.value ?? 0;
  }, [bundle, selected]);

  const leagueAvg = useMemo(() => {
    if (!bundle) return {} as Record<string, number | null>;
    const out: Record<string, number | null> = {};
    for (const axis of Object.keys(AXIS_LABELS)) {
      const vals = bundle.teams
        .map((t) => bundle.fingerprints[t.team_id]?.axes[axis]?.value ?? null)
        .filter((v): v is number => v !== null);
      out[axis] = vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null;
    }
    return out;
  }, [bundle]);

  const narrow = useNarrow();
  const axes = Object.keys(AXIS_LABELS);
  const isReal = (bundle?.meta.source_type ?? "") === "public_dataset";
  const missingAxes = fp ? axes.filter((a) => (fp.axes[a]?.value ?? null) === null) : [];

  const radarOption: EChartsOption = useMemo(() => {
    const teamVals = axes.map((a) => displayValue(a, fp?.axes[a]?.value ?? null) ?? 0);
    const avgVals = axes.map((a) => displayValue(a, leagueAvg[a] ?? null) ?? 0);
    return {
      backgroundColor: "transparent",
      textStyle: chartText,
      legend: {
        data: [team?.name ?? selected, "League average"],
        textStyle: { color: "#94A3B8" },
        bottom: 0,
      },
      tooltip: {
        backgroundColor: "#121B2E",
        borderColor: "#1F2C46",
        textStyle: { color: "#E6EDF7" },
        // side_bias is plotted normalized ((v+1)/2); the tooltip shows raw values.
        formatter: () =>
          axes
            .map(
              (a) =>
                `${AXIS_LABELS[a]}: ${rawLabel(a, fp?.axes[a]?.value ?? null)}` +
                ` (avg ${rawLabel(a, leagueAvg[a] ?? null)})`,
            )
            .join("<br/>"),
      },
      radar: {
        indicator: axes.map((a) => ({ name: AXIS_LABELS[a], min: 0, max: 1 })),
        axisName: {
          color: "#94A3B8",
          fontSize: narrow ? 10 : 12,
          formatter: narrow ? (name: string) => wrapAxisName(name) : undefined,
        },
        splitLine: { lineStyle: { color: "#1F2C46" } },
        splitArea: { areaStyle: { color: ["transparent", "rgba(31,44,70,0.25)"] } },
        axisLine: { lineStyle: { color: "#1F2C46" } },
        radius: narrow ? "46%" : "62%",
        center: ["50%", "50%"],
      },
      series: [
        {
          type: "radar",
          data: [
            {
              value: teamVals,
              name: team?.name ?? selected,
              lineStyle: { color: "#22D3EE", width: 2 },
              itemStyle: { color: "#22D3EE" },
              areaStyle: { color: "rgba(34,211,238,0.18)" },
            },
            {
              value: avgVals,
              name: "League average",
              lineStyle: { color: "#8B5CF6", width: 2, type: "dashed" },
              itemStyle: { color: "#8B5CF6" },
              areaStyle: { color: "rgba(139,92,246,0.08)" },
            },
          ],
        },
      ],
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fp, leagueAvg, selected, team?.name, narrow]);

  const pickStyleOption: EChartsOption = useMemo(() => {
    const entries = Object.entries(fp?.pick_style ?? {}).sort((a, b) => b[1] - a[1]);
    return {
      backgroundColor: "transparent",
      textStyle: chartText,
      tooltip: {
        backgroundColor: "#121B2E",
        borderColor: "#1F2C46",
        textStyle: { color: "#E6EDF7" },
        formatter: (p: unknown) => `${(p as { name: string }).name}: ${formatPct((p as { value: number }).value)}`,
      },
      grid: { ...baseGrid, left: 8 },
      xAxis: {
        type: "value",
        max: (v: { max: number }) => Math.max(0.3, Math.ceil(v.max * 10) / 10),
        axisLabel: { color: "#94A3B8", formatter: (v: number) => `${Math.round(v * 100)}%` },
        splitLine: { lineStyle: { color: "#1F2C46" } },
      },
      yAxis: {
        type: "category",
        data: entries.map(([k]) => k),
        axisLabel: { color: "#94A3B8" },
        axisLine: { lineStyle: { color: "#1F2C46" } },
      },
      series: [
        {
          type: "bar",
          data: entries.map(([, v]) => +v.toFixed(4)),
          itemStyle: { color: "#8B5CF6", borderRadius: [0, 4, 4, 0] },
          barMaxWidth: 18,
        },
      ],
    };
  }, [fp]);

  if (!bundle) return <Spinner label="Loading engine data" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">Team Radar</h1>
          <p className="mt-1 text-sm text-ink-mute">
            Tactical fingerprint and macro tendencies. Heuristic indices from observed matches,
            not probabilities.
          </p>
        </div>
        <DataTag label={label} extra="engine metrics" />
      </div>

      {status === "fallback" && (
        <Notice kind="info">
          Radar and macro data come from the analytics engine over the bundled {label} dataset;
          these views are identical online or offline.
        </Notice>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <label htmlFor="team-select" className="text-sm font-medium text-ink-mute">
          Team
        </label>
        <select
          id="team-select"
          value={selected}
          onChange={(e) => setTeamId(e.target.value)}
          className="rounded-lg border border-edge bg-panel px-3 py-1.5 text-sm text-ink"
        >
          {teams.map((t) => (
            <option key={t.team_id} value={t.team_id}>
              {t.name} ({t.team_id})
            </option>
          ))}
        </select>
        {gamesPlayed < 10 ? (
          <span className="inline-flex items-center gap-1 rounded border border-warn/50 bg-warn/10 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-warn">
            exploratory · n={gamesPlayed}
          </span>
        ) : (
          <span className="text-xs text-ink-faint">n={gamesPlayed} games</span>
        )}
        <Link
          to={`/evidence?team=${encodeURIComponent(selected)}`}
          className="text-sm text-cyan-dim underline underline-offset-2 hover:text-cyan"
        >
          Open scouting evidence
        </Link>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel
          title="Tactical fingerprint"
          subtitle="Heuristic indices 0-1 (side bias normalized from -1..1). Index, not probability."
          actions={<DataTag label={label} extra={`fp v${fp?.fingerprint_version ?? "?"}`} />}
        >
          {fp ? (
            <>
              <Chart
                option={radarOption}
                height={narrow ? 400 : 340}
                ariaLabel={`Radar chart of tactical fingerprint for ${team?.name}. ${axes
                  .map((a) => `${AXIS_LABELS[a]} ${rawLabel(a, fp.axes[a]?.value ?? null)}`)
                  .join(", ")}`}
              />
              <details className="mt-2">
                <summary className="cursor-pointer text-xs text-ink-mute hover:text-ink">
                  Data table (screen-reader alternative)
                </summary>
                <div className="overflow-x-auto">
              <table className="mt-2 w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-edge text-xs uppercase tracking-wide text-ink-mute">
                      <th scope="col" className="py-1.5 pr-4">Axis</th>
                      <th scope="col" className="py-1.5 pr-4">{team?.name}</th>
                      <th scope="col" className="py-1.5">League avg</th>
                    </tr>
                  </thead>
                  <tbody>
                    {axes.map((a) => (
                      <tr key={a} className="border-b border-edge/50">
                        <td className="py-1.5 pr-4">{AXIS_LABELS[a]}</td>
                        <td className="py-1.5 pr-4 tabular-nums">
                          {rawLabel(a, fp.axes[a]?.value ?? null)}
                        </td>
                        <td className="py-1.5 tabular-nums">
                          {rawLabel(a, leagueAvg[a] ?? null)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              </details>
              {missingAxes.length > 0 && (
                <p className="mt-2 rounded border border-edge/60 bg-panel px-2 py-1.5 text-xs text-ink-mute">
                  No data for {missingAxes.map((a) => AXIS_LABELS[a]).join(", ")}:{" "}
                  {isReal
                    ? "not in Oracle's Elixir - this public dataset carries no objective/gold timeline events. Nothing was estimated to fill them."
                    : "not present in this dataset. Nothing was estimated to fill them."}
                </p>
              )}
            </>
          ) : (
            <Empty>No fingerprint computed for this team.</Empty>
          )}
        </Panel>

        <Panel
          title="Pick style"
          subtitle="Share of the team's picks by champion tag."
          actions={<DataTag label={label} />}
        >
          {fp && Object.keys(fp.pick_style).length ? (
            <Chart
              option={pickStyleOption}
              height={340}
              ariaLabel={`Bar chart of pick style for ${team?.name}.`}
            />
          ) : (
            <Empty>
              Pick style needs champion tags (role/archetype labels). The real Oracle&apos;s Elixir
              data carries no tags, so this panel has no honest data to show here. Open the
              SYNTHETIC demo dataset to see how the panel works with tagged champions.
            </Empty>
          )}
          {fp?.summary && <p className="mt-3 text-sm text-ink-mute">{fp.summary}</p>}
        </Panel>
      </div>

      <Panel
        title="Macro tendencies"
        subtitle="Patch-aware objective shares and first-take rates. Win conversion is observed, not predictive."
        actions={<DataTag label={label} extra={`macro v${macro?.macro_version ?? "?"}`} />}
      >
        {macro ? (
          <div className="space-y-4">
            <div className="flex flex-wrap gap-x-8 gap-y-2 text-sm">
              <p>
                <span className="text-ink-mute">Objective priority: </span>
                {macro.objective_priority.join(" > ") || "n/a"}
              </p>
              <p>
                <span className="text-ink-mute">Preferred side: </span>
                {macro.preferred_side} (blue {formatPct(macro.blue_win_rate)} on {sideCounts.blueWins} of{" "}
                {sideCounts.blueGames} games, red {formatPct(macro.red_win_rate)} on {sideCounts.redWins} of{" "}
                {sideCounts.redGames} games)
              </p>
              <p>
                <span className="text-ink-mute">First blood win conversion: </span>
                {macro.first_blood_win_conversion === null
                  ? "no recorded first-blood events in this slice"
                  : formatPct(macro.first_blood_win_conversion)}
              </p>
            </div>
            <div className="overflow-x-auto">
              <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-edge text-xs uppercase tracking-wide text-ink-mute">
                    <th scope="col" className="py-2 pr-4">Objective</th>
                    <th scope="col" className="py-2 pr-4">Share</th>
                    <th scope="col" className="py-2 pr-4">First-take rate</th>
                    <th scope="col" className="py-2 pr-4">Win conversion</th>
                    <th scope="col" className="py-2 pr-4">Matches</th>
                    <th scope="col" className="py-2">Patches</th>
                  </tr>
                </thead>
                <tbody>
                  {macro.objective_tendencies.map((t) => (
                    <tr key={t.objective} className="border-b border-edge/50">
                      <td className="py-2 pr-4 font-medium">{t.objective.replace(/_/g, " ")}</td>
                      <td className="py-2 pr-4 tabular-nums">{formatPct(t.share)}</td>
                      <td className="py-2 pr-4 tabular-nums">{formatPct(t.first_rate)}</td>
                      <td className="py-2 pr-4 tabular-nums">{formatPct(t.win_conversion)}</td>
                      <td className="py-2 pr-4 tabular-nums">{t.matches_with_events}</td>
                      <td className="py-2 text-ink-mute">
                        {t.patches.slice(-8).join(", ")}
                        {t.patches.length > 8 ? ` (+${t.patches.length - 8} earlier)` : ""}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              </div>
            </div>
            {macro.patch_splits.length > 0 && (
              <div>
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-ink-mute">
                  Patch splits
                </h3>
                <div className="flex flex-wrap gap-2">
                  {macro.patch_splits.map((p) => (
                    <span
                      key={p.patch}
                      className="rounded-lg border border-edge bg-bg/60 px-3 py-1.5 text-sm tabular-nums"
                    >
                      <span className="font-mono text-cyan-dim">{p.patch}</span> · {p.wins}/{p.games} wins (
                      {formatPct(p.win_rate)})
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : (
          <Empty>No macro tendencies computed for this team.</Empty>
        )}
      </Panel>

      <RosterFitPanel teamId={selected} label={label} />

      <CounterStrategyPanel teamId={selected} teamName={team?.name ?? selected} label={label} />

      <BriefingPanels teamId={selected} label={label} />
      <DraftTendenciesPanel teamId={selected} label={label} />
      <WeaknessPanel teamId={selected} label={label} />
    </div>
  );
}
