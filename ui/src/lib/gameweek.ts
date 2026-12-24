import type { MatchAnalysis, MatchAnalysisResponse, Probs, SeasonOutlook, SeasonRemainingFixture } from "./contract";
import { pct } from "./format";

export type Voice = "elo_ordlogit" | "dixon_coles";

export function futureRounds(outlook: SeasonOutlook, now: number) {
  const rounds = new Map<number, SeasonRemainingFixture[]>();
  const certificate = outlook.fixture_certificate;
  const clubs = new Set(outlook.current_table.map(row => row.team));
  if (outlook.competition_id !== "england-premier-league" || outlook.season !== "2026-27" || outlook.scenario ||
      !certificate.complete_fixture_list || certificate.future_completed_results ||
      !/^[a-f0-9]{64}$/.test(outlook.provenance.index_sha256) ||
      clubs.size !== 20 || outlook.current_table.length !== clubs.size) return null;
  const ids = new Set<string>();
  const pairs = new Set<string>();
  for (const fixture of outlook.remaining_fixtures) {
    const { gameweek, match_id, kickoff_utc, home_team, away_team } = fixture;
    if (Date.parse(kickoff_utc) <= now) continue;
    if (!Number.isFinite(Date.parse(kickoff_utc)) || !match_id || ids.has(match_id) ||
        home_team === away_team || !clubs.has(home_team) || !clubs.has(away_team)) return null;
    const pair = JSON.stringify([home_team, away_team]);
    if (pairs.has(pair)) return null;
    pairs.add(pair);
    ids.add(match_id);
    if (gameweek == null) continue;
    if (!Number.isInteger(gameweek) || gameweek < 1 || gameweek > 38) return null;
    const week = rounds.get(gameweek) ?? [];
    if (week.length >= 10 || week.some(row => row.home_team === home_team || row.away_team === home_team ||
      row.home_team === away_team || row.away_team === away_team)) return null;
    week.push(fixture);
    rounds.set(gameweek, week);
  }
  // The server orders by kickoff. A postponed game can bring back an earlier round.
  return { rounds, unassigned: ids.size - [...rounds.values()].reduce((n, week) => n + week.length, 0) };
}

export function checkedPreview(response: MatchAnalysisResponse, fixture: SeasonRemainingFixture, index: string) {
  const a = response.analysis;
  if (!response.available || !a) return null;
  if (response.provenance?.index_sha256 !== index || a.analysis_kind !== "preview" ||
      a.match.is_complete !== false || a.match.competition !== "English Premier League" ||
      a.match.match_id !== fixture.match_id || a.match.home_team !== fixture.home_team ||
      a.match.away_team !== fixture.away_team ||
      Date.parse(a.match.kickoff_utc) !== Date.parse(fixture.kickoff_utc) ||
      !(Date.parse(a.information_cutoff_utc) < Date.parse(fixture.kickoff_utc))) {
    throw new Error("This preview belongs to a different fixture or data snapshot.");
  }
  return a;
}

export function voiceProbs(a: MatchAnalysis, voice: Voice): Probs | null {
  if (a.abstained !== false) return null;
  const models = a.models.filter(m => m.role === "voice" && m.family === voice);
  if (models.length !== 1 || models[0].abstained !== false) return null;
  const p = models[0].probs;
  // Each outcome is rounded separately to six decimal places by the engine.
  return p && [p.home, p.draw, p.away].every(v => Number.isFinite(v) && v >= 0 && v <= 1)
    && Math.abs(p.home + p.draw + p.away - 1) <= 0.0000011 ? p : null;
}

export function clearLeader(p: Probs) {
  const [first, second] = [...(["home", "draw", "away"] as const)].sort((a, b) => p[b] - p[a]);
  return pct(p[first]) === pct(p[second]) ? null : first;
}
