"""Import an Oracle's Elixir CSV slice into DraftDNA entity JSONs.

Source: Oracle's Elixir match data downloads (oracleselixir.com/tools/downloads),
free for analysts/commentators/fans; game statistics are property of Riot Games
and used here under Riot's fan-content policies. Retrieval date and source IDs
are recorded in data/real/c9_2026/REAL_DATA_NOTICE.txt.

Honesty rules (same as the upload pipeline):
- never invent values: missing stats stay absent (pydantic default None);
- no objective/position/gold timeline events are emitted: Oracle's Elixir team
  rows carry flags and counts, not event times, and fabricating times would be
  fake data. The available team-level per-game aggregates are preserved separately;
- draft order: OE gives per-team ban1..5/pick1..5 but not the interleaved global
  order, so the standard competitive draft sequence is assumed (documented in
  DATA_PROVENANCE.md);
- every entity carries source_type="public_dataset"; teams are is_synthetic=False.
"""
from __future__ import annotations
import csv, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analytics.schemas import (Tournament, Series, Team, Player, Champion, PatchMetadata,
                               Match, PlayerMatchStats, TeamMatchStats, DraftEvent)

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/real/originals/oe2026_c9_games.csv")
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("data/real/c9_2026")

ROLE_MAP = {"top": "top", "jng": "jungle", "mid": "mid", "bot": "bot", "sup": "support"}
# Standard competitive draft order (blue = first-pick side), 20 events.
ORDER = [("B","ban",1),("R","ban",1),("B","ban",2),("R","ban",2),("B","ban",3),("R","ban",3),
         ("B","pick",1),("R","pick",1),("R","pick",2),("B","pick",2),("B","pick",3),("R","pick",3),
         ("R","ban",4),("B","ban",4),("R","ban",5),("B","ban",5),
         ("R","pick",4),("B","pick",4),("B","pick",5),("R","pick",5)]


def _optional_int(value: str | int | float | None) -> int | None:
    if value is None or not str(value).strip():
        return None
    try:
        number = float(value)
        return int(number) if number.is_integer() else None
    except (TypeError, ValueError):
        return None


def _optional_bool(value: str | int | None) -> bool | None:
    if value is None:
        return None
    normalized = str(value).strip()
    if normalized == "1":
        return True
    if normalized == "0":
        return False
    return None


def team_match_stats_from_row(match_id: str, team_id: str, row: dict) -> TeamMatchStats:
    return TeamMatchStats(
        match_id=match_id, team_id=team_id,
        first_blood=_optional_bool(row.get("firstblood")),
        first_dragon=_optional_bool(row.get("firstdragon")),
        first_herald=_optional_bool(row.get("firstherald")),
        first_baron=_optional_bool(row.get("firstbaron")),
        first_tower=_optional_bool(row.get("firsttower")),
        gold_diff_10=_optional_int(row.get("golddiffat10")),
        dragons=_optional_int(row.get("dragons")),
        opp_dragons=_optional_int(row.get("opp_dragons")),
        heralds=_optional_int(row.get("heralds")),
        opp_heralds=_optional_int(row.get("opp_heralds")),
        barons=_optional_int(row.get("barons")),
        opp_barons=_optional_int(row.get("opp_barons")),
        towers=_optional_int(row.get("towers")),
        opp_towers=_optional_int(row.get("opp_towers")))


# Manual team-code map. Covers current LTA teams and every disambiguation needed
# for the 2014-2026 slice (codes must be unique per real-world team; OE name
# variants of one org share a code, e.g. the SK Telecom T1 -> T1 rename).
TEAM_CODES = {
    "cloud9": "C9", "team liquid": "TL", "flyquest": "FLY", "sentinels": "SEN",
    "furia": "FUR", "dignitas": "DIG", "shopify rebellion": "SR", "lyon": "LYON",
    "red canids": "RED", "disguised": "DSG", "karmine corp": "KC",
    "100 thieves": "100T", "paineiras": "PNG",
    # 2014-2026 disambiguations (auto-initials would collide):
    "beyond gaming": "BYG", "bilibili gaming": "BLG",
    "clutch gaming": "CG", "complexity gaming": "COL",
    "edward gaming": "EDG", "evil geniuses": "EG",
    "g2 esports": "G2", "galatasaray esports": "GS", "gambit esports": "GMB",
    "gen.g": "GEN", "golden guardians": "GG",
    "team coast": "CST", "team curse": "CRS",
    # recorded-name aliases of the same organization (documented in DATA_PROVENANCE.md):
    "sk telecom t1": "T1", "t1": "T1",
}

