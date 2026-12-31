"""Verify the optional historical layer against the real, immutable match index."""

import shutil

import pytest
from fastapi.testclient import TestClient
from golavo_core import resources
from golavo_server import main, matches, research_pack

BRIGHTON = "m_00e972c3ad964f1a"
UNITED = "m_78edfba64a143e12"
FIXTURES = {
    "m_8500cff75431bdc7": (49, 7, 11),
    "m_30844f755492a160": (56, 16, 20),
    "m_b1f289c55e299c56": (62, 17, 9),
    "m_5507087688d3db16": (68, 13, 19),
    "m_0b93b7ef73afc07f": (73, 10, 10),
    BRIGHTON: (73, 24, 21),
}


def test_debrief_reconciles_every_fixture_and_only_uses_earlier_evidence():
    client = TestClient(main.app)
    for i, (match_id, expected) in enumerate(FIXTURES.items()):
        result = client.get(f"/api/v1/matches/{match_id}/debrief").json()
        assert result["season"] is None and all(t["change"] is None for t in result["teams"])
        evidence = result.pop("research")
        if match_id == BRIGHTON:
            assert result.pop("opponent_research")["team"] == "Brighton & Hove Albion"
        assert result == matches.match_debrief(match_id)
        assert evidence["source_id"] == "pappalardo-wyscout-events"
        assert evidence["license"] == "CC-BY-4.0" and evidence["era"] == "2017/18"
        assert evidence["team"] == "Liverpool"
        assert [h["match_id"] for h in evidence["previous"]] == list(FIXTURES)[:i]
        assert all(h["date"] < result["date"] for h in evidence["previous"])
        current, first, second = evidence["periods"]
        assert (
            current["team"]["entries"],
            current["team"]["centre"],
            current["team"]["shots"],
        ) == expected
        for key, n in current["team"].items():
            assert n == first["team"][key] + second["team"][key]
            for period in evidence["periods"]:
                assert period["team"][key] == sum(p["stats"][key] for p in period["players"])
        if i < 3:
            assert evidence["comparison"] is None
    assert evidence["comparison"] == [
        {"average": 12.6, "per_100": 3.7, "prior_per_100": 2.4},
        {"average": 5, "per_100": 4.5, "prior_per_100": 1.8},
        {"average": 7.6, "per_100": 3.1, "prior_per_100": 3.0},
    ]
    assert current["team"]["level_entries"] == 20 and current["team"]["level_centre"] == 6
    jordan = next(p["stats"] for p in current["players"] if p["name"] == "J. Henderson")
    assert [jordan[k] for k in ("entries", "attempted", "centre")] == [21, 24, 3]


@pytest.mark.parametrize(
    ("club", "fixtures", "central", "rates"),
    [
        (
            "Brighton & Hove Albion",
            [
                "m_9c76b6d9ccab4fbf",
                "m_9247deee4d6f36e4",
                "m_93d7d781850dc88e",
                UNITED,
                "m_e4fd98562aa93513",
                BRIGHTON,
            ],
            [5, 3, 6, 5, 3, 4],
            (2.1, 1.7),
        ),
        (
            "Manchester United",
            [
                "m_4e0f7509d0784561",
                "m_fbc02a8de764b776",
                "m_000d529770309408",
                UNITED,
                "m_881c7361d456d850",
                "m_ac2bcc2d5032549d",
            ],
            [25, 10, 9, 12, 15, 11],
            (2.0, 2.6),
        ),
    ],
)
def test_club_history_never_mixes_sides(club, fixtures, central, rates):
    client = TestClient(main.app)
    for i, match_id in enumerate(fixtures):
        result = client.get(f"/api/v1/matches/{match_id}/debrief").json()
        sides = [result.pop("research")]
        if match_id in (BRIGHTON, UNITED):
            sides.append(result.pop("opponent_research"))
            assert [side["team"] for side in sides] == [t["team"] for t in result["teams"]]
        assert result == matches.match_debrief(match_id)
        (evidence,) = [side for side in sides if side["team"] == club]
        assert evidence["periods"][0]["team"]["centre"] == central[i]
        assert [p["match_id"] for p in evidence["previous"]] == fixtures[:i]
        assert (evidence["comparison"] is None) == (i < 3)
        if match_id == UNITED:
            full = evidence["comparison"][0]
            assert (full["per_100"], full["prior_per_100"]) == rates


@pytest.mark.parametrize(
    "change",
    [
        {"source": "openfootball-england"},
        {"date": "2018-05-12"},
        {"competition": "Friendly"},
        {"match_id": "m_different"},
        {"full_time": [2, 0]},
        {"half_time": [1, 0]},
        {"season": "2018-19"},
        {"teams": [{"team": "Brighton & Hove Albion"}, {"team": "Liverpool"}]},
    ],
)
def test_unmatched_result_cannot_borrow_the_pilot(change):
    result = matches.match_debrief(BRIGHTON)
    for team in result["teams"]:
        assert research_pack.debrief({**result, **change}, team["team"]) is None


def test_no_pack_or_altered_bytes_leave_the_score_intact(monkeypatch, tmp_path):
    result = matches.match_debrief(BRIGHTON)
    root = resources.resource_root()
    monkeypatch.setattr(resources, "resource_root", lambda: tmp_path)
    client = TestClient(main.app)
    url = f"/api/v1/matches/{BRIGHTON}/debrief"
    assert client.get(url).json() == result
    name = "wyscout-liverpool-2018"
    pack = tmp_path / "packs" / name
    shutil.copytree(root / "packs" / name, pack)
    shutil.copyfile(root / "packs/isolated.json", pack.parent / "isolated.json")
    assert client.get(url).json()["research"]["wyscout_id"] == 2500092
    data = pack / "liverpool-2018.json"
    data.write_bytes(data.read_bytes() + b" ")
    assert client.get(url).json() == result
    clubs = "wyscout-clubs-2018"
    shutil.copytree(root / "packs" / clubs, pack.parent / clubs)
    fallback = client.get(url).json()
    assert fallback.pop("research")["team"] == "Brighton & Hove Albion"
    assert fallback == result
    (pack.parent / clubs / "clubs-2018.json").write_text("{}")
    assert client.get(url).json() == result
