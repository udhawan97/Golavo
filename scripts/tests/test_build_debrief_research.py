"""Lock the three six-game samples without requiring raw data or network in CI."""

import json
from collections import Counter

import pytest

from scripts import build_debrief_research as pilot

# Independent pilot recount in half order: passes, completed, attempted, entries,
# left, centre, right, shots, goals, entries while level, central while level.
HALVES = [
    (308, 277, 31, 24, 11, 3, 10, 8, 0, 24, 3),
    (235, 196, 40, 25, 6, 4, 15, 3, 0, 25, 4),
    (339, 297, 43, 32, 6, 6, 20, 10, 1, 9, 0),
    (277, 243, 32, 24, 5, 10, 9, 10, 2, 0, 0),
    (304, 273, 43, 36, 11, 8, 17, 5, 1, 3, 1),
    (252, 204, 37, 26, 6, 9, 11, 4, 1, 3, 1),
    (278, 231, 41, 29, 9, 3, 17, 7, 0, 29, 3),
    (333, 291, 48, 39, 14, 10, 15, 12, 0, 39, 10),
    (362, 331, 43, 27, 13, 5, 9, 5, 0, 19, 5),
    (389, 335, 56, 46, 25, 5, 16, 5, 0, 0, 0),
    (328, 288, 45, 33, 10, 13, 10, 15, 2, 20, 6),
    (387, 355, 47, 40, 13, 11, 16, 6, 2, 0, 0),
]
BRIGHTON_HALVES = [
    (145, 109, 27, 14, 5, 1, 8, 4, 2, 0, 0),
    (181, 139, 41, 26, 10, 4, 12, 5, 0, 0, 0),
    (188, 149, 12, 6, 1, 1, 4, 5, 0, 6, 1),
    (160, 117, 32, 21, 13, 2, 6, 3, 1, 21, 2),
    (216, 168, 32, 19, 9, 3, 7, 4, 0, 19, 3),
    (187, 148, 28, 21, 15, 3, 3, 4, 0, 21, 3),
    (180, 148, 29, 19, 8, 4, 7, 8, 0, 19, 4),
    (107, 86, 12, 8, 4, 1, 3, 3, 1, 4, 0),
    (144, 120, 15, 9, 1, 2, 6, 2, 1, 6, 1),
    (146, 125, 15, 12, 5, 1, 6, 4, 0, 0, 0),
    (122, 93, 15, 8, 1, 1, 6, 1, 0, 4, 1),
    (132, 101, 20, 12, 3, 3, 6, 1, 0, 0, 0),
]
UNITED_HALVES = [
    (383, 354, 50, 45, 23, 15, 7, 6, 0, 45, 15),
    (347, 299, 62, 54, 18, 10, 26, 6, 0, 27, 3),
    (299, 260, 31, 19, 9, 4, 6, 7, 1, 9, 3),
    (247, 213, 33, 24, 4, 6, 14, 6, 1, 0, 0),
    (321, 286, 29, 17, 6, 5, 6, 7, 1, 5, 2),
    (300, 268, 29, 24, 10, 4, 10, 8, 1, 22, 3),
    (309, 276, 36, 28, 10, 4, 14, 3, 0, 28, 4),
    (358, 330, 43, 34, 17, 8, 9, 12, 0, 5, 0),
    (304, 273, 38, 30, 10, 9, 11, 8, 0, 30, 9),
    (268, 240, 35, 30, 14, 6, 10, 8, 0, 30, 6),
    (241, 201, 30, 23, 16, 4, 3, 4, 1, 19, 3),
    (204, 163, 31, 23, 10, 7, 6, 3, 0, 0, 0),
]


@pytest.mark.parametrize(
    "path, club, halves, half_times",
    [
        (pilot.OUTPUT, "Liverpool", HALVES, [[0, 0], [1, 0], [0, 1], [0, 0], [1, 0], [2, 0]]),
        (
            pilot.CLUBS_OUTPUT,
            "Brighton & Hove Albion",
            BRIGHTON_HALVES,
            [[3, 2], [0, 0], [0, 0], [0, 0], [2, 1], [2, 0]],
        ),
        (
            pilot.CLUBS_OUTPUT,
            "Manchester United",
            UNITED_HALVES,
            [[0, 0], [0, 1], [1, 0], [0, 0], [0, 0], [1, 0]],
        ),
    ],
)
def test_published_pilot_reconciles_by_half_and_player(path, club, halves, half_times):
    manifest = json.loads(path.with_name("manifest.json").read_bytes())
    assert {
        item["name"]: (item["figshare_file_id"], item["sha256"])
        for item in manifest["source_files"]
    } == pilot.SOURCES
    games = [
        g for g in json.loads(path.read_bytes())["matches"] if g.get("team", "Liverpool") == club
    ]
    reviewed = {mid for mid, row in pilot.FIXTURES.items() if club in row[2:4]}
    assert {g["wyscout_id"] for g in games} == reviewed
    assert [g["date"] for g in games] == sorted(g["date"] for g in games)
    assert [g["half_time"] for g in games] == half_times
    for i, game in enumerate(games):
        fixture = tuple(game[k] for k in ("match_id", "date", "home", "away", "full_time"))
        assert fixture == pilot.FIXTURES[game["wyscout_id"]]
        full, first, second = game["periods"]
        for h, period in enumerate((first, second)):
            assert tuple(period["team"][k] for k in pilot.FIELDS) == halves[2 * i + h]
        for period in game["periods"]:
            team = Counter()
            for player in period["players"]:
                assert set(player) == {"name", "on", "off", "stats"}
                assert set(player["stats"]) == set(pilot.FIELDS)
                assert all(type(n) is int and n >= 0 for n in player["stats"].values())
                team.update(player["stats"])
            assert dict(team) == period["team"]
        for player in full["players"]:
            appearances = [
                p
                for half in (first, second)
                for p in half["players"]
                if p["name"] == player["name"]
            ]
            assert len(appearances) == (player["on"] < 45) + (
                player["off"] is None or player["off"] > 45
            )
            assert all(
                sum(p["stats"][k] for p in appearances) == player["stats"][k] for k in pilot.FIELDS
            )


