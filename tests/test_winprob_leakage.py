"""Leakage tests for the EXPERIMENTAL win-forecast features: game i must be
described only from games before i. Fabricated records, no OE data needed."""
from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")  # training-time dependencies only: the training
pytest.importorskip("pandas")     # module imports pandas, so skip instead of erroring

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


def test_simultaneous_games_do_not_depend_on_tie_order():
    """Games with an identical timestamp have no knowable order: features must
    not change when they are shuffled (batch read, then update)."""
    import itertools
    recs = _recs(30)
    t = recs[10][0]
    tied = [r[:0] + (t,) + r[1:] for r in recs[10:14]]
    base = recs[:10] + tied + [r for r in recs[14:] if r[0] > t]
    X0, _, st0 = build_features(base)
    X1, _, st1 = build_features(base[:10] + list(reversed(tied)) + base[14:])
    n = 10
    assert np.allclose(sorted(map(tuple, X0[n:n + 4])), sorted(map(tuple, X1[n:n + 4])))
    assert st0[0] == st1[0] and st0[1] == st1[1]
    # tied games never see each other: features equal those from state before t
    Xb, _, _ = build_features(base[:10] + tied[:1] + [])
    assert np.allclose(Xb[10], X0[10])
    Xc, _, _ = build_features(base[:10] + tied[1:2])
    assert np.allclose(Xc[10], X0[11])


def test_public_winprob_copy_matches_trained_artifact():
    root = Path(__file__).resolve().parents[1]
    assert (root / "data/model/winprob_v6.json").read_bytes() == (root / "apps/web/public/data/winprob-v6.json").read_bytes()
