import { useContext } from "react";
import { utcDate } from "../lib/format";
import { useAsync } from "../lib/hooks";
import { fetchOpenLigaDBMatches } from "../lib/openligadb";
import { OpenLigaDBContext } from "../lib/openligadb-context";

export function PremierCommunityResults() {
  const status = useContext(OpenLigaDBContext)?.status;
  if (!status?.overlay_supported) return null;
  const active = status.active_generation;
  const ready = status.enabled && status.selected_competitions.includes("pl") &&
    active?.season === "2026" && status.capabilities.some(
      (c) => c.shortcut === "pl" && c.season === active.season && c.state === "available",
    );
  return (
    <section className="panel" aria-label="Community scores">
      <div className="panel__body stack">
        <strong>Community scores · Premier League 2026–27</strong>
        {ready ? (
          <>
            <p className="small dim">
              {status.license.attribution} · Saved {utcDate(active.created_at_utc)}.
              {" "}Unverified. Kept separate from the table, predictions and picks.
            </p>
            {(status.health !== "ready" || active.using_previous_generation) &&
              <p role="status">Last saved copy. Scores may be out of date.</p>}
            <SavedScores key={active.generation_id} />
          </>
        ) : (
          <p className="small">
            For more recent results, enable OpenLigaDB in <a href="#/settings">Settings</a>,
            select Premier League and choose Refresh overlay. Community scores stay separate from forecasts.
          </p>
        )}
      </div>
    </section>
  );
}

function SavedScores() {
  const state = useAsync(() => fetchOpenLigaDBMatches(500, "pl"), []);
  if (state.status === "loading") return <p role="status">Reading saved scores…</p>;
  if (state.status === "error") return <p role="status">Saved scores are unavailable.</p>;
  const results = state.data.matches.filter((m) =>
    m.shortcut === "pl" && m.season === "2026" && m.is_finished &&
    m.final_home_goals !== null && m.final_away_goals !== null,
  ).sort((a, b) => b.kickoff_utc.localeCompare(a.kickoff_utc));
  if (!results.length) return <p>No finished matches in this copy.</p>;
  const groups = [...new Set(results.map((m) => m.group_name))];
  return (
    <details>
      <summary>{results.length} {results.length === 1 ? "score" : "scores"} through {utcDate(results[0].kickoff_utc)} · Browse by round</summary>
      {groups.map((group, i) => (
        <details key={group} open={i === 0}>
          <summary>{group.replace(/^(\d+)\. Spieltag$/, "Round $1")}</summary>
          <ul>
            {results.filter((m) => m.group_name === group).map((m) => (
              <li key={m.source_match_id}>
                {utcDate(m.kickoff_utc)} · {m.home_team_name} <strong>{m.final_home_goals}–{m.final_away_goals}</strong> {m.away_team_name}
              </li>
            ))}
          </ul>
        </details>
      ))}
    </details>
  );
}
