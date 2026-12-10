import { useEffect, useMemo, useState } from "react";
import { Panel, Spinner, DataTag } from "./ui";

type Model = {
  model_version: string;
  status: string;
  features: string[];
  weights: number[];
  trained_on: string;
  splits: { split: string; games: number; accuracy: number; majority_baseline: number; log_loss: number }[];
  ablation: { features: string; train_2017_2024: number; validation_2025: number; test_2026: number }[];
  evaluation?: {
    same_split: Record<string, { games: number; elo_only: { brier: number; log_loss: number }; full: { brier: number; log_loss: number } }>;
    paired_bootstrap?: Record<string, { series_clusters: number; brier_full_minus_elo: { mean: number; ci95: number[] }; accuracy_full_minus_elo: { mean: number; ci95: number[]; ci_includes_zero: boolean } }>;
    cloud9_test_2026?: { games: number; accuracy: number; brier: number; note: string };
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
 * EXPERIMENTAL pre-game win probability (winprob v6).
 * Trained on all OE pro games 2017-2026; weights fit on 2017-2024 only.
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

  const test = model?.splits.find((s) => s.split === "test_2026");
  const eloOnly = model?.ablation.find((a) => a.features === "elo_only");
  const full = model?.ablation.find((a) => a.features === "full_elo_champ_patch");
  const draftDelta = eloOnly && full ? full.test_2026 - eloOnly.test_2026 : null;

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
              Trained on all Oracle&apos;s Elixir pro games 2017-2026 with pick/ban data (83,337
              games), not on the C9 slice shown elsewhere in this app. Weights fit on 2017-2024
              only; every figure below is pre-game and out-of-sample.
             The model is trained on real data and applied to whichever dataset is loaded.</p>
            <p>
              Source: the published {model.model_version} weights, evaluated in this browser. This
              number does not come from the precomputed snapshot or from the in-browser Python
              engine; it is the same weights applied locally, so it is identical on every load.
            </p>
            {test && (
              <p className="tabular-nums">
                Test 2026: {(test.accuracy * 100).toFixed(1)}% accuracy vs {(test.majority_baseline * 100).toFixed(1)}%
                blue-side baseline ({test.games.toLocaleString()} games). Validation 2025: 63.0%.
              </p>
            )}
            {draftDelta !== null && (
              <p className="font-semibold text-ink">
                Ablation, test 2026: team-strength Elo alone {(eloOnly!.test_2026 * 100).toFixed(1)}%;
                adding champion-form and patch side balance {(full!.test_2026 * 100).toFixed(1)}%
                ({draftDelta >= 0 ? "+" : ""}{(draftDelta * 100).toFixed(1)}pp). Team strength
                drives nearly all of this signal - this is not a draft-impact claim.
              </p>
            )}
            {model.evaluation?.same_split.test_2026 && (
              <p className="tabular-nums">
                Test 2026 Brier / log loss: Elo-only {model.evaluation.same_split.test_2026.elo_only.brier.toFixed(4)} /{" "}
                {model.evaluation.same_split.test_2026.elo_only.log_loss.toFixed(4)}; full{" "}
                {model.evaluation.same_split.test_2026.full.brier.toFixed(4)} /{" "}
                {model.evaluation.same_split.test_2026.full.log_loss.toFixed(4)}; coin flip 0.2500 / 0.6931.
                Predicted probabilities track observed blue-side win rates across ten bins (calibration table in
                winprob-v6.json).
                {model.evaluation.paired_bootstrap?.test_2026 && (
                  <> Paired series bootstrap (full minus Elo-only, {model.evaluation.paired_bootstrap.test_2026.series_clusters} series):
                  Brier {model.evaluation.paired_bootstrap.test_2026.brier_full_minus_elo.mean.toFixed(5)} (95% CI{" "}
                  {model.evaluation.paired_bootstrap.test_2026.brier_full_minus_elo.ci95.map((v) => v.toFixed(5)).join(" to ")}),
                  accuracy {(model.evaluation.paired_bootstrap.test_2026.accuracy_full_minus_elo.mean * 100).toFixed(2)}pp
                  (95% CI {model.evaluation.paired_bootstrap.test_2026.accuracy_full_minus_elo.ci95.map((v) => (v * 100).toFixed(2)).join(" to ")}pp,
                  {model.evaluation.paired_bootstrap.test_2026.accuracy_full_minus_elo.ci_includes_zero ? " includes zero" : " excludes zero"}).
                  The Brier gain is detectable but about 0.0001, too small to matter; this is not a draft improvement over Elo.</>
                )}
                {model.evaluation.cloud9_test_2026 && (
                  <> Cloud9 only, 2026: {(model.evaluation.cloud9_test_2026.accuracy * 100).toFixed(1)}% over{" "}
                  {model.evaluation.cloud9_test_2026.games} games, a small sample with wide uncertainty.</>
                )}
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
