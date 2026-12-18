"""Check sidecar storage boundaries using only disposable files."""

from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from golavo_server import (
    conditions,
    main,
    matches,
    picks,
    research_pack,
    runtime,
    storage_paths,
    weather,
    weather_source,
    weather_store,
)

READING = {"fetched_at_utc": "2026-06-01T12:34:56Z"}


def _link(path: Path, target: Path) -> None:
    try:
        path.symlink_to(target, target_is_directory=target.is_dir())
    except OSError as exc:
        if getattr(exc, "winerror", None) == 1314:
            pytest.skip("Windows user lacks symlink privileges")
        raise


@pytest.mark.parametrize(
    "bad", ["", ".", "..", "m/1", "m\\1", "m?1", "m:1", "m_1.", "NUL", "com1.txt", "m\n"]
)
def test_ambiguous_ids_cannot_alias_real_records(tmp_path, bad):
    root = tmp_path / "weather"
    with pytest.raises(ValueError):
        weather_store.save_reading(root, bad, READING)
    assert not root.exists()
    assert weather_store.load_latest(root, bad) is None
    with pytest.raises(picks.PickError) as caught:
        picks._draft_path(tmp_path, bad)
    assert (caught.value.status_code, caught.value.reason_code) == (404, "match_not_found")


def test_directory_boundary_precedes_entry_inspection(tmp_path, monkeypatch):
    # Exercise the independent directory check even if a future ID parser
    # accidentally accepts a sibling with the same prefix.
    root = tmp_path / "store"
    root.mkdir()
    sibling = tmp_path / "store-backup"
    monkeypatch.setattr(storage_paths, "storage_name", lambda name: name)
    original = Path.lstat

    def checked_lstat(path):
        assert path != sibling
        return original(path)

    monkeypatch.setattr(Path, "lstat", checked_lstat)
    with pytest.raises(OSError, match="outside its parent"):
        storage_paths.store_child(root, str(sibling))


def test_weather_preserves_names_and_failed_replacement_preserves_bytes(tmp_path):
    path = weather_store.save_reading(tmp_path, "m_a.b-1", READING)
    assert path == tmp_path / "m_a.b-1" / "2026-06-01T12_34_56Z.json"
    before = path.read_bytes()
    with pytest.raises(TypeError):
        weather_store.save_reading(tmp_path, "m_a.b-1", {**READING, "bad": object()})
    assert list(path.parent.iterdir()) == [path]
    assert path.read_bytes() == before
    with pytest.raises(ValueError):
        weather_store.save_reading(tmp_path, "m_a.b-1", {"fetched_at_utc": "invalid/name"})
    assert weather_store.load_latest(tmp_path, "m_a.b-1") == READING


@pytest.mark.parametrize("level", ["root", "match", "capture", "hardlink"])
def test_weather_skips_linked_captures_and_never_overwrites_them(tmp_path, level):
    root = tmp_path / "weather"
    original = weather_store.save_reading(tmp_path / "other", "m_1", READING)
    before = original.read_bytes()
    expected = None
    if level == "root":
        _link(root, tmp_path / "other")
    elif level == "match":
        root.mkdir()
        _link(root / "m_1", original.parent)
    else:
        expected = {"fetched_at_utc": "2026-05-01T12:00:00Z"}
        older = weather_store.save_reading(root, "m_1", expected)
        alias = older.with_name(original.name)
        if level == "hardlink":
            alias.hardlink_to(original)
        else:
            _link(alias, original)
    assert weather_store.load_latest(root, "m_1") == expected
    with pytest.raises(OSError):
        weather_store.save_reading(root, "m_1", {**READING, "extra": "changed"})
    assert original.read_bytes() == before


