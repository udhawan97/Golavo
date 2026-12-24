import { useEffect, useRef, useState } from "react";
import { API_BASE, apiHeaders } from "../lib/api";

const sources = { polymarket: "Polymarket", kalshi: "Kalshi via The Odds API" };
type Provider = keyof typeof sources;
type Quote = {
  match_id: string;
  kickoff_utc: string;
  provider: Provider;
  oldest_update_utc: string;
  expires_at_utc: string;
  prices: number[];
};

export function MarketComparison({ matchId, kickoff, home, away }: {
  matchId: string; kickoff: string; home: string; away: string;
}) {
  const [quote, setQuote] = useState<Quote | null>(null);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const pending = useRef<AbortController | undefined>(undefined);
  const [finished, setFinished] = useState(false);
  const start = Date.parse(kickoff);
  useEffect(() => () => pending.current?.abort(), []);
  useEffect(() => {
    const expires = quote ? Date.parse(quote.expires_at_utc) : start;
    const check = () => {
      if (Date.now() >= start) {
        pending.current?.abort();
        setFinished(true);
      } else if (Date.now() >= expires) {
        setQuote(null);
        setMessage("Snapshot expired. Check again for fresh prices.");
      }
    };
    const timer = window.setTimeout(check, Math.min(expires - Date.now(), 2_147_483_647));
    document.addEventListener("visibilitychange", check);
    window.addEventListener("focus", check);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener("visibilitychange", check);
      window.removeEventListener("focus", check);
    };
  }, [start, quote]);
  if (!API_BASE || !apiHeaders()["x-golavo-token"] || finished || !(start > Date.now())) return null;

  function clear() {
    pending.current?.abort();
    pending.current = undefined;
    setLoading(false);
    setQuote(null);
    setMessage("");
  }

  async function load(provider: Provider) {
    if (pending.current || start <= Date.now()) return;
    const request = new AbortController();
    pending.current = request;
    setLoading(true);
    setQuote(null);
    setMessage("Checking " + sources[provider] + "…");
    try {
      const response = await fetch(
        API_BASE + "/api/v1/matches/" + encodeURIComponent(matchId) + "/market-comparison/" + provider,
        { method: "POST", headers: apiHeaders(), signal: request.signal, cache: "no-store" },
      );
      const value: Quote | null = response.ok ? (await response.json()).quote : null;
      if (request.signal.aborted) return;
      if (!value || value.provider !== provider || value.match_id !== matchId ||
          value.kickoff_utc !== kickoff || !(Date.parse(value.expires_at_utc) > Date.now()) ||
          Date.now() >= start || value.prices.length !== 3 || !value.prices.every(Number.isFinite)) {
        throw new Error();
      }
      setMessage("");
      setQuote(value);
    } catch {
      if (!request.signal.aborted) setMessage(sources[provider] + " has no verified comparison available.");
    } finally {
      if (!request.signal.aborted) {
        pending.current = undefined;
        setLoading(false);
      }
    }
  }

  return (
    <section className="outside-signals panel" aria-label="Outside signals · market comparison">
      <div className="panel__body stack">
        <h2>Outside signals · Market comparison</h2>
        <p>Speculative market prices · not a Golavo forecast. They never affect predictions or picks.</p>
        <p className="small dim">Each check shares your IP. Polymarket receives the teams and date.
          The Odds API receives a Premier League request and uses your own free key quota.
          Coverage varies. Nothing is saved by Golavo.</p>
        <div className="outside-signals__fetch">
          <button type="button" className="btn" disabled={loading} onClick={() => void load("polymarket")}>
            Check Polymarket
          </button>
          <button type="button" className="btn" disabled={loading} onClick={() => void load("kalshi")}>
            Check Kalshi via The Odds API · free key required
          </button>
          {(message || quote) && <button type="button" className="btn btn--ghost" onClick={clear}>Clear</button>}
        </div>
        <div role="status">
          {message}
          {quote && <>
            <strong>{sources[quote.provider]} · {quote.provider === "kalshi" ? "Decimal odds" : "Yes prices in US dollars"}</strong>
            <p>{[home, "Draw", away].map((name, i) => name + " " +
              (quote.provider === "kalshi" ? "" : "$") + quote.prices[i]).join(" · ")}</p>
            <small>Oldest update {new Date(quote.oldest_update_utc).toLocaleString()}</small>
          </>}
        </div>
      </div>
    </section>
  );
}
