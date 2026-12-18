"""Route failures must preserve the public contract without quoting exceptions."""

import pytest
from fastapi.testclient import TestClient
from golavo_server import main, ratings, scorers

ANALYTICS = "/analytics/competitions/example"
SCENARIO = f"{ANALYTICS}/season-scenario"
ARCHIVE = "/personal/archive"


@pytest.mark.parametrize(
    ("url", "service", "operation", "error", "status"),
    [
        (ANALYTICS, main.analytics, "get_competition_analytics", ValueError, 400),
        ("/competitions/example/scorers", scorers, "get_competition_scorers", ValueError, 400),
        ("/ratings/international", ratings, "get_international_ratings", TypeError, 400),
        ("/ratings/club/example", ratings, "get_club_ratings", LookupError, 404),
        ("/ratings/club/example", ratings, "get_club_ratings", ValueError, 400),
        ("/tournaments/worldcup-2026/outlook", main.outlook, "world_cup_2026", TypeError, 400),
        (f"{ANALYTICS}/season-outlook", main.outlook, "season", ValueError, 400),
        (SCENARIO, main.outlook, "season", ValueError, 422),
        (
            ANALYTICS,
            main.analytics,
            "get_competition_analytics",
            main.matches.MatchIndexUnavailable,
            503,
        ),
        (f"{ARCHIVE}/preview", main.personal_archive, "inspect_archive", OSError, 422),
        (f"{ARCHIVE}/restore", main.personal_archive, "restore_archive", OSError, 422),
        (f"{ARCHIVE}/restore", main.personal_archive, "restore_archive", FileExistsError, 409),
        ("/data/rollback", main.refresh_jobs, "rollback", RuntimeError, 409),
    ],
)
def test_public_errors(monkeypatch, tmp_path, url, service, operation, error, status):
    def fail(*args, **kwargs):
        raise error("private diagnostic")

    monkeypatch.setattr(main, "ARTIFACT_DIR", tmp_path)
    monkeypatch.setattr(service, operation, fail)
    monkeypatch.setenv("GOLAVO_TOKEN", "disposable-test")
    client = TestClient(main.app, headers={main.runtime.TOKEN_HEADER: "disposable-test"})
    if url == SCENARIO:
        response = client.post("/api/v1" + url, json={"forced_results": [{}]})
    elif url.startswith(ARCHIVE) or url == "/data/rollback":
        response = client.post("/api/v1" + url)
    else:
        response = client.get("/api/v1" + url)
    assert response.status_code == status
    assert "private diagnostic" not in response.text
    detail = response.json()["detail"]
    if url == "/data/rollback":
        assert detail["reason_code"] == "rollback_unavailable"
        assert detail["message"]
    else:
        assert isinstance(detail, str) and detail
    assert not list(tmp_path.iterdir())


def test_restore_still_requires_launch_token(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "ARTIFACT_DIR", tmp_path)
    monkeypatch.delenv("GOLAVO_TOKEN", raising=False)
    response = TestClient(main.app).post("/api/v1/personal/archive/restore")
    assert response.status_code == 403
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("slug", ["a" * 65, "not-a-slug!"])
def test_club_error_omits_noncanonical_identifiers(slug):
    response = TestClient(main.app).get(f"/api/v1/ratings/club/{slug}")
    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown club competition."
