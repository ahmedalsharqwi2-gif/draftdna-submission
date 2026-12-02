"""Briefing tests. All data is SYNTHETIC."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
import pytest
from analytics.briefing import (build_briefing, validate_briefing, to_markdown, to_html,
                                Claim, BriefingError)
from analytics.draft import DraftEngine
from analytics.providers.synthetic import SyntheticProvider


@pytest.fixture(scope="module")
def ds():
    return SyntheticProvider().load()


@pytest.fixture(scope="module")
def b(ds):
    return build_briefing(ds, "TM1")


def test_every_claim_has_resolvable_evidence(b):
    for c in b.claims:
        if c.label != "NOT_COMPUTABLE":
            assert c.evidence_ids
        assert all(e in b.evidence for e in c.evidence_ids)


def test_sections_present(b):
    secs = {c.section for c in b.claims}
    assert {"Scouting", "Signature champions", "Draft suggestions"} <= secs


def test_heuristic_wording_kept(b):
    heur = [c for c in b.claims if c.label == "HEURISTIC"]
    assert heur
    for c in heur:
        assert "probab" in (c.text + " ".join(c.caveats)).lower()


def test_deterministic(ds):
    assert build_briefing(ds, "TM1").model_dump() == build_briefing(ds, "TM1").model_dump()


def test_synthetic_badge_in_exports(b):
    assert b.synthetic
    assert "SYNTHETIC DATA" in to_markdown(b)
    assert "SYNTHETIC DATA" in to_html(b)


def test_markdown_lists_evidence_ids(b):
    md = to_markdown(b)
    for c in b.claims[:5]:
        for e in c.evidence_ids[:1]:
            assert e in md
    assert "## Evidence appendix" in md


def test_html_escapes(ds):
    b = build_briefing(ds, "TM1")
    b2 = b.model_copy(update={"team_name": "<script>alert(1)</script>"})
    out = to_html(b2)
    assert "<script>alert" not in out and "&lt;script&gt;" in out


def test_claim_without_evidence_rejected(b):
    bad = b.model_copy(update={"claims": b.claims + [
        Claim(claim_id="X", section="Scouting", text="x", label="DESCRIPTIVE")]})
    with pytest.raises(BriefingError):
        validate_briefing(bad)
    with pytest.raises(BriefingError):
        to_markdown(bad)


def test_dangling_evidence_rejected(b):
    bad = b.model_copy(update={"claims": [Claim(claim_id="X", section="S", text="x",
                                                label="DESCRIPTIVE", evidence_ids=["nope"])]})
    with pytest.raises(BriefingError):
        validate_briefing(bad)


def test_heuristic_without_probability_wording_rejected(b):
    ev = next(iter(b.evidence))
    bad = b.model_copy(update={"claims": [Claim(claim_id="X", section="S", text="strong pick",
                                                label="HEURISTIC", evidence_ids=[ev])]})
    with pytest.raises(BriefingError):
        validate_briefing(bad)


def test_unknown_team_and_opponent(ds):
    with pytest.raises(BriefingError):
        build_briefing(ds, "NOPE")
    with pytest.raises(BriefingError):
        build_briefing(ds, "TM1", opponent_id="TM1")


def test_whatif_for_banned_champion(ds):
    eng = DraftEngine(champions={c.champion_id: c for c in ds.champions}, series_id="S", session_id="DS-X",
                      team_ids=("TM1", "TM2"), fearless=True)
    top = build_briefing(ds, "TM1", engine=eng).claims
    cid = next(c.claim_id for c in top if c.section == "Draft suggestions")
    rec_champ = next(c.text.split("(")[1].split(")")[0] for c in top if c.section == "Draft suggestions")
    eng.ban("TM2", rec_champ)
    b = build_briefing(ds, "TM1", engine=eng)
    wi = [c for c in b.claims if c.section.startswith("Unavailable")]
    assert wi and all(c.text.startswith("Hypothetical") for c in wi)
    assert not any(rec_champ in c.text for c in b.claims if c.section == "Draft suggestions")
    for c in wi:
        assert c.label in ("HYPOTHETICAL", "NOT_COMPUTABLE")


def test_not_computable_has_no_fake_evidence(ds):
    from analytics.providers.base import Dataset
    empty = Dataset(source_type=ds.source_type, teams=ds.teams, champions=ds.champions, series=ds.series)
    try:
        b = build_briefing(empty, "TM1")
    except BriefingError:
        return  # refusing is acceptable; fabricating is not
    for c in b.claims:
        if c.label == "NOT_COMPUTABLE":
            assert not c.evidence_ids


def test_non_synthetic_badge_not_claimed(b):
    real = b.model_copy(update={"synthetic": False, "source_type": "csv", "notices": ["heuristics only, not probability"]})
    assert "SYNTHETIC DATA" not in to_markdown(real)
