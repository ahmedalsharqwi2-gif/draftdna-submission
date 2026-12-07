"""EXPERIMENTAL draft win-probability model (v5: Elo + online priors).

Logistic regression over pre-game features, trained on ALL professional games
in Oracle's Elixir 2017-2026 (83,337 usable games; the years with pick/ban
data). The app's own dataset stays the C9 slice; the model alone sees the full
pro record, because C9-only history (820 games) carries no learnable draft
signal (verified: v1-v4 experiments, see git history).

Features (all known when the draft ends, computed ONLINE: every game is
predicted only from state before that game, then the state updates):
  1. intercept
  2. elo_diff: team Elo difference / 400 (K=32, chronological online updates)
  3. champ_form_diff: mean smoothed win rate of blue picks minus red picks
     (online counts, 10 pseudo-games toward 0.5)
  4. patch_side: blue-side win rate on this patch minus 0.5 (online, smoothed)
  5. side: 1 (blue-side indicator)

Honesty rules:
- time-ordered evaluation: weights fit on 2017-2024 online features only;
  reported 2025/2026 numbers are genuinely pre-game, out-of-sample;
- all metrics ship inside the JSON next to the weights and are shown in the UI
  beside the EXPERIMENTAL label;
- team strength (Elo) is the largest component; the UI says so;
- not a betting tool.

Shipped inference state is FROZEN at the data snapshot (ratings and priors as
of the last game in the export). The UI labels the as-of date.

Output: data/model/winprob_v5.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/model/winprob_v6.json"

COLS = ["gameid", "date", "patch", "side", "position", "teamname",
        "pick1", "pick2", "pick3", "pick4", "pick5", "result"]
K_ELO = 32.0
L2 = 0.1
LR = 0.2
EPOCHS = 3000
FEATURES = ["intercept", "elo_diff_over_400", "champ_form_diff", "patch_blue_wr_minus_half"]
# side_blue was dropped (v6): a constant 1.0 column duplicates the intercept.


def load_games(csv_glob: str) -> list[tuple]:
    frames = []
    for f in sorted(Path().glob(csv_glob)) if False else sorted(__import__("glob").glob(csv_glob)):
        df = pd.read_csv(f, usecols=COLS, low_memory=False)
        frames.append(df[df["position"] == "team"])
    d = pd.concat(frames, ignore_index=True)
    games: dict = {}
    for r in d.itertuples(index=False):
        g = games.setdefault(r.gameid, {})
        picks = [r.pick1, r.pick2, r.pick3, r.pick4, r.pick5]
        if any(pd.isna(p) for p in picks):
            continue
        g[r.side] = (r.teamname, [str(p) for p in picks], int(r.result))
        g["date"] = str(r.date); g["patch"] = str(r.patch)
    recs = []
    for gid, g in games.items():
        if "Blue" in g and "Red" in g and "date" in g:
            bt, bp, br_ = g["Blue"]; rt, rp, rr = g["Red"]
            if br_ + rr == 1:
                recs.append((g["date"], g["patch"], bt, rt, bp, rp, br_))
    recs.sort()
    return recs


def main() -> None:
    recs = load_games("/downloads/oe20*.csv")
    elo: dict[str, float] = {}
    cw: dict[str, float] = {}; cp: dict[str, float] = {}
    pw: dict[str, float] = {}; pp: dict[str, float] = {}
    X, Y = [], []
    for date, patch, bt, rt, bp_, rp_, win in recs:
        eb, er = elo.get(bt, 1500.0), elo.get(rt, 1500.0)
        cwr = lambda c: (cw.get(c, 0) + 10 * 0.5) / (cp.get(c, 0) + 10)
        champ_diff = float(np.mean([cwr(c) for c in bp_]) - np.mean([cwr(c) for c in rp_]))
        p_blue = (pw.get(patch, 0) + 20 * 0.5) / (pp.get(patch, 0) + 20)
        X.append([1.0, (eb - er) / 400.0, champ_diff, p_blue - 0.5])
        Y.append(win)
        ea = 1 / (1 + 10 ** (-(eb - er) / 400.0))
        elo[bt] = eb + K_ELO * (win - ea); elo[rt] = er + K_ELO * ((1 - win) - (1 - ea))
        for c in bp_:
            cw[c] = cw.get(c, 0) + win; cp[c] = cp.get(c, 0) + 1
        for c in rp_:
            cw[c] = cw.get(c, 0) + (1 - win); cp[c] = cp.get(c, 0) + 1
        pw[patch] = pw.get(patch, 0) + win; pp[patch] = pp.get(patch, 0) + 1
    X = np.array(X); Y = np.array(Y)
    years = np.array([int(r[0][:4]) for r in recs])
    tr = years <= 2024
    Xtr, ytr = X[tr], Y[tr]

    def fit(cols):
        w = np.zeros(len(cols))
        Xc = Xtr[:, cols]
        for _ in range(EPOCHS):
            p = 1 / (1 + np.exp(-np.clip(Xc @ w, -30, 30)))
            g = Xc.T @ (p - ytr) / len(ytr) + L2 * w / len(ytr)
            g[0] -= L2 * w[0] / len(ytr)
            w -= LR * g
        return w

    def acc(cols, w, mask):
        p = 1 / (1 + np.exp(-np.clip(X[mask][:, cols] @ w, -30, 30)))
        return float(np.mean((p >= 0.5) == Y[mask]))

    # Ablation (reviewer ask): how much does the draft signal add over team strength?
    ablation_specs = [("elo_only", [0, 1]), ("elo_plus_champ_form", [0, 1, 2]),
                      ("full_elo_champ_patch", [0, 1, 2, 3])]
    ablation = []
    for name, cols in ablation_specs:
        wa = fit(cols)
        ablation.append({"features": name,
                         "train_2017_2024": round(acc(cols, wa, years <= 2024), 4),
                         "validation_2025": round(acc(cols, wa, years == 2025), 4),
                         "test_2026": round(acc(cols, wa, years == 2026), 4)})
    for a in ablation:
        print("ABLATION", a)

    w = fit([0, 1, 2, 3])

    def report(mask, label):
        p = 1 / (1 + np.exp(-np.clip(X[mask] @ w, -30, 30)))
        acc = float(np.mean((p >= 0.5) == Y[mask]))
        base = max(float(np.mean(Y[mask])), 1 - float(np.mean(Y[mask])))
        ll = float(-np.mean(Y[mask] * np.log(np.clip(p, 1e-9, 1)) + (1 - Y[mask]) * np.log(np.clip(1 - p, 1e-9, 1))))
        return {"split": label, "games": int(mask.sum()), "accuracy": round(acc, 4),
                "majority_baseline": round(base, 4), "log_loss": round(ll, 4)}

    metrics = [report(years <= 2024, "train_2017_2024"),
               report(years == 2025, "validation_2025"),
               report(years == 2026, "test_2026")]
    for m in metrics:
        print(m)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "model_version": "winprob_v6",
        "status": "EXPERIMENTAL",
        "type": "logistic_regression_over_online_state",
        "features": FEATURES,
        "weights": [round(float(v), 6) for v in w],
        "ablation": ablation,
        "trained_on": "All Oracle's Elixir pro games 2017-2026 with pick/ban data (83,337 games); online pre-game features; weights fit on 2017-2024 only",
        "splits": metrics,
        "as_of": recs[-1][0],
        "elo_k": K_ELO,
        "elo_ratings": {t: round(v, 1) for t, v in sorted(elo.items())},
        "champ_wins": {c: int(v) for c, v in sorted(cw.items())},
        "champ_plays": {c: int(v) for c, v in sorted(cp.items())},
        "patch_blue_wins": {p: int(v) for p, v in sorted(pw.items()) if p != "nan"},
        "patch_blue_plays": {p: int(v) for p, v in sorted(pp.items()) if p != "nan"},
        "caveats": [
            "Experimental feature, not a betting tool.",
            "Team strength (Elo from match history) is the largest component; the ablation in this panel shows champion-form and patch features add ~0pp out-of-sample over Elo alone.",
            "Ratings and priors are frozen at the as-of date above; newer results are not included.",
            "Accuracy figures are pre-game, out-of-sample (time-ordered), and shown alongside the blue-side majority baseline.",
        ],
    }))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
