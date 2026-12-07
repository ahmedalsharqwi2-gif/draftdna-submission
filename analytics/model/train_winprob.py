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


def build_features(recs: list[tuple]):
    """ONLINE features: game i is described only from games before i (the state
    updates after the features are read). Returns (X, Y, final_state)."""
    elo: dict[str, float] = {}
    cw: dict[str, float] = {}; cp: dict[str, float] = {}
    pw: dict[str, float] = {}; pp: dict[str, float] = {}
    X, Y = [], []
    # Games with the SAME timestamp have no knowable order (92 such timestamps in
    # the OE export, 3 where one team appears twice): features for every game at a
    # timestamp are read first, then the state updates, so the result does not
    # depend on how ties happen to be sorted.
    i, n = 0, len(recs)
    while i < n:
        j = i
        while j < n and recs[j][0] == recs[i][0]:
            j += 1
        batch = recs[i:j]
        for date, patch, bt, rt, bp_, rp_, win in batch:
            eb, er = elo.get(bt, 1500.0), elo.get(rt, 1500.0)
            cwr = lambda c: (cw.get(c, 0) + 10 * 0.5) / (cp.get(c, 0) + 10)
            champ_diff = float(np.mean([cwr(c) for c in bp_]) - np.mean([cwr(c) for c in rp_]))
            p_blue = (pw.get(patch, 0) + 20 * 0.5) / (pp.get(patch, 0) + 20)
            X.append([1.0, (eb - er) / 400.0, champ_diff, p_blue - 0.5])
            Y.append(win)
        pre = {t: elo.get(t, 1500.0) for g in batch for t in (g[2], g[3])}
        for date, patch, bt, rt, bp_, rp_, win in batch:
            eb, er = pre[bt], pre[rt]
            ea = 1 / (1 + 10 ** (-(eb - er) / 400.0))
            elo[bt] = elo.get(bt, 1500.0) + K_ELO * (win - ea)
            elo[rt] = elo.get(rt, 1500.0) + K_ELO * ((1 - win) - (1 - ea))
            for c in bp_:
                cw[c] = cw.get(c, 0) + win; cp[c] = cp.get(c, 0) + 1
            for c in rp_:
                cw[c] = cw.get(c, 0) + (1 - win); cp[c] = cp.get(c, 0) + 1
            pw[patch] = pw.get(patch, 0) + win; pp[patch] = pp.get(patch, 0) + 1
        i = j
    return np.array(X), np.array(Y), (elo, cw, cp, pw, pp)


