import { useContext, useState } from "react";
import { handleExternalLinkClick } from "../lib/external-links";
import { utcDate } from "../lib/format";
import { useAsync } from "../lib/hooks";
import { fetchOpenLigaDBMatches } from "../lib/openligadb";
import { canOfferPremierUpdates, OpenLigaDBContext } from "../lib/openligadb-context";

export function PremierCommunityResults() {
  const overlay = useContext(OpenLigaDBContext);
  const [accepted, setAccepted] = useState(false);
  const [saving, setSaving] = useState(false);
  const status = overlay?.status;
  if (!overlay || !status?.overlay_supported) return null;
  const selected = status.enabled && status.selected_competitions.includes("pl");
  const active = status.active_generation;
  const ready = selected &&
    active?.season === "2026" && status.capabilities.some(
      (c) => c.shortcut === "pl" && c.season === active.season && c.state === "available",
    );
  return (
    <section className="panel" aria-label="Community scores">
      <div className="panel__body stack">
        <strong>Community scores · Premier League 2026–27</strong>
        {canOfferPremierUpdates(status) ? <>
          <p className="small">
            Fill in recent scores here for free. Golavo checks OpenLigaDB for this league only
            while the app is visible on any page. After a successful check it waits at least 12 hours.
            The provider sees your IP address.
            Scores are unverified and stored separately. They never change the table, predictions or picks.
          </p>
          <label className="small">
            <input type="checkbox" checked={accepted} disabled={saving}
              onChange={e => setAccepted(e.target.checked)} /> I agree to local downloads and attribution
            under the Open Database License (ODbL 1.0).
          </label>
          <div className="gw-actions">
            <button type="button" className="btn" disabled={!accepted || saving} onClick={async () => {
              setSaving(true);
              try { await overlay.enablePremierUpdates(); }
              finally { setSaving(false); setAccepted(false); }
            }}>{saving ? "Saving…" : "Turn on automatic scores"}</button>
            <a href="https://www.openligadb.de/lizenz" target="_blank" rel="noreferrer"
              onClick={handleExternalLinkClick}>Read the licence</a>
            <a href="#/settings">Manual checks and opt-out</a>
          </div>
        </> : selected ? (
          <p className="small">
            {status.refresh_policy === "while_open" ? "Automatic checks while Golavo is visible." : "Manual checks only."}
            {" "}<a href="#/settings">Manage OpenLigaDB in Settings</a>
          </p>
        ) : (
          <p className="small">
            For more recent scores, choose Premier League in <a href="#/settings">OpenLigaDB settings</a>.
            Choose “On launch and periodically while open” to check automatically. Community scores stay separate.
          </p>
        )}
        {selected && (status.health === "refreshing" || overlay.job?.state === "queued" || overlay.job?.state === "running"
          ? <p role="status">Checking OpenLigaDB for new scores…</p>
          : !ready && !status.last_error && <p role="status">No saved Premier League scores yet.</p>)}
        {(overlay.error || (selected && status.last_error)) && <p role="status">
          {overlay.error?.message || status.last_error?.message}
          {status.last_error?.code === "source_conflict" && status.last_error.message.includes("'ffb1'") &&
            " Check the Frauen-Bundesliga selection in Settings. A conflict there can block all selected leagues."}
          {status.health === "backoff" && " Waiting before the next check."}
        </p>}
        {ready && (
          <>
            <p className="small dim">
              {status.license.attribution} · Saved {utcDate(active.created_at_utc)}.
              {" "}Unverified. Kept separate from the table, predictions and picks.
            </p>
            {(status.health !== "ready" || active.using_previous_generation) &&
              <p role="status">Last saved copy. Scores may be out of date.</p>}
            <SavedScores key={active.generation_id} />
          </>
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
