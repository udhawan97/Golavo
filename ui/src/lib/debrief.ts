import { ContractError, getJson } from "./api";
import { SCHEMA_VERSION, type MatchRow } from "./contract";

type Score = [number, number];
type Comparison = {
  period: "first" | "second" | "full";
  action: "scored" | "conceded";
  goals: number;
  average: number;
  tied: boolean;
  history: { date: string; opponent: string; goals: number }[];
};

type TeamView = { team: string; prior_count: number; change: Comparison | null };
const counts = ["passes", "completed", "attempted", "entries", "left", "centre", "right",
  "shots", "goals", "level_entries", "level_centre"] as const;
type Stats = Record<typeof counts[number], number>;
type Player = { name: string; on: number; off: number | null; stats: Stats };
type Period = { team: Stats; players: Player[] };
const clubs = ["Liverpool", "Brighton & Hove Albion", "Manchester United"] as const;
export type DebriefResearch = {
  source_id: "pappalardo-wyscout-events";
  license: "CC-BY-4.0";
  team: typeof clubs[number];
  era: "2017/18";
  wyscout_id: number;
  match_id: string;
  date: string;
  home: string;
  away: string;
  full_time: Score;
  half_time: Score;
  periods: Period[];
  previous: { match_id: string; date: string; opponent: string; centre: number[]; completed: number[] }[];
  comparison: { average: number; per_100: number; prior_per_100: number }[] | null;
};

export type Debrief = {
  schema_version: typeof SCHEMA_VERSION;
  match_id: string;
  date: string;
  competition: string;
  source: string;
  index_sha256: string;
  season: string | null;
  full_time: Score;
  half_time: Score | null;
  teams: [TeamView, TeamView];
  research?: DebriefResearch;
  opponent_research?: DebriefResearch;
};

const goals = (x: number) => Number.isSafeInteger(x) && x >= 0;
const score = (x: Score) => Array.isArray(x) && x.length === 2 && x.every(goals);

function validDate(day: string) {
  return typeof day === "string" && /^\d{4}-\d{2}-\d{2}$/.test(day) &&
    Number.isFinite(Date.parse(day)) && new Date(day).toISOString().slice(0, 10) === day;
}

function validStats(s: Stats) {
  return s && counts.every(k => goals(s[k])) && s.completed <= s.passes &&
    s.entries <= s.completed && s.entries <= s.attempted && s.attempted <= s.passes &&
    s.left + s.centre + s.right === s.entries && s.goals <= s.shots &&
    s.level_entries <= s.entries && s.level_centre <= Math.min(s.level_entries, s.centre);
}

function validPeriod(p: Period) {
  return p && validStats(p.team) && Array.isArray(p.players) &&
    p.players.length >= 11 && p.players.length <= 14 &&
    p.players.every(v => v && typeof v.name === "string" && v.name.trim() && goals(v.on) &&
      v.on <= 120 && (v.off === null || (goals(v.off) && v.off > v.on && v.off <= 120)) &&
      validStats(v.stats)) &&
    new Set(p.players.map(v => v.name)).size === p.players.length &&
    counts.every(k => p.players.reduce((n, v) => n + v.stats[k], 0) === p.team[k]);
}

