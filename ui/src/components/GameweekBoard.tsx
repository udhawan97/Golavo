import { useEffect, useMemo, useState } from "react";
import { fetchMatchAnalysis } from "../lib/api";
import type { MatchAnalysis, Probs, SeasonOutlook, SeasonRemainingFixture as Fixture } from "../lib/contract";
import { fixtureTime, pct } from "../lib/format";
import { checkedPreview, clearLeader, futureRounds, voiceProbs, type Voice } from "../lib/gameweek";
import { ScrollableTable } from "./ScrollableTable";

type Reading = MatchAnalysis | "error" | null;
const link = (f: Fixture) => "#/match/" + encodeURIComponent(f.match_id);

function status(reading: Reading | undefined) {
  if (reading === undefined) return "Calculating…";
  if (reading === "error") return "Check failed";
  if (!reading) return "Preview unavailable";
  const support = reading.explanation?.history_support;
  if (reading.abstained && support && support.minimum_qualifying_matches < support.model_floor) {
    return "Short history · " + support.minimum_qualifying_matches + " of " + support.model_floor + " needed";
  }
  return reading.abstained ? reading.abstain_reason || "Insufficient history" : "Model unavailable";
}

function Chances({ p, reverse = false, club = false }: { p: Probs; reverse?: boolean; club?: boolean }) {
  const values = reverse ? [p.away, p.draw, p.home] : [p.home, p.draw, p.away];
  const labels = club ? ["Win", "Draw", "Loss"] : ["Home", "Draw", "Away"];
  return <div className="gw-chances num">
    <div className="gw-bar" aria-hidden>{values.map((v, i) => <i key={i} style={{ width: v * 100 + "%" }} />)}</div>
    <div className="gw-values">{values.map((v, i) => <span key={i}>
      <span className="visually-hidden">{labels[i]} </span>{pct(v)}
    </span>)}</div>
  </div>;
}

export function GameweekBoard({ outlook }: { outlook: SeasonOutlook }) {
  const [now, setNow] = useState(Date.now);
  const [week, setWeek] = useState<number>();
  const [open, setOpen] = useState(false);
  const [club, setClub] = useState(false);
  const [voice, setVoice] = useState<Voice>("elo_ordlogit");
  const schedule = useMemo(() => futureRounds(outlook, now), [outlook, now]);
  const first = schedule?.rounds.keys().next().value;
  const selected = week ?? first;
  const games = selected && schedule?.rounds.get(selected);
  const next = first && schedule?.rounds.get(first)?.[0].kickoff_utc;

  useEffect(() => {
    if (!next) return;
    const wake = () => { if (Date.now() >= Date.parse(next)) setNow(Date.now()); };
    // Re-arm long waits even when the browser's maximum timeout expires before kickoff.
    const delay = Math.min(2_147_483_647, Math.max(0, Date.parse(next) - Date.now()) + 1);
    const timer = window.setTimeout(() => setNow(Date.now()), delay);
    window.addEventListener("focus", wake);
    document.addEventListener("visibilitychange", wake);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener("focus", wake);
      document.removeEventListener("visibilitychange", wake);
    };
  }, [next, now]);

  if (!schedule) return null;
  if (first == null && !week) return schedule.unassigned ?
    <p className="gw-note">No verified gameweek for the remaining fixtures.</p> : null;
  const gaps = outlook.fixture_certificate.past_result_gaps;
  return <section className="gw" aria-labelledby="gameweek-heading">
    <header className="gw-heading">
      <div>
        <span className="upper">Premier League · {outlook.season.replace("-", "–")}</span>
        <h2 id="gameweek-heading">Gameweek probabilities</h2>
      </div>
      <div className="gw-actions">
        <select className="select" aria-label="Upcoming gameweek" value={selected}
          onChange={e => setWeek(Number(e.target.value))}>
          {!games && <option disabled value={week}>Gameweek {week} started</option>}
          {[...schedule.rounds.keys()].map(n => <option key={n} value={n}>Gameweek {n}</option>)}
        </select>
        <button className="btn btn--primary" type="button" aria-expanded={open}
          onClick={() => { setWeek(selected); setOpen(!open); }}>{open ? "Hide probabilities" : "Show probabilities"}</button>
      </div>
    </header>
    <p className="gw-note">
      Upcoming fixtures · {games ? games.length : 0}. Speculative estimates from recorded results.
      {gaps > 0 && <> <strong>Partial table · {gaps} missing results.</strong> Recent form may be incomplete.</>}
      {schedule.unassigned > 0 && <> Fixtures without a verified round · {schedule.unassigned}.</>}
    </p>
    {open && <>
      <div className="gw-controls">
        <div className="outlook-voices" role="group" aria-label="Probability view">
          {[false, true].map(tab => <button key={String(tab)} type="button" aria-pressed={club === tab}
            className={club === tab ? "is-active" : ""} onClick={() => setClub(tab)}>{tab ? "League table" : "Fixtures"}</button>)}
        </div>
        <div className="outlook-voices" role="group" aria-label="Gameweek model">
          {(["elo_ordlogit", "dixon_coles"] as const).map(id => <button key={id} type="button"
            aria-pressed={voice === id} className={voice === id ? "is-active" : ""} onClick={() => setVoice(id)}>
            {id === "elo_ordlogit" ? "Elo ratings" : "Dixon–Coles"}
          </button>)}
        </div>
      </div>
      {games ? <Round key={selected} games={games} outlook={outlook} club={club} voice={voice} />
        : <p role="status">No upcoming fixtures left in this gameweek.</p>}
      <footer className="gw-note">
        OpenFootball England · <code>openfootball-england</code>. The ratings model compares team strength.
        The goals model weighs possible scorelines. Each uses only recorded history before kickoff.
        {" "}<a href="#/lab/methods">Methods and papers</a> · <a href="#/lab/backtests">Historical tests</a>
      </footer>
    </>}
  </section>;
}

