// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { MarketComparison } from "./MarketComparison";

vi.mock("../lib/api", () => ({
  API_BASE: "http://localhost", apiHeaders: () => ({ "x-golavo-token": "synthetic" }),
}));

const start = new Date(Date.now() + 3600_000).toISOString();
let div: HTMLDivElement;
let root: Root;
const request = vi.fn();
beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  vi.stubGlobal("fetch", request);
  div = document.createElement("div");
  root = createRoot(div);
});
afterEach(() => {
  act(() => root.unmount());
  vi.unstubAllGlobals();
  vi.useRealTimers();
  request.mockReset();
});

async function render(id = "fixture") {
  await act(async () => root.render(<MarketComparison key={id} matchId={id} kickoff={start}
    home="Alpha" away="Beta" />));
}

function response() {
  return { ok: true, json: async () => ({ quote: {
    match_id: "fixture", provider: "polymarket", kickoff_utc: start, prices: [.47, .25, .28],
    expires_at_utc: new Date(Date.now() + 5000).toISOString(), oldest_update_utc: new Date().toISOString(),
  } }) };
}
async function click(text: string) {
  const button = [...div.querySelectorAll("button")].find((node) => node.textContent?.includes(text));
  expect(button).toBeDefined();
  await act(async () => button!.click());
}

it("loads only on request and discards expired quotes", async () => {
  vi.useFakeTimers();
  await render();
  expect(request).not.toHaveBeenCalled();
  expect(div.textContent).toContain("not a Golavo forecast");
  request.mockResolvedValueOnce(response());
  await click("Polymarket");
  expect(request).toHaveBeenCalledTimes(1);
  expect(div.textContent).toContain("Alpha $0.47 · Draw $0.25 · Beta $0.28");
  act(() => vi.advanceTimersByTime(5000));
  expect(div.textContent).not.toContain("$0.47");
  expect(div.textContent).toContain("expired");
  request.mockResolvedValueOnce({ ok: true, json: async () => ({quote: null}) });
  await click("Kalshi");
  expect(div.textContent).toContain("no verified comparison");
  expect(request).toHaveBeenCalledTimes(2);
});

it.each(["clear", "navigate"])("ignores a delayed response after %s", async (action) => {
  let resolve!: (v: unknown) => void;
  request.mockReturnValueOnce(new Promise((done) => { resolve = done; }));
  await render();
  await click("Polymarket");
  if (action === "clear") await click("Clear");
  else await render("other");
  expect(request.mock.calls[0][1].signal.aborted).toBe(true);
  await act(async () => resolve(response()));
  expect(div.textContent).not.toContain("$0.47");
});
