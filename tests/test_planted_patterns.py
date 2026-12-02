"""Pinned demo patterns (docs/DATA_PROVENANCE.md). SYNTHETIC data only.

The generator plants (a) a recurring opponent pattern the scouting/briefing
layers must surface and (b) a set of contradictory records the quality checker
must catch. These tests keep both halves honest and keep the committed demo
files in sync with the generator.
"""
import json
import sys
import pathlib
from collections import Counter

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from analytics.providers.synthetic import (
    SyntheticProvider, PLANTED_QUALITY_CODES, PATTERN_TEAM_ID, PATTERN_SIGNATURE_CHAMPION,
)
from analytics.macro.tendencies import macro_tendencies
from analytics.briefing import build_briefing
from analytics.validation import fingerprint, quality_report

DEMO = pathlib.Path(__file__).resolve().parents[1] / "data" / "demo"


@pytest.fixture(scope="module")
def ds():
    return SyntheticProvider().load()


def test_default_dataset_stays_clean(ds):
    rep = quality_report(ds)
    assert rep["status"] == "pass" and rep["errors"] == 0


def test_deterministic_with_planted_pattern():
    assert fingerprint(SyntheticProvider().load()) == fingerprint(SyntheticProvider().load())


def test_signature_first_pick_is_planted_and_surfaces(ds):
    played = Counter(s.champion_id for s in ds.stats if s.team_id == PATTERN_TEAM_ID)
    top_champ, top_n = played.most_common(1)[0]
    assert top_champ == PATTERN_SIGNATURE_CHAMPION
    # clearly the most-recorded pick: at least double the runner-up
    assert top_n >= 2 * played.most_common(2)[1][1]
    # the briefing demonstrates it as the team's first signature champion
    b = build_briefing(ds, PATTERN_TEAM_ID)
    sig = [c for c in b.claims if c.section == "Signature champions"]
    assert sig and PATTERN_SIGNATURE_CHAMPION in sig[0].text and sig[0].evidence_ids


def test_herald_first_pattern_surfaces(ds):
    mt = macro_tendencies(ds, PATTERN_TEAM_ID)
    assert mt.objective_priority[0] == "herald"
    herald = next(t for t in mt.objective_tendencies if t.objective == "herald")
    assert herald.first_rate is not None and herald.first_rate >= 0.7
    assert herald.evidence_ids


def test_quality_demo_contradictions_are_caught():
    rep = quality_report(SyntheticProvider().load_quality_demo())
    codes = {i["code"] for i in rep["issues"]}
    assert set(PLANTED_QUALITY_CODES) <= codes
    assert rep["status"] == "fail" and rep["errors"] >= 2


def test_committed_demo_files_match_generator(ds):
    committed = json.loads((DEMO / "quality_report.json").read_text())
    assert committed["dataset_fingerprint"] == fingerprint(ds)
    assert committed["status"] == "pass"
    demo_rep = json.loads((DEMO / "quality_demo_report.json").read_text())
    assert demo_rep == quality_report(SyntheticProvider().load_quality_demo())