def usable_name(name: str | None) -> bool:
    """True when a team name yields at least one Latin letter or digit.

    Oracle's Elixir carries a handful of records whose team name is written only in
    CJK characters (observed in the 2026 file, league WLRQ). Those cannot produce a
    stable code, and inventing one would silently merge unrelated teams, so the games
    that contain them are skipped and counted instead.
    """
    return bool(re.findall(r"[A-Za-z0-9]+", name or ""))


def assign_codes(names) -> dict[str, str]:
    """Map every recorded team name to a code that is unique per real team.

    Initials alone are not unique on a full-season file: 39 bases collide in the 2026
    data (e.g. "EE" covers Estral Esports, EXILE esports, EKO Esports and four more),
    and merging them would attribute one org's games to another. Explicit TEAM_CODES
    entries keep their code, because those are the documented aliases of one org.
    Anything else keeps its initials when they are free and otherwise takes the first
    free numeric suffix in sorted-name order, so the result is deterministic.
    """
    mapping: dict[str, str] = {}
    owner: dict[str, str] = {}
    for key, assigned in TEAM_CODES.items():
        owner.setdefault(assigned, key)
    for name in sorted({n for n in names if usable_name(n)}):
        key = name.strip().lower()
        if key in TEAM_CODES:
            mapping[key] = TEAM_CODES[key]
            continue
        words = re.findall(r"[A-Za-z0-9]+", name)
        base = ("".join(w[0] for w in words) if len(words) > 1 else words[0][:4]).upper()[:5]
        candidate, n = base, 1
        while candidate in owner and owner[candidate] != key:
            n += 1
            candidate = f"{base}{n}"
        owner.setdefault(candidate, key)
        mapping[key] = candidate
    return mapping


_CODE_MAP: dict[str, str] = {}


def code(name: str) -> str:
    key = name.strip().lower()
    if key in _CODE_MAP: return _CODE_MAP[key]
    if key in TEAM_CODES: return TEAM_CODES[key]
    words = re.findall(r"[A-Za-z0-9]+", name)
    if not words:
        return ""  # unreachable for rows that passed usable_name(); never invents a code
    base = "".join(w[0] for w in words) if len(words) > 1 else words[0][:4]
    return base.upper()[:5]

def champ_id(name: str) -> str:
    return "CH-" + re.sub(r"[^A-Z0-9]", "", name.upper())

