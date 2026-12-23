/**
 * Matchday — the default landing surface.
 *
 * Current-season first: it opens on upcoming real matches from the local index,
 * grouped by competition with the
 * bundled club competitions and major internationals surfaced first. Every card links to
 * its Match Cockpit — the analytics showcase. Sealing is a small side feature now,
 * explained in its own guide, not the front door.
 *
 * Historical result windows stay one click away and remain explicit model input,
 * not the product headline.
 */
import { ResultCoverage } from "../components/ResultCoverage";
import { useState } from "react";
import type { MatchRow, MatchWindow, MatchesWindowResponse, PickView } from "../lib/contract";
import { fetchMatchesWindow } from "../lib/api";
import { groupMatchesByCompetition, leagueSlugFor, LEAGUES } from "../lib/leagues";
import { fixtureTime, utcDate } from "../lib/format";
import { useAsync } from "../lib/hooks";
import type { AsyncState } from "../lib/hooks";
import { BlockSkeleton, EmptyState, ErrorState } from "../components/states";
import { ChevronRight, PinIcon, SearchIcon } from "../components/icons";
import { useWarmupStatus } from "../lib/warmup";
import { WarmupHero } from "../components/EngineWarmup";
import { usePicks } from "../lib/picks";
import { PickChip, pickChipLabel } from "../components/PickChip";
import { nationalFlag, teamMonogram, teamNameDensity } from "../lib/teamIdentity";
import { useDataGenerationRevision, useDataRefresh } from "../lib/data-refresh-context";
import { FollowButton } from "../components/FollowButton";
import { FollowedMatchesPanel } from "../components/FollowedMatchesPanel";
import { FollowUpdatesInbox } from "../components/FollowUpdatesInbox";
import { useFollows } from "../lib/follow-context";
import { CorrectionButton } from "../components/CorrectionButton";
import { annotationIsCurrent, useCorrections } from "../lib/correction-context";

const WELCOME_KEY = "golavo-welcome-dismissed";
const MATCHDAY_WINDOW_KEY = "golavo-matchday-window";

/** A one-time, dismissible orientation card — what Golavo is for, in three lines.
 *  Sealing is mentioned as an option (with a link to its guide), not the headline. */
function WelcomeCard() {
  const [dismissed, setDismissed] = useState(() => {
    try {
      return localStorage.getItem(WELCOME_KEY) === "1";
    } catch {
      return false;
    }
  });
  if (dismissed) return null;
  const dismiss = () => {
    setDismissed(true);
    try {
      localStorage.setItem(WELCOME_KEY, "1");
    } catch {
      /* private mode — it just won't persist */
    }
  };
  return (
    <aside className="welcome" aria-label="Getting started">
      <div className="welcome__icon" aria-hidden>
        <SearchIcon size={22} />
      </div>
      <div className="welcome__body">
        <p className="welcome__title">New here? What Golavo does</p>
        <ul className="welcome__list">
          <li><b>Open any match</b> — past or upcoming — for a deep analytics read: two deterministic voices, team style, and source-backed facts.</li>
          <li><b>See where the methods agree</b>, and where they don’t — no averaging into false certainty.</li>
          <li><b>Make your own call</b> before kickoff, then race five transparent model rivals. <a href="#/guide/picks">How picks work ›</a></li>
        </ul>
      </div>
      <button type="button" className="welcome__dismiss" onClick={dismiss}>
        Got it
      </button>
    </aside>
  );
}

const WINDOWS: { value: MatchWindow; label: string }[] = [
  { value: "upcoming", label: "Upcoming" },
  { value: "week", label: "Recent 7 days" },
  { value: "month", label: "Recent 30 days" },
];

function initialMatchdayWindow(): MatchWindow {
  try {
    const saved = sessionStorage.getItem(MATCHDAY_WINDOW_KEY);
    return WINDOWS.some((window) => window.value === saved) ? saved as MatchWindow : "upcoming";
  } catch {
    return "upcoming";
  }
}

