import { useEffect, useMemo, useState } from "react";
import { Panel, Spinner, DataTag } from "./ui";

type Model = {
  model_version: string;
  status: string;
  features: string[];
  weights: number[];
  trained_on: string;
  splits: { split: string; games: number }[];
  ablation: { features: string; train: number; test_holdout: number; brier_holdout: number }[];
  evaluation?: {
    holdout: {
      games: number;
      full: { accuracy: number; brier: number; log_loss: number };
      elo_only: { accuracy: number; brier: number; log_loss: number };
      blue_side_baseline_accuracy: number;
    };
    in_sample?: { games: number; accuracy: number; brier: number; log_loss: number };
  };
  as_of: string;
  elo_k: number;
  elo_ratings: Record<string, number>;
  patch_blue_wins: Record<string, number>;
  patch_blue_plays: Record<string, number>;
  caveats: string[];
};

const sigmoid = (z: number) => 1 / (1 + Math.exp(-Math.max(-30, Math.min(30, z))));

function latestPatchTerm(m: Model): { patch: string; term: number } {
  const patches = Object.keys(m.patch_blue_plays)
    .filter((k) => /^\d+(\.\d+)?$/.test(k))
    .sort((a, b) => a.localeCompare(b, undefined, { numeric: true }));
  const patch = patches[patches.length - 1];
  const wr = ((m.patch_blue_wins[patch] ?? 0) + 20 * 0.5) / ((m.patch_blue_plays[patch] ?? 0) + 20);
  return { patch, term: wr - 0.5 };
}

/**
 * EXPERIMENTAL pre-game win probability (winprob_syn-1).
 * Fitted on the SYNTHETIC demo set only (59 matches; weights fit on the first 41, scored on the
 * remaining 18). The earlier model fitted on licensed data was removed with that data.
 * Ablated: Elo alone carries the signal, draft-form features add ~0pp -
 * the UI says so plainly. Champion-form term is neutral in the lab because
 * the shared used-champion list does not attribute picks to a side.
 */
export function WinprobPanel({
  teamAName,
  teamBName,
  label,
}: {
  teamAName: string;
  teamBName: string;
  label: string;
}) {
  const [model, setModel] = useState<Model | null>(null);
  const [failed, setFailed] = useState(false);
  const [blueIsA, setBlueIsA] = useState(true);

  useEffect(() => {
    let live = true;
    fetch(`${import.meta.env.BASE_URL}data/winprob-v6.json`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((d: Model) => live && setModel(d))
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, []);

  const result = useMemo(() => {
    if (!model) return null;
    const blueName = blueIsA ? teamAName : teamBName;
    const redName = blueIsA ? teamBName : teamAName;
    const eloB = model.elo_ratings[blueName] ?? 1500;
    const eloR = model.elo_ratings[redName] ?? 1500;
    const { patch, term: patchTerm } = latestPatchTerm(model);
    const [intercept, wElo, , wPatch] = model.weights; // champ-form term neutral (0) in the lab
    const z = intercept + wElo * ((eloB - eloR) / 400) + wPatch * patchTerm;
    return {
      blueName, redName, eloB, eloR, patch,
      pBlue: sigmoid(z),
      eloUnknown: !(blueName in model.elo_ratings) || !(redName in model.elo_ratings),
    };
  }, [model, blueIsA, teamAName, teamBName]);

  if (failed) return null;

  const hold = model?.evaluation?.holdout;
  const draftDelta = hold ? hold.full.accuracy - hold.elo_only.accuracy : null;

  return (
    <Panel
      title="Pre-game win probability (EXPERIMENTAL)"
      subtitle="Logistic regression over online pre-game state. Honest framing: read the ablation note below before trusting this."
      actions={<DataTag label={label} extra={model ? model.model_version : undefined} />}
    >
      {!model || !result ? (
        <Spinner />
      ) : (
        <div className="space-y-4 text-sm">
          <div className="flex flex-wrap items-center gap-3">
            <span className="text-xs text-ink-mute">Blue side:</span>
            {[true, false].map((isA) => (
              <button
                key={String(isA)}
                onClick={() => setBlueIsA(isA)}
                className={`rounded-lg border px-3 py-1.5 text-sm ${
                  blueIsA === isA ? "border-cyan-dim bg-cyan-dim/15 font-semibold" : "border-edge bg-bg/60"
                }`}
              >
                {isA ? teamAName : teamBName}
              </button>
            ))}
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="rounded-lg border border-edge bg-bg/60 p-4 text-center">
              <div className="text-2xl font-bold tabular-nums">{(result.pBlue * 100).toFixed(1)}%</div>
              <div className="text-xs text-ink-mute">{result.blueName} (blue) - Elo {result.eloB.toFixed(0)}</div>
            </div>
            <div className="rounded-lg border border-edge bg-bg/60 p-4 text-center">
              <div className="text-2xl font-bold tabular-nums">{((1 - result.pBlue) * 100).toFixed(1)}%</div>
              <div className="text-xs text-ink-mute">{result.redName} (red) - Elo {result.eloR.toFixed(0)}</div>
            </div>
          </div>
          {result.eloUnknown && (
            <p className="text-xs text-warn">
              One or both teams are missing from the rating table and use the default 1500 rating.
            </p>
          )}
          <div className="rounded-lg border border-edge bg-bg/40 p-3 text-xs text-ink-mute space-y-1.5">
            <p>
              Fitted on the SYNTHETIC demo set only: {hold ? hold.games + 41 : 59} matches, six
              fictional teams, champions named &quot;Champion NN&quot;. Weights fit on the first 41
              matches; the numbers below are scored on the remaining {hold ? hold.games : 18}. This
              is far too small a sample to claim forecasting skill, and the panel says so rather
              than dressing it up.</p>
            <p>
              Source: the published {model.model_version} weights, evaluated in this browser. This
              number does not come from the precomputed snapshot or from the in-browser Python
              engine; it is the same weights applied locally, so it is identical on every load.
            </p>
            {hold && (
              <p className="tabular-nums">
                Holdout: {(hold.full.accuracy * 100).toFixed(1)}% accuracy on {hold.games} games
                against a {(hold.blue_side_baseline_accuracy * 100).toFixed(1)}% blue-side baseline.
                Brier {hold.full.brier.toFixed(4)}, log loss {hold.full.log_loss.toFixed(4)}; a coin
                flip scores 0.2500 / 0.6931.
              </p>
            )}
            {draftDelta !== null && (
              <p className="font-semibold text-ink">
                Ablation on the same holdout: Elo alone {(hold!.elo_only.accuracy * 100).toFixed(1)}%,
                adding champion-form and patch side balance {(hold!.full.accuracy * 100).toFixed(1)}%
                ({draftDelta >= 0 ? "+" : ""}{(draftDelta * 100).toFixed(1)}pp). The draft features
                add nothing measurable here, and on this sample the model does not beat the
                blue-side baseline at all.
              </p>
            )}
            <p>
              Champion-form term is neutral in this lab view: the shared used-champion list does
              not attribute picks to a side, so no draft state enters the number above. Patch side
              balance uses patch {result.patch} (latest in the data, as of {model.as_of}).
            </p>
            <ul className="list-disc pl-4">
              {model.caveats.map((c, i) => (
                <li key={i}>{c}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </Panel>
  );
}