def test_refresh_reports_storage_failure_without_path_details(tmp_path, monkeypatch):
    match = {"kickoff_utc": "2026-06-02T00:00:00Z", "city": "Test"}
    monkeypatch.setattr(matches, "get_match", lambda *a, **kw: {"match": match})
    monkeypatch.setattr(conditions, "resolve_coords", lambda *a: (0, 0))
    monkeypatch.setattr(runtime, "weather_dir", lambda: tmp_path)
    monkeypatch.setattr(weather_source, "fetch_forecast", lambda *a, **kw: READING)
    (tmp_path / "m_1").write_text("occupied")
    with pytest.raises(weather.WeatherRefreshError) as caught:
        weather.refresh("m_1", now_utc=datetime(2026, 6, 1, tzinfo=UTC))
    assert (caught.value.status, caught.value.reason_code) == (503, "weather_store_unavailable")
    assert str(tmp_path) not in str(caught.value)


@pytest.mark.parametrize("level", ["picks", "drafts", "file"])
def test_pick_reads_and_cleanup_reject_links(tmp_path, monkeypatch, level):
    ledger = tmp_path / "ledger"
    original = picks._draft_path(tmp_path / "other", "m_1")
    original.parent.mkdir(parents=True)
    original.write_text("preserve")
    draft = picks._draft_path(ledger, "m_1")
    depth = {"picks": 2, "drafts": 1, "file": 0}[level]
    alias, target = draft, original
    for _ in range(depth):
        alias, target = alias.parent, target.parent
    alias.parent.mkdir(parents=True)
    _link(alias, target)
    monkeypatch.setattr(matches, "index_snapshot", lambda: None)
    for operation in (picks.get_pick, picks.delete_pick):
        with pytest.raises(picks.PickError) as caught:
            operation("m_1", ledger=ledger)
        assert (caught.value.status_code, caught.value.reason_code) == (500, "integrity_error")
    if level != "file":
        with pytest.raises(picks.PickError):
            picks._all_match_ids(ledger)
    assert alias.is_symlink()
    assert original.read_text() == "preserve"


def test_research_distinguishes_unknown_competition_from_linked_pack(tmp_path, monkeypatch):
    monkeypatch.setattr(research_pack.resources, "wyscout_research_pack_path", lambda: tmp_path)
    _link(tmp_path / "uefa-euro.json", tmp_path / "absent")
    for competition, status in (("unknown", 404), ("uefa-euro", 503)):
        with pytest.raises(main.HTTPException) as caught:
            main.get_research_team_analytics(competition)
        assert caught.value.status_code == status


@pytest.mark.parametrize("level", ["directory", "file"])
def test_untrusted_notebook_is_unavailable_to_facts_and_narration(tmp_path, monkeypatch, level):
    monkeypatch.setattr(main, "ARTIFACT_DIR", tmp_path)
    artifact = tmp_path / "fa_1.json"
    artifact.write_text("{}")
    notebook = tmp_path / "notebooks" / artifact.name
    other = tmp_path / "other" / artifact.name
    other.parent.mkdir()
    other.write_text('{"facts": []}')
    if level == "file":
        notebook.parent.mkdir()
        _link(notebook, other)
    else:
        _link(notebook.parent, other.parent)
    assert main.forecast_facts("fa_1") == {
        "artifact_id": "fa_1", "available": False, "notebook": None,
    }
    assert main._notebook_evidence(artifact) == ([], [])


def test_match_notebook_uses_the_same_checks_and_keeps_on_demand_fallback(tmp_path, monkeypatch):
    snapshot = SimpleNamespace(
        frame=pd.DataFrame({"match_id": ["m_1"]}), goalscorers_path=None, shootouts_path=None
    )
    monkeypatch.setattr(matches, "index_snapshot", lambda: snapshot)
    monkeypatch.setattr(matches, "artifact_links", lambda folder: ({}, {}))
    monkeypatch.setattr(matches, "_links_for_row", lambda *a: ([{"artifact_id": "fa_1"}], None))
    fallback = {"computed": "on_demand"}
    monkeypatch.setattr(matches, "_compute_notebook_on_demand", lambda *a, **kw: fallback)
    notebook = tmp_path / "notebooks" / "fa_1.json"
    notebook.parent.mkdir()
    notebook.write_text('{"facts": []}')
    assert matches.match_notebook("m_1", forecasts_dir=tmp_path)["computed"] == "precomputed"
    original = notebook.rename(tmp_path / "other.json")
    _link(notebook, original)
    assert matches.match_notebook("m_1", forecasts_dir=tmp_path) == fallback