def main() -> None:
    rows = list(csv.DictReader(SRC.open()))
    games: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        games[r["gameid"]].append(r)

    global _CODE_MAP
    _CODE_MAP = assign_codes(r["teamname"] for r in rows if r.get("teamname"))
    team_name_dates: dict[str, tuple[str, str]] = {}  # code -> (latest date, recorded name)
    players: dict[str, dict] = {}
    champions: dict[str, dict] = {}
    tournaments: dict[str, Tournament] = {}
    series: dict[str, Series] = {}
    matches, stats, teamstats, drafts = [], [], [], []
    skipped_incomplete = 0
    skipped_unusable = 0
    patches: dict[str, PatchMetadata] = {}

    for gid, grows in sorted(games.items()):
        team_rows = [r for r in grows if r["position"] == "team"]
        player_rows = [r for r in grows if r["position"] in ROLE_MAP]
        if len(team_rows) != 2 or len(player_rows) != 10:
            skipped_incomplete += 1
            continue  # incomplete game record; skip rather than guess
        if not all(usable_name(r["teamname"]) for r in grows):
            skipped_unusable += 1
            continue  # team name cannot produce a stable code; skip rather than invent one
        blue = next((r for r in team_rows if r["side"] == "Blue"), None)
        red = next((r for r in team_rows if r["side"] == "Red"), None)
        if not blue or not red:
            continue
        for tr in team_rows:
            cid = code(tr["teamname"])
            # display name = the name recorded in this code's most recent game
            prev = team_name_dates.get(cid)
            if prev is None or tr["date"] >= prev[0]:
                team_name_dates[cid] = (tr["date"], tr["teamname"])
        bid, rid = code(blue["teamname"]), code(red["teamname"])

        tname = f'{blue["league"]} {blue["split"] or "Season"}{" Playoffs" if blue["playoffs"] == "1" else ""} {blue["year"]}'
        tid = re.sub(r"[^A-Z0-9]", "", (blue["league"] + blue["split"] + ("P" if blue["playoffs"]=="1" else "")).upper())
        tournaments.setdefault(tid, Tournament(tournament_id=tid, name=tname, source_type="public_dataset"))

        day = blue["date"].split(" ")[0]
        skey = f'{day}-{min(bid,rid)}-{max(bid,rid)}'
        game_no = int(blue["game"])
        if skey not in series:
            series[skey] = Series(series_id=f"OE-S-{skey}", tournament_id=tid,
                                  team_a_id=bid, team_b_id=rid, best_of=1, fearless=False)
        sid = series[skey].series_id

        patch = blue["patch"]
        patches.setdefault(patch, PatchMetadata(
            patch=patch,
            objectives=["first_blood", "turret", "dragon", "herald", "atakhan", "baron"],
            released=None))

        winner = next((code(r["teamname"]) for r in team_rows if r["result"] == "1"), None)
        glen = int(float(blue["gamelength"])) if blue["gamelength"] else None
        matches.append(Match(match_id=f"OE-{gid}", series_id=sid, game_number=game_no,
                             patch=patch, played_at=day, duration_s=glen,
                             blue_team_id=bid, red_team_id=rid, winner_team_id=winner,
                             source_type="public_dataset"))
        teamstats.extend(team_match_stats_from_row(f"OE-{gid}", code(tr["teamname"]), tr)
                         for tr in team_rows)

        for pr in player_rows:
            handle = pr["playername"] or "unknown"
            pid = "PL-" + re.sub(r"[^A-Z0-9]", "", handle.upper())
            p = players.setdefault(pid, {"handle": handle, "teams": {}, "roles": Counter()})
            p["teams"][code(pr["teamname"])] = day
            p["roles"][ROLE_MAP[pr["position"]]] += 1
            cname = pr["champion"]
            chid = champ_id(cname)
            c = champions.setdefault(chid, {"name": cname, "roles": Counter()})
            c["roles"][ROLE_MAP[pr["position"]]] += 1

            def num(k):
                v = pr.get(k, "")
                return int(float(v)) if v not in ("", None) else None
            stats.append(PlayerMatchStats(
                match_id=f"OE-{gid}", player_id=pid, team_id=code(pr["teamname"]),
                role=ROLE_MAP[pr["position"]], champion_id=chid,
                kills=num("kills"), deaths=num("deaths"), assists=num("assists"),
                gold=num("totalgold"), damage_to_champions=num("damagetochampions"),
                vision_score=num("visionscore")))

        sides = {"B": blue, "R": red}
        for i, (s, action, idx) in enumerate(ORDER, start=1):
            tr = sides[s]
            cname = tr[f"{'ban' if action=='ban' else 'pick'}{idx}"]
            if not cname:
                continue
            chid = champ_id(cname)
            champions.setdefault(chid, {"name": cname, "roles": Counter()})
            drafts.append(DraftEvent(match_id=f"OE-{gid}", order=i, team_id=code(tr["teamname"]),
                                     action=action, champion_id=chid))

    # finalize series best_of (conservative: games observed, documented)
    games_per_series: Counter = Counter(m.series_id for m in matches)
    for s in series.values():
        s.best_of = max(1, min(7, games_per_series.get(s.series_id, 1)))

    final_players = [Player(player_id=pid, handle=p["handle"],
                            team_id=max(p["teams"].items(), key=lambda kv: kv[1])[0],
                            primary_role=p["roles"].most_common(1)[0][0])
                     for pid, p in players.items()]
    final_champs = [Champion(champion_id=cid, name=c["name"],
                             roles=[r for r, _ in c["roles"].most_common()], tags=[])
                    for cid, c in champions.items()]

    OUT.mkdir(parents=True, exist_ok=True)
    def dump(fn, items):
        with (OUT / fn).open("w") as f:
            json.dump([i.model_dump(mode="json") for i in items], f, indent=1)
    dump("tournaments.json", tournaments.values())
    dump("series.json", series.values())
    dump("teams.json", [Team(team_id=cid, name=name, is_synthetic=False)
                        for cid, (_, name) in sorted(team_name_dates.items())])
    dump("players.json", final_players)
    dump("champions.json", final_champs)
    dump("patches.json", patches.values())
    dump("matches.json", matches)
    dump("stats.json", stats)
    dump("teamstats.json", teamstats)
    dump("drafts.json", drafts)
    print(f"skipped: incomplete={skipped_incomplete} unusable_name={skipped_unusable} "
          f"of {len(games)} game ids in the source")
    print(f"games={len(matches)} series={len(series)} teams={len(team_name_dates)} "
          f"players={len(final_players)} champions={len(final_champs)} "
          f"stats={len(stats)} drafts={len(drafts)} -> {OUT}")

if __name__ == "__main__":
    main()