def test_shared_fixture_has_two_distinct_rosters():
    games = json.loads(pilot.CLUBS_OUTPUT.read_bytes())["matches"]
    assert [g["team"] for g in games] == ["Brighton & Hove Albion"] * 6 + ["Manchester United"] * 6
    home, away = (g for g in games if g["match_id"] == "m_78edfba64a143e12")
    assert home["team"] == home["home"] and away["team"] == away["away"]
    assert [g["periods"][0]["team"]["goals"] for g in (home, away)] == [1, 0]
    home_names, away_names = [{p["name"] for p in g["periods"][0]["players"]} for g in (home, away)]
    assert home_names.isdisjoint(away_names)
    assert "P. Groß" in home_names and "M. Darmian" in away_names


def test_henderson_appearances():
    games = json.loads(pilot.OUTPUT.read_bytes())["matches"]
    henderson = [
        next(p for p in g["periods"][0]["players"] if p["name"] == "J. Henderson")
        for g in games[-2:]
    ]
    assert [p["on"] for p in henderson] == [59, 0]
    assert [henderson[1]["stats"][k] for k in ("entries", "attempted", "centre")] == [21, 24, 3]


def test_half_time_sub_and_score_before_each_event():
    formation = {
        "lineup": [{"playerId": i} for i in range(1, 12)],
        "substitutions": [{"playerIn": 12, "playerOut": 1, "minute": 45}],
    }
    game = {
        "wyId": 2500068,
        "dateutc": "2018-04-21",
        "status": "Played",
        "duration": "Regular",
        "teamsData": {
            "1": {"teamId": 1, "side": "home", "score": 2},
            "1612": {"teamId": 1612, "side": "away", "score": 2, "formation": formation},
        },
    }
    teams = {1: "West Bromwich Albion", 1612: "Liverpool"}
    names = {i: f"Player {i}" for i in range(1, 13)}

    def event(key, h, sec, team, kind):
        return {
            "id": key,
            "matchId": game["wyId"],
            "matchPeriod": h,
            "eventSec": sec,
            "teamId": team,
            "playerId": 1 if h == "1H" else 12,
            "eventId": kind,
            "subEventId": 33 if kind == 3 else 0,
            "tags": [{"id": 1801 if kind == 8 else 101}],
            "positions": [{"x": 66, "y": 20}, {"x": 67, "y": 34}],
        }

    events = [
        event(1, "1H", 15, 1612, 3),
        event(2, "1H", 15, 1612, 8),  # same time as first goal, still level
        event(3, "2H", 1, 1612, 8),  # Liverpool still lead
        event(4, "2H", 2, 1, 10),
        event(5, "2H", 3, 1612, 8),  # level again
        event(6, "2H", 4, 1612, 10),
        event(7, "2H", 5, 1, 10),
    ]
    report = pilot._match(game, events, teams, names)
    assert report["half_time"] == [0, 1]
    full, first, second = report["periods"]
    assert full["team"]["level_centre"] == 2
    assert full["team"]["centre"] == 3
    assert len(first["players"]) == len(second["players"]) == 11
    assert first["players"][0]["off"] == second["players"][-1]["on"] == 45
    game["teamsData"]["1"]["formation"] = formation
    opposing = pilot._match(game, events, teams, names, club=1)
    assert opposing["full_time"] == report["full_time"]
    assert opposing["periods"][0]["team"]["passes"] == 0
    assert opposing["periods"][0]["team"]["goals"] == 2
    with pytest.raises(ValueError, match="Mismatched fixture"):
        pilot._match(game, events, teams, names, club=1611)
    with pytest.raises(ValueError, match="Scoring events"):
        pilot._match(game, events[:-1], teams, names)
    with pytest.raises(ValueError, match="Inconsistent event"):
        pilot._match(game, events + events[:1], teams, names)
    with pytest.raises(ValueError, match="Player absent"):
        pilot._match(game, [*events[:2], dict(events[2], playerId=1), *events[3:]], teams, names)
    formation["substitutions"][0]["playerIn"] = 2
    with pytest.raises(ValueError, match="Invalid substitution"):
        pilot._match(game, events, teams, names)


@pytest.mark.parametrize("tags, y", [(set(), 50), ({1801, 1802}, 50), ({1801}, 101), ({1801}, -1)])
def test_reject_invalid_pass(tags, y):
    with pytest.raises(ValueError, match="Invalid pass"):
        pilot._pass({}, [{"x": 10, "y": 50}, {"x": 95, "y": y}], tags, True)


def test_reject_unverified_archive(tmp_path):
    (tmp_path / "events.zip").write_bytes(b"unverified")
    with pytest.raises(ValueError, match="Digest mismatch for events.zip"):
        pilot.build(tmp_path)
