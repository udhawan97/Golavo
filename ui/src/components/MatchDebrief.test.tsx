// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { SCHEMA_VERSION, type MatchRow } from "../lib/contract";
import { DATA_GENERATION_CHANGED_EVENT } from "../lib/data-refresh-context";
import { getJson } from "../lib/api";
import { MatchDebrief } from "./MatchDebrief";
import { debriefFixture } from "../../tests/fixtures/debrief";
import sample from "../../../packs/wyscout-liverpool-2018/liverpool-2018.json";

vi.mock("../lib/api", async (importOriginal) => ({
  ...await importOriginal<typeof import("../lib/api")>(),
  HAS_BACKEND: true, getJson: vi.fn(),
}));

const source = "openfootball-england";
const match: MatchRow = {
  match_id: "m_recorded", home_team: "West", away_team: "East", home_score: 0,
  away_score: 3, kickoff_utc: "2024-09-15T13:00:00Z", kickoff_precision: "exact",
  is_complete: true, source_kind: "club", competition: "English Premier League",
  source_id: "openfootball-football-json", provenance: { identity: source, result: source },
  country: "England", neutral: false, city: null, forecasts: [],
};
const response = {
  schema_version: SCHEMA_VERSION, match_id: match.match_id, source, index_sha256: "a".repeat(64),
  full_time: [0, 3], half_time: [0, 0], season: "2024-25", date: "2024-09-15", competition: match.competition,
  teams: [
    {team: "West", prior_count: 4, change: {
      period: "second", action: "conceded", goals: 3, average: 1, tied: false,
      history: ["North", "South", "Central"].map((opponent,i) =>
        ({date: "2024-08-2" + i, opponent, goals: i})),
    }},
    {team: "East", prior_count: 2, change: null},
  ],
};

let root: Root;
let div: HTMLDivElement;
const get = vi.mocked(getJson);
beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  div = document.createElement("div");
  root = createRoot(div);
  get.mockReset();
});
afterEach(() => {
  act(() => root.unmount());
  vi.unstubAllGlobals();
});

async function render(row = match) {
  await act(async () => root.render(<MatchDebrief match={row} />));
}
async function click(name: string) {
  const button = [...div.querySelectorAll("button")].find(node => node.textContent === name);
  await act(async () => button!.click());
}

async function selectPlayer(name: string) {
  const select = div.querySelector("select")!;
  select.value = name;
  await act(async () => { select.dispatchEvent(new Event("change", {bubbles:true})); });
}

async function debrief(id: string, patch = {}) {
  const { row, data } = debriefFixture(id);
  get.mockResolvedValueOnce({...data, ...patch});
  await render(row);
  await click("Generate debrief");
}

const final = sample.matches[5].match_id;
const shared = "m_78edfba64a143e12";
const united = "m_ac2bcc2d5032549d";
const brighton = "Brighton & Hove Albion";

it("keeps the six-match comparison separate from the unavailable scoring baseline", async () => {
  await debrief(final);
  expect(div.textContent).toContain("24 of 73");
  expect(div.textContent).toContain("12.6");
  expect(div.textContent).toContain("6 of 20");
  await click("First half");
  expect(div.textContent).toContain("4.5 central entries per 100 completed passes, compared with 1.8");
  await click("Full match");
  expect(div.textContent).toContain("CC BY 4.0");
  expect(div.querySelectorAll("a")).toHaveLength(5);
  await selectPlayer("J. Henderson");
  expect(div.textContent).toContain("3 of 21");
  expect(div.textContent).not.toContain("12.6");
  await click("First half");
  expect(div.textContent).toContain("2 of 10");
  await click("Second half");
  expect(div.textContent).toContain("1 of 11");
  await click(brighton);
  expect(div.querySelector("select")!.value).toBe("");
  expect(div.textContent).toContain("4 of 20");
  expect(div.textContent).toContain("Brighton & Hove Albion averaged 4.4");
  expect(div.textContent).not.toContain("J. Henderson");
  expect(div.querySelector("a")?.textContent).toBe("Crystal Palace");
  await selectPlayer("P. Groß");
  expect(div.textContent).toContain("Came on at 57");
  await click("Liverpool");
  expect(div.textContent).toContain("24 of 73");
  expect(get).toHaveBeenCalledTimes(1);
});

it("reaches all sixteen fixtures through the two final matches and their team histories", async () => {
  const ids = new Set([final, united]);
  for (const id of ids) {
    await debrief(id);
    const { research, opponent_research } = debriefFixture(id).data;
    for (const side of [research, opponent_research].filter(Boolean)) {
      await click(side.team);
      expect(div.textContent).toContain(side.team + " · 2017/18 research");
      expect(div.querySelectorAll("a")).toHaveLength(side.previous.length);
      div.querySelectorAll("a").forEach(a => ids.add(a.hash.slice("#/match/".length)));
    }
  }
  expect(ids.size).toBe(16);
});

it("opens the only available away side and hides its roster on the other team", async () => {
  await debrief("m_fbc02a8de764b776");
  expect(div.textContent).toContain("10 of 43");
  await click("Bournemouth");
  expect(div.querySelector("select")).toBeNull();
  expect(div.textContent).toContain("covers Manchester United only");
});

it("keeps the other team's evidence if the primary roster is invalid", async () => {
  const { research } = debriefFixture(shared).data;
  await debrief(shared, {research: {...research, periods: []}});
  expect(div.textContent).toContain("12 of 62");
  await click(brighton);
  expect(div.querySelector("table")).not.toBeNull();
  expect(div.querySelector("select")).toBeNull();
});