export function MatchdayHome() {
  const warmup = useWarmupStatus();
  const dataRefresh = useDataRefresh();
  const follows = useFollows();
  const refreshRunning = dataRefresh.job?.state === "queued" || dataRefresh.job?.state === "running";
  const premierLeagueSource = dataRefresh.status?.sources.find(
    (source) => source.source_id === "openfootball-england",
  );
  return (
    <div className="stack" style={{ ["--gap" as string]: "1.5rem" }}>
      <header className="matchday-hero">
        <div className="matchday-hero__copy">
          <span className="upper">2026–27 prediction desk</span>
          <h1>Make the score call.<br /><em>Then face the models.</em></h1>
          <p className="measure dim" style={{ margin: 0 }}>
            Current fixtures lead. Open a match for two deterministic forecast voices, exact-score
            distributions, recorded form and source-backed context—then save your score before kickoff
            and see who read it better.
          </p>
          <div className="matchday-hero__actions">
            <a className="btn" href="#/league/premier-league">Premier League desk</a>
            <a className="btn btn--ghost" href="#/season">My scorecard</a>
          </div>
        </div>
        <div className="matchday-hero__instrument" aria-label="Golavo prediction workflow">
          <span className="matchday-hero__live"><i aria-hidden /> Current-season fixtures</span>
          <div><strong>01</strong><span>Read two model voices</span></div>
          <div><strong>02</strong><span>Inspect score + fair line</span></div>
          <div><strong>03</strong><span>Lock your score call</span></div>
          <p>History trains the models. It no longer owns the screen.</p>
        </div>
      </header>

      {dataRefresh.status && (
        <div className="current-data-strip" role="status">
          <div>
            <span className="current-data-strip__signal" aria-hidden />
            <span>
              <strong>{dataRefresh.status.active_generation ? "Approved generation active" : "Bundled generation active"}</strong>
              <small>
                Premier League refresh · {premierLeagueSource?.last_checked_at_utc
                  ? premierLeagueSource.health : "not checked yet"}
              </small>
            </span>
          </div>
          <span className="current-data-strip__actions">
            <button className="btn btn--compact btn--ghost" type="button" disabled={refreshRunning} onClick={() => void dataRefresh.refreshNow()}>
              {refreshRunning ? "Refreshing…" : "Refresh approved sources"}
            </button>
            <a href="#/settings">Source health ›</a>
          </span>
        </div>
      )}

      {dataRefresh.error && <p className="correction-error small" role="alert">Refresh held back: {dataRefresh.error.message}</p>}

      {follows.error && (
        <p className="small correction-error" role="alert" style={{ margin: 0 }}>
          Follow state could not update: {follows.error.message}
        </p>
      )}

      <WelcomeCard />

      <FollowedMatchesPanel />

      <FollowUpdatesInbox />

      <LocalMissingFixturesPanel />

      <a className="search-cta" href="#/matches">
        <SearchIcon />
        <span>Search current fixtures plus 100,000+ historical model inputs</span>
        <ChevronRight size={16} />
      </a>

      <nav className="league-chips" aria-label="Browse competitions">
        {LEAGUES.map((l) => (
          <a key={l.slug} className="league-chip" href={`#/league/${l.slug}`}>
            {l.name}
          </a>
        ))}
      </nav>

      {/* Hold the window query until the index is warm — firing it early blocks
          ~25s inside pandas' import lock. The store flips to ready the moment the
          index is up, and MatchdayFeed then fetches instantly. */}
      {warmup.phase === "warming" ? <WarmupHero rows={warmup.rows} /> : <MatchdayFeed />}

      <p className="small dim" style={{ margin: 0 }}>
        Your score calls live in <a href="#/season">My Season ›</a>. Expert model forecasts and
        their audit record live in <a href="#/lab/track-record">Model Lab › Track record ›</a>
      </p>
    </div>
  );
}

