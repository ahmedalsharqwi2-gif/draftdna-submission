import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useAppData } from "../api/AppDataContext";
import type { WebBundle } from "../api/bundle";
import { DataTag, Empty, Panel, SampleNote } from "./ui";

/**
 * Opponent draft tendencies, computed from recorded draft actions only.
 *
 * Four coach questions the product could not answer before: what an opponent
 * opens with, what they ban, what they pick straight after an opposing ban,
 * and what they pick in a game 3 they entered 2-0 up. Every number carries its
 * denominator and opens the matches behind it. Where the recorded data holds
 * no repeated behaviour, the panel says so instead of showing a rate.
 */

function MatchLinks({ ids }: { ids: string[] }) {
  const shown = ids.slice(0, 6);
  return (
    <span className="inline-flex flex-wrap gap-1">
      {shown.map((m) => (
        <Link
          key={m}
          to={`/evidence?match=${encodeURIComponent(m)}`}
          className="rounded border border-edge px-1 text-[10px] text-ink-mute hover:border-cyan/50 hover:text-cyan-dim"
        >
          {m}
        </Link>
      ))}
      {ids.length > shown.length && (
        <span className="text-[10px] text-ink-mute">+{ids.length - shown.length}</span>
      )}
    </span>
  );
}

function CountTable({
  rows,
  denominator,
  championName,
  caption,
  empty,
}: {
  rows: { champion_id: string; times: number; match_ids: string[] }[];
  denominator: number;
  championName: (id: string) => string;
  caption: string;
  empty: string;
}) {
  return (
    <div>
      <div className="mb-1 text-xs text-ink-mute">{caption}</div>
      {rows.length === 0 ? (
        <div className="text-xs text-ink-mute">{empty}</div>
      ) : (
        <table className="w-full text-xs">
          <thead>
            <tr className="text-left text-ink-mute">
              <th className="py-1 font-normal">Champion</th>
              <th className="py-1 font-normal">Count</th>
              <th className="py-1 font-normal">Share</th>
              <th className="py-1 font-normal">Matches</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.champion_id} className="border-t border-edge/60">
                <td className="py-1">{championName(r.champion_id)}</td>
                <td className="py-1 tabular-nums">
                  {r.times} / {denominator}
                </td>
                <td className="py-1 tabular-nums">
                  {denominator ? `${Math.round((r.times / denominator) * 100)}%` : "-"}
                </td>
                <td className="py-1">
                  <MatchLinks ids={r.match_ids} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function teamSeries(bundle: WebBundle | null | undefined, teamId: string) {
  if (!bundle) return [] as { series_id: string; opponent_id: string; played_at: string }[];
  const firstPlayed: Record<string, string> = {};
  for (const m of Object.values(bundle.matches ?? {})) {
    const rec = m.match;
    if (!rec?.series_id) continue;
    if (teamId !== rec.blue_team_id && teamId !== rec.red_team_id) continue;
    const cur = firstPlayed[rec.series_id];
    if (!cur || rec.played_at < cur) firstPlayed[rec.series_id] = rec.played_at;
  }
  const opponent: Record<string, string> = {};
  for (const s of bundle.series ?? []) {
    opponent[s.series_id] = s.team_a_id === teamId ? s.team_b_id : s.team_a_id;
  }
  return Object.keys(firstPlayed)
    .sort((a, b) => (firstPlayed[a] === firstPlayed[b]
      ? a.localeCompare(b)
      : firstPlayed[a] < firstPlayed[b] ? -1 : 1))
    .map((sid) => ({ series_id: sid, opponent_id: opponent[sid] ?? "", played_at: firstPlayed[sid] }));
}

export function DraftTendenciesPanel({ teamId, label }: { teamId: string; label: string }) {
  const { bundle } = useAppData();
  const [targetSeries, setTargetSeries] = useState("");
  const series = useMemo(() => teamSeries(bundle, teamId), [bundle, teamId]);
  const t = targetSeries
    ? bundle?.draft_tendencies_by_series?.[teamId]?.[targetSeries]
    : bundle?.draft_tendencies?.[teamId];
  const teamName = (id: string) =>
    bundle?.teams.find((x) => x.team_id === id)?.name ?? id;
  const championName = (id: string) =>
    bundle?.champions.find((c) => c.champion_id === id)?.name ?? id;

  return (
    <Panel
      title="Opponent draft tendencies"
      actions={<DataTag label={label} extra="draft actions only" />}
    >
      {!t ? (
        <Empty>No recorded draft actions for this team in the loaded dataset.</Empty>
      ) : (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-2 text-xs text-ink-mute">
            <label htmlFor="draft-target-series">Preparing for a series?</label>
            <select
              id="draft-target-series"
              data-testid="draft-target-series"
              value={targetSeries}
              onChange={(e) => setTargetSeries(e.target.value)}
              className="rounded-lg border border-edge bg-panel px-2 py-1 text-xs text-ink"
            >
              <option value="">All matches (retrospective, no cutoff)</option>
              {series.map((s) => (
                <option key={s.series_id} value={s.series_id}>
                  Before {s.series_id}
                  {s.opponent_id ? ` vs ${teamName(s.opponent_id)}` : ""}
                </option>
              ))}
            </select>
          </div>
          {t.games === 0 ? (
            <div className="text-xs text-ink-mute">
              No match for this team before {targetSeries}, so there is nothing to report
              yet. Empty result, not a zero.
            </div>
          ) : (
            <div className="text-xs text-ink-mute">
              Computed from {t.games} recorded games with draft actions for this team. No
              reason is inferred: the dataset records which champion was picked or banned,
              never why.
            </div>
          )}
          {t.window_note && (
            <div className="text-xs text-ink-mute" data-testid="draft-window">
              {t.window_note}
              {t.excluded_match_ids && t.excluded_match_ids.length > 0 && (
                <> Excluded matches: {t.excluded_match_ids.slice(0, 6).join(", ")}
                  {t.excluded_match_ids.length > 6 && ` +${t.excluded_match_ids.length - 6}`}.</>
              )}
            </div>
          )}

          <CountTable
            rows={t.opening_picks}
            denominator={t.games}
            championName={championName}
            caption={`Opens with (first pick of the game, per game). Highest repeat: ${t.opening_repeat_max} of ${t.games} games.`}
            empty="No picks recorded."
          />
          {t.opening_repeat_max <= 2 && t.games > 0 && (
            <div className="text-xs text-ink-mute">
              No opening pick repeats more than {t.opening_repeat_max} times across{" "}
              {t.games} games. The list is frequency in this dataset, not a habit.
            </div>
          )}

          <CountTable
            rows={t.ban_targets}
            denominator={t.games}
            championName={championName}
            caption="Bans (per game, so shares can sum past 100%)."
            empty="No bans recorded."
          />

          <div>
            <div className="mb-1 text-xs text-ink-mute">
              Answer to an opposing ban (the pick on the turn straight after the other
              team banned). {t.ban_response_turns} such turns examined; only pairs that
              repeat are shown.
            </div>
            {t.ban_responses.length === 0 ? (
              <div className="text-xs text-ink-mute">
                No answer repeats: every champion this team picked after an opposing ban
                appeared once in {t.ban_response_turns} turns. Nothing here is a response
                pattern.
              </div>
            ) : (
              <table className="w-full text-xs">
                <thead>
                  <tr className="text-left text-ink-mute">
                    <th className="py-1 font-normal">Opponent banned</th>
                    <th className="py-1 font-normal">They picked</th>
                    <th className="py-1 font-normal">Count</th>
                    <th className="py-1 font-normal">Matches</th>
                  </tr>
                </thead>
                <tbody>
                  {t.ban_responses.map((r) => (
                    <tr
                      key={`${r.banned_champion_id}>${r.pick_champion_id}`}
                      className="border-t border-edge/60"
                    >
                      <td className="py-1">{championName(r.banned_champion_id)}</td>
                      <td className="py-1">{championName(r.pick_champion_id)}</td>
                      <td className="py-1 tabular-nums">{r.times}</td>
                      <td className="py-1">
                        <MatchLinks ids={r.match_ids} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          <div>
            <div className="mb-1 text-xs text-ink-mute">
              Game 3 after a 2-0 series lead.
            </div>
            {t.game3_with_two_game_lead.length === 0 ? (
              <div className="text-xs text-ink-mute">
                No series in this dataset where this team led 2-0 after two games, so
                there is no game-3 pick to show. Empty result, not a zero.
              </div>
            ) : (
              <div className="space-y-1">
                <div className="text-xs text-ink-mute">
                  {t.game3_with_two_game_lead_series.length} series (
                  {t.game3_with_two_game_lead_series.join(", ")}). Example, not a rate.
                </div>
                <div className="flex flex-wrap gap-2 text-xs">
                  {t.game3_with_two_game_lead.map((r) => (
                    <span key={r.champion_id} className="rounded border border-edge px-2 py-1">
                      {championName(r.champion_id)} <MatchLinks ids={r.match_ids} />
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div>
            <div className="mb-1 text-xs text-ink-mute">Game length (recorded duration).</div>
            {t.game_length.games === 0 ? (
              <div className="text-xs text-ink-mute">No durations recorded.</div>
            ) : (
              <div className="flex flex-wrap items-baseline gap-4 text-xs">
                <span>
                  mean{" "}
                  <span className="tabular-nums text-ink">
                    {Math.round((t.game_length.mean_s ?? 0) / 60)}m{" "}
                    {Math.round((t.game_length.mean_s ?? 0) % 60)}s
                  </span>
                </span>
                <span>
                  median{" "}
                  <span className="tabular-nums text-ink">
                    {Math.round((t.game_length.median_s ?? 0) / 60)}m{" "}
                    {Math.round((t.game_length.median_s ?? 0) % 60)}s
                  </span>
                </span>
                <span>
                  range{" "}
                  <span className="tabular-nums text-ink">
                    {Math.round((t.game_length.min_s ?? 0) / 60)}m -{" "}
                    {Math.round((t.game_length.max_s ?? 0) / 60)}m
                  </span>
                </span>
                <SampleNote n={t.game_length.games} />
              </div>
            )}
          </div>

          <ul className="space-y-1 text-[11px] text-ink-mute">
            {t.caveats.map((c) => (
              <li key={c}>- {c}</li>
            ))}
          </ul>
        </div>
      )}
    </Panel>
  );
}
