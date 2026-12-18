import { afterEach, describe, expect, it, vi } from "vitest";
import { newJobId, nextProgressState } from "./aiProgress";
import type { AiProgress, ProgressState } from "./aiProgress";

const running: AiProgress = {
  state: "running", stage: "writing", detail: "Reading: X — Wikipedia",
  counts: { fetched: 2, planned: 5 }, elapsed_s: 3,
};

describe("newJobId", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("keeps the native UUID and default analysis lane", () => {
    const id = "cdc74e12-8980-4e16-9939-af1957d8c574";
    vi.stubGlobal("crypto", { randomUUID: () => id });
    expect(newJobId()).toBe(`cl-${id}`);
  });

  it.each(["cl", "rt", "dl"] as const)("uses fresh secure bytes in the %s lane", (lane) => {
    let counter = 0;
    vi.stubGlobal("crypto", {
      getRandomValues: (bytes: Uint8Array) => bytes.fill(++counter),
    });
    expect(newJobId(lane)).toBe(`${lane}-${"01".repeat(16)}`);
    expect(newJobId(lane)).toBe(`${lane}-${"02".repeat(16)}`);
  });

  it("can recover from a blocked UUID call using secure bytes", () => {
    vi.stubGlobal("crypto", {
      randomUUID: () => { throw new Error("blocked"); },
      getRandomValues: (bytes: Uint8Array) => bytes.fill(255),
    });
    expect(newJobId()).toBe(`cl-${"ff".repeat(16)}`);
  });

  it("stops without a secure source and hides platform errors", () => {
    vi.stubGlobal("crypto", undefined);
    expect(() => newJobId()).toThrow("secure job ID");
    const blocked = () => { throw new Error("internal platform error"); };
    vi.stubGlobal("crypto", { randomUUID: blocked, getRandomValues: blocked });
    expect(() => newJobId()).toThrow("secure job ID");
  });
});

describe("nextProgressState", () => {
  it("adopts a live sample", () => {
    const s = nextProgressState({ kind: "waiting" }, { kind: "progress", progress: running });
    expect(s).toEqual({ kind: "live", progress: running });
  });

  it("latches to unsupported and never leaves it", () => {
    const s = nextProgressState({ kind: "waiting" }, { kind: "unsupported" });
    expect(s.kind).toBe("unsupported");
    // A later live sample cannot revive it.
    const s2 = nextProgressState(s, { kind: "progress", progress: running });
    expect(s2.kind).toBe("unsupported");
  });

  it("keeps the last live state on a transient error", () => {
    const prev: ProgressState = { kind: "live", progress: running };
    expect(nextProgressState(prev, { kind: "error" })).toBe(prev);
  });

  it("waits through an error before any live sample", () => {
    expect(nextProgressState({ kind: "waiting" }, { kind: "error" })).toEqual({ kind: "waiting" });
  });
});
