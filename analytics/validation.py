"""Data-quality checks (brief section 6). Never replaces missing values; reports them."""
from __future__ import annotations
import hashlib, json
from collections import Counter
from analytics.providers.base import Dataset
from analytics import ANALYTICS_VERSION
from analytics.schemas import PatchMetadata


def fingerprint(ds: Dataset) -> str:
    h = hashlib.sha256()
    for name in ("teams", "players", "champions", "patches", "series", "matches", "stats", "teamstats", "drafts", "objectives", "golds"):
        for row in getattr(ds, name):
            h.update(json.dumps(row.model_dump(mode="json"), sort_keys=True).encode())
    return h.hexdigest()


def quality_report(ds: Dataset) -> dict:
    issues: list[dict] = []
    add = lambda sev, code, msg, ref="": issues.append({"severity": sev, "code": code, "message": msg, "ref": ref})
    team_ids = {t.team_id for t in ds.teams}
    champ_ids = {c.champion_id for c in ds.champions}
    patches = {p.patch: p for p in ds.patches}
    match_ids = Counter(m.match_id for m in ds.matches)
    for mid, n in match_ids.items():
        if n > 1: add("error", "DUPLICATE_MATCH", f"match id appears {n} times", mid)
    series = {s.series_id: s for s in ds.series}
    for m in ds.matches:
        for t in (m.blue_team_id, m.red_team_id):
            if t not in team_ids: add("error", "UNKNOWN_TEAM", f"team {t} not in teams", m.match_id)
        if m.blue_team_id == m.red_team_id: add("error", "SAME_TEAM_BOTH_SIDES", "blue and red are the same team", m.match_id)
        if m.duration_s is None: add("warning", "MISSING_DURATION", "duration missing; excluded from duration metrics", m.match_id)
        if m.winner_team_id is None: add("warning", "MISSING_OUTCOME", "no winner recorded; incomplete record", m.match_id)
        elif m.winner_team_id not in (m.blue_team_id, m.red_team_id): add("error", "WINNER_NOT_PARTICIPANT", "winner not in match", m.match_id)
        if m.patch not in patches: add("error", "UNKNOWN_PATCH", f"patch {m.patch} has no metadata", m.match_id)
        if m.series_id not in series: add("error", "UNKNOWN_SERIES", m.series_id, m.match_id)
    by_match = {}
    for e in ds.drafts: by_match.setdefault(e.match_id, []).append(e)
    for mid, evs in by_match.items():
        for e in evs:
            if e.champion_id not in champ_ids: add("error", "INVALID_CHAMPION", f"{e.champion_id} unknown", mid)
        picks = [e.champion_id for e in evs if e.action == "pick"]
        if len(picks) != len(set(picks)): add("error", "DUPLICATE_PICK", "champion picked twice in one game", mid)
        banned = {e.champion_id for e in evs if e.action == "ban"}
        if banned & set(picks): add("error", "PICKED_BANNED", "banned champion was picked", mid)
    # Fearless: a champion picked in an earlier game of the series cannot be picked again
    order = {m.match_id: (m.series_id, m.game_number) for m in ds.matches}
    seen: dict[str, set[str]] = {}
    for mid in sorted(order, key=lambda x: order[x]):
        sid = order[mid][0]
        if sid in series and series[sid].fearless:
            picks = {e.champion_id for e in by_match.get(mid, []) if e.action == "pick"}
            dup = picks & seen.get(sid, set())
            if dup: add("error", "FEARLESS_VIOLATION", f"re-picked in series: {sorted(dup)}", mid)
            seen.setdefault(sid, set()).update(picks)
    mm = {m.match_id: m for m in ds.matches}
    for o in ds.objectives:
        if o.match_id in mm:
            dur = mm[o.match_id].duration_s
            if dur and o.t_s > dur: add("error", "EVENT_AFTER_END", f"{o.objective} at {o.t_s}s after game end", o.match_id)
            pm = mm[o.match_id]
            if o.objective not in patches.get(pm.patch, PatchMetadata(patch="", objectives=[])).objectives:
                add("warning", "OBJECTIVE_NOT_IN_PATCH", f"{o.objective} not defined for patch {pm.patch}", o.match_id)
    for p in ds.stats:
        if p.kills is None or p.deaths is None: add("warning", "MISSING_KD", "kills/deaths missing", p.match_id)
    errs = sum(i["severity"] == "error" for i in issues)
    return {"analytics_version": ANALYTICS_VERSION, "dataset_fingerprint": fingerprint(ds), "source_type": ds.source_type.value,
            "counts": {"matches": len(ds.matches), "stats": len(ds.stats), "drafts": len(ds.drafts), "objectives": len(ds.objectives)},
            "errors": errs, "warnings": len(issues) - errs, "status": "fail" if errs else ("warn" if issues else "pass"), "issues": issues,
            "unsupported_metrics": ["position heatmaps (no PositionEvent in dataset)", "ward clears (no VisionEvent in dataset)"] if not ds.positions else []}