def main() -> None:
    recs = load_games("/downloads/oe20*.csv")
    X, Y, (elo, cw, cp, pw, pp) = build_features(recs)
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

    # Reviewer ask (ChatGPT #1284): same-split Brier / log loss / calibration for
    # Elo-only vs full, plus a Cloud9 subset with its sample size.
    def probs(cols, wv, mask):
        return 1 / (1 + np.exp(-np.clip(X[mask][:, cols] @ wv, -30, 30)))

    def brier(pv, yv):
        return float(np.mean((pv - yv) ** 2))

    def logloss(pv, yv):
        return float(-np.mean(yv * np.log(np.clip(pv, 1e-9, 1)) + (1 - yv) * np.log(np.clip(1 - pv, 1e-9, 1))))

    w_elo = fit([0, 1])
    evaluation = {"same_split": {}, "calibration_full_test_2026": [], "cloud9_test_2026": {}}
    for label, mask in (("validation_2025", years == 2025), ("test_2026", years == 2026)):
        yv = Y[mask]
        evaluation["same_split"][label] = {
            "games": int(mask.sum()),
            "constant_0.5": {"brier": 0.25, "log_loss": round(float(np.log(2)), 4)},
            "elo_only": {"brier": round(brier(probs([0, 1], w_elo, mask), yv), 4),
                         "log_loss": round(logloss(probs([0, 1], w_elo, mask), yv), 4)},
            "full": {"brier": round(brier(probs([0, 1, 2, 3], w, mask), yv), 4),
                     "log_loss": round(logloss(probs([0, 1, 2, 3], w, mask), yv), 4)}}
    m26 = years == 2026
    p26, y26 = probs([0, 1, 2, 3], w, m26), Y[m26]
    edges = np.linspace(0.0, 1.0, 11)
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = (p26 >= lo) & ((p26 < hi) if hi < 1.0 else (p26 <= hi))
        if sel.sum():
            evaluation["calibration_full_test_2026"].append(
                {"bin": f"{lo:.1f}-{hi:.1f}", "games": int(sel.sum()),
                 "mean_predicted": round(float(p26[sel].mean()), 4),
                 "observed_blue_win_rate": round(float(y26[sel].mean()), 4)})
    c9_idx = np.array([("Cloud9" == r[2] or "Cloud9" == r[3]) for r in recs])
    c9m = m26 & c9_idx
    if c9m.sum():
        pc = probs([0, 1, 2, 3], w, c9m); yc = Y[c9m]
        evaluation["cloud9_test_2026"] = {
            "games": int(c9m.sum()),
            "accuracy": round(float(np.mean((pc >= 0.5) == yc)), 4),
            "brier": round(brier(pc, yc), 4),
            "note": "small sample; wide uncertainty, not evidence of draft value"}
    # Paired cluster bootstrap (ChatGPT re-review): resample whole series
    # (clusters = same calendar day + same team pair; OE has no series id) and
    # compare Elo-only vs full on the SAME games. 2,000 resamples, fixed seed.
    def paired_ci(mask, label):
        idx = np.where(mask)[0]
        keys = {}
        for k, i in enumerate(idx):
            r = recs[i]
            keys.setdefault((r[0][:10], frozenset((r[2], r[3]))), []).append(k)
        groups = [np.array(v) for v in keys.values()]
        pe, pf, yv = probs([0, 1], w_elo, mask), probs([0, 1, 2, 3], w, mask), Y[mask]
        d_b = (pf - yv) ** 2 - (pe - yv) ** 2
        d_l = (-(yv * np.log(np.clip(pf, 1e-9, 1)) + (1 - yv) * np.log(np.clip(1 - pf, 1e-9, 1)))
               + (yv * np.log(np.clip(pe, 1e-9, 1)) + (1 - yv) * np.log(np.clip(1 - pe, 1e-9, 1))))
        d_a = ((pf >= 0.5) == yv).astype(float) - ((pe >= 0.5) == yv).astype(float)
        rng = np.random.default_rng(7)
        out = {"games": int(mask.sum()), "series_clusters": len(groups), "resamples": 2000}
        for name, d in (("brier_full_minus_elo", d_b), ("log_loss_full_minus_elo", d_l),
                        ("accuracy_full_minus_elo", d_a)):
            sums = np.array([d[g].sum() for g in groups]); cnt = np.array([len(g) for g in groups])
            m = len(groups); bs = []
            for _ in range(2000):
                pick = rng.integers(0, m, m)
                bs.append(sums[pick].sum() / cnt[pick].sum())
            lo, hi = np.percentile(bs, [2.5, 97.5])
            out[name] = {"mean": round(float(d.mean()), 5), "ci95": [round(float(lo), 5), round(float(hi), 5)],
                         "ci_includes_zero": bool(lo <= 0 <= hi)}
        return out
    evaluation["paired_bootstrap"] = {"validation_2025": paired_ci(years == 2025, "v"),
                                      "test_2026": paired_ci(years == 2026, "t")}
    # Elo-only calibration on the 2026 test split.
    pe26 = probs([0, 1], w_elo, m26)
    evaluation["calibration_elo_only_test_2026"] = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = (pe26 >= lo) & ((pe26 < hi) if hi < 1.0 else (pe26 <= hi))
        if sel.sum():
            evaluation["calibration_elo_only_test_2026"].append(
                {"bin": f"{lo:.1f}-{hi:.1f}", "games": int(sel.sum()),
                 "mean_predicted": round(float(pe26[sel].mean()), 4),
                 "observed_blue_win_rate": round(float(y26[sel].mean()), 4)})
    for k, v in evaluation.items():
        print("EVAL", k, v)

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
        "evaluation": evaluation,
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
