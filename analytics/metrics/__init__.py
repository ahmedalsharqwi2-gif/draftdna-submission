"""Scoring engine: metric definitions and computation (brief sections 8-10).

Every metric has an explicit definition and denominator, and every result
carries EvidenceReference entries that link the number back to match ids.
Missing values stay None; a zero denominator yields value=None plus a caveat,
never a fabricated 0.
"""
from analytics.metrics.definitions import METRICS_VERSION, MetricDefinition, DEFINITIONS, get_definition
from analytics.metrics.compute import (
    MetricResult,
    compute_team_metrics,
    compute_player_metrics,
    compute_all,
)

__all__ = [
    "METRICS_VERSION",
    "MetricDefinition",
    "DEFINITIONS",
    "get_definition",
    "MetricResult",
    "compute_team_metrics",
    "compute_player_metrics",
    "compute_all",
]
