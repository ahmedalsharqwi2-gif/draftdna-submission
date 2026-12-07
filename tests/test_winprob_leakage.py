"""Leakage tests for the EXPERIMENTAL win-forecast features: game i must be
described only from games before i. Fabricated records, no OE data needed."""
from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")  # training-time dependency only

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analytics.model.train_winprob import build_features  # noqa: E402


def _recs(n: int = 60, seed: int = 3):
    rnd = random.Random(seed)
    teams = [f"T{i}" for i in range(6)]
    champs = [f"C{i}" for i in range(20)]
    out = []
    for i in range(n):
        bt, rt = rnd.sample(teams, 2)
        out.append((f"2025-01-{1 + i // 3:02d}T{i % 3:02d}", f"15.{1 + i // 20}", bt, rt,
                    rnd.sample(champs, 5), rnd.sample(champs, 5), rnd.randint(0, 1)))
    out.sort()
    return out


def test_flipping_a_future_result_never_changes_earlier_features():
    recs = _recs()
    X0, _, _ = build_features(recs)
    for k in (10, 30, 59):
        flipped = list(recs)
        d = flipped[k]
        flipped[k] = d[:6] + (1 - d[6],)
        X1, _, _ = build_features(flipped)
        # features of games 0..k are identical (game k's own result is only
        # visible to games AFTER k)
        assert np.array_equal(X0[: k + 1], X1[: k + 1]), f"leak at flip {k}"


def test_first_game_uses_priors_only():
    X, _, _ = build_features(_recs())
    assert X[0, 1] == 0.0 and abs(X[0, 2]) < 1e-12 and abs(X[0, 3]) < 1e-12


def test_dropping_all_future_games_does_not_change_earlier_features():
    recs = _recs()
    Xf, _, _ = build_features(recs)
    Xp, _, _ = build_features(recs[:25])
    assert np.array_equal(Xf[:25], Xp)


def test_own_result_changes_later_features_so_the_test_has_power():
    recs = _recs()
    X0, _, _ = build_features(recs)
    d = recs[5]
    flipped = list(recs); flipped[5] = d[:6] + (1 - d[6],)
    X1, _, _ = build_features(flipped)
    assert not np.array_equal(X0[6:], X1[6:])
