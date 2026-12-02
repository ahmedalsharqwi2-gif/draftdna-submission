"""Upload pipeline. Entity is chosen by file stem (matches.csv, drafts.json, ...).
Rules: originals are stored byte-for-byte and never modified; bad rows are rejected and reported
(never repaired); missing values stay None; nothing is sent over the network."""
from __future__ import annotations
import csv, hashlib, io, json, os, re, stat
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from pydantic import ValidationError
from analytics import ANALYTICS_VERSION
from analytics.providers.base import Dataset, DataProvider
from analytics.schemas import *
from analytics.validation import quality_report

ENTITY_MODELS = {"tournaments": Tournament, "series": Series, "teams": Team, "players": Player,
                 "champions": Champion, "patches": PatchMetadata, "matches": Match, "stats": PlayerMatchStats,
                 "drafts": DraftEvent, "objectives": ObjectiveEvent, "golds": GoldSnapshot,
                 "positions": PositionEvent, "visions": VisionEvent}
LIST_FIELDS = {"roles", "tags", "objectives"}   # CSV: values separated by "|"
BOOL_FIELDS = {"fearless", "is_synthetic"}
MAX_BYTES = 25 * 1024 * 1024
MAX_ROWS = 200_000


@dataclass
class IngestResult:
    dataset: Dataset
    report: dict
    manifest: list = field(default_factory=list)


def _issue(sev, code, msg, ref=""):
    return {"severity": sev, "code": code, "message": msg, "ref": ref}


def _coerce_csv_row(row: dict) -> dict:
    out = {}
    for k, v in row.items():
        if k is None:                      # extra cells beyond header
            out["__extra__"] = v; continue
        k = k.strip()
        v = v.strip() if isinstance(v, str) else v
        if v is None or v == "":
            continue                       # absent -> pydantic default / required error; never 0
        if k in LIST_FIELDS: v = [x.strip() for x in v.split("|") if x.strip()]
        elif k in BOOL_FIELDS:
            lv = v.lower()
            v = True if lv in ("true", "1", "yes") else False if lv in ("false", "0", "no") else v
        out[k] = v
    return out


def _formula_like(cell: str) -> bool:
    """Excel/Sheets execute cells starting with =, @, + or - as formulas.
    A leading +/- on a plain number (e.g. a negative delta) is data, not a formula."""
    s = cell.strip()
    if s[:1] in ("=", "@"):
        return True
    if s[:1] in ("+", "-"):
        try:
            float(s)
            return False                   # legit signed number
        except ValueError:
            return True
    return False