/** Owns the window state + fetch — mounted only once the index is warm. */
function MatchdayFeed() {
  const [window, setWindow] = useState<MatchWindow>(initialMatchdayWindow);
  const generationRevision = useDataGenerationRevision();
  const state = useAsync(() => fetchMatchesWindow(window), [window, generationRevision]);
  const picks = usePicks();
  const selectWindow = (value: MatchWindow) => {
    setWindow(value);
    try {
      sessionStorage.setItem(MATCHDAY_WINDOW_KEY, value);
    } catch {
      // A restricted session still works; only back-navigation continuity is lost.
    }
  };
  return (
    <section className="stack" style={{ ["--gap" as string]: ".9rem" }} aria-label="Matchday feed">
      <div className="mv-filter-chips" role="group" aria-label="Time window">
        {WINDOWS.map((w) => (
          <button
            key={w.value}
            type="button"
            className={`mv-filter-chip${window === w.value ? " is-active" : ""}`}
            aria-pressed={window === w.value}
            onClick={() => selectWindow(w.value)}
          >
            {w.label}
          </button>
        ))}
      </div>
      <WindowBody key={window} window={window} state={state} picks={picks.byMatch} />
    </section>
  );
}

/** The honest range + staleness line above the results. */
function WindowMeta({ data }: { data: MatchesWindowResponse }) {
  if (data.window === "upcoming") {
    return (
      <p className="small dim" role="status" style={{ margin: 0 }}>
        Scheduled fixtures, soonest first.
      </p>
    );
  }
  if (!data.window_start_utc || !data.window_end_utc) return null;
  const start = utcDate(data.window_start_utc);
  const end = utcDate(data.window_end_utc);
  // Stale if the freshest result is older than yesterday (snapshot behind real time).
  const yesterday = Date.now() - 2 * 86_400_000;
  const stale = data.latest_result_utc && new Date(data.latest_result_utc).getTime() < yesterday;
  return (
    <p className="small dim" role="status" style={{ margin: 0 }}>
      Results {start} – {end}.
      {stale && data.latest_result_utc && (
        <> Freshest result in this snapshot: {utcDate(data.latest_result_utc)}.</>
      )}
    </p>
  );
}

export function WindowBody({
  window,
  state,
  picks,
}: {
  window: MatchWindow;
  state: AsyncState<MatchesWindowResponse>;
  picks: ReadonlyMap<string, PickView>;
}) {
  const initialGroupCount = window === "upcoming" ? 3 : 4;
  const [visibleGroupCount, setVisibleGroupCount] = useState(initialGroupCount);
  if (state.status === "loading") return <BlockSkeleton lines={6} />;
  if (state.status === "error") return <ErrorState error={state.error} />;
  const data = state.data;

  if (data.matches.length === 0) {
    if (window === "upcoming") {
      return (
        <EmptyState title="No forward fixtures in this snapshot">
          This active generation contains no scheduled matches. You can check the approved sources
          in <a href="#/settings">Settings</a>. Club fixtures are shown only when the approved source
          actually publishes a current-season file; no publication is inferred. Switch to <b>Last week</b>
          for recent results.
          <span className="empty-state__actions"><a className="btn btn--ghost" href="#/corrections/new-fixture">Propose a missing fixture</a></span>
        </EmptyState>
      );
    }
    return (
      <EmptyState title="No results in this snapshot">
        There are no completed matches in this window. <a href="#/matches">Search all matches ›</a>
      </EmptyState>
    );
  }

  const groups = groupMatchesByCompetition(data.matches);
  const shownGroups = groups.slice(0, visibleGroupCount);
  const remainingGroups = Math.max(0, groups.length - shownGroups.length);
  return (
    <div className="stack" style={{ ["--gap" as string]: "1.5rem" }}>
      <WindowMeta data={data} />
      <ResultCoverage data={data.premier_league_results} />
      {shownGroups.map((g, i) => (
        <CompetitionSection
          key={`${g.competition}|${g.sourceKind}`}
          competition={g.competition}
          sourceKind={g.sourceKind}
          matches={g.matches}
          anchorFirst={i === 0}
          picks={picks}
          initialCap={window === "upcoming" ? 4 : 6}
        />
      ))}
      {remainingGroups > 0 && (
        <button
          type="button"
          className="comp-section__more comp-section__more--groups small"
          onClick={() => setVisibleGroupCount((count) => Math.min(count + initialGroupCount, groups.length))}
        >
          Show {Math.min(initialGroupCount, remainingGroups)} more competitions · {remainingGroups} remaining ›
        </button>
      )}
    </div>
  );
}

