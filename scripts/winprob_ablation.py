"""Elo-vs-draft ablation on any entity-JSON directory, with the same fit the demo used.

This is the same measurement as the shipped synthetic ablation (docs/WINPROB_ABLATION.md), pointed at
another dataset: the four-feature online logistic form, fitted on the earliest matches in chronological
order and scored on the remainder, then refitted on intercept + Elo only and scored on the same holdout.
Nothing here writes a model file and nothing ships a weight; it prints a table.

Run:
    python3 scripts/winprob_ablation.py data/demo
    python3 scripts/winprob_ablation.py /path/to/imported/oe/dir [split_fraction]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.train_winprob_synthetic import FEATURES, build, fit, score  # noqa: E402


def load(directory: Path):
    def read(name):
        path = directory / f"{name}.json"
        return json.loads(path.read_text()) if path.exists() else []

    matches, drafts, teams = read("matches"), read("drafts"), read("teams")
    name = {t["team_id"]: t["name"] for t in teams}
    picks: dict[str, dict[str, list[str]]] = {}
    for event in drafts:
        if event["action"] == "pick":
            picks.setdefault(event["match_id"], {}).setdefault(event["team_id"], []).append(event["champion_id"])
    matches.sort(key=lambda m: (m["played_at"], m["match_id"]))
    return matches, picks, name


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    directory = Path(sys.argv[1])
    split = float(sys.argv[2]) if len(sys.argv) > 2 else 0.7
    matches, picks, name = load(directory)
    if not matches:
        print(f"no matches in {directory}")
        return 2
    rows, _elo, *_ = build(matches, picks, name)
    X = np.array([r[2] for r in rows])
    y = np.array([r[3] for r in rows])
    cut = int(len(rows) * split)
    if cut == 0 or cut == len(rows):
        print(f"split {split} leaves an empty train or holdout set on {len(rows)} matches")
        return 2
    w_full = fit(X[:cut], y[:cut])
    w_elo = fit(X[:cut], y[:cut], cols=[0, 1])
    full = score(X[cut:], y[cut:], w_full)
    elo = score(X[cut:], y[cut:], w_elo, cols=[0, 1])
    insample = score(X, y, w_full)
    baseline = float(max(np.mean(y[cut:]), 1 - np.mean(y[cut:])))
    print(f"data: {directory}")
    print(f"matches: {len(rows)}  train: {cut}  holdout: {len(rows) - cut}  blue-side rate overall: {np.mean(y):.4f}")
    print(f"{'':38s} {'accuracy':>9s} {'brier':>9s} {'log loss':>9s}")
    print(f"{'full model (elo + champ + patch)':38s} {full[0]:9.4f} {full[1]:9.5f} {full[2]:9.5f}")
    print(f"{'elo only':38s} {elo[0]:9.4f} {elo[1]:9.5f} {elo[2]:9.5f}")
    print(f"{'always predict the majority side':38s} {baseline:9.4f} {'-':>9s} {'-':>9s}")
    print(f"in sample, all {len(rows)} matches: accuracy {insample[0]:.4f} brier {insample[1]:.5f} log loss {insample[2]:.5f}")
    print(f"features: {', '.join(FEATURES)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
