"""Local followed-match persistence, identity and API contracts."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from golavo_server import follows, personal_archive, refresh_sources
from golavo_server import main as server_main
from jsonschema import Draft202012Validator, FormatChecker


def _match(**updates: object) -> dict:
    value = {
        "match_id": "match-1",
        "kickoff_utc": "2026-07-20T00:00:00Z",
        "kickoff_precision": "day",
        "home_team": "France",
        "away_team": "Spain",
        "home_score": None,
        "away_score": None,
        "competition": "FIFA World Cup",
        "country": "United States",
        "city": "Dallas",
        "neutral": True,
        "is_complete": False,
        "source_kind": "international",
        "source_id": "openfootball-worldcup-json",
        "upstream_fixture_key": "openfootball-worldcup-json:2026:72",
        "provenance": {
            "identity": "openfootball-worldcup-json",
            "kickoff": "openfootball-worldcup-json",
            "venue": "openfootball-worldcup-json",
            "result": "openfootball-worldcup-json",
        },
        "forecasts": [],
    }
    value.update(updates)
    return value


def _frame(match: dict) -> pd.DataFrame:
    row = {
        **match,
        "date": str(match["kickoff_utc"])[:10],
        "home_norm": str(match["home_team"]).casefold(),
        "away_norm": str(match["away_team"]).casefold(),
        "identity_source_id": match["provenance"]["identity"],
        "kickoff_source_id": match["provenance"]["kickoff"],
        "venue_source_id": match["provenance"]["venue"],
        "result_source_id": match["provenance"]["result"],
    }
    row.pop("provenance")
    row.pop("forecasts")
    return pd.DataFrame([row])


def _status(ref: str = "a" * 40, health: str = "current") -> dict[str, dict]:
    return {
        "openfootball-worldcup-json": {
            "source_id": "openfootball-worldcup-json",
            "health": health,
            "active_ref": ref,
            "observed_ref": ref,
            "last_checked_at_utc": "2026-07-15T12:00:00Z",
        }
    }


def test_follow_is_idempotent_and_refollow_preserves_history(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger"
    first, created = follows.follow_match(_match(), ledger=ledger)
    second, duplicated = follows.follow_match(_match(), ledger=ledger)
    assert created is True
    assert duplicated is False
    assert second["follow_id"] == first["follow_id"]

    unfollowed = follows.unfollow(first["follow_id"], ledger=ledger)
    assert unfollowed["subscription_state"] == "unfollowed"
    refollowed, recreated = follows.follow_match(_match(), ledger=ledger)
    assert recreated is True
    assert refollowed["follow_id"] == first["follow_id"]
    assert [event["event_type"] for event in refollowed["events"]] == [
        "refollowed",
        "unfollowed",
        "followed",
    ]


def test_generation_commit_rolls_back_follow_and_reconciliation(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger"
    with pytest.raises(follows.FollowError, match="index changed") as caught:
        follows.follow_match(_match(), ledger=ledger, generation_commit=lambda operation: False)
    assert caught.value.reason_code == "index_generation_changed"
    assert follows.list_follows(ledger=ledger)["total"] == 0

    followed, _ = follows.follow_match(_match(), ledger=ledger)
    changed = _match(city="Houston")
    with pytest.raises(follows.FollowError, match="index changed") as caught:
        follows.reconcile(
            ledger=ledger,
            frame=_frame(changed),
            index_fingerprint="f" * 64,
            generation_id="g_" + "1" * 64,
            source_status=_status(),
            generation_commit=lambda operation: False,
        )
    assert caught.value.reason_code == "index_generation_changed"
    current = follows.list_follows(ledger=ledger)["items"][0]
    assert current["follow_id"] == followed["follow_id"]
    assert current["current"]["city"] == "Dallas"
    assert [event["event_type"] for event in current["events"]] == ["followed"]


def test_reconcile_records_changes_once_and_repoints_exact_stable_key(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger"
    followed, _ = follows.follow_match(_match(), ledger=ledger)
    changed = _match(
        match_id="match-2",
        kickoff_utc="2026-07-21T00:00:00Z",
        city="Houston",
        home_score=2,
        away_score=1,
        is_complete=True,
    )
    first = follows.reconcile(
        ledger=ledger,
        frame=_frame(changed),
        index_fingerprint="f" * 64,
        generation_id="g_" + "1" * 64,
        source_status=_status(),
    )
    assert len(first["event_ids"]) == 4
    current = follows.list_follows(ledger=ledger)["items"][0]
    assert current["follow_id"] == followed["follow_id"]
    assert current["canonical_match_id"] == "match-2"
    assert current["data_state"] == "completed"
    assert {event["event_type"] for event in current["events"]} >= {
        "match_repointed",
        "kickoff_changed",
        "venue_changed",
        "score_published",
    }

    repeated = follows.reconcile(
        ledger=ledger,
        frame=_frame(changed),
        index_fingerprint="f" * 64,
        generation_id="g_" + "1" * 64,
        source_status=_status(),
    )
    assert repeated["event_ids"] == []


def test_reconcile_never_fuzzy_merges_an_unstable_identity(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger"
    original = _match(
        source_id="martj42-international-results",
        upstream_fixture_key="martj42-international-results:old-date:france:spain",
        provenance={
            "identity": "martj42-international-results",
            "kickoff": "martj42-international-results",
            "venue": "martj42-international-results",
            "result": "martj42-international-results",
        },
    )
    follows.follow_match(original, ledger=ledger)
    candidate = _match(
        match_id="new-id",
        source_id="martj42-international-results",
        upstream_fixture_key="martj42-international-results:new-date:france:spain",
        provenance=original["provenance"],
    )
    result = follows.reconcile(
        ledger=ledger,
        frame=_frame(candidate),
        index_fingerprint="f" * 64,
        generation_id=None,
        source_status={},
    )
    assert len(result["event_ids"]) == 1
    item = follows.list_follows(ledger=ledger)["items"][0]
    assert item["canonical_match_id"] == "match-1"
    assert item["resolution_state"] == "identity_unresolved"


def test_openligadb_cannot_enter_core_follow_store(tmp_path: Path) -> None:
    match = _match(source_id="openligadb")
    try:
        follows.follow_match(match, ledger=tmp_path / "ledger")
    except follows.FollowError as exc:
        assert exc.reason_code == "unsupported_follow_source"
    else:
        raise AssertionError("ODbL identities must fail closed")


def test_follow_list_reports_calendar_inclusions_and_fail_closed_omissions(
    tmp_path: Path,
) -> None:
    ledger = tmp_path / "ledger"
    follows.follow_match(_match(), ledger=ledger)
    follows.follow_match(
        _match(
            match_id="match-2",
            upstream_fixture_key="fixture-2",
            kickoff_precision="exact",
        ),
        ledger=ledger,
    )

    listed = follows.list_follows(ledger=ledger)
    assert listed["calendar_exportable_count"] == 1
    assert listed["calendar_omitted_count"] == 1


def test_notifications_require_local_opt_in_and_claim_once(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger"
    follows.follow_match(_match(), ledger=ledger)
    follows.update_settings(True, ledger=ledger, notifications_supported=True)
    changed = _match(kickoff_utc="2026-07-21T00:00:00Z")
    follows.reconcile(
        ledger=ledger,
        frame=_frame(changed),
        index_fingerprint="f" * 64,
        generation_id="g_" + "2" * 64,
        source_status=_status("b" * 40),
    )
    claim = follows.claim_notifications(ledger=ledger)
    assert claim["batch_id"].startswith("fn_")
    assert [event["event_type"] for event in claim["events"]] == ["kickoff_changed"]
    assert follows.claim_notifications(ledger=ledger)["events"] == []


def test_verified_completed_snapshot_reports_settlement_availability_without_mutating_seal(
    tmp_path: Path,
) -> None:
    ledger = tmp_path / "ledger"
    ledger.mkdir()
    artifact = ledger / "fa_pending.json"
    artifact.write_text(
        json.dumps(
            {
                "artifact_id": "fa_pending",
                "status": "sealed",
                "match": {
                    "match_id": "match-1",
                    "kickoff_utc": "2026-07-20T00:00:00Z",
                    "home_team": "France",
                    "away_team": "Spain",
                },
                "forecast": {},
            },
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    sealed_bytes = artifact.read_bytes()
    follows.follow_match(_match(), ledger=ledger)
    completed = _match(home_score=2, away_score=1, is_complete=True)
    result = follows.reconcile(
        ledger=ledger,
        frame=_frame(completed),
        index_fingerprint="f" * 64,
        generation_id="g_" + "3" * 64,
        source_status=_status(),
    )
    events = follows.list_follows(ledger=ledger)["items"][0]["events"]
    assert "settlement_available" in {event["event_type"] for event in events}
    assert len(result["event_ids"]) == 2
    assert artifact.read_bytes() == sealed_bytes


def test_structured_refresh_conflict_keeps_active_snapshot(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger"
    followed, _ = follows.follow_match(_match(), ledger=ledger)
    event_ids = follows.record_conflicts(
        [
            {
                "kind": "changed_sealed_fixture",
                "match_id": "match-1",
                "field": "kickoff_utc",
                "before": "2026-07-20T00:00:00Z",
                "candidate": "2026-07-21T00:00:00Z",
            }
        ],
        ledger=ledger,
        source_status=_status("b" * 40, health="conflict"),
    )
    assert len(event_ids) == 1
    current = follows.list_follows(ledger=ledger)["items"][0]
    assert current["follow_id"] == followed["follow_id"]
    assert current["data_state"] == "source_conflict"
    assert current["current"]["kickoff_utc"] == "2026-07-20T00:00:00Z"
    assert current["events"][0]["conflict"]["candidate"] == "2026-07-21T00:00:00Z"


def test_remove_history_is_scoped_to_follow_directory(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger"
    seal = ledger / "fa_keep.json"
    seal.parent.mkdir(parents=True)
    seal.write_text("{}", encoding="utf-8")
    follows.follow_match(_match(), ledger=ledger)
    result = follows.remove_history(ledger=ledger)
    assert result["removed"] is True
    assert seal.read_text(encoding="utf-8") == "{}"
    assert follows.list_follows(ledger=ledger)["items"] == []


def test_follow_api_and_contract(monkeypatch, tmp_path: Path) -> None:
    ledger = tmp_path / "ledger"
    monkeypatch.setattr(server_main, "ARTIFACT_DIR", ledger)
    monkeypatch.setattr(
        server_main.matches,
        "get_match",
        lambda match_id, **_kwargs: {
            "schema_version": "0.2.0",
            "match": _match(match_id=match_id),
            "linked_by": None,
        },
    )
    monkeypatch.setattr(server_main.matches, "index_fingerprint", lambda: "f" * 64)
    monkeypatch.setattr(
        server_main.refresh_jobs,
        "status",
        lambda: {
            "active_generation": {"generation_id": "g_" + "1" * 64},
            "sources": [next(iter(_status().values()))],
        },
    )
    client = TestClient(server_main.app)
    created = client.put("/api/v1/matches/match-1/follow")
    assert created.status_code == 201
    assert client.put("/api/v1/matches/match-1/follow").status_code == 200
    listing = client.get("/api/v1/follows").json()

    schema = json.loads(
        (
            Path(__file__).resolve().parents[2] / "docs/contracts/followed_match.schema.json"
        ).read_text(encoding="utf-8")
    )
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(listing)

    follow_id = listing["items"][0]["follow_id"]
    assert client.delete(f"/api/v1/follows/{follow_id}").status_code == 200
    assert client.request("DELETE", "/api/v1/follows/history", json={}).status_code == 422
    removed = client.request(
        "DELETE",
        "/api/v1/follows/history",
        json={"confirm": "remove_follow_history"},
    )
    assert removed.status_code == 200


def test_follow_runtime_path_is_inside_ledger(monkeypatch, tmp_path: Path) -> None:
    from golavo_server import runtime

    ledger = tmp_path / "Application Support" / "Golavo" / "ledger"
    monkeypatch.setenv("GOLAVO_DATA_DIR", str(ledger))
    assert runtime.follows_dir() == ledger / "follows"


def _premier_follow(tmp_path):
    source = refresh_sources.ENGLAND
    now = datetime.fromisoformat("2026-12-26T12:00:00Z")
    match = _match(
        competition="English Premier League",
        source_id=refresh_sources.FOOTBALL,
        source_kind="club",
        kickoff_precision="exact",
        kickoff_utc="2026-12-26T12:30:00Z",
        upstream_fixture_key="openfootball-england:2026-27:17:example-test",
        provenance={"identity": source, "kickoff": source, "result": None, "venue": None},
    )
    follows.follow_match(match, ledger=tmp_path, now=now)
    status = {
        "source_id": source,
        "active_ref": "a" * 40,
        "observed_ref": "a" * 40,
        "health": "current",
        "last_checked_at_utc": "2026-12-25T12:05:00Z",
        "current_paths": ["2026-27/1-premierleague.txt"],
        "capability": "partial",
        "season": "2026-27",
    }
    return (
        match,
        status,
        {
            "ledger": tmp_path,
            "frame": _frame(match),
            "index_fingerprint": "f" * 64,
            "generation_id": "g_" + "1" * 64,
            "source_status": {source: status},
            "now": now,
        },
    )


@pytest.mark.parametrize("native", [True, False])
def test_due_reminder_survives_restart_revision_and_archive(tmp_path, native):
    ledger = tmp_path / "ledger"
    match, status, args = _premier_follow(ledger)
    assert follows.source_ids(ledger=ledger) == [refresh_sources.ENGLAND]
    follows.update_settings(native, ledger=ledger, notifications_supported=True)
    assert not follows.reconcile(**args)["event_ids"]
    args["kickoff_reminders"] = True
    with pytest.raises(follows.FollowError, match="generation|index"):
        follows.reconcile(**args, generation_commit=lambda _: False)
    result = follows.reconcile(**args)
    assert len(result["event_ids"]) == 1
    assert len(result["reminders"]) == int(native)
    assert not follows.claim_notifications(ledger=ledger)["events"]
    status["observed_ref"] = status["active_ref"] = "b" * 40
    assert not follows.reconcile(**args)["event_ids"]
    listing = follows.list_follows(ledger=ledger)
    schema = Path(__file__).resolve().parents[2] / "docs/contracts/followed_match.schema.json"
    Draft202012Validator(json.loads(schema.read_text()), format_checker=FormatChecker()).validate(
        listing
    )
    events = [e for e in listing["items"][0]["events"] if e["event_type"] == "kickoff_reminder"]
    assert len(events) == 1
    assert events[0]["notification_status"] == ("claimed" if native else "not_eligible")
    assert events[0]["effective_at_utc"] == match["kickoff_utc"]
    archive, _ = personal_archive.export_archive(ledger)
    target = tmp_path / "restored"
    preview, _ = personal_archive.inspect_archive(archive, ledger=target)
    personal_archive.restore_archive(
        archive, ledger=target, preview_token=preview["restore_preview_token"]
    )
    args["ledger"] = target
    assert not follows.reconcile(**args)["event_ids"]
    args["frame"] = _frame({**match, "kickoff_utc": "2026-12-26T13:30:00Z"})
    args["now"] += timedelta(hours=1)
    status["last_checked_at_utc"] = "2026-12-26T12:55:00Z"
    assert len(follows.reconcile(**args)["event_ids"]) == 2


def test_ineligible_reminders_never_fire(tmp_path):
    match, status, args = _premier_follow(tmp_path)
    source = refresh_sources.ENGLAND

    def due(offset=0, **changes):
        now = args["now"] + timedelta(seconds=offset)
        return follows._reminder_due(match, {source: {**status, **changes}}, now.isoformat())

    assert due(120) and not due(-1) and not due(121) and not due(1800)
    for health in ("stale", "offline", "backoff", "conflict", "unavailable", "invalid"):
        assert not due(health=health)
    for checked in (None, "bad", "2026-12-25T11:59:59Z", "2026-12-26T12:00:01Z"):
        assert not due(last_checked_at_utc=checked)
    assert not due(observed_ref="b" * 40) and not due(active_ref=None)
    assert not due(current_paths=[]) and not due(capability="last-known-good")
    assert not due(season="2025-26")
    match["kickoff_precision"] = "day"
    assert not due()
    match["kickoff_precision"] = "exact"
    match["is_complete"] = True
    assert not due()
    follow = follows.list_follows(ledger=tmp_path)["items"][0]
    follows.unfollow(follow["follow_id"], ledger=tmp_path)
    assert not follows.reconcile(**args, kickoff_reminders=True)["event_ids"]


def test_checked_bundle_is_eligible_but_rejected_or_overridden_data_is_not(tmp_path, monkeypatch):
    from golavo_core import resources
    from golavo_core.ingest.snapshot import co_source_descriptors
    from golavo_server import matches, refresh_jobs, refresh_state

    monkeypatch.setenv("GOLAVO_DATA_DIR", str(tmp_path))
    match, status, args = _premier_follow(tmp_path)
    source = refresh_sources.ENGLAND
    ref = co_source_descriptors(resources.resource("packs", "openfootball-eng-pl"))[0][
        "upstream_ref"
    ]
    status.update(health="unchanged", observed_ref=ref, active_ref=None)
    job = {"mode": "check", "state": "done", "result": {"observed": {source: ref}}}
    state = {"sources": {source: status}, "job": job}
    monkeypatch.setattr(refresh_state, "load_state", lambda: state)

    def checked():
        return next(row for row in refresh_jobs.status()["sources"] if row["source_id"] == source)

    args.update(generation_id=None, kickoff_reminders=True)
    status["quarantined_ref"] = ref
    args["source_status"][source] = checked()
    assert checked()["health"] == "conflict"
    follows.reconcile(**args)

    def events():
        return [
            e["event_type"] for e in follows.list_follows(ledger=tmp_path)["items"][0]["events"]
        ]

    assert "source_conflict" in events() and "kickoff_reminder" not in events()
    status.pop("quarantined_ref")
    with monkeypatch.context() as m:
        m.setattr(matches, "INDEX_PATH", tmp_path / "other.parquet")
        assert checked()["active_ref"] is None
    with monkeypatch.context() as m:
        m.setitem(job, "mode", "refresh")
        assert checked()["active_ref"] is None
    assert checked()["active_ref"] == ref
    args["source_status"][source] = checked()
    follows.reconcile(**args)
    assert events().count("kickoff_reminder") == 1
    assert not follows.reconcile(**args)["event_ids"]


def test_pending_reminder_cannot_be_restored_or_claimed_as_general_alert(tmp_path):
    _, _, args = _premier_follow(tmp_path)
    follows.update_settings(True, ledger=tmp_path, notifications_supported=True)
    assert len(follows.reconcile(**args, kickoff_reminders=True)["reminders"]) == 1
    path = follows._database_path(tmp_path)
    with sqlite3.connect(path) as db:
        db.execute(
            "UPDATE follow_events SET notification_status='pending' "
            "WHERE event_type='kickoff_reminder'"
        )
    db.close()
    with pytest.raises(ValueError, match="outside its domain"):
        personal_archive._validate_follow_database(personal_archive._snapshot_follow_database(path))
    assert not follows.claim_notifications(ledger=tmp_path)["events"]


def test_check_only_notifies_only_a_new_unquarantined_england_revision(tmp_path, monkeypatch):
    from golavo_core import resources
    from golavo_core.ingest.snapshot import co_source_descriptors
    from golavo_server import matches, refresh_jobs, refresh_state

    monkeypatch.setenv("GOLAVO_DATA_DIR", str(tmp_path))
    source = refresh_sources.ENGLAND
    ref = co_source_descriptors(resources.resource("packs", "openfootball-eng-pl"))[0][
        "upstream_ref"
    ]
    match = matches.get_match("m_84f50ee82cd69ce5", forecasts_dir=tmp_path)["match"]
    follows.follow_match(match, ledger=tmp_path, now=datetime.fromisoformat("2026-12-22T10:00:00Z"))

    def check(observed):
        observation = refresh_sources.SourceObservation(
            source,
            observed,
            "2026-12-11T14:57:23Z",
            None,
            "2026-12-23T10:00:00Z",
            True,
            "available",
            "2026-27",
            ("2026-27/1-premierleague.txt",),
        )
        monkeypatch.setattr(refresh_sources, "check_source", lambda *a, **kw: observation)
        coordinator = refresh_jobs.RefreshCoordinator()
        job, _ = coordinator.start(mode="check", trigger="manual", source_ids=[source])
        coordinator._thread.join(timeout=20)
        result = coordinator.get(job["job_id"])
        assert result["state"] == "done", result.get("error")
        return result["result"]["follow_event_ids"]

    assert not check(ref)
    state = refresh_state.load_state()
    state["sources"][source]["quarantined_ref"] = "b" * 40
    refresh_state.save_state(state)
    assert not check("b" * 40)
    assert len(check("c" * 40)) == 1
    assert not check("c" * 40)
