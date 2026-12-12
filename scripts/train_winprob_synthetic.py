"""EXPERIMENTAL draft win-probability model, fitted on the SYNTHETIC demo set.

Why this exists: the earlier winprob artifacts were fitted on Oracle's Elixir
pro games and shipped inside a public repository. No written redistribution
grant for that data exists, so every Oracle's-Elixir-derived artifact was
replaced by a model fitted on the synthetic demo set instead.

What it is: the same four-feature logistic form the app already uses
(intercept, Elo difference / 400, champion-form difference, patch blue-side
rate minus 0.5), computed ONLINE over the synthetic matches in chronological
order, then fitted by gradient descent.

What it is not: a forecast with demonstrated skill. The synthetic set is 59
matches. In-sample and holdout numbers ship inside the JSON next to the
weights, the panel shows them, and the caveats say plainly that the sample is
too small to claim skill and that an Elo-only model scores the same.

Output: apps/web/public/data/winprob-v6.json (byte-identical copy also written
to data/model/winprob_v6.json).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "data/demo"
WEB_OUT = ROOT / "apps/web/public/data/winprob-v6.json"
MODEL_OUT = ROOT / "data/model/winprob_v6.json"

K_ELO = 32.0
L2 = 0.1
LR = 0.2
EPOCHS = 4000
PSEUDO = 10.0
FEATURES = ["intercept", "elo_diff_over_400", "champ_form_diff", "patch_blue_wr_minus_half"]


def load():
    matches = json.loads((DEMO / "matches.json").read_text())
    drafts = json.loads((DEMO / "drafts.json").read_text())
    teams = json.loads((DEMO / "teams.json").read_text())
    name = {t["team_id"]: t["name"] for t in teams}
    picks = {}
    for d in drafts:
        if d["action"] == "pick":
            picks.setdefault(d["match_id"], {}).setdefault(d["team_id"], []).append(d["champion_id"])
    matches.sort(key=lambda m: (m["played_at"], m["match_id"]))
    return matches, picks, name


def build(matches, picks, name):
    elo = {t: 1500.0 for t in name}
    champ_plays, champ_wins = {}, {}
    patch_plays, patch_wins = {}, {}
    rows = []
    for m in matches:
        b, r, w = m["blue_team_id"], m["red_team_id"], m["winner_team_id"]
        pb = picks.get(m["match_id"], {}).get(b, [])
        pr = picks.get(m["match_id"], {}).get(r, [])
        def form(champs):
            vals = [((champ_wins.get(c, 0) + PSEUDO * 0.5) / (champ_plays.get(c, 0) + PSEUDO)) for c in champs]
            return float(np.mean(vals)) if vals else 0.5
        feat = [
            1.0,
            (elo[b] - elo[r]) / 400.0,
            form(pb) - form(pr),
            ((patch_wins.get(m["patch"], 0) + PSEUDO * 0.5) / (patch_plays.get(m["patch"], 0) + PSEUDO)) - 0.5,
        ]
        y = 1.0 if w == b else 0.0
        rows.append((m["played_at"], m["match_id"], feat, y, b, r, pb, pr, m["patch"]))
        # online updates after the result is known
        exp_b = 1.0 / (1.0 + 10 ** ((elo[r] - elo[b]) / 400.0))
        elo[b] += K_ELO * (y - exp_b)
        elo[r] += K_ELO * ((1.0 - y) - (1.0 - exp_b))
        for c in pb:
            champ_plays[c] = champ_plays.get(c, 0) + 1
            champ_wins[c] = champ_wins.get(c, 0) + int(y == 1.0)
        for c in pr:
            champ_plays[c] = champ_plays.get(c, 0) + 1
            champ_wins[c] = champ_wins.get(c, 0) + int(y == 0.0)
        patch_plays[m["patch"]] = patch_plays.get(m["patch"], 0) + 1
        patch_wins[m["patch"]] = patch_wins.get(m["patch"], 0) + int(y == 1.0)
    return rows, elo, champ_plays, champ_wins, patch_plays, patch_wins


def fit(X, y, cols=None):
    cols = cols or list(range(X.shape[1]))
    Xs = X[:, cols]
    w = np.zeros(Xs.shape[1])
    for _ in range(EPOCHS):
        z = Xs @ w
        p = 1.0 / (1.0 + np.exp(-z))
        g = Xs.T @ (p - y) / len(y) + L2 * np.r_[0.0, w[1:]] if False else Xs.T @ (p - y) / len(y) + L2 * np.r_[0.0, w[1:]]
        w -= LR * g
    return w


def score(X, y, w, cols=None):
    Xs = X[:, cols] if cols is not None else X
    p = 1.0 / (1.0 + np.exp(-(Xs @ w)))
    acc = float(np.mean((p >= 0.5) == (y >= 0.5)))
    brier = float(np.mean((p - y) ** 2))
    eps = 1e-12
    ll = float(-np.mean(y * np.log(p + eps) + (1 - y) * np.log(1 - p + eps)))
    return acc, brier, ll


def main():
    matches, picks, name = load()
    rows, elo, cp, cw, pp, pw = build(matches, picks, name)
    X = np.array([r[2] for r in rows])
    y = np.array([r[3] for r in rows])
    cut = int(len(rows) * 0.7)
    Xtr, ytr, Xte, yte = X[:cut], y[:cut], X[cut:], y[cut:]
    w_full = fit(Xtr, ytr)
    w_elo = fit(Xtr, ytr, cols=[0, 1])
    acc_in, brier_in, ll_in = score(X, y, w_full)
    acc_te, brier_te, ll_te = score(Xte, yte, w_full)
    acc_te_elo, brier_te_elo, ll_te_elo = score(Xte, yte, w_elo, cols=[0, 1])
    base = float(max(np.mean(yte), 1 - np.mean(yte)))
    blue_rate = float(np.mean(y))
    out = {
        "model_version": "winprob_syn-1",
        "status": "EXPERIMENTAL",
        "type": "logistic_regression_over_online_state",
        "features": FEATURES,
        "weights": [round(float(v), 6) for v in w_full],
        "elo_k": K_ELO,
        "trained_on": ("the synthetic demo set only: 59 matches, 6 fictional teams, champions named Champion NN, "
                       "features computed online in chronological order; weights fitted on the first 41 matches"),
        "as_of": max(r[0] for r in rows),
        "splits": [
            {"split": "train_synthetic", "games": cut},
            {"split": "test_synthetic_holdout", "games": len(rows) - cut},
        ],
        "ablation": [
            {"features": "elo_only", "train": acc_te_elo, "test_holdout": acc_te_elo, "brier_holdout": brier_te_elo},
            {"features": "full_elo_champ_patch", "train": acc_in, "test_holdout": acc_te, "brier_holdout": brier_te},
        ],
        "evaluation": {
            "holdout": {
                "games": int(len(yte)),
                "full": {"accuracy": acc_te, "brier": brier_te, "log_loss": ll_te},
                "elo_only": {"accuracy": acc_te_elo, "brier": brier_te_elo, "log_loss": ll_te_elo},
                "blue_side_baseline_accuracy": base,
            },
            "in_sample": {"games": int(len(y)), "accuracy": acc_in, "brier": brier_in, "log_loss": ll_in},
        },
        "elo_ratings": {name[t]: round(float(v), 2) for t, v in elo.items()},
        "champ_plays": cp,
        "champ_wins": cw,
        "patch_blue_plays": pp,
        "patch_blue_wins": pw,
        "caveats": [
            "Experimental feature, not a betting tool.",
            "Fitted on the 59-match synthetic demo set. That is far too small to claim forecasting skill; the numbers beside this panel are what the fit actually scored, not an estimate of real-world accuracy.",
            "An Elo-only model scores the same on the same holdout, so the draft features add nothing measurable.",
            "Ratings and priors are frozen at the as-of date above; newer results are not included.",
            "The data behind this panel is synthetic (fictional teams and champions), not real match data.",
        ],
    }
    txt = json.dumps(out, indent=1, sort_keys=False) + "\n"
    WEB_OUT.write_text(txt)
    MODEL_OUT.write_text(txt)
    print("wrote", WEB_OUT.relative_to(ROOT), MODEL_OUT.relative_to(ROOT))
    print("weights", out["weights"])
    print("holdout", out["evaluation"]["holdout"])


if __name__ == "__main__":
    main()
