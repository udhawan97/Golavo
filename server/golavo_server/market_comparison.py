"""Foreground-only Premier League comparisons. No persistence or model inputs."""

from __future__ import annotations

import http.client
import json
import os
import re
import ssl
from datetime import UTC, datetime, timedelta
from typing import Any

import certifi
from golavo_core.ingest.openfootball import canonical_team

from golavo_server.refresh_sources import ENGLAND

_GAMMA = "gamma-api.polymarket.com"
_ODDS = "api.the-odds-api.com"
_LIMIT = 512 * 1024
_MAX_AGE = timedelta(hours=1)


def _read(host: str, path: str) -> Any:
    headers = {"Accept": "application/json", "User-Agent": "Golavo"}
    if host == _ODDS:
        key = os.environ.get("GOLAVO_ODDS_API_FREE_KEY", "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", key):
            raise ValueError
        headers["x-api-key"] = key
    connection = http.client.HTTPSConnection(
        host, timeout=7, context=ssl.create_default_context(cafile=certifi.where())
    )
    try:
        connection.request("GET", path, headers=headers)
        response = connection.getresponse()
        if response.status != 200 or response.headers.get_content_type() != "application/json":
            raise ValueError
        payload = response.read(_LIMIT + 1)
        if len(payload) > _LIMIT:
            raise ValueError
        return json.loads(payload)
    finally:
        connection.close()


def _time(value: str) -> datetime:
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError
    return stamp.astimezone(UTC)


def _open(item: dict[str, Any]) -> bool:
    return item["active"] is True and item["closed"] is False and item["archived"] is False


def _polymarket(teams: list[str], kickoff: datetime) -> tuple[list[float], list[datetime]]:
    directory = _read(_GAMMA, "/teams?league=epl&limit=100")
    pair = []
    for name in teams:
        (team,) = [
            row
            for row in directory
            if row["league"] == "epl" and canonical_team(row["name"]) == name
        ]
        if (
            type(team["id"]) is not int
            or team["id"] <= 0
            or not re.fullmatch("[a-z0-9]{2,6}", team["abbreviation"])
        ):
            raise ValueError
        pair.append(team)
    home, away = [row["abbreviation"] for row in pair]
    if home == away or pair[0]["id"] == pair[1]["id"]:
        raise ValueError
    slug = f"epl-{home}-{away}-{kickoff.date()}"
    event = _read(_GAMMA, f"/events/slug/{slug}")
    title = f"{pair[0]['name']} vs. {pair[1]['name']}"
    if (
        event["slug"] != slug
        or event["title"] != title
        or not _open(event)
        or event.get("live")
        or event.get("ended")
        or _time(event["startTime"]) != kickoff
        or len(event["teams"]) != 2
        or any(
            actual[field] != expected[field]
            for actual, expected in zip(event["teams"], pair, strict=True)
            for field in ("league", "id", "name", "abbreviation")
        )
    ):
        raise ValueError
    prices, updates = [], []
    lines = [row for row in event["markets"] if row.get("sportsMarketType") == "moneyline"]
    if len(lines) != 3:
        raise ValueError
    for suffix, label in (
        (home, pair[0]["name"]),
        ("draw", f"Draw ({title})"),
        (away, pair[1]["name"]),
    ):
        (line,) = [row for row in lines if row["slug"] == f"{slug}-{suffix}"]
        if (
            not _open(line)
            or line["acceptingOrders"] is not True
            or line["groupItemTitle"] != label
            or _time(line["gameStartTime"]) != kickoff
            or json.loads(line["outcomes"]) != ["Yes", "No"]
        ):
            raise ValueError
        pair_prices = json.loads(line["outcomePrices"])
        if not isinstance(pair_prices, list) or len(pair_prices) != 2:
            raise ValueError
        yes, no = pair_prices
        if not all(isinstance(x, str) and 0 < float(x) < 1 for x in (yes, no)):
            raise ValueError
        prices.append(float(yes))
        updates.append(_time(line["updatedAt"]))
    return prices, updates


def _kalshi(teams: list[str], kickoff: datetime) -> tuple[list[float], list[datetime]]:
    events = _read(
        _ODDS, "/v4/sports/soccer_epl/odds?bookmakers=kalshi&markets=h2h&oddsFormat=decimal"
    )
    (event,) = [
        row
        for row in events
        if row["sport_key"] == "soccer_epl"
        and _time(row["commence_time"]) == kickoff
        and [canonical_team(row[key]) for key in ("home_team", "away_team")] == teams
    ]
    (book,) = [row for row in event["bookmakers"] if row["key"] == "kalshi"]
    (market,) = [row for row in book["markets"] if row["key"] == "h2h"]
    outcomes = market["outcomes"]
    if len(outcomes) != 3:
        raise ValueError
    prices = []
    for name in (teams[0], "Draw", teams[1]):
        (price,) = [row["price"] for row in outcomes if canonical_team(row["name"]) == name]
        if type(price) not in (int, float) or not 1 < price < 10000:
            raise ValueError
        prices.append(price)
    return prices, [_time(book["last_update"]), _time(market["last_update"])]


def compare(match: dict[str, Any], provider: str) -> dict[str, Any] | None:
    """Require unambiguous home/draw/away coverage at this exact future kickoff."""
    try:
        kickoff = _time(match["kickoff_utc"])
        teams = [match["home_team"], match["away_team"]]
        if (
            match["competition"] != "English Premier League"
            or match["provenance"]["kickoff"] != ENGLAND
            or match["kickoff_precision"] != "exact"
            or kickoff <= datetime.now(UTC)
            or match["is_complete"] is not False
            or match["home_score"] is not None
            or match["away_score"] is not None
            or not all(teams)
            or teams[0] == teams[1]
        ):
            return None
        fetch = {"polymarket": _polymarket, "kalshi": _kalshi}[provider]
        prices, stamps = fetch(teams, kickoff)
        now = datetime.now(UTC)
        expires = min(kickoff, min(stamps) + _MAX_AGE)
        if max(stamps) > now or now >= expires:
            return None
        return {
            "provider": provider,
            "match_id": match["match_id"],
            "kickoff_utc": match["kickoff_utc"],
            "prices": prices,
            "oldest_update_utc": min(stamps).isoformat(),
            "expires_at_utc": expires.isoformat(),
        }
    except (
        OSError,
        http.client.HTTPException,
        ValueError,
        TypeError,
        AttributeError,
        KeyError,
        OverflowError,
        RecursionError,
    ):
        # Never forward upstream content, credentials or provider errors.
        return None
