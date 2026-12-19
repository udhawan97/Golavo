from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from golavo_server import main as server_main

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_read_only_forecast_and_eval_routes(monkeypatch) -> None:
    samples = REPO_ROOT / "data/fixtures/sample_artifacts"
    summary = REPO_ROOT / "docs/handoff/eval_summary.json"
    monkeypatch.setattr(server_main, "ARTIFACT_DIR", samples)
    monkeypatch.setattr(server_main, "EVAL_SUMMARY_PATHS", (summary,))
    client = TestClient(server_main.app)

    response = client.get(
        "/api/v1/forecasts", headers={"Origin": "http://127.0.0.1:5173"}
    )
    assert response.status_code == 200
    forecasts = response.json()
    assert len(forecasts) == 8
    created = [item["provenance"]["created_at_utc"] for item in forecasts]
    assert created == sorted(created, reverse=True)
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"

    artifact_id = forecasts[0]["artifact_id"]
    assert client.get(f"/api/v1/forecasts/{artifact_id}").json()["artifact_id"] == artifact_id
    assert client.get("/api/v1/forecasts/fa_missing00").status_code == 404
    combined = client.get("/api/v1/eval/summary").json()
    assert combined["folds"] == json.loads(summary.read_text())["folds"]
    assert combined["primary_metric"] == "log_loss"


def test_fresh_install_shows_an_empty_forecast_list(monkeypatch, tmp_path) -> None:
    # Synthetic samples are never served as data: a fresh install with an empty
    # ledger honestly shows an empty forecast list (the UI links to the sealing
    # guide, where the one teaching example lives).
    empty_ledger = tmp_path / "ledger"
    empty_ledger.mkdir()
    monkeypatch.setattr(server_main, "ARTIFACT_DIR", empty_ledger)
    client = TestClient(server_main.app)

    assert client.get("/api/v1/forecasts").json() == []
    # A sample-id deep link now 404s honestly rather than rendering a synthetic
    # artifact as a real page.
    assert client.get("/api/v1/forecasts/fa_5cb65a59b038d9586aea").status_code == 404
    calib = client.get("/api/v1/calibration").json()
    assert calib.get("count", 0) == 0


def test_real_ledger_serves_real_seals(monkeypatch, tmp_path) -> None:
    # The forecast surface reads the real ledger and only the real ledger.
    ledger = tmp_path / "ledger"
    ledger.mkdir()
    samples = REPO_ROOT / "data/fixtures/sample_artifacts"
    real = next(samples.glob("fa_*.json"))
    (ledger / real.name).write_text(real.read_text(), encoding="utf-8")
    monkeypatch.setattr(server_main, "ARTIFACT_DIR", ledger)
    client = TestClient(server_main.app)

    forecasts = client.get("/api/v1/forecasts").json()
    assert len(forecasts) == 1


def test_forecast_proof_route_exports_an_offline_verifiable_bundle(monkeypatch, tmp_path) -> None:
    from golavo_core.proof import verify_forecast_proof

    ledger = tmp_path / "ledger"
    ledger.mkdir()
    real = next((REPO_ROOT / "data/fixtures/sample_artifacts").glob("fa_*.json"))
    (ledger / real.name).write_text(real.read_text(), encoding="utf-8")
    monkeypatch.setattr(server_main, "ARTIFACT_DIR", ledger)

    client = TestClient(server_main.app)
    response = client.get(f"/api/v1/forecasts/{real.stem}/proof")

    assert response.status_code == 200
    assert response.headers["content-disposition"] == (
        f'attachment; filename="{real.stem}.proof.json"'
    )
    assert verify_forecast_proof(response.json())["verified"] is True
    verified = client.post("/api/v1/proofs/verify", content=response.content)
    assert verified.status_code == 200
    assert verified.json()["root_artifact_id"] == real.stem

    too_large = client.post("/api/v1/proofs/verify", content=b"{" + b" " * (1024 * 1024))
    assert too_large.status_code == 413
    nested: object = {"value": 1}
    for _ in range(70):
        nested = {"child": nested}
    deep = client.post("/api/v1/proofs/verify", content=json.dumps(nested))
    assert deep.status_code == 422
    assert "nesting" in deep.json()["detail"]["message"]


