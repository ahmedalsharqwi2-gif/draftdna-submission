"""DraftDNA API (FastAPI). Data is SYNTHETIC unless the user uploads files.
Run: uvicorn apps.api.main:app   Export spec: python -m apps.api.export_openapi"""
from __future__ import annotations
import tempfile, uuid
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from pydantic import BaseModel, Field
from analytics import ANALYTICS_VERSION
from analytics.schemas import (Team, ScoutingReport, DraftSession, DraftRecommendation,
                               CoachDecision, DataSourceType)
from analytics.providers.synthetic import SyntheticProvider
from analytics.providers.base import Dataset
from analytics.ingest.pipeline import ingest_files, verify_originals
from analytics.validation import quality_report, fingerprint
from analytics.briefing.model import Briefing
from analytics.analyst.claims import Explanation
from draftdna_settings import get_settings
from . import adapters

app = FastAPI(title="DraftDNA API", version="0.1.0",
              description="Esports draft analytics. Default data is SYNTHETIC. Recommendations are heuristics, not probabilities.")

STORE_ROOT = get_settings().api_store_root or (Path(tempfile.gettempdir()) / "draftdna_api")
STATE: dict = {"dataset": None, "label": None, "store": None, "report": None}
SESSIONS: dict[str, DraftSession] = {}
DECISIONS: list[CoachDecision] = []
MAX_UPLOAD = get_settings().api_max_upload_bytes


def _dataset() -> Dataset:
    if STATE["dataset"] is None:
        STATE.update(dataset=SyntheticProvider().load(), label="SYNTHETIC", store=None, report=None)
    return STATE["dataset"]


class Health(BaseModel):
    status: str
    analytics_version: str
    scouting_mock: bool
    draft_mock: bool


class DatasetInfo(BaseModel):
    label: str = Field(description="SYNTHETIC or USER_FILE")
    source_type: DataSourceType
    fingerprint: str
    counts: dict[str, int]


class IngestResponse(BaseModel):
    label: str
    status: str
    errors: int
    warnings: int
    rows_rejected: int
    report: dict
    originals_intact: bool


class SessionCreate(BaseModel):
    series_id: str
    fearless: bool = False


class SessionUpdate(BaseModel):
    used_champions: list[str]


class DecisionCreate(BaseModel):
    recommendation_ref: Optional[str] = None
    decision: str = Field(pattern="^(accepted|rejected|modified)$")
    rationale: str


class QualityIssue(BaseModel):
    severity: str = Field(description="error | warning")
    code: str
    message: str
    ref: str = ""


class QualityReport(BaseModel):
    """Shape of analytics.validation.quality_report (plus ingest-only extras).
    Extra keys an ingest report carries (files, accepted_counts) are dropped by
    the response model; the full report is stored server-side."""
    analytics_version: str
    dataset_fingerprint: str
    source_type: str
    counts: dict[str, int]
    errors: int
    warnings: int
    status: str = Field(description="pass | warn | fail")
    issues: list[QualityIssue]
    unsupported_metrics: list[str] = []
    rows_rejected: Optional[int] = None


@app.get("/health", response_model=Health)
def health():
    return Health(status="ok", analytics_version=ANALYTICS_VERSION,
                  scouting_mock=adapters.scouting_is_mock(), draft_mock=adapters.draft_is_mock())


@app.get("/dataset", response_model=DatasetInfo)
def dataset_info():
    ds = _dataset()
    names = ("teams", "players", "champions", "patches", "series", "matches", "stats", "drafts", "objectives", "golds")
    return DatasetInfo(label=STATE["label"], source_type=ds.source_type, fingerprint=fingerprint(ds),
                       counts={n: len(getattr(ds, n)) for n in names})


@app.post("/dataset/synthetic", response_model=DatasetInfo)
def reset_synthetic():
    STATE.update(dataset=None); return dataset_info()


@app.post("/ingest", response_model=IngestResponse)
async def ingest(files: list[UploadFile] = File(...)):
    store = STORE_ROOT / uuid.uuid4().hex
    inbox = store / "inbox"; inbox.mkdir(parents=True)
    paths = []
    for f in files:
        data = await f.read(MAX_UPLOAD + 1)
        if len(data) > MAX_UPLOAD:
            raise HTTPException(413, f"{f.filename} exceeds {MAX_UPLOAD} bytes")
        p = inbox / Path(f.filename or "upload").name
        p.write_bytes(data); paths.append(p)
    res = ingest_files(paths, store / "store")
    STATE.update(dataset=res.dataset, label="USER_FILE", store=store / "store", report=res.report)
    return IngestResponse(label="USER_FILE", status=res.report["status"], errors=res.report["errors"],
                          warnings=res.report["warnings"], rows_rejected=res.report["rows_rejected"],
                          report=res.report, originals_intact=not verify_originals(store / "store"))


@app.get("/quality", response_model=QualityReport)
def quality(demo: Optional[str] = Query(None, pattern="^planted$")):
    """Quality report for the active dataset. `?demo=planted` runs the checker over
    the disclosed contradictory-records demo dataset (docs/DATA_PROVENANCE.md) so the
    demo can show it catching them; the default dataset stays clean."""
    if demo == "planted":
        return quality_report(SyntheticProvider().load_quality_demo())
    return STATE["report"] or quality_report(_dataset())


@app.get("/teams", response_model=list[Team])
def teams():
    return _dataset().teams


@app.get("/teams/{team_id}/scouting", response_model=ScoutingReport)
def scouting(team_id: str):
    ds = _dataset()
    if team_id not in {t.team_id for t in ds.teams}:
        raise HTTPException(404, "unknown team")
    return adapters.build_report(ds, team_id)


