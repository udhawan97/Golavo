from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from datetime import UTC, datetime
from pathlib import Path
from threading import Event
from urllib.error import HTTPError

import pytest
from fastapi.testclient import TestClient
from golavo_server import (
    main as server_main,
)
from golavo_server import (
    openligadb_jobs,
    openligadb_overlay,
    openligadb_source,
    openligadb_state,
    runtime,
)
from jsonschema import Draft202012Validator, FormatChecker


class FakeOpenLigaDB:
    def __init__(
        self,
        *,
        duplicate_league: bool = False,
        finished_without_final: bool = False,
        match_id: int = 83161,
        last_change: str = "2026-07-15T11:47:24.363",
    ):
        self.duplicate_league = duplicate_league
        self.finished_without_final = finished_without_final
        self.match_id = match_id
        self.last_change = last_change
        self.paths: list[str] = []

    def get_path(self, path: str, *, season: str, cancel=None, max_bytes=None):
        assert openligadb_source.approved_path(path, season=season)
        self.paths.append(path)
        if path == f"/getavailableleagues/{season}":
            league = {
                "leagueId": 4937,
                "leagueName": f"1. Fußball-Bundesliga {season}/{int(season) + 1}",
                "leagueShortcut": "bl1",
                "leagueSeason": season,
                "sport": {"sportId": 1, "sportName": "Fußball"},
            }
            payload = [league, dict(league)] if self.duplicate_league else [league]
        elif path == f"/getavailablegroups/bl1/{season}":
            payload = [{"groupName": "1. Spieltag", "groupOrderID": 1, "groupID": 50633}]
        elif path == f"/getlastchangedate/bl1/{season}/1":
            payload = self.last_change
        elif path == f"/getmatchdata/bl1/{season}/1":
            payload = [
                {
                    "matchID": self.match_id,
                    "matchDateTime": f"{season}-08-29T15:30:00",
                    "timeZoneID": "W. Europe Standard Time",
                    "leagueId": 4937,
                    "leagueName": f"1. Fußball-Bundesliga {season}/{int(season) + 1}",
                    "leagueSeason": int(season),
                    "leagueShortcut": "bl1",
                    "matchDateTimeUTC": f"{season}-08-29T13:30:00Z",
                    "group": {
                        "groupName": "1. Spieltag",
                        "groupOrderID": 1,
                        "groupID": 50633,
                    },
                    "team1": {
                        "teamId": 81,
                        "teamName": "1. FSV Mainz 05",
                        "shortName": "Mainz",
                        "teamIconUrl": "https://example.invalid/logo.svg",
                    },
                    "team2": {
                        "teamId": 31,
                        "teamName": "SC Paderborn 07",
                        "shortName": "Paderborn",
                        "teamIconUrl": "https://example.invalid/logo.svg",
                    },
                    "lastUpdateDateTime": "2026-07-03T07:36:40.837",
                    "matchIsFinished": self.finished_without_final,
                    "matchResults": [],
                    "goals": [],
                }
            ]
        else:  # pragma: no cover - a new endpoint must update the test allowlist
            raise AssertionError(path)
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
        return openligadb_source.HttpResponse(
            status=200,
            headers={"content-type": "application/json; charset=utf-8"},
            body=body,
            final_url=openligadb_source.API_ORIGIN + path,
        )


class OfflineOpenLigaDB(FakeOpenLigaDB):
    def get_path(self, path: str, *, season: str, cancel=None, max_bytes=None):
        raise openligadb_source.OpenLigaDBError("offline", "source is offline")