function validResearch(r: DebriefResearch, match: MatchRow, d: Debrief) {
  if (!r || r.source_id !== "pappalardo-wyscout-events" || r.license !== "CC-BY-4.0" ||
      r.era !== "2017/18" || !clubs.includes(r.team) || !goals(r.wyscout_id) || !r.wyscout_id ||
      (d.season !== null && d.season !== "2017-18") ||
      match.competition !== "English Premier League" || d.source !== "openfootball-football-json" ||
      r.match_id !== match.match_id || !/^m_[a-f0-9]{16}$/.test(r.match_id) || r.date !== d.date ||
      r.date < "2018-04-07" || r.date > "2018-05-13" ||
      r.home !== match.home_team || r.away !== match.away_team || ![r.home, r.away].includes(r.team) ||
      !score(r.full_time) || !score(r.half_time) ||
      r.full_time.some((n, i) => n !== d.full_time[i] || r.half_time[i] > n ||
        (d.half_time && r.half_time[i] !== d.half_time[i])) ||
      !Array.isArray(r.periods) || r.periods.length !== 3 || !r.periods.every(validPeriod)) return false;
  const [full, first, second] = r.periods;
  const side = r.home === r.team ? 0 : 1;
  if (full.team.goals !== d.full_time[side] || first.team.goals !== r.half_time[side] ||
      !counts.every(k => full.team[k] === first.team[k] + second.team[k])) return false;
  // Totals alone would still reconcile if two players' half-by-half records were swapped.
  if (full.players.filter(p => p.on === 0).length !== 11 ||
      first.players.length !== full.players.filter(p => p.on < 45).length ||
      second.players.length !== full.players.filter(p => p.off === null || p.off > 45).length ||
      !full.players.every(p => {
        const samePlayer = (v: Player) => v.name === p.name && v.on === p.on && v.off === p.off;
        const a = first.players.find(samePlayer);
        const b = second.players.find(samePlayer);
        return !!a === (p.on < 45) && !!b === (p.off === null || p.off > 45) &&
          counts.every(k => p.stats[k] === (a?.stats[k] ?? 0) + (b?.stats[k] ?? 0));
      })) return false;
  const prior = r.previous;
  if (!Array.isArray(prior) || prior.length > 5 || !prior.every((h, i) => h &&
      typeof h.match_id === "string" && validDate(h.date) &&
      /^m_[a-f0-9]{16}$/.test(h.match_id) && h.match_id !== r.match_id &&
      typeof h.opponent === "string" && h.opponent.trim() && h.opponent !== r.team &&
      h.date >= "2018-04-07" && h.date < r.date && (!i || prior[i-1].date < h.date) &&
      Array.isArray(h.centre) && h.centre.length === 3 && h.centre.every(goals) &&
      Array.isArray(h.completed) && h.completed.length === 3 &&
      h.completed.every((n, j) => goals(n) && n > 0 && h.centre[j] <= n) &&
      h.completed[0] === h.completed[1] + h.completed[2] && h.centre[0] === h.centre[1] + h.centre[2]) ||
      new Set(prior.map(h => h.match_id)).size !== prior.length) return false;
  const comparison = r.comparison;
  const rounded = (v: number, actual: number) => Number.isFinite(v) && Math.abs(v - actual) < 0.050001;
  return prior.length < 3 ? comparison === null : Array.isArray(comparison) && comparison.length === 3 &&
    comparison.every((v, i) => {
      const centre = prior.reduce((n, h) => n + h.centre[i], 0);
      const completed = prior.reduce((n, h) => n + h.completed[i], 0);
      const team = r.periods[i].team;
      return v && rounded(v.average, centre / prior.length) &&
        rounded(v.per_100, 100 * team.centre / team.completed) &&
        rounded(v.prior_per_100, 100 * centre / completed);
    });
}

function validView(v: TeamView, side: number, data: Debrief, match: MatchRow): boolean {
  if (!v || v.team !== (side === 0 ? match.home_team : match.away_team) ||
      !goals(v.prior_count) || v.prior_count > 5) return false;
  const c = v.change;
  if (c === null) return v.prior_count < 3;
  if (!data.season || !c || !["first", "second", "full"].includes(c.period) ||
      !["scored", "conceded"].includes(c.action) || typeof c.tied !== "boolean" ||
      !Array.isArray(c.history) || c.history.length < 3 || c.history.length > v.prior_count ||
      !c.history.every((h, i) => h && typeof h.opponent === "string" && h.opponent.trim() && h.opponent !== v.team &&
        validDate(h.date) && h.date < data.date && (!i || c.history[i-1].date < h.date) &&
        goals(h.goals))) return false;
  const i = c.action === "scored" ? side : 1 - side;
  const first = data.half_time?.[i];
  const expected = c.period === "full" ? data.full_time[i] :
    first === undefined ? null : c.period === "first" ? first : data.full_time[i] - first;
  const average = c.history.reduce((a, h) => a + h.goals, 0) / c.history.length;
  return expected !== null && c.goals === expected && Number.isFinite(c.average) && Math.abs(average - c.average) < 0.005;
}

export async function fetchDebrief(match: MatchRow): Promise<Debrief> {
  const data = await getJson(`/api/v1/matches/${encodeURIComponent(match.match_id)}/debrief`) as Debrief;
  if (data?.schema_version !== SCHEMA_VERSION || data.match_id !== match.match_id ||
      data.competition !== match.competition || !validDate(data.date) || data.date !== match.kickoff_utc.slice(0, 10) ||
      !data.source || data.source !== match.provenance?.result ||
      !/^[a-f0-9]{64}$/.test(data.index_sha256) ||
      (data.season !== null && !/^\d{4}-\d{2}$/.test(data.season)) ||
      !score(data.full_time) || data.full_time[0] !== match.home_score ||
      data.full_time[1] !== match.away_score ||
      (data.half_time !== null && (!score(data.half_time) ||
        data.half_time.some((n, i) => n > data.full_time[i]))) ||
      !Array.isArray(data.teams) || data.teams.length !== 2 ||
      !data.teams.every((v, i) => validView(v, i, data, match))) {
    throw new ContractError("The debrief does not match this result.");
  }
  // Keep each verified side even if the other team's optional evidence is incomplete.
  const { research, opponent_research: other } = data;
  const primary = research && validResearch(research, match, data) ? research : undefined;
  const opponent = other && research?.team === match.home_team && other.team === match.away_team &&
    validResearch(other, match, data) && (!primary || (other.wyscout_id === primary.wyscout_id &&
      other.half_time.every((n, i) => n === primary.half_time[i]))) ? other : undefined;
  return { ...data, research: primary ?? opponent, opponent_research: primary && opponent };
}
