"""A per-user, on-disk store for fetched weather readings — one file per capture.

Readings live under ``<data_dir>/weather/<match_id>/<fetched_at>.json`` (never in
the bundled index or any CC0/ODbL store): weather is per-user context a user
fetched onto their own machine. ``load_latest`` returns the most recently fetched
capture, which the conditions reader then gates on ``fetched_at < kickoff``.
"""

from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path
from typing import Any

from golavo_server.storage_paths import store_child


def save_reading(weather_root: Path, match_id: str, reading: dict[str, Any]) -> Path:
    """Persist one reading, keyed by its ``fetched_at_utc`` so captures accumulate."""
    # Retain the existing filename convention for ISO timestamps.
    stamp = re.sub(r"[:+]", "_", str(reading["fetched_at_utc"]))
    directory = store_child(weather_root, match_id)
    path = store_child(directory, f"{stamp}.json")
    directory.mkdir(parents=True, exist_ok=True)
    temp = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False)
    pending = Path(temp.name)
    try:
        with temp:
            json.dump(reading, temp, indent=2, sort_keys=True)
            temp.write("\n")
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)
    return path


def load_latest(weather_root: Path, match_id: str) -> dict[str, Any] | None:
    """The most recently fetched reading for a match, or None if none are stored."""
    try:
        directory = store_child(weather_root, match_id)
    except (OSError, ValueError):
        return None
    if not directory.is_dir():
        return None
    latest: dict[str, Any] | None = None
    for entry in directory.glob("*.json"):
        try:
            path = store_child(directory, entry.name)
            reading = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(reading, dict) or "fetched_at_utc" not in reading:
            continue
        if latest is None or str(reading["fetched_at_utc"]) > str(latest["fetched_at_utc"]):
            latest = reading
    return latest
