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
export type Debrief = {
  schema_version: typeof SCHEMA_VERSION;
  match_id: string;
  source: string;
  index_sha256: string;
  season: string | null;
  full_time: Score;
  half_time: Score | null;
  teams: [TeamView, TeamView];
};

const goals = (x: number) => Number.isSafeInteger(x) && x >= 0;
const score = (x: Score) => Array.isArray(x) && x.length === 2 && x.every(goals);

function validView(v: TeamView, side: number, data: Debrief, match: MatchRow): boolean {
  if (!v || v.team !== (side === 0 ? match.home_team : match.away_team) ||
      !goals(v.prior_count) || v.prior_count > 5) return false;
  const c = v.change;
  if (c === null) return v.prior_count < 3;
  if (!data.season || !c || !["first", "second", "full"].includes(c.period) ||
      !["scored", "conceded"].includes(c.action) || typeof c.tied !== "boolean" ||
      !Array.isArray(c.history) || c.history.length < 3 || c.history.length > v.prior_count ||
      !c.history.every(h => h && typeof h.opponent === "string" && h.opponent.trim() && h.opponent !== v.team &&
        /^\d{4}-\d{2}-\d{2}$/.test(h.date) && h.date < match.kickoff_utc.slice(0, 10) &&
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
  return data;
}
