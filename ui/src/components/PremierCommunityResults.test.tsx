// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { expect, it, vi } from "vitest";
import { OpenLigaDBContext, type OpenLigaDBController } from "../lib/openligadb-context";
import { fetchOpenLigaDBMatches } from "../lib/openligadb";
import { PremierCommunityResults } from "./PremierCommunityResults";

vi.mock("../lib/openligadb", () => ({ fetchOpenLigaDBMatches: vi.fn() }));

it("keeps verified history separate, loads on explicit league selection and hides on withdrawal", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  const div = document.createElement("div");
  const root = createRoot(div);
  async function render(selected: string[]) {
    const controller = { status: {
      enabled: true, overlay_supported: true, selected_competitions: selected, health: "stale",
      active_generation: {generation_id:"one", season:"2026", created_at_utc:"2026-12-18T11:00:00Z"},
      capabilities:[{shortcut:"pl",state:"available",season:"2026"}], license:{attribution:"OpenLigaDB"},
    } } as OpenLigaDBController;
    await act(async () => root.render(<OpenLigaDBContext.Provider value={controller}>
      <PremierCommunityResults />
    </OpenLigaDBContext.Provider>));
  }
  const row = {shortcut:"pl", season:"2026", is_finished:true, final_home_goals:1, final_away_goals:0,
    kickoff_utc:"2026-12-17T13:00:00Z", group_name:"Round", source_match_id:42, home_team_name:"Example"};
  vi.mocked(fetchOpenLigaDBMatches).mockResolvedValue({matches:[row,
    {...row, final_home_goals:null}, {...row, is_finished:false}, {...row, shortcut:"bl1"}]} as never);
  try {
    await render(["bl1"]);
    expect(fetchOpenLigaDBMatches).not.toHaveBeenCalled();
    await render(["pl"]);
    expect(fetchOpenLigaDBMatches).toHaveBeenCalledWith(500,"pl");
    expect(div.textContent).toContain("1 score through");
    expect(div.textContent).toContain("Example 1–0");
    expect(div.textContent).toContain("out of date");
    await render([]);
    expect(div.textContent).not.toContain("Example");
  } finally {
    act(() => root.unmount());
    vi.unstubAllGlobals();
  }
});