def test_personal_archive_and_checkpoint_routes(monkeypatch, tmp_path) -> None:
    ledger = tmp_path / "ledger"
    ledger.mkdir()
    real = next((REPO_ROOT / "data/fixtures/sample_artifacts").glob("fa_*.json"))
    (ledger / real.name).write_bytes(real.read_bytes())
    monkeypatch.setattr(server_main, "ARTIFACT_DIR", ledger)
    client = TestClient(server_main.app)

    exported = client.get("/api/v1/personal/archive")
    assert exported.status_code == 200
    assert exported.headers["content-type"].startswith("application/zip")
    preview = client.post("/api/v1/personal/archive/preview", content=exported.content)
    assert preview.json()["verified"] is True
    assert preview.json()["conflicts"] == []

    assert client.post("/api/v1/ledger/checkpoints").status_code == 403
    monkeypatch.setenv("GOLAVO_TOKEN", "trust-token")
    headers = {server_main.runtime.TOKEN_HEADER: "trust-token"}
    restored = client.post(
        "/api/v1/personal/archive/restore"
        f"?preview_token={preview.json()['restore_preview_token']}",
        content=exported.content,
        headers=headers,
    )
    assert restored.status_code == 200
    created = client.post("/api/v1/ledger/checkpoints", headers=headers)
    assert created.status_code == 200
    assert created.json()["checkpoint_count"] == 1
    assert client.get("/api/v1/ledger/checkpoints", headers=headers).json()["verified"] is True


