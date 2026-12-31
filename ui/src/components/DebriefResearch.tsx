import { useState } from "react";
import type { DebriefResearch } from "../lib/debrief";

const periods = ["Full match", "First half", "Second half"];

export function TeamResearch({ data }: { data: DebriefResearch }) {
  const [period, setPeriod] = useState(0);
  const [name, setName] = useState("");
  const view = data.periods[period];
  const player = view.players.find(p => p.name === name);
  const stats = player?.stats ?? view.team;
  const prior = data.previous;
  const roster = data.periods[0].players;
  const comparison = data.comparison?.[period];
  return (
    <section className="debrief-research stack" aria-label={`${data.team} tactical and player data`}>
      <div className="debrief-toolbar">
        <div>
          <p className="eyebrow">{data.team} · {data.era} research</p>
          <h3>Passing into the final third</h3>
        </div>
        <div className="debrief-switch" role="group" aria-label="Period">
          {periods.map((label, i) => <button key={label} type="button" className="btn"
            aria-pressed={period === i} onClick={() => setPeriod(i)}>{label}</button>)}
        </div>
      </div>
      <div className="debrief-body">
        <div className="stack">
          <label className="field">{data.team} player
            <select className="select" value={name} onChange={e => setName(e.target.value)}>
              <option value="">Whole team</option>
              {roster.map(p => <option key={p.name} value={p.name}>{p.name}</option>)}
            </select>
          </label>
          <div aria-live="polite" className="stack">
            {name && !player ? <p>{name} did not play in this half.</p> : <>
              {player && <p className="small muted">{player.on ? `Came on at ${player.on}′` : "Started"}
                {player.off !== null && ` · Went off at ${player.off}′`}</p>}
              <h3>{stats.entries ? `${stats.centre} of ${stats.entries} completed entries ended in the centre.`
                : "No completed entries in this period."}</h3>
              {!player && comparison &&
                <p>That’s <strong>{comparison.per_100.toFixed(1)}</strong> central entries per 100 completed
                  passes, compared with <strong>{comparison.prior_per_100.toFixed(1)}</strong> across the
                  same period in the previous {prior.length} league matches.</p>}
              {stats.entries > 0 && <p className="small muted">{stats.level_entries
                ? `With scores level, ${stats.level_centre} of ${stats.level_entries} ended centrally.`
                : "No completed entries while the scores were level."}</p>}
            </>}
          </div>
        </div>
        {(!name || player) && <div>
          <figure className="debrief-pitch" aria-label="Completed entries by destination">
            <svg viewBox="0 0 360 174" aria-hidden="true" fill="none" stroke="currentColor">
              <path d="M159 9V3h42v6M3 9H357V171H3Z M76 9v84h208V9 M134 9v28h92V9"/>
              <path d="M145 93q35 32 70 0 M3 18q9 0 9-9 M348 9q0 9 9 9"/>
              <circle cx="180" cy="65" r="2" fill="currentColor"/>
              <path d="M121 9V171M239 9V171" strokeDasharray="4 5"/>
            </svg>
            {(["left","centre","right"] as const).map(lane =>
              <div key={lane} style={{ background: `rgba(47,180,136,${0.55 * stats[lane] / (stats.entries || 1)})` }}>
                <strong>{stats[lane]}</strong><span>{lane}</span>
              </div>)}
          </figure>
          <dl className="debrief-counts">
            <div><dt>Entries</dt><dd>{stats.entries}/{stats.attempted}</dd></div>
            <div><dt>Passes</dt><dd>{stats.completed}/{stats.passes}</dd></div>
            <div><dt>Shots</dt><dd>{stats.shots}</dd></div>
            <div><dt>Goals</dt><dd>{stats.goals}</dd></div>
          </dl>
        </div>}
      </div>
      {!name && prior.length > 0 && <details className="debrief-evidence">
        <summary>Earlier central entries · {periods[period].toLowerCase()}</summary>
        {comparison && <p>{data.team} averaged {comparison.average} central entries in this period.</p>}
        <ul>{prior.map(h => <li key={h.match_id}>
          <time dateTime={h.date}>{h.date}</time>
          <a href={`#/match/${h.match_id}`}>{h.opponent}</a>
          <strong>{h.centre[period]}</strong>
        </li>)}</ul>
      </details>}
      <p className="small muted">Entries are passes from outside the final third into it. Counts show
        completed passes over attempts. The pitch groups destinations into equal lanes.
        These events cannot establish intent or off-ball movement.</p>
      <p className="small muted">Wyscout match {data.wyscout_id} · Adapted from Pappalardo &amp; Massucco
        · CC BY 4.0 · {data.source_id}</p>
    </section>
  );
}
