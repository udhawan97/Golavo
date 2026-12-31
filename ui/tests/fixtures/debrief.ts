import liverpool from "../../../packs/wyscout-liverpool-2018/liverpool-2018.json" with { type: "json" };
import clubs from "../../../packs/wyscout-clubs-2018/clubs-2018.json" with { type: "json" };
import { SCHEMA_VERSION, type MatchRow } from "../../src/lib/contract";

const games = [...liverpool.matches.map(g => ({...g, team: "Liverpool"})), ...clubs.matches];

function evidence(game: typeof games[number]) {
  const previous = games.filter(g => g.team === game.team && g.date < game.date).map(g => ({
    match_id: g.match_id, date: g.date, opponent: g.home === game.team ? g.away : g.home,
    centre: g.periods.map(p => p.team.centre),
    completed: g.periods.map(p => p.team.completed),
  }));
  const comparison = previous.length < 3 ? null : game.periods.map(({team}, i) => {
    const centre = previous.reduce((sum, h) => sum + h.centre[i], 0);
    const completed = previous.reduce((sum, h) => sum + h.completed[i], 0);
    return {average: centre/previous.length, per_100: 100*team.centre/team.completed, prior_per_100: 100*centre/completed};
  });
  const { source_id, era, license } = game.team === "Liverpool" ? liverpool : clubs;
  return { ...game, source_id, era, license, previous, comparison };
}

export function debriefFixture(match_id: string) {
  const [research, opponent_research] = games.filter(g => g.match_id === match_id).map(evidence);
  const { date, home, away, full_time, half_time } = research;
  const source = "openfootball-football-json";
  const competition = "English Premier League";
  const row: MatchRow = {
    match_id, home_team: home, away_team: away, home_score: full_time[0], away_score: full_time[1],
    kickoff_utc: date + "T00:00:00Z", kickoff_precision: "day", is_complete: true, source_kind: "club",
    competition, source_id: source, provenance: {identity: source, result: source},
    country: "England", neutral: false, city: null, forecasts: [],
  };
  const data = {
    schema_version: SCHEMA_VERSION, match_id, date, competition, full_time, half_time, season: null,
    source, index_sha256: "a".repeat(64), research, opponent_research,
    teams: [home, away].map(team => ({team, prior_count: 0, change: null})),
  };
  return { row, data };
}
