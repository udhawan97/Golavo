"""Rebuild 2017/18 league debriefs from local, pinned Wyscout data.

Use the four files at https://ndownloader.figshare.com/files/{file_id} from
Pappalardo and Massucco, https://doi.org/10.6084/m9.figshare.c.4415000.v5
(CC BY 4.0). Run python scripts/build_debrief_research.py INPUT_DIRECTORY
for Liverpool or add --clubs for Brighton and Manchester United.
Only grouped counts, substitution minutes and public short names are exported.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from itertools import groupby
from operator import itemgetter
from pathlib import Path
from zipfile import ZipFile

OUTPUT = Path(__file__).resolve().parents[1] / "packs/wyscout-liverpool-2018/liverpool-2018.json"
CLUBS_OUTPUT = OUTPUT.parents[1] / "wyscout-clubs-2018/clubs-2018.json"
SOURCES = {
    "events.zip": (14464685, "877e015b716ffdeea18f04418e3f24fed307ed03c37ff305cabe1f47c4822a45"),
    "matches.zip": (14464622, "c8f92bb7533e5c127e043cee764c991b5c25b4f5e70a65be931baae0b1765ce9"),
    "players.json": (15073721, "877a111cb1005b73df5645e9338bd74fb4b496bace2fbc545a72abb3b73efa2e"),
    "teams.json": (15073697, "9f7a4a3b3d92c0be33f40613ad6e6eb4316c3b9771ec74c61a22c9b8ece23a4d"),
}
# Wyscout match → reviewed openfootball-football-json ID, date, home, away, final.
CLUB = 1612
ADDED_CLUBS = (1651, 1611)  # Brighton & Hove Albion, Manchester United
FIXTURES = {
    2500043: ("m_8500cff75431bdc7", "2018-04-07", "Everton", "Liverpool", [0, 0]),
    2500052: ("m_30844f755492a160", "2018-04-14", "Liverpool", "Bournemouth", [3, 0]),
    2500068: ("m_b1f289c55e299c56", "2018-04-21", "West Bromwich Albion", "Liverpool", [2, 2]),
    2500072: ("m_5507087688d3db16", "2018-04-28", "Liverpool", "Stoke City", [0, 0]),
    2500082: ("m_0b93b7ef73afc07f", "2018-05-06", "Chelsea", "Liverpool", [1, 0]),
    2500092: ("m_00e972c3ad964f1a", "2018-05-13", "Liverpool", "Brighton & Hove Albion", [4, 0]),
    2500050: (
        "m_9c76b6d9ccab4fbf",
        "2018-04-14",
        "Crystal Palace",
        "Brighton & Hove Albion",
        [3, 2],
    ),
    2500061: (
        "m_9247deee4d6f36e4",
        "2018-04-17",
        "Brighton & Hove Albion",
        "Tottenham Hotspur",
        [1, 1],
    ),
    2500069: ("m_93d7d781850dc88e", "2018-04-28", "Burnley", "Brighton & Hove Albion", [0, 0]),
    2500081: (
        "m_78edfba64a143e12",
        "2018-05-04",
        "Brighton & Hove Albion",
        "Manchester United",
        [1, 0],
    ),
    2500024: (
        "m_e4fd98562aa93513",
        "2018-05-09",
        "Manchester City",
        "Brighton & Hove Albion",
        [3, 1],
    ),
    2500053: (
        "m_4e0f7509d0784561",
        "2018-04-15",
        "Manchester United",
        "West Bromwich Albion",
        [0, 1],
    ),
    2500059: ("m_fbc02a8de764b776", "2018-04-18", "Bournemouth", "Manchester United", [0, 2]),
    2500073: ("m_000d529770309408", "2018-04-29", "Manchester United", "Arsenal", [2, 1]),
    2500028: ("m_881c7361d456d850", "2018-05-10", "West Ham United", "Manchester United", [0, 0]),
    2500093: ("m_ac2bcc2d5032549d", "2018-05-13", "Manchester United", "Watford", [1, 0]),
}
FIELDS = (
    "passes",
    "completed",
    "attempted",
    "entries",
    "left",
    "centre",
    "right",
    "shots",
    "goals",
    "level_entries",
    "level_centre",
)


def _events(path: Path, match_ids: set[int]) -> dict[int, list]:
    # Keep each selected fixture once, even when both teams have a debrief.
    with ZipFile(path) as archive:
        data = archive.read("events_England.json").decode()
    selected = {mid: [] for mid in match_ids}
    decoder = json.JSONDecoder()
    start = re.compile(r"[,\s]*")
    offset = 1
    for _ in range(643150):
        event, offset = decoder.raw_decode(data, start.match(data, offset).end())
        if event["matchId"] in selected:
            selected[event["matchId"]].append(event)
    if data[offset:].strip() != "]":
        raise ValueError("Unexpected England event count")
    return selected


def _roster(formation: dict, names: dict) -> dict:
    on = {p["playerId"]: 0 for p in formation["lineup"]}
    off = {}
    if len(on) != 11 or len(formation["lineup"]) != 11:
        raise ValueError("Invalid lineup")
    for sub in formation["substitutions"]:
        start, end, minute = sub["playerIn"], sub["playerOut"], sub["minute"]
        if (
            start in on
            or end not in on
            or end in off
            or type(minute) is not int
            or not on[end] < minute <= 120
        ):
            raise ValueError("Invalid substitution")
        on[start] = off[end] = minute
    if len({names.get(pid) for pid in on if names.get(pid)}) != len(on):
        raise ValueError("Ambiguous or missing player name")
    return {
        pid: {"name": names[pid], "on": minute, "off": off.get(pid)} for pid, minute in on.items()
    }


def _pass(stats: dict, positions: list, tags: set, level: bool) -> None:
    start, end = positions
    if len(tags & {1801, 1802}) != 1 or any(
        type(p[k]) is not int or not 0 <= p[k] <= 100 for p in positions for k in "xy"
    ):
        raise ValueError("Invalid pass outcome or coordinates")
    completed = 1801 in tags
    stats["passes"] += 1
    stats["completed"] += int(completed)
    if start["x"] <= 66 < end["x"]:
        stats["attempted"] += 1
        if completed:
            lane = "left" if end["y"] < 34 else "right" if end["y"] > 66 else "centre"
            stats["entries"] += 1
            stats[lane] += 1
            stats["level_entries"] += int(level)
            stats["level_centre"] += int(level and lane == "centre")


def _sum(rows: list) -> dict:
    return {field: sum(row[field] for row in rows) for field in FIELDS}


def _match(game: dict, events: list, teams: dict, names: dict, club: int | None = None) -> dict:
    if club is None:
        club = CLUB
    mid = game["wyId"]
    match_id, date, home, away, final = FIXTURES[mid]
    sides = sorted(game["teamsData"].values(), key=lambda t: t["side"] != "home")
    ids = [t["teamId"] for t in sides]
    if (
        game["dateutc"][:10] != date
        or game["status"] != "Played"
        or game["duration"] != "Regular"
        or [t["side"] for t in sides] != ["home", "away"]
        or club not in ids
        or [teams[i] for i in ids] != [home, away]
        or [t["score"] for t in sides] != final
    ):
        raise ValueError("Mismatched fixture")
    if (
        len({e["id"] for e in events}) != len(events)
        or any(e["matchId"] != mid for e in events)
        or {e["matchPeriod"] for e in events} != {"1H", "2H"}
        or {e["teamId"] for e in events} != set(ids)
    ):
        raise ValueError("Inconsistent event set")
    roster = _roster(sides[ids.index(club)]["formation"], names)
    halves = {
        "1H": {p: dict.fromkeys(FIELDS, 0) for p, r in roster.items() if r["on"] < 45},
        "2H": {
            p: dict.fromkeys(FIELDS, 0) for p, r in roster.items() if not r["off"] or r["off"] > 45
        },
    }
    score, half = [0, 0], [0, 0]
    clock = itemgetter("matchPeriod", "eventSec")
    # Simultaneous events share the score strictly before their timestamp.
    for (period, sec), group in groupby(sorted(events, key=clock), key=clock):
        level = score[0] == score[1]
        for e in group:
            tags = {t["id"] for t in e["tags"]}
            if sec < 0 or tags & {102, 1701, 1703}:
                raise ValueError("Unexpected clock, own goal or dismissal")
            shot = e["eventId"] == 10 or e["subEventId"] in (33, 35)
            goal = shot and 101 in tags
            if goal:
                side = ids.index(e["teamId"])
                score[side] += 1
                if period == "1H":
                    half[side] += 1
            if e["teamId"] != club or (not shot and e["eventId"] != 8):
                continue
            stats = halves[period].get(e["playerId"])
            if stats is None:
                raise ValueError("Player absent in this period")
            if shot:
                stats["shots"] += 1
                stats["goals"] += int(goal)
            else:
                _pass(stats, e["positions"], tags, level)
    if score != final:
        raise ValueError("Scoring events disagree with result")

    full = {p: _sum([h[p] for h in halves.values() if p in h]) for p in roster}
    periods = []
    for counts in [full, *halves.values()]:
        players = [{**roster[p], "stats": stats} for p, stats in counts.items()]
        periods.append({"team": _sum(list(counts.values())), "players": players})
    return {
        "match_id": match_id,
        "wyscout_id": mid,
        "date": date,
        "home": home,
        "away": away,
        "full_time": score,
        "half_time": half,
        "periods": periods,
    }


def build(directory: Path, *, clubs: bool = False) -> dict:
    for name, (_, expected) in SOURCES.items():
        with (directory / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"Digest mismatch for {name}")
    teams = {t["wyId"]: t["name"] for t in json.loads((directory / "teams.json").read_bytes())}
    if teams[1659] != "AFC Bournemouth":
        raise ValueError("Unexpected Bournemouth identity")
    teams[1659] = "Bournemouth"
    # Some short names in this release contain a second layer of Unicode escaping.
    names = {
        p["wyId"]: re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), p["shortName"])
        for p in json.loads((directory / "players.json").read_bytes())
    }
    with ZipFile(directory / "matches.zip") as archive:
        games = json.loads(archive.read("matches_England.json"))
    season = [g for g in games if g["competitionId"] == 364 and g["seasonId"] == 181150]
    selected = []
    for club in ADDED_CLUBS if clubs else (CLUB,):
        schedule = sorted(
            (g for g in season if str(club) in g["teamsData"]), key=itemgetter("dateutc")
        )
        reviewed = {mid for mid, row in FIXTURES.items() if teams[club] in row[2:4]}
        if (
            len(schedule) != 38
            or len(reviewed) != 6
            or {g["wyId"] for g in schedule[-6:]} != reviewed
        ):
            raise ValueError(f"Unexpected {teams[club]} season")
        selected.extend((club, g) for g in schedule[-6:])
    events = _events(directory / "events.zip", {g["wyId"] for _, g in selected})
    matches = []
    for club, game in selected:
        record = _match(game, events[game["wyId"]], teams, names, club)
        if clubs:
            record["team"] = teams[club]
        matches.append(record)
    return {
        "source_id": "pappalardo-wyscout-events",
        "license": "CC-BY-4.0",
        "era": "2017/18",
        "matches": matches,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--clubs", action="store_true", help="Build the Brighton and Man United pack"
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or (CLUBS_OUTPUT if args.clubs else OUTPUT)
    payload = json.dumps(
        build(args.directory, clubs=args.clubs), ensure_ascii=False, separators=(",", ": ")
    )
    # Keep one line per match header, period and player for review.
    for key, indent in (("match_id", 2), ("team", 4), ("name", 6)):
        token = '{"' + key + '":'
        payload = payload.replace(token, "\n" + " " * indent + token)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes((payload + "\n").encode())
