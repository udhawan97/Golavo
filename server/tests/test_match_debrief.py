"""A result-only comparison never fits a forecast or reads a provider."""

from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from golavo_core.identity import normalize
from golavo_server import main, matches

PATH = "/api/v1/matches/m_5/debrief"
SOURCE = "openfootball-england"


def game(day, home, away, final, half):
    date = pd.Timestamp(2024, 9, day)
    return dict(
        match_id=f"m_{day}",
        date=date,
        kickoff_utc=date.tz_localize("UTC"),
        kickoff_precision="exact",
        competition="English Premier League",
        home_team=home,
        away_team=away,
        source_kind="club",
        source_id="openfootball-football-json",
        identity_source_id=SOURCE,
        result_source_id=SOURCE,
        is_complete=True,
        upstream_fixture_key=f"{SOURCE}:2024-25:{day}:{normalize(home)}-{normalize(away)}",
        home_score=final[0],
        away_score=final[1],
        ht_home_score=half[0],
        ht_away_score=half[1],
    )


@pytest.fixture
def rows():
    return [
        game(1, "One", "Reds", (1, 0), (0, 0)),
        game(2, "Reds", "Two", (0, 1), (0, 0)),
        game(3, "Three", "Reds", (0, 0), (0, 0)),
        game(4, "Reds", "Four", (0, 0), (None, None)),
        game(5, "Reds", "Blues", (0, 3), (0, 0)),
        game(6, "Blues", "Reds", (9, 0), (0, 0)),
    ]


def request(rows, monkeypatch, tmp_path: Path, *, current=True):
    frame = pd.DataFrame(rows)
    for col in ("ht_home_score", "ht_away_score", "home_score", "away_score"):
        frame[col] = pd.array(frame[col], dtype="Int16")
    snapshot = matches.IndexSnapshot(frame, "a" * 64, 0)
    monkeypatch.setattr(matches, "index_snapshot", lambda: snapshot)
    monkeypatch.setattr(matches, "snapshot_is_current", lambda s: current and s is snapshot)
    monkeypatch.setattr(main, "ARTIFACT_DIR", tmp_path)
    marker = tmp_path / "fa_sealed.json"
    marker.write_bytes(b"unchanged")
    before = frame.copy()
    response = TestClient(main.app).get(PATH)
    pd.testing.assert_frame_equal(frame, before)
    assert marker.read_bytes() == b"unchanged"
    return response


def test_comparison_is_directional_and_skips_unreported_halves(rows, monkeypatch, tmp_path):
    result = request(rows[::-1], monkeypatch, tmp_path).json()
    assert result["season"] == "2024-25" and result["source"] == SOURCE
    assert result["index_sha256"] == "a" * 64
    home, away = result["teams"]
    assert home["prior_count"] == 4
    assert away == {"team": "Blues", "prior_count": 0, "change": None}
    change = home["change"]
    assert (change["period"], change["action"], change["goals"]) == ("second", "conceded", 3)
    assert change["average"] == 0.67 and not change["tied"]
    assert [x["goals"] for x in change["history"]] == [1, 1, 0]
    assert [x["opponent"] for x in change["history"]] == ["One", "Two", "Three"]


def test_missing_half_and_away_perspective(rows, monkeypatch, tmp_path):
    rows[4] = game(5, "Blues", "Reds", (3, 0), (None, None))
    result = request(rows, monkeypatch, tmp_path).json()
    assert result["half_time"] is None
    change = result["teams"][1]["change"]
    assert (change["period"], change["average"], change["goals"]) == ("full", 0.5, 3)


def test_no_season_guess_for_fiorentina_opener(rows, monkeypatch, tmp_path):
    for i, r in enumerate(rows):
        day = pd.Timestamp("2020-09-19" if i == 4 else f"2020-07-{20 + i}")
        r.update(
            competition="Serie A",
            home_team="Fiorentina",
            date=day,
            kickoff_utc=day.tz_localize("UTC"),
            result_source_id=r["source_id"],
            identity_source_id=r["source_id"],
            upstream_fixture_key=f"openfootball-football-json:m_{i + 1}",
        )
    result = request(rows, monkeypatch, tmp_path).json()
    assert result["season"] is None and result["teams"][0]["change"] is None


@pytest.mark.parametrize(
    "update",
    [
        {"is_complete": False},
        {"home_score": None},
        {"home_score": -1},
        {"ht_home_score": 1},
        {"ht_home_score": None},
        {"result_source_id": "overlay"},
        {"kickoff_utc": pd.Timestamp("2099-01-01", tz="UTC")},
        {"competition": "Friendly"},
    ],
)
def test_untrusted_result_is_unavailable(rows, update, monkeypatch, tmp_path):
    rows[4].update(update)
    assert request(rows, monkeypatch, tmp_path).status_code == 422


def test_self_play_cannot_supply_a_comparison(rows, monkeypatch, tmp_path):
    rows[0] = game(1, "Reds", "Reds", (0, 9), (0, 0))
    assert request(rows, monkeypatch, tmp_path).status_code == 422


def test_duplicate_or_retired_index_is_never_served(rows, monkeypatch, tmp_path):
    assert request(rows + [rows[4]], monkeypatch, tmp_path).status_code == 422
    assert request(rows[:4], monkeypatch, tmp_path).status_code == 404
    assert request(rows, monkeypatch, tmp_path, current=False).status_code == 409


def test_compare_only_trusted_earlier_matches_in_the_same_season(rows, monkeypatch, tmp_path):
    rows[0]["upstream_fixture_key"] = f"{SOURCE}:2023-24:1:one-reds"
    rows[1]["result_source_id"] = "overlay"
    rows[2]["competition"] = "Serie A"
    view = request(rows, monkeypatch, tmp_path).json()["teams"][0]
    assert view == {"team": "Reds", "prior_count": 1, "change": None}


def test_last_five_exclude_old_outlier_and_keep_joint_changes(monkeypatch, tmp_path):
    rows = [game(i, "Reds", f"Opponent{i}", (0, 0), (0, 0)) for i in range(1, 8)]
    rows[0]["home_score"] = 10
    rows[4]["match_id"], rows[6]["match_id"] = "m_7", "m_5"
    rows[6].update(home_score=1, away_score=1)
    change = request(rows, monkeypatch, tmp_path).json()["teams"][0]["change"]
    assert change["tied"] and change["goals"] == 1 and change["average"] == 0
    assert len(change["history"]) == 5
    assert change["history"][0]["date"] == "2024-09-02"
