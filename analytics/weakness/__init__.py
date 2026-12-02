"""Weakness detector: evidence-linked, heuristic-labelled flags over recorded games."""
from analytics.weakness.model import WeaknessFinding, WeaknessReport, WEAKNESS_VERSION
from analytics.weakness.detector import detect_weaknesses

__all__ = ["WeaknessFinding", "WeaknessReport", "WEAKNESS_VERSION", "detect_weaknesses"]
