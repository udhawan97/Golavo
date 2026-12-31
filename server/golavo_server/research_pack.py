"""Read-only access to isolated historical research artifacts."""

from __future__ import annotations

import json
from typing import Any

from golavo_core import resources
from jsonschema import Draft202012Validator

from golavo_server.storage_paths import store_child

_FILENAMES = {
    key: f"{key}.json"
    for key in (
        "england-premier-league",
        "spain-la-liga",
        "germany-bundesliga",
        "italy-serie-a",
        "france-ligue-1",
        "uefa-euro",
        "fifa-world-cup",
    )
}


def team_analytics(competition_id: str) -> dict[str, Any]:
    """Load and validate one competition-era aggregate; never join it to core."""
    filename = _FILENAMES.get(competition_id)
    if filename is None:
        raise ValueError(f"no historical research pack for competition_id {competition_id!r}")
    artifact_path = store_child(resources.wyscout_research_pack_path(), filename)
    artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    schema = json.loads(resources.research_team_analytics_schema_path().read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(artifact)
    if artifact["competition_id"] != competition_id:
        raise ValueError("research artifact competition identity mismatch")
    return artifact


_DEBRIEF_PACKS = {
    "Liverpool": "liverpool-2018",
    "Brighton & Hove Albion": "clubs-2018",
    "Manchester United": "clubs-2018",
}


def debrief(result: dict[str, Any], club: str) -> dict[str, Any] | None:
    """Join one verified club perspective, without touching the score comparison."""
    name = _DEBRIEF_PACKS.get(club)
    teams = [t["team"] for t in result["teams"]]
    if (
        name is None
        or club not in teams
        or result["competition"] != "English Premier League"
        or result["source"] != "openfootball-football-json"
        or result["season"] not in (None, "2017-18")
        or not "2018-04-07" <= result["date"] <= "2018-05-13"
    ):
        return None
    from golavo_core.ingest.snapshot import validate_registered_pack

    pack = resources.resource("packs", f"wyscout-{name}")
    try:
        manifest = validate_registered_pack(
            pack,
            resources.resource("packs", "isolated.json"),
            expected_source_id="pappalardo-wyscout-events",
        )
        data = json.loads((pack / f"{name}.json").read_text(encoding="utf-8"))
        if (
            data["source_id"] != manifest["source_id"]
            or data["license"] != "CC-BY-4.0"
            or data["era"] != "2017/18"
        ):
            return None
        # The original Liverpool-only pack predates the team field.
        games = [g for g in data["matches"] if g.get("team", "Liverpool") == club]
        (game,) = (g for g in games if g["match_id"] == result["match_id"])
        if (
            game["date"] != result["date"]
            or [game["home"], game["away"]] != teams
            or game["full_time"] != result["full_time"]
            or (result["half_time"] is not None and result["half_time"] != game["half_time"])
        ):
            return None
        previous = [
            {
                "date": g["date"],
                "match_id": g["match_id"],
                "opponent": g["away"] if g["home"] == club else g["home"],
                "centre": [p["team"]["centre"] for p in g["periods"]],
                "completed": [p["team"]["completed"] for p in g["periods"]],
            }
            for g in games
            if g["date"] < game["date"]
        ]
        comparison = []
        if len(previous) >= 3:
            for i, period in enumerate(game["periods"]):
                team = period["team"]
                centre = sum(h["centre"][i] for h in previous)
                completed = sum(h["completed"][i] for h in previous)
                if not completed or not team["completed"]:
                    return None
                comparison.append(
                    {
                        "average": round(centre / len(previous), 1),
                        "per_100": round(100 * team["centre"] / team["completed"], 1),
                        "prior_per_100": round(100 * centre / completed, 1),
                    }
                )
        return {
            **game,
            "team": club,
            "source_id": data["source_id"],
            "license": data["license"],
            "era": data["era"],
            "previous": previous,
            "comparison": comparison or None,
        }
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        # A missing or unverified optional pack must never hide a valid recorded score.
        return None
