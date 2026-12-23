// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { fetchMatchAnalysis } from "../lib/api";
import type { MatchAnalysisResponse, SeasonOutlook, SeasonRemainingFixture } from "../lib/contract";
import { checkedPreview, clearLeader, futureRounds, voiceProbs } from "../lib/gameweek";
import { GameweekBoard } from "./GameweekBoard";

vi.mock("../lib/api", () => ({ fetchMatchAnalysis: vi.fn() }));
const fetchPreview = vi.mocked(fetchMatchAnalysis);
const index = "a".repeat(64);
const now = Date.parse("2026-12-23T12:00:00Z");
const clubs = Array.from({length: 20}, (_, i) => "Club " + i);
function fixture(id: number, week: number, seconds: number) {
  return { match_id: "m" + id, home_team: clubs[id], away_team: clubs[id + 1],
    gameweek: week, kickoff_utc: new Date(now + seconds * 1000).toISOString() } as SeasonRemainingFixture;
}
const first = fixture(0, 17, 5), later = fixture(2, 17, 10), postponed = fixture(4, 12, 15);
function season(...fixtures: SeasonRemainingFixture[]) {
  return { competition_id: "england-premier-league", season: "2026-27", provenance: {index_sha256: index},
    current_table: clubs.map((team,i) => ({team, position:i+1, played:6, points:15})),
    fixture_certificate: {complete_fixture_list:true,past_result_gaps:100},
    remaining_fixtures: fixtures } as unknown as SeasonOutlook;
}
function preview(f: SeasonRemainingFixture): MatchAnalysisResponse {
  return { available: true, provenance: {index_sha256: index}, analysis: {
    analysis_kind: "preview", information_cutoff_utc:new Date(now).toISOString(), abstained:false,
    match: {...f, is_complete:false, competition:"English Premier League"},
    models: [
      { role:"voice", family:"elo_ordlogit", abstained:false, probs:{home:.246001,draw:.294,away:.46} },
      { role:"voice", family:"dixon_coles", abstained:false, probs:{home:.48,draw:.219999,away:.30} },
    ],
    team_form:{[f.home_team]:[{result:"W"}]},
  } } as unknown as MatchAnalysisResponse;
}
let host: HTMLDivElement;
let root: ReturnType<typeof createRoot>;
async function click(label: string) {
  await act(async () => { [...host.querySelectorAll("button")].find(b => b.textContent === label)!.click(); });
}
async function render(data: SeasonOutlook) {
  await act(async () => root.render(<GameweekBoard key={data.provenance.index_sha256} outlook={data} />));
}
beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  vi.useFakeTimers();
  vi.setSystemTime(now);
  host = document.createElement("div");
  root = createRoot(host);
  fetchPreview.mockReset();
});
afterEach(() => {
  act(() => root.unmount());
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

it("fits the selected round on demand, reverses visitor chances and switches voices without refitting", async () => {
  fetchPreview.mockResolvedValueOnce(preview(first));
  await render(season(first, postponed, {...fixture(6,18,30),gameweek:undefined}));
  expect(fetchPreview).not.toHaveBeenCalled();
  expect(host.querySelector("select")!.value).toBe("17");
  expect(host.textContent).toContain("100 missing");
  expect(host.textContent).toContain("without a verified round");
  await click("Show probabilities");
  expect(host.textContent).toContain("Home 24.6%Draw 29.4%Away 46.0%");
  expect(host.textContent).toContain("Different favourites");
  await click("League table");
  const rows = host.querySelectorAll("tbody tr");
  expect(rows).toHaveLength(20);
  expect(rows[0].textContent).toContain("Win 24.6%Draw 29.4%Loss 46.0%W");
  expect(rows[1].textContent).toContain("Win 46.0%Draw 29.4%Loss 24.6%");
  expect(rows[2].textContent).toContain("No upcoming fixture");
  await click("Dixon–Coles");
  expect(rows[1].textContent).toContain("Win 30.0%Draw 22.0%Loss 48.0%");
  expect(fetchPreview.mock.calls).toEqual([["m0"]]);
});

it("keeps abstentions distinct and retries only failures on request", async () => {
  const short = preview(first);
  short.analysis!.abstained = true;
  fetchPreview.mockResolvedValueOnce(short).mockRejectedValueOnce(new Error("offline")).mockResolvedValueOnce(preview(later));
  await render(season(first,later));
  await click("Show probabilities");
  expect(host.textContent).toContain("Insufficient history");
  expect(host.textContent).toContain("Check failed");
  await click("Retry failed checks");
  expect(host.textContent).toContain("1 of 2 previews");
  expect(fetchPreview.mock.calls).toEqual([["m0"],["m2"],["m2"]]);
});

it("discards a late response, stops the superseded queue and expires at kickoff", async () => {
  let finish!: (result: MatchAnalysisResponse) => void;
  fetchPreview.mockReturnValueOnce(new Promise(resolve => { finish = resolve; })).mockResolvedValueOnce(preview(postponed));
  await render(season(first, later, postponed));
  await click("Show probabilities");
  const select = host.querySelector("select")!;
  await act(async () => { select.value = "12"; select.dispatchEvent(new Event("change",{bubbles:true})); });
  await act(async () => finish(preview(first)));
  expect(fetchPreview.mock.calls).toEqual([["m0"],["m4"]]);
  expect(host.textContent).not.toContain("Club 0");
  expect(host.textContent).toContain("Club 4");
  for (const ms of [5001, 5000, 5000]) await act(async () => { vi.advanceTimersByTime(ms); });
  expect(host.textContent).toContain("No upcoming fixtures");
  expect(host.textContent).not.toContain("Club 4");
});

it("does not open another round automatically or show a pending preview after kickoff", async () => {
  let finish!: (result: MatchAnalysisResponse) => void;
  fetchPreview.mockReturnValueOnce(new Promise(resolve => { finish = resolve; }));
  await render(season(first,postponed));
  await click("Show probabilities");
  await act(async () => { vi.advanceTimersByTime(5001); });
  await act(async () => finish(preview(first)));
  expect(host.textContent).toContain("No upcoming fixtures");
  expect(fetchPreview).toHaveBeenCalledTimes(1);
});

it("rearms a capped timeout when the next kickoff is more than 25 days away", async () => {
  const distant = fixture(0, 17, 26 * 86400);
  fetchPreview.mockResolvedValueOnce(preview(distant));
  await render(season(distant));
  await click("Show probabilities");
  await act(async () => { vi.advanceTimersByTime(2_147_483_647); });
  expect(host.textContent).toContain("1 of 1 previews");
  await act(async () => { vi.advanceTimersByTime(26 * 86400000 - 2_147_483_647 + 1); });
  expect(host.textContent).toContain("No upcoming fixtures");
});

it("rejects inconsistent schedules, wrong previews, rounded ties and invalid probabilities", () => {
  for (const f of [{...later,match_id:first.match_id},{...later,home_team:first.away_team},
    {...first,match_id:"m3",gameweek:19},{...later,gameweek:39},{...later,home_team:"Unknown"}]) {
    expect(futureRounds(season(first,f),now)).toBeNull();
  }
  expect(futureRounds({...season(first),season:"2027-28"},now)).toBeNull();
  const response = preview(first);
  const a = response.analysis!;
  expect(() => checkedPreview(response,first,"b".repeat(64))).toThrow();
  expect(() => checkedPreview(response,later,index)).toThrow();
  a.analysis_kind = "replay";
  expect(() => checkedPreview(response,first,index)).toThrow();
  const voice = a.models[0];
  voice.probs = {home:.4,draw:.39999,away:.20001};
  expect(clearLeader(voice.probs)).toBeNull();
  voice.role = "baseline";
  expect(voiceProbs(a,"elo_ordlogit")).toBeNull();
  voice.role = "voice";
  for (const home of [NaN, -1, 1.5, .40001]) {
    voice.probs.home = home;
    expect(voiceProbs(a,"elo_ordlogit")).toBeNull();
  }
});
