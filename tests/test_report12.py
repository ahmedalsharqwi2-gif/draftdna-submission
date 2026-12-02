"""Twelve-section report: structure, evidence integrity, exports, API."""
import csv, io
import pytest
from fastapi.testclient import TestClient
from analytics.providers.synthetic import SyntheticProvider
from analytics.briefing import build_report, validate_report, report_to_markdown, report_to_html, report_claims_csv, report_evidence_csv
from analytics.briefing.report import SECTION_TITLES, ReportItem, BriefingError
from apps.api.main import app

DS = SyntheticProvider().load()
TEAMS = [t.team_id for t in DS.teams]


@pytest.mark.parametrize("tid", TEAMS)
def test_twelve_nonempty_sections_and_evidence(tid):
    r = build_report(DS, tid)
    assert [s.title for s in r.sections] == SECTION_TITLES and len(r.sections) == 12
    assert all(s.items for s in r.sections)
    for s in r.sections:
        for it in s.items:
            assert all(e in r.evidence for e in it.evidence_ids)
            if it.label in ("HEURISTIC", "DESCRIPTIVE"):
                assert it.evidence_ids


def test_claim_without_evidence_is_rejected():
    r = build_report(DS, "TM1")
    r.sections[1].items.append(ReportItem(text="Unsupported conclusion.", label="DESCRIPTIVE"))
    with pytest.raises(BriefingError):
        validate_report(r)


def test_empty_section_is_rejected():
    r = build_report(DS, "TM1")
    r.sections[3].items.clear()
    with pytest.raises(BriefingError):
        validate_report(r)


def test_exports_have_badge_sections_and_all_evidence():
    r = build_report(DS, "TM3")
    md, html = report_to_markdown(r), report_to_html(r)
    for t in SECTION_TITLES:
        assert t in md and t in html
    assert "SYNTHETIC DATA" in md and "SYNTHETIC DATA" in html and "@media print" in html
    rows = list(csv.DictReader(io.StringIO(report_claims_csv(r))))
    assert {int(x["section_number"]) for x in rows} == set(range(1, 13))
    ev_rows = list(csv.DictReader(io.StringIO(report_evidence_csv(r))))
    assert len(ev_rows) == len(r.evidence)
    cited = {e for s in r.sections for it in s.items for e in it.evidence_ids}
    assert cited <= {x["evidence_id"] for x in ev_rows}


def test_api_formats():
    c = TestClient(app)
    j = c.get("/teams/TM1/report").json()
    assert len(j["sections"]) == 12 and j["synthetic"] is True
    assert "text/html" in c.get("/teams/TM1/report?format=html").headers["content-type"]
    assert c.get("/teams/TM1/report?format=csv").text.startswith("section_number")
    assert c.get("/teams/NOPE/report").status_code == 404