class LiveShapedFrauenBundesliga:
    """Pinned shape observed from the live ffb1 2026 group-one endpoints."""

    def get_path(self, path: str, *, season: str, cancel=None, max_bytes=None):
        assert season == "2026"
        if path == "/getavailableleagues/2026":
            payload = [
                {
                    "leagueId": 5972,
                    "leagueName": "Frauen Fußballbundesliga",
                    "leagueShortcut": "ffb1",
                    "leagueSeason": "2026",
                    "sport": {"sportId": 1, "sportName": "Fußball"},
                }
            ]
        elif path == "/getavailablegroups/ffb1/2026":
            payload = [
                {"groupName": "1. Spieltag", "groupOrderID": 1, "groupID": 52505},
                {"groupName": "27. Spieltag", "groupOrderID": 27, "groupID": 52531},
            ]
        elif path == "/getlastchangedate/ffb1/2026/1":
            payload = "2026-08-21T20:14:01.357"
        elif path == "/getlastchangedate/ffb1/2026/27":
            raise openligadb_source.OpenLigaDBError(
                "not_found", "OpenLigaDB returned HTTP 404", retryable=False
            )
        elif path == "/getmatchdata/ffb1/2026/1":
            payload = [
                {
                    "matchID": 85162,
                    "matchDateTime": "2026-08-21T18:20:00",
                    "timeZoneID": None,
                    "leagueId": 5972,
                    "leagueName": "Frauen Fußballbundesliga",
                    "leagueSeason": 2026,
                    "leagueShortcut": "ffb1",
                    "matchDateTimeUTC": "2026-08-21T16:20:00Z",
                    "group": {
                        "groupName": "1. Spieltag",
                        "groupOrderID": 1,
                        "groupID": 52505,
                    },
                    "team1": {
                        "teamId": 6447,
                        "teamName": "1. FC Union Berlin Frauen",
                        "shortName": "Union Berlin",
                    },
                    "team2": {
                        "teamId": 6063,
                        "teamName": "FC Bayern München Frauen",
                        "shortName": "Bayern",
                    },
                    "lastUpdateDateTime": "2026-08-21T20:14:01.357",
                    "matchIsFinished": True,
                    "matchResults": [
                        {
                            "pointsTeam1": 1,
                            "pointsTeam2": 4,
                            "resultTypeID": 2,
                        }
                    ],
                    "goals": [],
                }
            ]
        elif path == "/getmatchdata/ffb1/2026/27":
            payload = []
        else:  # pragma: no cover - the fixture freezes the exact endpoint set
            raise AssertionError(path)
        return openligadb_source.HttpResponse(
            status=200,
            headers={"content-type": "application/json; charset=utf-8"},
            body=json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode(),
            final_url=openligadb_source.API_ORIGIN + path,
        )


class MissingRevisionWithMatches(LiveShapedFrauenBundesliga):
    def get_path(self, path: str, *, season: str, cancel=None, max_bytes=None):
        if path == "/getmatchdata/ffb1/2026/27":
            return openligadb_source.HttpResponse(
                status=200,
                headers={"content-type": "application/json"},
                body=b'[{"unexpected":"source facts without revision metadata"}]',
                final_url=openligadb_source.API_ORIGIN + path,
            )
        return super().get_path(path, season=season, cancel=cancel, max_bytes=max_bytes)