function Round({ games, outlook, club, voice }: {
  games: Fixture[]; outlook: SeasonOutlook; club: boolean; voice: Voice;
}) {
  const [readings, setReadings] = useState<Record<string, Reading>>({});
  const index = outlook.provenance.index_sha256;
  // Start the next fit only after the preceding result has rendered.
  const next = games.find(f => readings[f.match_id] === undefined);
  useEffect(() => {
    if (!next || Date.parse(next.kickoff_utc) <= Date.now()) return;
    let stopped = false;
    function record(value: Reading) {
      if (!stopped && next && Date.parse(next.kickoff_utc) > Date.now()) {
        setReadings(prev => ({ ...prev, [next.match_id]: value }));
      }
    }
    void fetchMatchAnalysis(next.match_id)
      .then(response => record(checkedPreview(response, next, index)))
      .catch(() => record("error"));
    return () => { stopped = true; };
  }, [next, index]);

  const rows = games.map(f => {
    const a = readings[f.match_id];
    const model = a && a !== "error" ? a : null;
    const elo = model && voiceProbs(model, "elo_ordlogit");
    const goals = model && voiceProbs(model, "dixon_coles");
    const e = elo && clearLeader(elo), g = goals && clearLeader(goals);
    return { f, model, p: voice === "elo_ordlogit" ? elo : goals, split: e && g && e !== g ? [e, g] : null };
  });
  const split = rows.find(row => row.split);
  const pending = rows.filter(({ f }) => readings[f.match_id] === undefined).length;
  const failed = rows.some(({ f }) => readings[f.match_id] === "error");
  const outcome = (f: Fixture, k: string) => k === "home" ? f.home_team : k === "away" ? f.away_team : "a draw";
  return <>
    {split?.split && <div className="gw-story">
      <strong>Different favourites</strong>
      <span>Elo leans toward {outcome(split.f, split.split[0])}. Dixon–Coles leans toward {outcome(split.f, split.split[1])}.
        {" "}<a href={link(split.f)}>Compare the two estimates ›</a></span>
    </div>}
    <div className="gw-key">
      <span role="status">{rows.filter(r => r.p).length} of {games.length} previews{pending ? " · Calculating…" : ""}</span>
      <span>{club ? "Win · Draw · Loss" : "Home · Draw · Away"}</span>
    </div>
    {failed && !pending && <button className="btn" type="button" onClick={() =>
      setReadings(prev => Object.fromEntries(Object.entries(prev).filter(([, value]) => value !== "error")))
    }>Retry failed checks</button>}
    {club ? <>
      <p className="gw-note">Table from recorded results. Chances refer to this fixture only.
        Form shows up to five recorded games, oldest first. W win, D draw, L loss.</p>
      <ScrollableTable label="Gameweek match probabilities by club" cue="More columns">
        <table className="grid gw-table">
          <thead><tr><th scope="col">#</th><th scope="col">Club</th><th scope="col">Played</th><th scope="col">Pts</th>
            <th scope="col">Opponent</th><th scope="col">Win · Draw · Loss</th><th scope="col">Form</th></tr></thead>
          <tbody>{outlook.current_table.map(team => {
            const row = rows.find(({ f }) => f.home_team === team.team || f.away_team === team.team);
            const away = row?.f.away_team === team.team;
            const form = row?.model?.team_form?.[team.team];
            return <tr key={team.team}>
              <td className="num">{team.position}</td><th scope="row">{team.team}</th>
              <td className="num">{team.played}</td><td className="num"><strong>{team.points}</strong></td>
              {!row ? <td colSpan={3}>No upcoming fixture listed this gameweek</td> : <>
                <td><a href={link(row.f)}>{away ? "at " + row.f.home_team : "vs " + row.f.away_team}</a></td>
                <td>{row.p ? <Chances p={row.p} reverse={away} club /> : status(readings[row.f.match_id])}</td>
                <td><span className="gw-form">{form?.length ? form.map((game, i) =>
                  <span key={i} className={"form-chip form-chip--" + game.result.toLowerCase()}
                    title={game.date + " · " + game.opponent + " " + game.gf + "–" + game.ga}>{game.result}</span>) : "—"}</span></td>
              </>}
            </tr>;
          })}</tbody>
        </table>
      </ScrollableTable>
    </> : <ul className="gw-list">
      {rows.map(({ f, p, split: divided }) => <li key={f.match_id}>
        <a href={link(f)}>
          <time dateTime={f.kickoff_utc}>{fixtureTime(f.kickoff_utc, "exact")}{divided && <b>Models split</b>}</time>
          <strong>{f.home_team}</strong>
          {p ? <Chances p={p} /> : <span className="gw-empty">{status(readings[f.match_id])}</span>}
          <strong>{f.away_team}</strong>
        </a>
      </li>)}
    </ul>}
  </>;
}
