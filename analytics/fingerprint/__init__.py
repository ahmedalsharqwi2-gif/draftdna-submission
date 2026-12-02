"""Tactical fingerprint: a per-team style vector built from metric results.

Axes are normalized across the teams in the dataset (min-max), so a
fingerprint is always relative to the competition in the loaded data.
Every axis keeps the evidence ids of the metric results it was built from.
"""
from analytics.fingerprint.fingerprint import (
    FINGERPRINT_VERSION,
    FingerprintAxis,
    TacticalFingerprint,
    build_fingerprint,
    build_fingerprints,
)

__all__ = [
    "FINGERPRINT_VERSION",
    "FingerprintAxis",
    "TacticalFingerprint",
    "build_fingerprint",
    "build_fingerprints",
]