def _ledger(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    ledger = tmp_path / "Application Support" / "com.golavo.app" / "ledger"
    ledger.mkdir(parents=True)
    monkeypatch.setenv("GOLAVO_DATA_DIR", str(ledger))
    return ledger


def _snapshot(staging: Path, fake: FakeOpenLigaDB | None = None) -> dict:
    return openligadb_source.capture_snapshot(
        staging / "raw",
        ["bl1"],
        fetcher=fake or FakeOpenLigaDB(),
        now=datetime(2026, 7, 15, tzinfo=UTC),
    )


def _install(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> dict:
    _ledger(monkeypatch, tmp_path)
    staging = openligadb_state.staging_dir() / "manual"
    staging.mkdir(parents=True)
    manifest = openligadb_overlay.write_generation(staging, _snapshot(staging))
    installed = openligadb_state.install_generation(staging, manifest["generation_id"])
    openligadb_state.activate_generation(installed.name, activated_at_utc="2026-07-15T12:00:00Z")
    openligadb_state.save_settings(
        {
            "enabled": True,
            "refresh_policy": "manual",
            "selected_competitions": ["bl1"],
            "license_accepted_at_utc": "2026-07-15T11:00:00Z",
        }
    )
    return manifest


def test_endpoint_allowlist_rejects_arbitrary_leagues_queries_hosts_and_redirects(
    monkeypatch,
) -> None:
    assert openligadb_source.approved_path("/getmatchdata/bl1/2026/1", season="2026")
    assert openligadb_source.approved_path("/getmatchdata/ffb1/2026/1", season="2026")
    assert not openligadb_source.approved_path("/getmatchdata/epl/2026/1", season="2026")
    assert not openligadb_source.approved_path("/getmatchdata/bl1/2026/Bayern", season="2026")
    assert not openligadb_source.approved_path("/getmatchdata/bl1/2026/1?x=1", season="2026")
    with pytest.raises(openligadb_source.OpenLigaDBError, match="unapproved"):
        openligadb_source._validate_url(
            "https://example.com/getmatchdata/bl1/2026/1", season="2026"
        )

    class RedirectResponse:
        status = 200
        headers = {"Content-Type": "application/json"}

        def geturl(self):
            return openligadb_source.API_ORIGIN + "/getmatchdata/bl1/2026/2"

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    monkeypatch.setattr(openligadb_source, "urlopen", lambda *_args, **_kwargs: RedirectResponse())
    with pytest.raises(openligadb_source.OpenLigaDBError) as redirected:
        openligadb_source.ApiFetcher().get_path("/getmatchdata/bl1/2026/1", season="2026")
    assert redirected.value.code == "unsafe_redirect"


def test_api_fetcher_classifies_missing_revision_resources(monkeypatch) -> None:
    def missing(*_args, **_kwargs):
        raise HTTPError(
            openligadb_source.API_ORIGIN + "/getlastchangedate/ffb1/2026/27",
            404,
            "Not Found",
            {},
            None,
        )

    monkeypatch.setattr(openligadb_source, "urlopen", missing)
    with pytest.raises(openligadb_source.OpenLigaDBError) as failure:
        openligadb_source.ApiFetcher().get_path("/getlastchangedate/ffb1/2026/27", season="2026")
    assert failure.value.code == "not_found"
    assert failure.value.retryable is False


def test_api_fetcher_retries_429_after_retry_after_delay(monkeypatch) -> None:
    path = "/getmatchdata/ffb1/2026/34"
    attempts = 0
    delays: list[float] = []

    class SuccessResponse:
        status = 200
        headers = {"Content-Type": "application/json"}

        def __init__(self) -> None:
            self._body = b"[]"

        def geturl(self):
            return openligadb_source.API_ORIGIN + path

        def read(self, _size):
            body, self._body = self._body, b""
            return body

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    def rate_limited_then_success(*_args, **_kwargs):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise HTTPError(
                openligadb_source.API_ORIGIN + path,
                429,
                "Too Many Requests",
                {"Retry-After": "2"},
                None,
            )
        return SuccessResponse()

    monkeypatch.setattr(openligadb_source, "urlopen", rate_limited_then_success)
    monkeypatch.setattr(openligadb_source.time, "sleep", delays.append)

    response = openligadb_source.ApiFetcher().get_path(path, season="2026")

    assert response.body == b"[]"
    assert attempts == 2
    assert delays == [2.0]


def test_api_fetcher_bounds_429_retries_without_retry_after(monkeypatch) -> None:
    path = "/getmatchdata/ffb1/2026/34"
    attempts = 0
    delays: list[float] = []

    def always_rate_limited(*_args, **_kwargs):
        nonlocal attempts
        attempts += 1
        raise HTTPError(
            openligadb_source.API_ORIGIN + path,
            429,
            "Too Many Requests",
            {},
            None,
        )

    monkeypatch.setattr(openligadb_source, "urlopen", always_rate_limited)
    monkeypatch.setattr(openligadb_source.time, "sleep", delays.append)

    with pytest.raises(openligadb_source.OpenLigaDBError, match="after 4 attempts") as failure:
        openligadb_source.ApiFetcher().get_path(path, season="2026")

    assert failure.value.code == "rate_limited"
    assert failure.value.retryable is True
    assert attempts == 4
    assert delays == [1.0, 2.0, 4.0]


def test_api_fetcher_uses_fallback_for_invalid_retry_after(monkeypatch) -> None:
    error = HTTPError(
        openligadb_source.API_ORIGIN + "/getmatchdata/ffb1/2026/34",
        429,
        "Too Many Requests",
        {"Retry-After": "NaN"},
        None,
    )

    assert openligadb_source._retry_delay_seconds(error, fallback=1.0) == 1.0


def test_api_fetcher_rejects_retry_after_beyond_local_budget(monkeypatch) -> None:
    path = "/getmatchdata/ffb1/2026/34"
    attempts = 0
    delays: list[float] = []

    def rate_limited(*_args, **_kwargs):
        nonlocal attempts
        attempts += 1
        raise HTTPError(
            openligadb_source.API_ORIGIN + path,
            429,
            "Too Many Requests",
            {"Retry-After": "3600"},
            None,
        )

    monkeypatch.setattr(openligadb_source, "urlopen", rate_limited)
    monkeypatch.setattr(openligadb_source.time, "sleep", delays.append)

    with pytest.raises(openligadb_source.OpenLigaDBError, match="exceeds") as failure:
        openligadb_source.ApiFetcher().get_path(path, season="2026")

    assert failure.value.code == "rate_limited"
    assert attempts == 1
    assert delays == []


def test_api_fetcher_allows_cancellation_during_retry_after(monkeypatch) -> None:
    path = "/getmatchdata/ffb1/2026/34"
    delays: list[float] = []

    def rate_limited(*_args, **_kwargs):
        raise HTTPError(
            openligadb_source.API_ORIGIN + path,
            429,
            "Too Many Requests",
            {"Retry-After": "30"},
            None,
        )

    class CancelDuringWait:
        def is_set(self):
            return False

        def wait(self, *, timeout):
            delays.append(timeout)
            return True

    monkeypatch.setattr(openligadb_source, "urlopen", rate_limited)

    with pytest.raises(openligadb_source.OpenLigaDBCancelled):
        openligadb_source.ApiFetcher().get_path(
            path,
            season="2026",
            cancel=CancelDuringWait(),
        )

    assert delays == [30.0]


def test_api_fetcher_retries_share_total_timeout_budget(monkeypatch) -> None:
    path = "/getmatchdata/ffb1/2026/34"
    elapsed = 0.0
    timeouts: list[float] = []

    def monotonic():
        return elapsed

    def sleep(delay):
        nonlocal elapsed
        elapsed += delay

    def slow_rate_limit(*_args, timeout, **_kwargs):
        nonlocal elapsed
        timeouts.append(timeout)
        elapsed += timeout
        raise HTTPError(
            openligadb_source.API_ORIGIN + path,
            429,
            "Too Many Requests",
            {},
            None,
        )

    monkeypatch.setattr(openligadb_source, "urlopen", slow_rate_limit)
    monkeypatch.setattr(openligadb_source.time, "monotonic", monotonic)
    monkeypatch.setattr(openligadb_source.time, "sleep", sleep)

    with pytest.raises(openligadb_source.OpenLigaDBError, match="exceeded 60 seconds") as failure:
        openligadb_source.ApiFetcher().get_path(path, season="2026")

    assert failure.value.code == "timeout"
    assert elapsed == 60.0
    assert timeouts == [20.0, 20.0, 17.0]


def test_api_fetcher_does_not_retry_rate_limit_after_redirect(monkeypatch) -> None:
    path = "/getmatchdata/ffb1/2026/34"
    attempts = 0
    delays: list[float] = []

    def redirected_rate_limit(*_args, **_kwargs):
        nonlocal attempts
        attempts += 1
        raise HTTPError(
            openligadb_source.API_ORIGIN + "/getmatchdata/ffb1/2026/33",
            429,
            "Too Many Requests",
            {"Retry-After": "2"},
            None,
        )

    monkeypatch.setattr(openligadb_source, "urlopen", redirected_rate_limit)
    monkeypatch.setattr(openligadb_source.time, "sleep", delays.append)

    with pytest.raises(openligadb_source.OpenLigaDBError) as failure:
        openligadb_source.ApiFetcher().get_path(path, season="2026")

    assert failure.value.code == "unsafe_redirect"
    assert failure.value.retryable is False
    assert attempts == 1
    assert delays == []


def test_current_frauen_bundesliga_identity_is_allowlisted_but_retired_fbl1_is_not() -> None:
    season = "2026"
    row = {
        "leagueId": 5972,
        "leagueName": "Frauen Fußballbundesliga",
        "leagueShortcut": "ffb1",
        "leagueSeason": season,
        "sport": {"sportId": 1, "sportName": "Fußball"},
    }
    resolved = openligadb_source._league_rows(json.dumps([row]).encode(), season)
    assert resolved["ffb1"]["leagueId"] == 5972
    assert openligadb_source.approved_path("/getavailablegroups/ffb1/2026", season=season)
    assert not openligadb_source.approved_path("/getavailablegroups/fbl1/2026", season=season)


def test_live_shaped_frauen_bundesliga_round_trips_without_inventing_timezone(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _ledger(monkeypatch, tmp_path)
    staging = openligadb_state.staging_dir() / "live-shaped-ffb1"
    staging.mkdir(parents=True)
    snapshot = openligadb_source.capture_snapshot(
        staging / "raw",
        ["ffb1"],
        fetcher=LiveShapedFrauenBundesliga(),
        now=datetime(2026, 8, 25, tzinfo=UTC),
    )
    manifest = openligadb_overlay.write_generation(staging, snapshot)
    installed = openligadb_state.install_generation(staging, manifest["generation_id"])
    openligadb_state.activate_generation(installed.name, activated_at_utc="2026-08-25T12:00:00Z")

    result = openligadb_overlay.list_matches(shortcut="ffb1")
    assert result["matches"][0]["source_match_id"] == 85162
    assert result["matches"][0]["kickoff_utc"] == "2026-08-21T16:20:00Z"
    database = openligadb_state.active_database()
    assert database is not None
    connection = openligadb_state.open_readonly_database(database)
    try:
        assert (
            connection.execute(
                "SELECT time_zone_id FROM matches WHERE source_match_id = 85162"
            ).fetchone()[0]
            is None
        )
        revision = connection.execute(
            "SELECT last_change_source_value, raw_sha256, raw_endpoint "
            "FROM groups WHERE shortcut = 'ffb1' AND group_order_id = 27"
        ).fetchone()
        assert tuple(revision) == (None, None, None)
    finally:
        connection.close()


def test_nonempty_group_without_revision_metadata_fails_closed(tmp_path: Path) -> None:
    with pytest.raises(openligadb_source.OpenLigaDBConflict, match="matches but no last-change"):
        openligadb_source.capture_snapshot(
            tmp_path / "raw",
            ["ffb1"],
            fetcher=MissingRevisionWithMatches(),
            now=datetime(2026, 8, 25, tzinfo=UTC),
        )


def test_source_capture_retains_raw_hashes_and_fails_closed_on_identity_conflict(tmp_path) -> None:
    staging = tmp_path / "ok"
    staging.mkdir()
    snapshot = _snapshot(staging)
    assert snapshot["source_id"] == "openligadb"
    assert snapshot["license"] == "ODbL-1.0"
    assert snapshot["capabilities"][0]["state"] == "available"
    assert len(snapshot["receipts"]) == 4
    for receipt in snapshot["receipts"]:
        raw = staging / "raw" / receipt["path"]
        assert raw.is_file()
        assert hashlib.sha256(raw.read_bytes()).hexdigest() == receipt["sha256"]

    conflict = tmp_path / "conflict"
    conflict.mkdir()
    with pytest.raises(openligadb_source.OpenLigaDBConflict, match="multiple"):
        _snapshot(conflict, FakeOpenLigaDB(duplicate_league=True))


def test_preflight_cancellation_leaves_no_partial_response(tmp_path) -> None:
    cancelled = Event()
    cancelled.set()
    raw = tmp_path / "raw"
    with pytest.raises(openligadb_source.OpenLigaDBCancelled):
        openligadb_source.capture_snapshot(
            raw,
            ["bl1"],
            fetcher=FakeOpenLigaDB(),
            cancel=cancelled,
            now=datetime(2026, 7, 15, tzinfo=UTC),
        )
    assert not list(raw.rglob("*.part"))


def test_atomic_write_failure_leaves_no_partial_response(monkeypatch, tmp_path) -> None:
    def fail_replace(*_args):
        raise OSError("simulated atomic rename failure")

    monkeypatch.setattr(openligadb_source.os, "replace", fail_replace)
    raw = tmp_path / "raw"
    with pytest.raises(OSError, match="simulated atomic rename failure"):
        openligadb_source.capture_snapshot(
            raw,
            ["bl1"],
            fetcher=FakeOpenLigaDB(),
            now=datetime(2026, 7, 15, tzinfo=UTC),
        )
    assert not list(raw.rglob("*.part"))


def test_generation_isolated_readonly_provenanced_and_display_only(monkeypatch, tmp_path) -> None:
    manifest = _install(monkeypatch, tmp_path)
    assert manifest["display_only"] is True
    assert manifest["license"] == "ODbL-1.0"
    active, fallback = openligadb_state.active_generation()
    assert active is not None and fallback is False
    assert len(list(openligadb_state.generations_dir().iterdir())) == 1

    result = openligadb_overlay.list_matches(shortcut="bl1")
    assert result["display_only"] is True
    assert result["identity_policy"].startswith("OpenLigaDB source ids only")
    assert len(result["matches"]) == 1
    match = result["matches"][0]
    assert match["source_match_id"] == 83161
    assert match["core_relation"] == "not_compared"
    assert match["provenance"]["source_id"] == "openligadb"
    assert len(match["provenance"]["raw_sha256"]) == 64

    competitions = openligadb_overlay.list_competitions()
    assert competitions["attribution"] == openligadb_source.ATTRIBUTION
    assert competitions["competitions"][0]["provenance"]["source_id"] == "openligadb"
    assert len(competitions["competitions"][0]["provenance"]["raw_sha256"]) == 64

    database = openligadb_state.active_database()
    assert database is not None
    connection = openligadb_state.open_readonly_database(database)
    try:
        create_sql = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'matches'"
        ).fetchone()[0]
        assert "core_match_id" not in create_sql.casefold()
        with pytest.raises(sqlite3.DatabaseError):
            connection.execute("ATTACH DATABASE ':memory:' AS core")
        with pytest.raises(sqlite3.DatabaseError):
            connection.execute("DELETE FROM matches")
    finally:
        connection.close()


def test_identical_raw_bodies_from_distinct_endpoints_do_not_collide(tmp_path) -> None:
    staging = tmp_path / "duplicate-body"
    staging.mkdir()
    snapshot = _snapshot(staging)
    original = next(
        receipt
        for receipt in snapshot["receipts"]
        if receipt["endpoint"] == "/getlastchangedate/bl1/2026/1"
    )
    duplicate_path = Path("bl1/groups/002-last-change.json")
    body = (staging / "raw" / original["path"]).read_bytes()
    (staging / "raw" / duplicate_path).write_bytes(body)
    snapshot["receipts"].append(
        {
            **original,
            "path": duplicate_path.as_posix(),
            "endpoint": "/getlastchangedate/bl1/2026/2",
        }
    )

    openligadb_overlay.write_generation(staging, snapshot)
    connection = sqlite3.connect(staging / "overlay.sqlite3")
    try:
        assert connection.execute(
            "SELECT COUNT(*) FROM raw_responses WHERE sha256 = ?", (original["sha256"],)
        ).fetchone() == (2,)
    finally:
        connection.close()


def test_finished_match_without_one_final_result_never_activates(monkeypatch, tmp_path) -> None:
    _ledger(monkeypatch, tmp_path)
    staging = openligadb_state.staging_dir() / "conflict"
    staging.mkdir(parents=True)
    snapshot = _snapshot(staging, FakeOpenLigaDB(finished_without_final=True))
    with pytest.raises(openligadb_source.OpenLigaDBConflict, match="unambiguous final"):
        openligadb_overlay.write_generation(staging, snapshot)
    assert openligadb_state.active_database() is None


def test_two_generation_rollback_and_corrupt_active_lkg_fallback(monkeypatch, tmp_path) -> None:
    first = _install(monkeypatch, tmp_path)
    staging = openligadb_state.staging_dir() / "second"
    staging.mkdir(parents=True)
    second_snapshot = _snapshot(
        staging,
        FakeOpenLigaDB(match_id=83162, last_change="2026-07-16T01:00:00"),
    )
    second = openligadb_overlay.write_generation(staging, second_snapshot)
    installed = openligadb_state.install_generation(staging, second["generation_id"])
    openligadb_state.activate_generation(installed.name, activated_at_utc="2026-07-16T02:00:00Z")
    assert second["generation_id"] != first["generation_id"]
    assert len(list(openligadb_state.generations_dir().iterdir())) == 2

    rolled = openligadb_state.rollback(activated_at_utc="2026-07-16T03:00:00Z")
    assert rolled["active_generation_id"] == first["generation_id"]
    active_database = openligadb_state.active_database()
    assert active_database is not None
    active_database.chmod(0o644)
    active_database.write_bytes(b"corrupt")
    fallback, used_previous = openligadb_state.active_generation()
    assert fallback is not None and fallback.name == second["generation_id"]
    assert used_previous is True


def test_premier_setup_is_explicit_once_and_respects_opt_out(monkeypatch, tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    _ledger(monkeypatch, tmp_path)
    setup = {
        "enabled": True,
        "selected_competitions": ["pl"],
        "refresh_policy": "while_open",
        "only_if_unconfigured": True,
    }
    with pytest.raises(PermissionError):
        openligadb_jobs.configure(setup)

    def enable(_):
        try:
            return openligadb_jobs.configure({**setup, "accept_odbl": True})["enabled"]
        except RuntimeError as exc:
            assert "Settings" in str(exc)
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(enable, range(2))) == [False, True]
    settings = openligadb_state.load_settings()
    assert settings["selected_competitions"] == ["pl"]
    assert settings["refresh_policy"] == "while_open"
    openligadb_jobs.configure({"enabled": False})
    assert enable(0) is False
    assert openligadb_state.load_settings()["enabled"] is False
    with pytest.raises(PermissionError):
        openligadb_jobs.coordinator().start(trigger="launch")


@pytest.mark.parametrize("data", [b"", b"unreadable"])
def test_quick_setup_never_replaces_existing_settings(monkeypatch, tmp_path, data):
    _ledger(monkeypatch, tmp_path)
    path = openligadb_state.settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    with pytest.raises(RuntimeError, match="Settings"):
        openligadb_jobs.configure(
            {"enabled": True, "accept_odbl": True, "only_if_unconfigured": True}
        )
    assert path.read_bytes() == data


def test_backend_consent_defaults_disabled_and_delete_preserves_siblings(
    monkeypatch, tmp_path
) -> None:
    ledger = _ledger(monkeypatch, tmp_path)
    sibling_refresh = ledger.parent / "refresh" / "keep.txt"
    sibling_refresh.parent.mkdir(parents=True)
    sibling_refresh.write_text("keep", encoding="utf-8")
    ledger_file = ledger / "keep.json"
    ledger_file.write_text("{}", encoding="utf-8")
    client = TestClient(server_main.app)

    initial = client.get("/api/v1/overlays/openligadb/status")
    assert initial.status_code == 200
    assert initial.json()["enabled"] is False
    assert client.get("/api/v1/overlays/openligadb/matches").status_code == 409
    rejected = client.put("/api/v1/overlays/openligadb/settings", json={"enabled": True})
    assert rejected.status_code == 409
    enabled = client.put(
        "/api/v1/overlays/openligadb/settings",
        json={
            "enabled": True,
            "accept_odbl": True,
            "refresh_policy": "manual",
            "selected_competitions": ["bl1"],
        },
    )
    assert enabled.status_code == 200
    assert enabled.json()["license"]["accepted_at_utc"]
    deleted = client.delete("/api/v1/overlays/openligadb")
    assert deleted.status_code == 200
    assert ledger_file.is_file()
    assert sibling_refresh.read_text(encoding="utf-8") == "keep"
    assert client.get("/api/v1/overlays/openligadb/status").json()["enabled"] is False


def test_coordinator_activates_atomically_then_reports_unchanged(monkeypatch, tmp_path) -> None:
    ledger = _ledger(monkeypatch, tmp_path)
    sealed = ledger / "fa_user_seal.json"
    sealed.write_text('{"immutable":"user"}\n', encoding="utf-8")
    sealed_before = sealed.read_bytes()
    openligadb_state.save_settings(
        {
            "enabled": True,
            "refresh_policy": "while_open",
            "selected_competitions": ["bl1"],
            "license_accepted_at_utc": "2026-07-15T00:00:00Z",
        }
    )
    coordinator = openligadb_jobs.OpenLigaDBCoordinator()
    first_source = FakeOpenLigaDB()
    job, _ = coordinator.start(trigger="manual", fetcher=first_source)
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        current = coordinator.get(job["job_id"])
        if current and current["state"] not in ("queued", "running"):
            break
        time.sleep(0.01)
    assert current is not None and current["state"] == "done", current
    assert current["result"]["activated"] is True
    first_generation = current["result"]["active_generation_id"]
    assert any(path.startswith("/getmatchdata/") for path in first_source.paths)

    second_source = FakeOpenLigaDB()
    second, _ = coordinator.start(trigger="manual", fetcher=second_source)
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        current = coordinator.get(second["job_id"])
        if current and current["state"] not in ("queued", "running"):
            break
        time.sleep(0.01)
    assert current is not None and current["state"] == "done", current
    assert current["result"] == {
        "activated": False,
        "reason": "unchanged",
        "active_generation_id": first_generation,
        "content_revision": current["result"]["content_revision"],
    }
    assert not any(path.startswith("/getmatchdata/") for path in second_source.paths)
    assert len(list(openligadb_state.generations_dir().iterdir())) == 1
    assert sealed.read_bytes() == sealed_before

    failed, _ = coordinator.start(trigger="manual", fetcher=OfflineOpenLigaDB())
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        current = coordinator.get(failed["job_id"])
        if current and current["state"] not in ("queued", "running"):
            break
        time.sleep(0.01)
    assert current is not None and current["state"] == "failed", current
    assert current["error"]["code"] == "offline"
    active, _ = openligadb_state.active_generation()
    assert active is not None and active.name == first_generation
    assert openligadb_state.load_state()["health"] == "backoff"
    assert sealed.read_bytes() == sealed_before


def test_terminal_job_is_not_deduplicated_while_worker_unwinds(monkeypatch, tmp_path) -> None:
    _ledger(monkeypatch, tmp_path)
    openligadb_state.save_settings(
        {
            "enabled": True,
            "refresh_policy": "while_open",
            "selected_competitions": ["bl1"],
            "license_accepted_at_utc": "2026-07-15T00:00:00Z",
        }
    )
    coordinator = openligadb_jobs.OpenLigaDBCoordinator()
    terminal_persisted = Event()
    release_worker = Event()
    original_finish = coordinator._finish

    def finish_then_wait(result: dict) -> None:
        original_finish(result)
        if not terminal_persisted.is_set():
            terminal_persisted.set()
            release_worker.wait(timeout=5)

    monkeypatch.setattr(coordinator, "_finish", finish_then_wait)
    first, _ = coordinator.start(trigger="manual", fetcher=FakeOpenLigaDB())
    assert terminal_persisted.wait(timeout=5)
    assert coordinator.get(first["job_id"])["state"] == "done"

    try:
        second, deduplicated = coordinator.start(trigger="manual", fetcher=FakeOpenLigaDB())
        assert deduplicated is False
        assert second["job_id"] != first["job_id"]
    finally:
        release_worker.set()

    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        current = coordinator.get(second["job_id"])
        if current and current["state"] not in ("queued", "running"):
            break
        time.sleep(0.01)
    assert current is not None and current["state"] == "done", current
    assert current["result"]["reason"] == "unchanged"


def test_status_matches_published_contract(monkeypatch, tmp_path) -> None:
    _ledger(monkeypatch, tmp_path)
    payload = TestClient(server_main.app).get("/api/v1/overlays/openligadb/status").json()
    schema_path = (
        Path(__file__).resolve().parents[2] / "docs/contracts/openligadb_overlay_api.schema.json"
    )
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(payload)


def test_runtime_path_is_a_sibling_not_the_ledger_or_cc0_refresh(monkeypatch, tmp_path) -> None:
    ledger = _ledger(monkeypatch, tmp_path)
    assert runtime.openligadb_dir() == ledger.parent / "overlays" / "openligadb"
    assert runtime.openligadb_dir() != runtime.refresh_dir()
    assert runtime.openligadb_dir() != runtime.data_dir()


def test_premier_league_identity_and_explicit_selection():
    source = openligadb_source
    assert "pl" not in source.DEFAULT_SHORTCUTS
    league = dict(
        leagueShortcut="pl",
        leagueName="Premier League 2026/2027",
        leagueId=5996,
        leagueSeason="2026",
        sport={"sportId": 1},
    )
    payload = json.dumps([league]).encode()
    assert source._league_rows(payload, "2026") == {}
    assert source._league_rows(payload, "2026", selected=("pl",)) == {"pl": league}
    for rows in (
        [league, league],
        [{**league, "leagueId": 123}],
        [{**league, "leagueName": "Premier League"}],
    ):
        with pytest.raises(source.OpenLigaDBConflict):
            source._league_rows(json.dumps(rows).encode(), "2026", selected=("pl",))

    other = dict(
        leagueShortcut="bl1",
        leagueName="1. Fußball-Bundesliga 2027/2028",
        leagueId=5555,
        leagueSeason="2027",
        sport={"sportId": 1},
    )
    later = json.dumps([{**league, "leagueSeason": "2027"}, other]).encode()
    assert source._league_rows(later, "2027", selected=("pl", "bl1")) == {"bl1": other}
