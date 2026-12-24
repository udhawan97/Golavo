"""Only synthetic, in-memory provider data crosses these tests."""

import json
from datetime import UTC, datetime, timedelta
from email.message import Message
from pathlib import Path

from fastapi.testclient import TestClient
from golavo_server import main, matches, runtime
from golavo_server import market_comparison as market

KICKOFF = (datetime.now(UTC) + timedelta(days=4)).isoformat()
STAMP = (datetime.now(UTC) - timedelta(minutes=5)).isoformat()
MATCH = dict(
    match_id="example",
    home_team="Alpha",
    away_team="Beta",
    competition="English Premier League",
    kickoff_precision="exact",
    kickoff_utc=KICKOFF,
    provenance={"kickoff": "openfootball-england"},
    is_complete=False,
    home_score=None,
    away_score=None,
)


def _gamma():
    teams = [
        dict(id=i, league="epl", name=name, abbreviation=code)
        for i, name, code in [(1, "Alpha FC", "alp"), (2, "Beta FC", "bet")]
    ]
    slug = f"epl-alp-bet-{KICKOFF[:10]}"
    title = "Alpha FC vs. Beta FC"
    flags = dict(active=True, closed=False, archived=False)
    rows = [
        dict(
            **flags,
            slug=f"{slug}-{suffix}",
            groupItemTitle=label,
            sportsMarketType="moneyline",
            updatedAt=STAMP,
            gameStartTime=KICKOFF,
            acceptingOrders=True,
            outcomes='["Yes","No"]',
            outcomePrices=json.dumps([yes, no]),
        )
        for suffix, label, yes, no in (
            ("alp", "Alpha FC", "0.35", "0.65"),
            ("bet", "Beta FC", "0.40", "0.60"),
            ("draw", f"Draw ({title})", "0.25", "0.75"),
        )
    ]
    return teams, dict(
        **flags, teams=teams[:], startTime=KICKOFF, title=title, slug=slug, markets=rows
    )


def test_only_three_open_ordered_lines(monkeypatch):
    teams, event = _gamma()
    paths = []

    def read(host, path):
        assert host == "gamma-api.polymarket.com"
        paths.append(path)
        return teams if path.startswith("/teams?") else event

    monkeypatch.setattr(market, "_read", read)
    for changes in (
        {"is_complete": True},
        {"away_score": 0},
        {"kickoff_precision": "day"},
        {"competition": "Friendly"},
        {"kickoff_utc": STAMP},
        {"provenance": {}},
    ):
        assert market.compare({**MATCH, **changes}, "polymarket") is None
    assert not paths
    assert market.compare(MATCH, "polymarket")["prices"] == [0.35, 0.25, 0.40]
    assert paths == ["/teams?league=epl&limit=100", "/events/slug/" + event["slug"]]
    for target, updates in (
        (event, {"live": True}),
        (event, {"teams": teams[::-1]}),
        (event, {"startTime": STAMP}),
        (event, {"markets": event["markets"][:2]}),
        (event["markets"][0], {"closed": True}),
        (event["markets"][0], {"outcomes": '["No","Yes"]'}),
        (event["markets"][1], {"outcomePrices": '["NaN","0.5"]'}),
        (event["markets"][1], {"outcomePrices": '["0.5"]'}),
        (event["markets"][1], {"outcomePrices": '{"0.1":false,"0.9":true}'}),
        (event["markets"][2], {"updatedAt": KICKOFF}),
        (event["markets"][2], {"updatedAt": (datetime.now(UTC) - timedelta(hours=1)).isoformat()}),
    ):
        with monkeypatch.context() as m:
            for key, value in updates.items():
                m.setitem(target, key, value)
            assert market.compare(MATCH, "polymarket") is None
    teams.append(teams[0])
    assert market.compare(MATCH, "polymarket") is None


def test_free_key_header_only_redaction_and_ambiguity(monkeypatch):
    calls = []
    outcomes = [dict(name=n, price=p) for n, p in (("Beta", 2.4), ("Draw", 3.3), ("Alpha", 2.8))]
    line = dict(key="h2h", last_update=STAMP, outcomes=outcomes)
    event = dict(
        sport_key="soccer_epl",
        commence_time=KICKOFF,
        home_team="Alpha",
        away_team="Beta",
        bookmakers=[dict(key="kalshi", last_update=STAMP, markets=[line])],
    )
    events = [event]

    class FakeConnection:
        status = 200
        headers = Message()
        headers["Content-Type"] = "application/json"

        def __init__(self, host, **kwargs):
            assert host == "api.the-odds-api.com" and kwargs["timeout"] <= 10

        def request(self, method, path, headers):
            calls.append((method, path, headers))

        def getresponse(self):
            return self

        def read(self, limit):
            return json.dumps(events).encode()[:limit]

        def close(self):
            pass

    monkeypatch.setattr(market.http.client, "HTTPSConnection", FakeConnection)
    monkeypatch.delenv("GOLAVO_ODDS_API_FREE_KEY", raising=False)
    assert market.compare(MATCH, "kalshi") is None and not calls
    key = "synthetic-key-for-test"
    monkeypatch.setenv("GOLAVO_ODDS_API_FREE_KEY", key)
    quote = market.compare(MATCH, "kalshi")
    assert quote["prices"] == [2.8, 3.3, 2.4] and key not in str(quote)
    assert len(calls) == 1 and calls[0][2]["x-api-key"] == key and key not in calls[0][1]
    events.append(event)
    assert market.compare(MATCH, "kalshi") is None
    events.pop()
    outcomes.pop()
    assert market.compare(MATCH, "kalshi") is None
    outcomes.append(dict(name="Alpha", price=2.8))
    FakeConnection.status = 302
    assert market.compare(MATCH, "kalshi") is None and len(calls) == 4


def test_desktop_token_required_and_no_cache(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("GOLAVO_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("GOLAVO_TOKEN", raising=False)
    client = TestClient(main.app)
    path = "/api/v1/matches/example/market-comparison/polymarket"
    assert client.post(path).status_code == 403
    monkeypatch.setenv("GOLAVO_TOKEN", "synthetic")
    assert client.post(path).status_code == 401
    monkeypatch.setattr(matches, "get_match", lambda *args, **kwargs: {"match": MATCH})
    monkeypatch.setattr(
        market, "_read", lambda *args: (_ for _ in ()).throw(OSError("private text"))
    )
    resp = client.post(path, headers={runtime.TOKEN_HEADER: "synthetic"})
    assert resp.status_code == 200 and resp.json() == {"quote": None}
    assert resp.headers["cache-control"] == "no-store"