export function CompetitionSection({
  competition,
  sourceKind,
  matches,
  anchorFirst = false,
  picks,
  initialCap = 4,
}: {
  competition: string;
  sourceKind: MatchRow["source_kind"];
  matches: MatchRow[];
  anchorFirst?: boolean;
  picks: ReadonlyMap<string, PickView>;
  initialCap?: number;
}) {
  const [expanded, setExpanded] = useState(false);
  const slug = leagueSlugFor(competition, sourceKind);
  const shown = expanded ? matches : matches.slice(0, initialCap);
  const overflow = matches.length - shown.length;
  return (
    <section className="stack" style={{ ["--gap" as string]: ".6rem" }} aria-label={competition}>
      <div className="comp-section__head">
        <h2 className="rail__title">{competition}</h2>
        <span className="comp-section__count small muted">{matches.length}</span>
      </div>
      <div className="game-grid">
        {shown.map((m, idx) => (
          <GameCard key={m.match_id} match={m} anchor={anchorFirst && idx === 0} pick={picks.get(m.match_id)} />
        ))}
      </div>
      {overflow > 0 &&
        (slug ? (
          <a className="comp-section__more small" href={`#/league/${slug}`}>
            All {competition} matches › ({matches.length})
          </a>
        ) : (
          <button
            type="button"
            className="comp-section__more small"
            onClick={() => setExpanded(true)}
          >
            Show all {matches.length} ›
          </button>
        ))}
    </section>
  );
}

export function Rail({
  title,
  matches,
  emptyNote,
  pageSize = 12,
}: {
  title: string;
  matches: MatchRow[];
  emptyNote: string;
  pageSize?: number;
}) {
  const [visibleCount, setVisibleCount] = useState(pageSize);
  const shown = matches.slice(0, visibleCount);
  const remaining = Math.max(0, matches.length - shown.length);
  return (
    <section className="stack" style={{ ["--gap" as string]: ".6rem" }} aria-label={title}>
      <div className="comp-section__head">
        <h2 className="rail__title">{title}</h2>
        {matches.length > 0 && <span className="comp-section__count small muted">{matches.length}</span>}
      </div>
      {matches.length === 0 ? (
        <p className="small dim measure" style={{ margin: 0 }}>
          {emptyNote}
        </p>
      ) : (
        <>
          <div className="game-grid">
            {shown.map((m) => (
              <GameCard key={m.match_id} match={m} />
            ))}
          </div>
          {remaining > 0 && (
            <button
              type="button"
              className="comp-section__more small"
              onClick={() => setVisibleCount((count) => Math.min(count + pageSize, matches.length))}
            >
              Show {Math.min(pageSize, remaining)} more · {remaining} remaining ›
            </button>
          )}
        </>
      )}
    </section>
  );
}

function TeamMark({ team, international }: { team: string; international: boolean }) {
  const flag = international ? nationalFlag(team) : null;
  return (
    <span className={`game-card__mark${flag ? " game-card__mark--flag" : ""}`} aria-hidden="true">
      {flag ?? teamMonogram(team)}
    </span>
  );
}

function MatchLocation({ match }: { match: MatchRow }) {
  const parts = [match.city, match.country].filter(
    (part, index, all): part is string => Boolean(part) && all.indexOf(part) === index,
  );
  if (parts.length === 0) return <span>Location unavailable</span>;
  return <span>{parts.join(" · ")}</span>;
}