@app.post("/draft/sessions", response_model=DraftSession, status_code=201)
def create_session(body: SessionCreate):
    if body.series_id not in {s.series_id for s in _dataset().series}:
        raise HTTPException(404, "unknown series")
    s = DraftSession(session_id=uuid.uuid4().hex[:12], series_id=body.series_id, fearless=body.fearless)
    SESSIONS[s.session_id] = s; return s


@app.put("/draft/sessions/{session_id}", response_model=DraftSession)
def update_session(session_id: str, body: SessionUpdate):
    s = SESSIONS.get(session_id)
    if not s: raise HTTPException(404, "unknown session")
    known = {c.champion_id for c in _dataset().champions}
    bad = [c for c in body.used_champions if c not in known]
    if bad: raise HTTPException(422, f"unknown champions: {bad}")
    s = s.model_copy(update={"used_champions": body.used_champions}); SESSIONS[session_id] = s; return s


@app.get("/draft/sessions/{session_id}/recommendations", response_model=list[DraftRecommendation])
def recommendations(session_id: str, action: str = Query("pick", pattern="^(pick|ban)$"), k: int = Query(5, ge=1, le=20)):
    s = SESSIONS.get(session_id)
    if not s: raise HTTPException(404, "unknown session")
    return adapters.recommend(_dataset(), s, action, k)


@app.get("/draft/sessions/{session_id}/prep")
def prep(session_id: str, k: int = Query(5, ge=1, le=20), role: Optional[str] = None):
    """Opponent preparation: the opponent's own record, picks and bans, and the prep index per champion.

    The shipped champion score travels alongside as a tie-break, never as the headline.
    """
    s = SESSIONS.get(session_id)
    if not s: raise HTTPException(404, "unknown session")
    return adapters.prep(_dataset(), s, k=k, role=role)


@app.get("/draft/sessions/{session_id}/check-pick")
def check_pick_endpoint(session_id: str, champion_id: str, used: Optional[str] = None):
    """Legality check from the draft engine's own rule; blocked picks return the reason and legal alternatives."""
    s = SESSIONS.get(session_id)
    if not s: raise HTTPException(404, "unknown session")
    from analytics.service import check_pick
    return check_pick(_dataset(), s.session_id, s.series_id, s.fearless, ([u for u in used.split(',') if u] if used is not None else list(s.used_champions or [])), champion_id)


@app.post("/draft/sessions/{session_id}/decisions", response_model=CoachDecision, status_code=201)
def record_decision(session_id: str, body: DecisionCreate):
    if session_id not in SESSIONS: raise HTTPException(404, "unknown session")
    d = CoachDecision(decision_id=uuid.uuid4().hex[:12], session_id=session_id, **body.model_dump())
    DECISIONS.append(d); return d


@app.get("/draft/sessions/{session_id}/decisions", response_model=list[CoachDecision])
def list_decisions(session_id: str):
    return [d for d in DECISIONS if d.session_id == session_id]


# ---- briefing and rule-based analyst (no external AI service is called) ----
from fastapi.responses import HTMLResponse, PlainTextResponse
from analytics.briefing import build_briefing, to_html, to_markdown, BriefingError
from analytics.analyst import explainer as _explainer


@app.get("/teams/{team_id}/briefing", response_model=Briefing)
def briefing(team_id: str, opponent_id: Optional[str] = None, format: str = Query("json", pattern="^(json|html|md)$"),
             as_of: Optional[str] = Query(None, description="Cut records to games dated strictly before this date")):
    try:
        b = build_briefing(_dataset(), team_id, opponent_id, as_of=as_of)
    except BriefingError as e:
        raise HTTPException(404, str(e))
    if format == "html":
        return HTMLResponse(to_html(b))
    if format == "md":
        return PlainTextResponse(to_markdown(b), media_type="text/markdown")
    return b


from analytics.briefing.report import (Report, build_report, report_to_markdown, report_to_html,
                                       report_claims_csv, report_evidence_csv)


@app.get("/teams/{team_id}/report", response_model=Report)
def report(team_id: str, opponent_id: Optional[str] = None,
           format: str = Query("json", pattern="^(json|html|md|csv|evidence-csv)$")):
    """Twelve-section match-preparation report. html is print-ready (browser Print > Save as PDF); csv exports every item."""
    try:
        r = build_report(_dataset(), team_id, opponent_id)
    except BriefingError as e:
        raise HTTPException(404, str(e))
    if format == "html":
        return HTMLResponse(report_to_html(r))
    if format == "md":
        return PlainTextResponse(report_to_markdown(r), media_type="text/markdown")
    if format == "csv":
        return PlainTextResponse(report_claims_csv(r), media_type="text/csv")
    if format == "evidence-csv":
        return PlainTextResponse(report_evidence_csv(r), media_type="text/csv")
    return r


@app.get("/teams/{team_id}/analyst", response_model=Explanation)
def analyst(team_id: str):
    if team_id not in {t.team_id for t in _dataset().teams}:
        raise HTTPException(404, "unknown team")
    return _explainer.explain(_dataset(), team_id)


# ---- player / roster fit (analytics.rosterfit) ----
from .rosterfit_routes import make_router as _rosterfit_router
app.include_router(_rosterfit_router(_dataset))
# ---- weakness detector (heuristic flags with evidence links; not predictions) ----
from analytics.weakness import detect_weaknesses, WeaknessReport


@app.get("/teams/{team_id}/weaknesses", response_model=WeaknessReport)
def weaknesses(team_id: str):
    """Heuristic weakness flags for a team, each linked to the matches behind it.
    Fixed-threshold rules over recorded games; labelled HEURISTIC, never a win probability."""
    if team_id not in {t.team_id for t in _dataset().teams}:
        raise HTTPException(404, "unknown team")
    return detect_weaknesses(_dataset(), team_id)
