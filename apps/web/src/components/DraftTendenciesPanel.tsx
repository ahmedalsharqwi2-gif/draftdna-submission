import { Link } from "react-router-dom";
import { useAppData } from "../api/AppDataContext";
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

export function DraftTendenciesPanel({ teamId, label }: { teamId: string; label: string }) {
  const { bundle } = useAppData();
  const t = bundle?.draft_tendencies?.[teamId];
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
          <div className="text-xs text-ink-mute">
            Computed from {t.games} recorded games with draft actions for this team. No
            reason is inferred: the dataset records which champion was picked or banned,
            never why.
          </div>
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
