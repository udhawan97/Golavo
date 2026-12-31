// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { SCHEMA_VERSION, type MatchRow } from "../lib/contract";
import { DATA_GENERATION_CHANGED_EVENT } from "../lib/data-refresh-context";
import { getJson } from "../lib/api";
import { MatchDebrief } from "./MatchDebrief";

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
  full_time: [0, 3], half_time: [0, 0], season: "2024-25",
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