export function GameCard({ match, anchor = false, pick }: { match: MatchRow; anchor?: boolean; pick?: PickView }) {
  const kickoff = Date.parse(match.kickoff_utc);
  const awaiting = !match.is_complete && (
    match.kickoff_precision === "exact" ? kickoff <= Date.now() : kickoff + 86_400_000 <= Date.now()
  );
  const date = fixtureTime(match.kickoff_utc, match.kickoff_precision);
  const pickLabel = awaiting && !pick ? "" : pickChipLabel(match, pick);
  const state = match.is_complete
    ? `played, final score ${match.home_score}–${match.away_score}`
    : awaiting ? "result pending" : "upcoming";
  const isInternational = match.source_kind === "international";
  const homeDensity = teamNameDensity(match.home_team);
  const awayDensity = teamNameDensity(match.away_team);
  return (
    <article className="game-card-shell" data-tour={anchor ? "match-card" : undefined}>
      <a
        className="game-card"
        href={`#/match/${encodeURIComponent(match.match_id)}`}
        aria-label={`${match.home_team} versus ${match.away_team}, ${match.competition}, ${state}, ${date}.${pickLabel ? ` ${pickLabel}.` : ""} ${match.is_complete || awaiting ? "Open analysis." : "Predict and compare."}`}
      >
        <div className="game-card__meta">
          <span className="game-card__state">{match.is_complete ? "Final" : awaiting ? "Result pending" : "Upcoming"}</span>
          <span className="game-card__date">{date}</span>
        </div>
        <div className="game-card__teams">
          <span className="game-card__side game-card__side--home">
            <TeamMark team={match.home_team} international={isInternational} />
            <span className={`game-card__team game-card__team--${homeDensity}`} title={match.home_team}>
              {match.home_team}
            </span>
          </span>
          <span className="game-card__mid">
            {match.is_complete ? (
              <span className="num game-card__score">
                {match.home_score}–{match.away_score}
              </span>
            ) : (
              <span className="small muted">v</span>
            )}
          </span>
          <span className="game-card__side game-card__side--away">
            <TeamMark team={match.away_team} international={isInternational} />
            <span className={`game-card__team game-card__team--away game-card__team--${awayDensity}`} title={match.away_team}>
              {match.away_team}
            </span>
          </span>
        </div>
        <div className="game-card__foot">
          <span className="game-card__location">
            <PinIcon size={13} />
            <MatchLocation match={match} />
          </span>
          <span className="game-card__analyze" aria-hidden>
            {match.is_complete || awaiting ? "Open analysis" : "Predict & compare"} <ChevronRight size={13} />
          </span>
        </div>
        {pickLabel && <PickChip match={match} pick={pick} />}
      </a>
      <div
        className="game-card-shell__follow"
        role="group"
        aria-label={`Match actions for ${match.home_team} versus ${match.away_team}`}
      >
        <span className="game-card-shell__action-label">Match actions</span>
        <span className="game-card-shell__action-buttons">
          <FollowButton matchId={match.match_id} compact />
          <CorrectionButton matchId={match.match_id} compact />
        </span>
      </div>
    </article>
  );
}

function LocalMissingFixturesPanel() {
  const corrections = useCorrections();
  const items = corrections.list.items.filter(
    (item) =>
      item.correction_type === "missing_fixture" &&
      annotationIsCurrent(item, corrections.capabilities?.current_index_fingerprint),
  );
  if (!items.length) return null;
  return (
    <section className="panel local-fixtures" aria-labelledby="local-fixtures-title">
      <div className="panel__head">
        <h2 id="local-fixtures-title">Your proposed fixtures</h2>
        <a href="#/corrections">Review queue ›</a>
      </div>
      <div className="panel__body stack">
        <p className="small dim">
          Local annotations only. These are not official or current fixtures and are excluded from
          forecasts and settlement.
        </p>
        {items.map((item) => (
          <div className="local-fixture" key={item.proposal_id}>
            <b>{String(item.proposed.home_team)} v {String(item.proposed.away_team)}</b>
            <span>{String(item.proposed.competition)} · {String(item.proposed.kickoff_utc)}</span>
            <span className="small dim">Proposed from {item.source_id}</span>
          </div>
        ))}
      </div>
    </section>
  );
}
