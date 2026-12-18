"""A typed response can still be successful when one of its inputs failed."""

from unittest.mock import Mock

import pandas as pd
from fastapi.testclient import TestClient
from golavo_core import analytics, evaluation, ingest, standings
from golavo_server import main, personal_archive, refresh_jobs, refresh_state, retrospective

_DIAGNOSTIC = "private diagnostic"


def test_standings_unavailable_keeps_the_reason_public(monkeypatch):
    rule = Mock(side_effect=ValueError(_DIAGNOSTIC))
    monkeypatch.setattr(standings, "league_rule", rule)
    cutoff = pd.Timestamp("2026-08-01T00:00:00Z")
    pulse = analytics._current_season_pulse(pd.DataFrame(), "example", cutoff)
    difficulty = analytics.schedule_difficulty(pd.DataFrame(), "example", as_of_utc=cutoff)

    assert rule.call_count == 2
    assert pulse["status"] == "unavailable"
    assert difficulty["status"] == "blocked"
    for result in (pulse, difficulty):
        assert "standings rule" in result["reason"]
        assert _DIAGNOSTIC not in result["reason"]
        assert result["teams"] == []


def test_unknown_pack_keeps_identity_and_trust_unknown(monkeypatch, tmp_path):
    descriptor = Mock(side_effect=OSError(_DIAGNOSTIC))
    evaluate = Mock(side_effect=ValueError(_DIAGNOSTIC))
    monkeypatch.setattr(ingest, "snapshot_descriptor", descriptor)
    monkeypatch.setattr(evaluation, "evaluate", evaluate)

    stamp, digest = retrospective._pack_identity(tmp_path)
    trust = retrospective._trust(tmp_path)
    descriptor.assert_called_once()
    evaluate.assert_called_once()
    assert digest is None and stamp.startswith("unidentified:")
    assert trust["status"] == "unavailable" and trust["cause"] == "evaluation_failed"
    assert _DIAGNOSTIC not in stamp and _DIAGNOSTIC not in trust["reason"]


def test_preview_keeps_restore_blocked_without_copying_disk_errors(monkeypatch, tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    data, _ = personal_archive.export_archive(source)
    inspect = personal_archive._checkpoint_overlay_status
    fail = Mock(side_effect=OSError(_DIAGNOSTIC))

    def simulate_overlay_error(content, *, ledger=None):
        if ledger is not None:
            return fail(ledger)
        return inspect(content)

    monkeypatch.setattr(personal_archive, "_checkpoint_overlay_status", simulate_overlay_error)
    preview, _ = personal_archive.inspect_archive(data, ledger=target)
    fail.assert_called_once_with(target)
    assert "checkpoint chain invalid" in preview["restore_blocked_reason"]
    assert _DIAGNOSTIC not in str(preview)
    assert not list(target.iterdir())


def test_rollback_receipt_failure_preserves_active_generation(monkeypatch, tmp_path):
    ledger = tmp_path / "ledger"
    ledger.mkdir()
    monkeypatch.setenv("GOLAVO_DATA_DIR", str(ledger))
    monkeypatch.setenv("GOLAVO_TOKEN", "disposable")
    monkeypatch.setattr(main, "ARTIFACT_DIR", ledger)
    before, after = "g_" + "a" * 64, "g_" + "b" * 64
    pointer = {"active_generation_id": before, "previous_generation_id": after}

    def switch(*, activated_at_utc):
        pointer.update(
            active_generation_id=after,
            previous_generation_id=before,
            activated_at_utc=activated_at_utc,
        )
        return dict(pointer)

    change = Mock(side_effect=switch)
    append = Mock(side_effect=OSError(_DIAGNOSTIC))
    monkeypatch.setattr(refresh_state, "load_pointer", lambda: dict(pointer))
    monkeypatch.setattr(refresh_state, "_rollback_unlocked", change)
    monkeypatch.setattr(refresh_state, "verify_generation", lambda _: {})
    monkeypatch.setattr(refresh_jobs.refresh_receipts, "append", append)
    monkeypatch.setattr(refresh_jobs, "_sync_state_to_generation", lambda *args: None)
    monkeypatch.setattr(refresh_jobs.matches, "repoint_to_refreshed", lambda: None)
    client = TestClient(main.app, headers={main.runtime.TOKEN_HEADER: "disposable"})
    response = client.post("/api/v1/data/rollback")
    assert response.status_code == 200
    result = response.json()
    change.assert_called_once()
    append.assert_called_once()
    assert result["active_generation_id"] == pointer["active_generation_id"] == after
    assert result["application_receipt"] is None
    warning = result["application_receipt_error"]
    assert warning and _DIAGNOSTIC not in response.text
    state = refresh_state.load_state()
    marker = state["application_receipt_pending"]
    assert marker["active_generation_id"] == after
    assert marker["error"] == warning
    assert _DIAGNOSTIC not in str(state)

    # An old pending marker may contain raw error text. A read must not replay it.
    marker["error"] = _DIAGNOSTIC
    refresh_state.save_state(state)
    history = client.get("/api/v1/data/receipts")
    assert history.status_code == 200
    assert history.json()["application_gap"]["message"] == warning
    assert _DIAGNOSTIC not in history.text
    change.assert_called_once()
    append.assert_called_once()