def test_calendar_export_pages_through_every_follow(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(server_main, "ARTIFACT_DIR", tmp_path / "ledger")
    items = [
        {
            "follow_id": f"fm_{index}",
            "current": {
                "match_id": f"m_{index}", "kickoff_utc": "2026-09-01T18:30:00Z",
                "kickoff_precision": "exact", "home_team": f"Home {index}",
                "away_team": "Away", "competition": "League",
            },
        }
        for index in range(450)
    ]

    def page(**kwargs):
        offset = kwargs["offset"]
        limit = kwargs["limit"]
        return {"items": items[offset:offset + limit], "total": len(items)}

    monkeypatch.setattr(server_main.follows, "list_follows", page)
    response = TestClient(server_main.app).get("/api/v1/follows/calendar.ics")
    assert response.status_code == 200
    assert response.text.count("BEGIN:VEVENT") == 450


def test_a_lone_corrupt_seal_does_not_crash_the_list(monkeypatch, tmp_path) -> None:
    # A crash could leave a single truncated fa_*.json. The list must fail closed
    # (skip it) and return an empty list, never a 500.
    ledger = tmp_path / "ledger"
    ledger.mkdir()
    (ledger / "fa_truncated.json").write_text("{ not valid json", encoding="utf-8")
    monkeypatch.setattr(server_main, "ARTIFACT_DIR", ledger)
    client = TestClient(server_main.app)

    resp = client.get("/api/v1/forecasts")
    assert resp.status_code == 200
    assert resp.json() == []


def test_meta_always_reports_ledger_source(monkeypatch, tmp_path) -> None:
    # Samples are never served, so meta always reports the honest "ledger" source
    # (the key is kept for envelope compatibility).
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setattr(server_main, "ARTIFACT_DIR", empty)
    client = TestClient(server_main.app)
    assert client.get("/api/v1/meta").json()["forecast_source"] == "ledger"

    samples = REPO_ROOT / "data/fixtures/sample_artifacts"
    real = next(samples.glob("fa_*.json"))
    (empty / real.name).write_text(real.read_text(), encoding="utf-8")
    assert client.get("/api/v1/meta").json()["forecast_source"] == "ledger"


def test_meta_reports_the_injected_release_commit(monkeypatch) -> None:
    monkeypatch.setenv("GOLAVO_SOURCE_SHA", "b" * 40)
    body = TestClient(server_main.app).get("/api/v1/meta").json()
    assert body["source_sha"] == "b" * 40


def test_health_remains_available() -> None:
    response = TestClient(server_main.app).get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_eval_summary_merges_all_league_folds() -> None:
    """The default summary paths are the six committed evaluation files; the
    endpoint must serve their folds concatenated, in declared order."""
    expected_folds: list[str] = []
    expected_report_cards: list[str] = []
    for path in server_main.EVAL_SUMMARY_PATHS:
        assert path.is_file(), f"missing committed summary: {path}"
        summary = json.loads(path.read_text())
        expected_folds.extend(fold["fold_id"] for fold in summary["folds"])
        expected_report_cards.extend(card["competition"] for card in summary["report_cards"])
    combined = TestClient(server_main.app).get("/api/v1/eval/summary").json()
    assert [fold["fold_id"] for fold in combined["folds"]] == expected_folds
    competitions = {fold["competition"] for fold in combined["folds"]}
    assert {
        "English Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1",
    } <= competitions
    assert len(combined["sources"]) == len(server_main.EVAL_SUMMARY_PATHS)
    assert [card["competition"] for card in combined["report_cards"]] == expected_report_cards


def test_calibration_route_recomputes_from_the_ledger(monkeypatch, tmp_path) -> None:
    from golavo_core.artifacts import score_forecast, seal_forecast

    ledger = tmp_path / "ledger"
    sealed = seal_forecast(
        pack_dir=REPO_ROOT / "packs/martj42-internationals-273c731492df",
        output_dir=ledger,
        date="2026-07-09",
        home_team="France",
        away_team="Morocco",
        as_of_utc="2026-07-08T00:00:00Z",
    )
    score_forecast(
        artifact_path=sealed,
        newer_pack_dir=REPO_ROOT / "packs/martj42-internationals",
        output_dir=ledger,
    )
    monkeypatch.setattr(server_main, "ARTIFACT_DIR", ledger)
    client = TestClient(server_main.app)

    body = client.get("/api/v1/calibration").json()
    assert body["schema_version"] == "0.2.0"
    assert body["primary_metric"] == "log_loss"
    assert body["counts"] == {
        "sealed": 1,
        "abstained": 0,
        "scored": 1,
        "voided": 0,
        "pending": 0,
    }
    assert body["running"]["n_scored"] == 1
    chain = body["chains"][0]
    assert chain["match"]["home_team"] == "France"
    assert chain["resolution"]["status"] == "scored"
    assert chain["resolution"]["actual"] == {
        "home_goals": 2,
        "away_goals": 0,
        "outcome": "home",
    }


def test_calibration_route_is_honest_about_an_empty_ledger(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(server_main, "ARTIFACT_DIR", tmp_path / "empty")
    body = TestClient(server_main.app).get("/api/v1/calibration").json()
    assert body["counts"]["sealed"] == 0
    assert body["running"] is None
    assert body["chains"] == []


def test_proof_loading_and_verification_stay_off_the_event_loop(monkeypatch) -> None:
    import asyncio
    import sys

    calls = []

    def record(step):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            calls.append(step)
        else:
            raise AssertionError(f"{step} stalled the server event loop")

    class ColdProof:
        @property
        def verify_forecast_proof(self):
            record("import")

            def verify(proof):
                record("verify")
                return {"verified": False}

            return verify

    monkeypatch.setitem(sys.modules, "golavo_core.proof", ColdProof())
    with TestClient(server_main.app) as client:
        assert client.post("/api/v1/proofs/verify", content=b" " * 1048577).status_code == 413
        assert not calls
        assert client.post("/api/v1/proofs/verify", json={}).json() == {"verified": False}
    assert calls == ["import", "verify"]