def _parse(name: str, data: bytes, issues: list):
    """Return list of (row_number, dict) or None when the file is unusable."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        issues.append(_issue("error", "BAD_ENCODING", "file is not valid UTF-8", name)); return None
    if not text.strip():
        issues.append(_issue("error", "EMPTY_FILE", "file is empty", name)); return None
    if name.lower().endswith(".json"):
        try:
            obj = json.loads(text)
        except json.JSONDecodeError as e:
            issues.append(_issue("error", "MALFORMED_JSON", f"line {e.lineno} col {e.colno}: {e.msg}", name)); return None
        if not isinstance(obj, list):
            issues.append(_issue("error", "JSON_NOT_ARRAY", "top level must be an array of objects", name)); return None
        rows = []
        for i, r in enumerate(obj, 1):
            if isinstance(r, dict): rows.append((i, r))
            else: issues.append(_issue("error", "ROW_NOT_OBJECT", "row is not an object, rejected", f"{name}#{i}"))
        return rows
    try:
        rdr = csv.DictReader(io.StringIO(text, newline=""))
        if not rdr.fieldnames:
            issues.append(_issue("error", "NO_HEADER", "CSV has no header row", name)); return None
        dup = {h for h in rdr.fieldnames if rdr.fieldnames.count(h) > 1}
        if dup:
            issues.append(_issue("error", "DUPLICATE_COLUMN", f"duplicate columns {sorted(dup)}", name)); return None
        rows = []
        for i, r in enumerate(rdr, 1):
            if any(isinstance(c, str) and _formula_like(c) for c in r.values() if c):
                issues.append(_issue("warning", "FORMULA_LIKE_CELL", "cell starts with =, @, + or -; treated as plain text", f"{name}#{i}"))
            rows.append((i, _coerce_csv_row(r)))
        return rows
    except csv.Error as e:
        issues.append(_issue("error", "BAD_CSV", f"unparseable CSV: {e}", name)); return None


def _store_original(store: Path, name: str, data: bytes, sha: str) -> Path:
    d = store / "originals"; d.mkdir(parents=True, exist_ok=True)
    dest = d / f"{sha[:16]}_{name}"
    if not dest.exists():
        dest.write_bytes(data)
        os.chmod(dest, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)   # read-only
    return dest


def ingest_files(paths, store_dir, source_label: str = "user_file") -> IngestResult:
    """Ingest uploaded files. Originals are copied unchanged into store_dir/originals/ first,
    then validated. Returns the dataset of accepted rows and a quality report."""
    store = Path(store_dir); issues: list = []; manifest: list = []
    ds = Dataset(source_type=DataSourceType.USER_FILE)
    rejected = 0; accepted_counts: dict = {}
    for p in paths:
        p = Path(p); name = re.sub(r"[^A-Za-z0-9._-]", "_", p.name)
        try:
            data = p.read_bytes()
        except OSError as e:
            issues.append(_issue("error", "UNREADABLE_FILE", str(e.strerror), name)); continue
        sha = hashlib.sha256(data).hexdigest()
        entry = {"filename": name, "sha256": sha, "bytes": len(data),
                 "ingested_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "stored_as": None, "entity": None, "rows_accepted": 0, "rows_rejected": 0}
        manifest.append(entry)
        entry["stored_as"] = str(_store_original(store, name, data, sha))   # preserved even if invalid
        ext = p.suffix.lower(); entity = p.stem.lower()
        if ext not in (".csv", ".json"):
            issues.append(_issue("error", "UNSUPPORTED_TYPE", f"{ext or 'no extension'} not supported (csv/json only)", name)); continue
        if len(data) > MAX_BYTES:
            issues.append(_issue("error", "FILE_TOO_LARGE", f"{len(data)} bytes > {MAX_BYTES}", name)); continue
        if entity not in ENTITY_MODELS:
            issues.append(_issue("error", "UNKNOWN_ENTITY", f"file stem '{entity}' not one of {sorted(ENTITY_MODELS)}", name)); continue
        entry["entity"] = entity
        rows = _parse(name, data, issues)
        if rows is None: continue
        if len(rows) > MAX_ROWS:
            issues.append(_issue("error", "TOO_MANY_ROWS", f"{len(rows)} > {MAX_ROWS}", name)); continue
        if not rows:
            issues.append(_issue("warning", "NO_ROWS", "file has a header but no rows", name)); continue
        model = ENTITY_MODELS[entity]; out = getattr(ds, entity)
        for i, r in rows:
            try:
                out.append(model.model_validate(r))
            except ValidationError as e:
                rejected += 1; entry["rows_rejected"] += 1
                for err in e.errors():
                    loc = ".".join(str(x) for x in err["loc"]) or "row"
                    code = {"missing": "MISSING_REQUIRED", "extra_forbidden": "UNKNOWN_COLUMN"}.get(err["type"], "INVALID_VALUE")
                    issues.append(_issue("error", code, f"{loc}: {err['msg']}", f"{name}#{i}"))
                continue
            entry["rows_accepted"] += 1
        accepted_counts[entity] = accepted_counts.get(entity, 0) + entry["rows_accepted"]
    # label check: uploaded matches must not pose as synthetic/official sources silently
    for m in ds.matches:
        if m.source_type != DataSourceType.USER_FILE:
            issues.append(_issue("warning", "SOURCE_TYPE_MISMATCH",
                                 f"row says {m.source_type.value}; dataset is treated as user_file", m.match_id))
    base = quality_report(ds)                      # cross-reference checks on accepted rows
    all_issues = issues + base["issues"]
    errs = sum(i["severity"] == "error" for i in all_issues)
    report = dict(base, issues=all_issues, errors=errs, warnings=len(all_issues) - errs,
                  status="fail" if errs else ("warn" if all_issues else "pass"),
                  files=manifest, rows_rejected=rejected, accepted_counts=accepted_counts,
                  analytics_version=ANALYTICS_VERSION)
    (store).mkdir(parents=True, exist_ok=True)
    (store / "manifest.json").write_text(json.dumps(manifest, indent=1))
    (store / "quality_report.json").write_text(json.dumps(report, indent=1))
    return IngestResult(ds, report, manifest)


def verify_originals(store_dir) -> list:
    """Re-hash stored originals against the manifest. Returns list of problems (empty = intact)."""
    store = Path(store_dir); problems = []
    for e in json.loads((store / "manifest.json").read_text()):
        f = Path(e["stored_as"])
        if not f.exists(): problems.append({"file": e["filename"], "problem": "missing"})
        elif hashlib.sha256(f.read_bytes()).hexdigest() != e["sha256"]: problems.append({"file": e["filename"], "problem": "modified"})
    return problems


class IngestFailed(ValueError):
    """Raised by UserFileProvider.load when the ingest report has errors.
    Carries the full IngestResult so the caller keeps the report, the manifest
    and the preserved originals."""

    def __init__(self, result: IngestResult):
        self.result = result
        errs = result.report["errors"]
        codes = sorted({i["code"] for i in result.report["issues"] if i["severity"] == "error"})
        super().__init__(f"ingest failed with {errs} error(s) {codes}; inspect .result.report['issues']")


class UserFileProvider(DataProvider):
    source_type = DataSourceType.USER_FILE

    def __init__(self, paths, store_dir):
        self.paths, self.store_dir, self.last = list(paths), store_dir, None

    def load(self) -> Dataset:
        """Ingest and return the dataset. Raises IngestFailed when the quality
        report has errors; a warn/pass report returns the dataset and stays
        available as ``self.last`` (full report + manifest)."""
        self.last = ingest_files(self.paths, self.store_dir)
        if self.last.report["status"] == "fail":
            raise IngestFailed(self.last)
        return self.last.dataset

    def license_note(self) -> str:
        return "User-provided files. The user is responsible for holding the right to use this data."