it.each([{team: brighton}, {team: "Manchester City"}, {wyscout_id: 123}, {half_time: [1, 0]},
         {era: "2018/19"}, {away: "United"}, {full_time: [2, 0]}, {periods: []}])(
  "keeps Brighton when the opponent evidence is invalid (%#)", async patch => {
    const { opponent_research } = debriefFixture(shared).data;
    await debrief(shared, {opponent_research: {...opponent_research, ...patch}});
    expect(div.textContent).toContain("5 of 27");
    await click("Manchester United");
    expect(div.querySelector("table")).not.toBeNull();
    expect(div.querySelector("select")).toBeNull();
  },
);

it.each(["2018-04-31", "2018-04-17", "2018-05-04"])(
  "rejects impossible, duplicated and non-prior comparison dates (%s)", async date => {
    const { research } = debriefFixture(shared).data;
    research.previous[2].date = date;
    await debrief(shared, {research, opponent_research: undefined});
    expect(div.querySelector("table")).not.toBeNull();
    expect(div.querySelector("select")).toBeNull();
  },
);

it("opens on Liverpool away, distinguishing absent players from zero actions", async () => {
  await debrief(sample.matches[4].match_id);
  expect(div.textContent).toContain("10 of 73");
  await selectPlayer("J. Henderson");
  expect(div.textContent).toContain("Came on at 59");
  await click("First half");
  expect(div.textContent).toContain("did not play");
  expect(div.querySelector("figure")).toBeNull();
  await debrief(sample.matches[0].match_id);
  expect(div.textContent).toContain("7 of 49");
  expect(div.textContent).not.toContain("averaged");
});

it("rejects a swap of two players’ counts even when the team totals still agree", async () => {
  const periods = structuredClone(sample.matches[5].periods);
  const [a, b] = periods[1].players;
  [a.stats, b.stats] = [b.stats, a.stats];
  await debrief(final, {research: {...debriefFixture(final).data.research, periods}, opponent_research: undefined});
  expect(div.querySelector("table")).not.toBeNull();
  expect(div.querySelector("select")).toBeNull();
});

it.each([{source_id:"other"}, {home:"Other"}, {match_id:"m_other"}, {date:"2018-05-12"},
  {previous:[{match_id:{toString:null}}]}, {previous:[{match_id:"m_8500cff75431bdc7",
    opponent:"Everton",date:{toString:null}}]},
  {periods:sample.matches[0].periods}, {comparison:[24,13,11]}, {periods:[{},null,{}]},
  {periods:sample.matches[5].periods.map(p => ({...p, players: p.players.slice(1)}))}])(
  "discards bad research without losing the result (%#)", async patch => {
    await debrief(final, {research: {...debriefFixture(final).data.research, ...patch}, opponent_research: undefined});
    expect(div.querySelector("table")).not.toBeNull();
    expect(div.querySelector("select")).toBeNull();
  },
);

it("only requests a completed result on demand and switches teams without refetching", async () => {
  get.mockResolvedValue(response);
  const today = new Date().toISOString().slice(0, 10);
  for (const patch of [{is_complete: false}, {kickoff_utc: "2099-09-15T13:00:00Z"},
                       {provenance: {identity: "other", result: source}},
                       {kickoff_utc: today + "T00:00:00Z", kickoff_precision: "day" as const},
                       {provenance: {}}, {competition: "Friendly"}]) {
    await render({...match, ...patch});
    expect(div.querySelector("button")).toBeNull();
  }
  await render();
  expect(get).not.toHaveBeenCalled();
  await click("Generate debrief");
  expect(get).toHaveBeenCalledWith("/api/v1/matches/m_recorded/debrief");
  expect(div.textContent).toContain("West conceded 3 after half-time");
  expect(div.textContent).toContain("1 earlier match lacked");
  await click("East");
  expect(div.textContent).toContain("at least three");
  expect(get).toHaveBeenCalledTimes(1);
  await act(async () => { window.dispatchEvent(new Event(DATA_GENERATION_CHANGED_EVENT)); });
  expect(div.textContent).toContain("Generate debrief");
  expect(div.textContent).not.toContain("at least three");
});

it.each([{source:"other"}, {full_time:[0,2]}, {half_time:[0,4]}, {match_id:"other"},
         {date:"2024-09-14"}, {competition:"Serie A"},
         {teams:[{...response.teams[0], change:{...response.teams[0].change,
           history:[...response.teams[0].change!.history].reverse(),
         }}, response.teams[1]]},
         {half_time:null, teams:[
           {...response.teams[0], change:{...response.teams[0].change, goals:null}}, response.teams[1],
         ]},
         {teams:[{...response.teams[0], change:{...response.teams[0].change,
           history:response.teams[0].change!.history.map(h => ({...h, opponent:"West"})),
         }}, response.teams[1]]},
         {index_sha256:""}, {teams:[response.teams[1], response.teams[0]]}])(
  "rejects mismatched data and allows retry for %o", async patch => {
    get.mockResolvedValueOnce({...response, ...patch}).mockResolvedValueOnce(response);
    await render();
    await click("Generate debrief");
    expect(div.textContent).toContain("Couldn’t verify");
    await click("Retry debrief");
    expect(div.textContent).toContain("West conceded 3");
  },
);

it("drops a delayed answer after navigating to another fixture", async () => {
  let resolve!: (data: unknown) => void;
  get.mockReturnValueOnce(new Promise(r => { resolve = r; }));
  await render();
  await click("Generate debrief");
  await render({...match, match_id: "m_other"});
  await act(async () => { resolve(response); });
  expect(div.textContent).toContain("Generate debrief");
  expect(div.textContent).not.toContain("West conceded");
});
