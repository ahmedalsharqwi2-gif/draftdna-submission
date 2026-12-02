"""Weakness findings appear in the briefing with evidence, heuristic labels and caveats."""
import pytest
from analytics.providers.synthetic import SyntheticProvider
from analytics.briefing.generator import build_briefing, SEC_WEAK, validate_briefing
from analytics.briefing.export import to_markdown, to_html
from analytics.weakness import detect_weaknesses

DS = SyntheticProvider().load()


@pytest.mark.parametrize("team_id", [t.team_id for t in DS.teams])
def test_every_finding_is_a_briefing_claim(team_id):
    b = build_briefing(DS, team_id)
    claims = [c for c in b.claims if c.section == SEC_WEAK]
    findings = detect_weaknesses(DS, team_id).findings
    assert len(claims) == len(findings)
    for c, f in zip(claims, findings):
        assert c.label == "HEURISTIC"
        assert c.evidence_ids == sorted(set(f.evidence_ids)) and c.evidence_ids
        assert all(e in b.evidence for e in c.evidence_ids)
        assert any("probab" in x.lower() for x in c.caveats)
        if f.exploratory:
            assert any("Exploratory" in x for x in c.caveats)
    validate_briefing(b)


def test_exports_include_weakness_section():
    b = build_briefing(DS, "TM3")
    assert SEC_WEAK in to_markdown(b) and SEC_WEAK in to_html(b)
