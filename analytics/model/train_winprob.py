"""EXPERIMENTAL draft win-probability model (v1).

Plain logistic regression trained on the REAL Oracle's Elixir C9 slice
(1,068 games, 2014-2026), draft-only features:

- intercept
- side: 1 if blue side (blue-side advantage is real in pro play)
- per champion-tag pick-count difference (blue picks minus red picks)

No team identity, no player identity, no result-derived features: the model
only sees what is known when the draft ends. Trained with plain numpy
gradient descent (no new dependency), L2 regularization.

Honesty rules:
- time-ordered split: train on 2014-2024, validation on 2025, test on 2026,
  so reported accuracy is genuinely out-of-sample;
- all metrics are written into the exported JSON next to the weights and are
  shown in the UI beside the EXPERIMENTAL label;
- this is not a betting tool and is labelled as such.

Output: data/model/winprob_v1.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from analytics.providers.jsondir import JsonDirProvider
from analytics.schemas import DataSourceType

DATA = ROOT / "data/real/c9_2014_2026"
OUT = ROOT / "data/model/winprob_v1.json"

L2 = 1.0
LR = 0.05
EPOCHS = 4000


def season_of(match_id: str) -> int:
    # use the played_at date (yyyy-mm-dd) year
    return int(str(match_id)[:4])


def build_features(ds) -> tuple[list[str], np.ndarray, np.ndarray, np.ndarray]:
    tags = sorted({t for c in ds.champions for t in c.tags})
    champ_tags = {c.champion_id: c.tags for c in ds.champions}
    rows, y, seasons = [], [], []
    for m in ds.matches:
        if m.winner_team_id is None:
            continue
        picks_blue = [e.champion_id for e in ds.drafts
                      if e.match_id == m.match_id and e.action == "pick" and e.team_id == m.blue_team_id]
        picks_red = [e.champion_id for e in ds.drafts
                     if e.match_id == m.match_id and e.action == "pick" and e.team_id == m.red_team_id]
        if len(picks_blue) != 5 or len(picks_red) != 5:
            continue  # incomplete draft record; skip honestly
        vec = [1.0, 1.0]  # intercept, side=blue indicator
        for t in tags:
            vec.append(sum(t in champ_tags.get(c, []) for c in picks_blue)
                       - sum(t in champ_tags.get(c, []) for c in picks_red))
        rows.append(vec)
        y.append(1.0 if m.winner_team_id == m.blue_team_id else 0.0)
        seasons.append(int(str(m.played_at)[:4]))
    return ["intercept", "side_blue"] + [f"tagdiff:{t}" for t in tags], \
        np.array(rows), np.array(y), np.array(seasons)


def logloss(w, X, y) -> float:
    z = np.clip(X @ w, -30, 30)
    p = 1 / (1 + np.exp(-z))
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def main() -> None:
    ds = JsonDirProvider(DATA, DataSourceType.PUBLIC_DATASET).load()
    names, X, y, seasons = build_features(ds)
    print(f"games used: {len(y)} of {len(ds.matches)} (complete drafts, known winner)")

    tr, va, te = seasons <= 2024, seasons == 2025, seasons == 2026
    Xtr, ytr = X[tr], y[tr]
    w = np.zeros(X.shape[1])
    for _ in range(EPOCHS):
        p = 1 / (1 + np.exp(-np.clip(Xtr @ w, -30, 30)))
        grad = Xtr.T @ (p - ytr) / len(ytr) + L2 * w / len(ytr)
        grad[0] -= L2 * w[0] / len(ytr)  # don't regularize intercept
        w -= LR * grad

    def report(mask, label):
        p = 1 / (1 + np.exp(-np.clip(X[mask] @ w, -30, 30)))
        acc = float(np.mean((p >= 0.5) == y[mask]))
        base = max(float(np.mean(y[mask])), 1 - float(np.mean(y[mask])))
        return {"split": label, "games": int(mask.sum()), "accuracy": round(acc, 4),
                "majority_baseline": round(base, 4), "log_loss": round(logloss(w, X[mask], y[mask]), 4)}

    metrics = [report(tr, "train_2014_2024"), report(va, "validation_2025"), report(te, "test_2026")]
    for m in metrics:
        print(m)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "model_version": "winprob_v1",
        "status": "EXPERIMENTAL",
        "type": "logistic_regression",
        "features": names,
        "weights": [round(float(v), 6) for v in w],
        "trained_on": "Oracle's Elixir C9 games 2014-2026, draft-only features",
        "splits": metrics,
        "caveats": [
            "Experimental feature. Accuracy is modest and shown above; treat output as a rough estimate, not a prediction to rely on.",
            "Draft-only inputs: side and champion-tag composition. No team/player identity, no in-game data.",
            "Trained on Cloud9's games 2014-2026 (Oracle's Elixir). Not a betting tool.",
        ],
    }, indent=2))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()

# Coverage note (verified 2026-12-07): Oracle's Elixir has no pick/ban data for
# 2014-2016, so 248 of 1,068 games are excluded; the model trains on 820 games
# (2017-2026). v1 finding: draft-only tag features yield test-2026 accuracy
# 55.1%, equal to the blue-side majority baseline - the model adds no signal
# over "always pick blue". v2 candidate: per-champion one-hot diffs.
