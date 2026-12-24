from __future__ import annotations

from pathlib import Path

import pytest
from golavo_core.ingest import load_matches
from golavo_server import refresh, refresh_sources

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(("clock", "expected"), [("13:45", "13:45"), ("", "00:00")])
def test_domestic_refresh_replaces_current_schedule_and_keeps_history(
    tmp_path: Path, clock: str, expected: str
) -> None:
    base = REPO_ROOT / "packs/openfootball-eng-pl"
    source_id = refresh_sources.ENGLAND
    ref = "7" * 40
    relative = "2026-27/1-premierleague.txt"
    raw = tmp_path / "raw" / source_id / ref
    (raw / "2026-27").mkdir(parents=True)
    text = (base / "2026-27.en.1.txt").read_text(encoding="utf-8")
    (raw / relative).write_text(
        text.replace("12:30  Aston Villa FC", f"{clock}  Aston Villa FC"), encoding="utf-8"
    )
    (raw / "LICENSE.md").write_text(
        "CC0 1.0 Universal (CC0 1.0) Public Domain Dedication\n", encoding="utf-8"
    )

    pack, capability = refresh.build_domestic_runtime_pack(
        base,
        tmp_path / "raw",
        source_id=source_id,
        upstream_ref=ref,
        upstream_committed_at="2026-12-23T00:00:00Z",
        season="2026-27",
        relative_path=relative,
        retrieved_at_utc="2026-12-23T01:00:00Z",
        output_dir=tmp_path / "pack",
        as_of_utc="2026-12-23T01:00:00Z",
    )

    frame = load_matches(pack)
    villa = frame.loc[(frame["date"] == "2026-12-26") & frame["home_team"].eq("Aston Villa")]
    assert villa["kickoff_utc"].item().strftime("%H:%M") == expected
    assert villa["kickoff_precision"].item() == ("exact" if clock else "day")
    assert "12:30  Aston Villa FC" in (base / "2026-27.en.1.txt").read_text(encoding="utf-8")
    assert frame["date"].dt.year.min() == 2010
    assert len(frame.loc[frame["date"] >= "2026-07-01"]) == 380
    assert capability["capability"] == "partial"
    assert capability["certificate"]["past_result_gaps"] == 100
    assert capability["source_id"] == source_id
    assert not (pack / "manifest.json.sig").exists()
