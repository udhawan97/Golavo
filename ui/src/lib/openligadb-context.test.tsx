// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { PremierCommunityResults } from "../components/PremierCommunityResults";
import { configureOpenLigaDB, fetchOpenLigaDBStatus, startOpenLigaDBRefresh, type OpenLigaDBStatus } from "./openligadb";
import { OpenLigaDBContext, useOpenLigaDBController, canOfferPremierUpdates } from "./openligadb-context";

vi.mock("./activity", () => ({ beginActivity: vi.fn(), endActivity: vi.fn() }));
vi.mock("./openligadb", () => ({
  fetchOpenLigaDBStatus: vi.fn(), configureOpenLigaDB: vi.fn(), startOpenLigaDBRefresh: vi.fn(),
}));
const fresh = {
  enabled:false, overlay_supported:true, refresh_policy:"manual", health:"disabled", storage_bytes:0,
  selected_competitions:["bl1","bl2","bl3","dfb","ffb1"], license:{accepted_at_utc:null},
} as OpenLigaDBStatus;
const active = { ...fresh, enabled:true, refresh_policy:"while_open", health:"stale",
  selected_competitions:["pl"], license:{accepted_at_utc:"2026-12-23T00:00:00Z"} } as OpenLigaDBStatus;
let root: ReturnType<typeof createRoot>;
let host: HTMLDivElement;
let current: OpenLigaDBStatus;
function Harness() {
  const overlay = useOpenLigaDBController(true);
  return <OpenLigaDBContext.Provider value={overlay}><PremierCommunityResults /></OpenLigaDBContext.Provider>;
}
const advance = async (ms: number) => { await act(async () => { await vi.advanceTimersByTimeAsync(ms); }); };
beforeEach(async () => {
  vi.useFakeTimers();
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT",true);
  vi.spyOn(document,"visibilityState","get").mockReturnValue("visible");
  current = fresh;
  vi.mocked(fetchOpenLigaDBStatus).mockImplementation(async () => current);
  vi.mocked(configureOpenLigaDB).mockImplementation(async () => { current = active; return current; });
  vi.mocked(startOpenLigaDBRefresh).mockResolvedValue({state:"done"} as never);
  host = document.createElement("div");
  root = createRoot(host);
  await act(async () => root.render(<Harness />));
});
afterEach(() => {
  act(() => root.unmount());
  vi.restoreAllMocks();
  vi.resetAllMocks();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});
async function optIn() {
  const button = host.querySelector("button")!;
  expect(button.disabled).toBe(true);
  await act(async () => host.querySelector("input")!.click());
  expect(button.disabled).toBe(false);
  await act(async () => button.click());
}

it("requires consent, selects only PL, respects visibility, then stops on opt-out",async () => {
  await advance(9000);
  expect(configureOpenLigaDB).not.toHaveBeenCalled();
  expect(startOpenLigaDBRefresh).not.toHaveBeenCalled();
  await optIn();
  expect(configureOpenLigaDB).toHaveBeenCalledExactlyOnceWith({
    enabled:true,accept_odbl:true,selected_competitions:["pl"],refresh_policy:"while_open",only_if_unconfigured:true,
  });
  expect(host.textContent).toContain("Automatic checks");
  await advance(8000);
  expect(startOpenLigaDBRefresh).toHaveBeenCalledExactlyOnceWith("launch");
  vi.spyOn(document,"visibilityState","get").mockReturnValue("hidden");
  await advance(3600000);
  expect(startOpenLigaDBRefresh).toHaveBeenCalledTimes(1);
  current = {...active,enabled:false,health:"disabled"};
  await advance(30001);
  vi.spyOn(document,"visibilityState","get").mockReturnValue("visible");
  await advance(3600000);
  expect(startOpenLigaDBRefresh).toHaveBeenCalledTimes(1);
  expect(host.querySelector("input")).toBeNull();
});

it("catches up once when a hidden launch becomes visible", async () => {
  vi.spyOn(document,"visibilityState","get").mockReturnValue("hidden");
  await optIn();
  await advance(9000);
  expect(startOpenLigaDBRefresh).not.toHaveBeenCalled();
  vi.spyOn(document,"visibilityState","get").mockReturnValue("visible");
  await act(async () => { document.dispatchEvent(new Event("visibilitychange")); });
  await act(async () => { document.dispatchEvent(new Event("visibilitychange")); });
  expect(startOpenLigaDBRefresh).toHaveBeenCalledExactlyOnceWith("launch");
});

it("preserves saved choices and detects a second window changing the selection",async () => {
  for (const s of [{storage_bytes:1}, {overlay_supported:false}, {license:active.license}, {last_error:{}},
    {job:{}}, {selected_competitions:["bl1"]}, {refresh_policy:"while_open"}]) {
    expect(canOfferPremierUpdates({...fresh,...s} as OpenLigaDBStatus)).toBe(false);
  }
  current = {...fresh, selected_competitions:["bl1"]};
  await optIn();
  expect(configureOpenLigaDB).not.toHaveBeenCalled();
  expect(host.textContent).toContain("preferences changed");
  expect(host.querySelector("input")).toBeNull();
});

it("does not replay a failed save or start checking without a confirmed enabled state",async () => {
  vi.mocked(configureOpenLigaDB).mockRejectedValueOnce(new Error("No acknowledgement"));
  await optIn();
  await advance(30001);
  expect(host.textContent).toContain("No acknowledgement");
  expect(host.querySelector("button")!.disabled).toBe(true);
  expect(configureOpenLigaDB).toHaveBeenCalledTimes(1);
  expect(startOpenLigaDBRefresh).not.toHaveBeenCalled();
});
