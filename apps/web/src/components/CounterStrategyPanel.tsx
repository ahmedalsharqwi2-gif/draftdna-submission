import { useEffect, useState } from "react";
import { Empty, Panel, Spinner, DataTag } from "./ui";
import { useAppData } from "../api/AppDataContext";

type PickRate = { champion_id: string; games: number; series: number; rate: number; match_ids: string[] };
type BanResponse = {
  champion_id: string; era: string; series_when_banned: number; wins_when_banned: number;
  win_rate_when_banned: number | null; series_when_open: number; wins_when_open: number;
  win_rate_when_open: number | null; match_ids: string[];
};
type Strategy = {
  team_id: string; series_vs_c9: number; fearless_series: number;
  game1_pick_rates: PickRate[]; deep_game_picks: PickRate[]; ban_responses: BanResponse[];
  match_ids: string[];
};
type Bundle = { meta: { label: string; notice: string }; strategies: Strategy[] };

const pct = (v: number | null) => (v === null ? "n/a" : `${(v * 100).toFixed(0)}%`);

/**
 * Counter-strategy panel (hackathon items 2/3): per-opponent draft tendencies
 * vs Cloud9 BY COUNT from the real OE slice - game-1 pick rates, Fearless
 * games 3-5 comfort picks, ban-response records. No modelling.
 */
export function CounterStrategyPanel({ teamId, teamName, label }: { teamId: string; teamName: string; label: string }) {
  const { bundle } = useAppData();
  const champName = (id: string) => bundle?.champions.find((c) => c.champion_id === id)?.name ?? id;
  const [data, setData] = useState<Bundle | null>(null);
  const [failed, setFailed] = useState(false);

  // Public builds serve no real-slice asset: the bundle this panel reads was removed from the
  // repository and the demo on 2026-12-11 (DATA_LICENSES.md). Without the flag the panel is not
  // rendered at all, so the browser never requests a file that is not there.
  const REAL_DEMO = import.meta.env.VITE_REAL_DEMO === "1";

  useEffect(() => {
    if (!REAL_DEMO) return;
    let live = true;
    fetch(`${import.meta.env.BASE_URL}data/counterstrategy-c9.json`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((d: Bundle) => live && setData(d))
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, [REAL_DEMO]);

  if (!REAL_DEMO || failed) return null;
  if (!data)
    return (
      <Panel title="Counter-strategy vs Cloud9" subtitle="Loading opponent tendencies.">
        <Spinner />
      </Panel>
    );

  const s = data.strategies.find((x) => x.team_id === teamId);
  if (teamId === "C9" || !s) return null;
  return (
    <Panel
      title={`Counter-strategy: how ${teamName} drafts vs Cloud9`}
      subtitle={`${data.meta.notice} Opponents shown need at least 3 recorded series vs C9.`}
      actions={<DataTag label={label} />}
    >
      {!s ? (
        <Empty>
          Fewer than 3 recorded series between {teamName} and Cloud9 in this slice, so no honest
          tendency counts to show.
        </Empty>
      ) : (
        <div className="space-y-5 text-sm">
          <p className="text-ink-mute">
            Sample: {s.series_vs_c9} series vs Cloud9 ({s.fearless_series} in the fearless era,
            2025+), {s.match_ids.length} games.
          </p>
          <div>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-ink-mute">
              Game-1 pick rates (fearless era)
            </h3>
            {s.game1_pick_rates.length === 0 ? (
              <Empty>No fearless-era game 1 recorded vs Cloud9.</Empty>
            ) : (
              <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead>
                  <tr className="border-b border-edge text-xs text-ink-mute">
                    <th className="py-1 pr-4 font-medium">Champion</th>
                    <th className="py-1 pr-4 font-medium">Game-1 series rate</th>
                    <th className="py-1 pr-4 font-medium">Series</th>
                    <th className="py-1 font-medium">Games</th>
                  </tr>
                </thead>
                <tbody>
                  {s.game1_pick_rates.slice(0, 8).map((p) => (
                    <tr key={p.champion_id} className="border-b border-edge/50">
                      <td className="py-1.5 pr-4 font-medium">{champName(p.champion_id)}</td>
                      <td className="py-1.5 pr-4 tabular-nums">{pct(p.rate)}</td>
                      <td className="py-1.5 pr-4 tabular-nums">{p.series}</td>
                      <td className="py-1.5 tabular-nums">{p.games}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              </div>
            )}
          </div>
          <div>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-ink-mute">
              Fearless games 3-5 comfort picks
            </h3>
            {s.deep_game_picks.length === 0 ? (
              <Empty>No fearless-era games 3-5 recorded vs Cloud9.</Empty>
            ) : (
              <div className="flex flex-wrap gap-2">
                {s.deep_game_picks.slice(0, 10).map((p) => (
                  <span key={p.champion_id} className="rounded-lg border border-edge bg-bg/60 px-3 py-1.5 tabular-nums">
                    {champName(p.champion_id)} · {pct(p.rate)} ({p.series} series)
                  </span>
                ))}
              </div>
            )}
          </div>
          <div>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-ink-mute">
              Ban response (all-years sample)
            </h3>
            {s.ban_responses.length === 0 ? (
              <Empty>No ban-response record computed.</Empty>
            ) : (
              <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead>
                  <tr className="border-b border-edge text-xs text-ink-mute">
                    <th className="py-1 pr-4 font-medium">Champion</th>
                    <th className="py-1 pr-4 font-medium">C9 record when banned</th>
                    <th className="py-1 font-medium">C9 record when open</th>
                  </tr>
                </thead>
                <tbody>
                  {s.ban_responses.slice(0, 6).map((b) => (
                    <tr key={b.champion_id} className="border-b border-edge/50">
                      <td className="py-1.5 pr-4 font-medium">{champName(b.champion_id)}</td>
                      <td className="py-1.5 pr-4 tabular-nums">
                        {b.wins_when_banned}-{b.series_when_banned - b.wins_when_banned} ({pct(b.win_rate_when_banned)}, {b.series_when_banned} series)
                      </td>
                      <td className="py-1.5 tabular-nums">
                        {b.wins_when_open}-{b.series_when_open - b.wins_when_open} ({pct(b.win_rate_when_open)}, {b.series_when_open} series)
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              </div>
            )}
            <p className="mt-2 text-xs text-ink-faint">
              Records are Cloud9&apos;s series results in this slice when the champion was banned
              away vs left open. Descriptive counts, not a causal claim.
            </p>
          </div>
        </div>
      )}
    </Panel>
  );
}
