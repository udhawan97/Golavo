import { useState } from "react";
import { HAS_BACKEND } from "../lib/api";
import type { MatchRow } from "../lib/contract";
import { useDataGenerationRevision } from "../lib/data-refresh-context";
import { fetchDebrief, type Debrief } from "../lib/debrief";
import { useAsync } from "../lib/hooks";
import { TeamResearch } from "./DebriefResearch";

const leagues = ["English Premier League", "Bundesliga", "Serie A", "La Liga", "Ligue 1"];
const periods = { first: "before half-time", second: "after half-time", full: "over the full match" };

export function MatchDebrief({ match }: { match: MatchRow }) {
  const revision = useDataGenerationRevision();
  const cutoff = match.kickoff_precision === "exact" ? Date.now() : new Date().setUTCHours(0, 0, 0, 0);
  if (!HAS_BACKEND || !match.is_complete || !match.provenance?.result ||
      match.provenance.identity !== match.provenance.result ||
      match.source_kind !== "club" || !leagues.includes(match.competition) ||
      !(Date.parse(match.kickoff_utc) < cutoff)) return null;
  return <DebriefPanel key={`${match.match_id}-${revision}`} match={match} />;
}

function DebriefPanel({ match }: { match: MatchRow }) {
  const [attempt, setAttempt] = useState(0);
  const state = useAsync(() => attempt ? fetchDebrief(match) : Promise.resolve(null), [attempt]);
  const loading = attempt > 0 && state.status === "loading";
  return (
    <section className="panel" aria-label="Match debrief">
      <div className="panel__head">
        <h2>Match debrief</h2>
        <span className="small muted">Recorded result</span>
      </div>
      <div className="panel__body stack">
        {state.status === "ready" && state.data ? <Report data={state.data} /> : <>
          <p>{state.status === "error"
            ? "Couldn’t verify this result against the local index. Retry or reopen the match after refreshing data."
            : "See how the score changed and compare each team with earlier league matches where available."}</p>
          <button type="button" className="btn btn--primary" disabled={loading}
            onClick={() => setAttempt(n => n + 1)}>
            {loading ? "Generating…" : state.status === "error" ? "Retry debrief" : "Generate debrief"}
          </button>
        </>}
      </div>
    </section>
  );
}

function Report({ data }: { data: Debrief }) {
  const [side, setSide] = useState(data.research?.team === data.teams[1].team ? 1 : 0);
  const { team, change, prior_count: count } = data.teams[side];
  const research = [data.research, data.opponent_research].find(r => r?.team === team);
  const half = data.half_time;
  const skipped = change ? count - change.history.length : 0;
  return <>
    <div className="debrief-switch" role="group" aria-label="Team to analyse">
      {data.teams.map((t, i) =>
        <button type="button" className="btn" key={t.team} aria-pressed={i === side}
          onClick={() => setSide(i)}>{t.team}</button>)}
    </div>
    <div className="debrief-body">
      <div aria-live="polite" className="stack">
        {change ? <>
          <p className="eyebrow">{change.goals === change.average ? "In line with earlier scores" :
            change.tied ? "Joint largest change" : "Largest scoring change"}</p>
          <h3>{team} {change.action} {change.goals} {periods[change.period]}.</h3>
          <p>The average was <strong>{change.average}</strong> across {change.history.length} earlier
            {change.period === "full" ? " matches" : " matches with half-time scores"} in {data.season}.</p>
          {skipped > 0 && <p className="small muted">{skipped} earlier {skipped === 1 ? "match lacked a half-time score." : "matches lacked half-time scores."}</p>}
        </> : <p>{!data.season
          ? "The results source gives no season, so there’s no scoring comparison."
          : `${team} have ${count} earlier league ${count === 1 ? "result" : "results"} in ${data.season}. A comparison needs at least three.`}</p>}
      </div>
      <table aria-label="Goals by half">
        <thead><tr><th scope="col">Team</th><th scope="col">1st half</th><th scope="col">2nd half</th><th scope="col">Final</th></tr></thead>
        <tbody>{data.teams.map((t, i) =>
          <tr key={t.team}><th scope="row">{t.team}</th><td>{half?.[i] ?? "—"}</td>
            <td>{half ? data.full_time[i] - half[i] : "—"}</td><td><strong>{data.full_time[i]}</strong></td></tr>
        )}</tbody>
      </table>
    </div>
    {!half && <p className="small muted">Half-time score unavailable. Neither half is estimated.</p>}
    {change && <details className="debrief-evidence">
      <summary>Compare earlier matches</summary>
      <p className="small muted">Goals {change.action} {periods[change.period]}</p>
      <ul>{change.history.map(h =>
        <li key={h.date + h.opponent}><time dateTime={h.date}>{h.date}</time><span>{h.opponent}</span><strong>{h.goals}</strong></li>)}</ul>
      <p className="small muted">We compare goals scored and conceded in up to five previous league matches and highlight the largest gap from the average. A comparison by half needs at least three earlier half-time scores.</p>
    </details>}
    <p className="small muted">Scores alone cannot establish tactical causes. Source · {data.source} · index <code>{data.index_sha256.slice(0, 12)}</code></p>
    {research ? <TeamResearch key={team} data={research} /> :
      data.research && <p className="small muted">Player data for this match covers {data.research.team} only.</p>}
  </>;
}
