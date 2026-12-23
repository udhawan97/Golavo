// @vitest-environment jsdom
import { act, createElement, createRef, forwardRef, useImperativeHandle } from "react";
import { createRoot } from "react-dom/client";
import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  claimFollowNotifications,
  fetchDataRefreshStatus,
  updateFollowNotification,
  fetchFollowSettings,
  fetchFollows,
  followMatch,
  markFollowEventsRead,
  reconcileFollows,
} from "./api";
import { localNotificationPermission, submitFollowNotification } from "./notifications";
import type { FollowedMatch } from "./contract";
import {
  fetchAllActiveFollows,
  type FollowController,
  useFollowController,
} from "./follow-context";

vi.mock("./api", () => ({
  fetchFollows: vi.fn(),
  fetchDataRefreshStatus: vi.fn(),
  claimFollowNotifications: vi.fn(),
  fetchFollowSettings: vi.fn(),
  followMatch: vi.fn(),
  markFollowEventsRead: vi.fn(),
  reconcileFollows: vi.fn(),
  removeFollowHistory: vi.fn(),
  unfollowMatch: vi.fn(),
  updateFollowNotification: vi.fn(),
  updateFollowSettings: vi.fn(),
  HAS_BACKEND: true,
}));

vi.mock("./notifications", () => ({
  localNotificationPermission: vi.fn(),
  requestLocalNotificationPermission: vi.fn(),
  submitFollowNotification: vi.fn(),
}));

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(fetchFollows).mockResolvedValue({
    schema_version: "0.1.0",
    items: [],
    total: 0,
    unread_event_count: 0,
    calendar_exportable_count: 0,
    calendar_omitted_count: 0,
  });
  vi.mocked(fetchFollowSettings).mockResolvedValue({
    schema_version: "0.1.0",
    notifications_opt_in: false,
    notifications_supported: false,
  });
  vi.mocked(localNotificationPermission).mockResolvedValue("unsupported");
  vi.mocked(reconcileFollows).mockResolvedValue({} as never);
  vi.mocked(claimFollowNotifications).mockResolvedValue({ events: [] } as never);
  vi.mocked(followMatch).mockResolvedValue({
    follow_id: "follow-1",
    canonical_match_id: "match-1",
    subscription_state: "active",
  } as never);
});

const ControllerHarness = forwardRef<FollowController, { backendReady: boolean }>(
  function ControllerHarness({ backendReady }, ref) {
    const controller = useFollowController(backendReady);
    useImperativeHandle(ref, () => controller, [controller]);
    return createElement("span", null, controller.error?.message ?? controller.listStatus);
  },
);

describe("fetchAllActiveFollows", () => {
  it("paginates the shared live set and preserves global counters", async () => {
    vi.mocked(fetchFollows)
      .mockResolvedValueOnce({
        schema_version: "0.1.0", total: 201, unread_event_count: 3,
        calendar_exportable_count: 199, calendar_omitted_count: 2,
        items: Array.from({ length: 200 }, (_, index) => ({
          canonical_match_id: `match-${index}`,
        })),
      } as never)
      .mockResolvedValueOnce({
        schema_version: "0.1.0", total: 201, unread_event_count: 3,
        calendar_exportable_count: 199, calendar_omitted_count: 2,
        items: [{ canonical_match_id: "match-200" }],
      } as never);

    const result = await fetchAllActiveFollows();

    expect(fetchFollows).toHaveBeenNthCalledWith(1, "active", 20, 200, 0);
    expect(fetchFollows).toHaveBeenNthCalledWith(2, "active", 20, 200, 200);
    expect(result.items).toHaveLength(201);
    expect(result.unread_event_count).toBe(3);
    expect(result.calendar_exportable_count).toBe(199);
  });

  it("reports mark-read failure and resolves without an unhandled rejection", async () => {
    (globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
    vi.mocked(markFollowEventsRead).mockRejectedValue(new Error("write failed"));
    const controller = createRef<FollowController>();
    const container = document.createElement("div");
    document.body.appendChild(container);
    const root = createRoot(container);
    await act(async () => root.render(
      createElement(ControllerHarness, { backendReady: false, ref: controller }),
    ));

    await act(async () => controller.current?.markRead(["event-1"]));

    expect(container.textContent).toBe("write failed");
    expect(controller.current?.markingRead).toBe(false);
    expect(controller.current?.markReadError?.message).toBe("write failed");
    act(() => root.unmount());
    container.remove();
  });

  it("fails follow state closed when a successful write cannot be read back", async () => {
    (globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
    const controller = createRef<FollowController>();
    const container = document.createElement("div");
    document.body.appendChild(container);
    const root = createRoot(container);
    await act(async () => root.render(
      createElement(ControllerHarness, { backendReady: true, ref: controller }),
    ));
    await act(async () => {
      await vi.waitFor(() => expect(controller.current?.listStatus).toBe("ready"));
    });
    vi.mocked(fetchFollows).mockRejectedValueOnce(new Error("read-back failed"));

    await act(async () => controller.current?.follow("match-1"));

    expect(followMatch).toHaveBeenCalledWith("match-1");
    expect(controller.current?.listStatus).toBe("error");
    expect(controller.current?.error?.message).toBe("read-back failed");
    act(() => root.unmount());
    container.remove();
  });

  it("serializes follow writes so overlapping buttons cannot race reloads", async () => {
    (globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
    const controller = createRef<FollowController>();
    const container = document.createElement("div");
    document.body.appendChild(container);
    const root = createRoot(container);
    await act(async () => root.render(
      createElement(ControllerHarness, { backendReady: true, ref: controller }),
    ));
    await act(async () => {
      await vi.waitFor(() => expect(controller.current?.listStatus).toBe("ready"));
    });
    let releaseWrite: ((value: FollowedMatch) => void) | undefined;
    vi.mocked(followMatch).mockReturnValueOnce(new Promise<FollowedMatch>((resolve) => { releaseWrite = resolve; }));

    let first: Promise<void> | undefined;
    act(() => {
      first = controller.current?.follow("match-1");
      void controller.current?.follow("match-2");
    });
    expect(followMatch).toHaveBeenCalledTimes(1);
    expect(followMatch).toHaveBeenCalledWith("match-1");
    await act(async () => {
      releaseWrite?.({
        follow_id: "follow-1",
        canonical_match_id: "match-1",
        subscription_state: "active",
      } as FollowedMatch);
      await first;
    });

    expect(controller.current?.listStatus).toBe("ready");
    act(() => root.unmount());
    container.remove();
  });
});


it.each(["granted", "bundle", "previous", "unavailable", "denied", "revoked", "stale", "unfollowed", "visible"])(
  "checks app-open reminder eligibility before notification (%s)", async (mode) => {
    vi.useFakeTimers();
    const root = createRoot(document.createElement("div"));
    const controller = createRef<FollowController>();
    const kickoff = new Date(Date.now() + 30 * 60_000).toISOString();
    const follow = {
      follow_id: "f1", subscription_state: "active", resolution_state: "resolved", data_state: "current",
      current: { competition: "English Premier League", kickoff_utc: kickoff, kickoff_precision: "exact" },
    };
    const active = { items: [follow], total: 1 };
    vi.mocked(fetchFollows).mockResolvedValue(active as never);
    vi.mocked(localNotificationPermission).mockResolvedValue("granted");
    vi.mocked(fetchFollowSettings).mockResolvedValue({
      schema_version: "0.1.0", notifications_opt_in: true, notifications_supported: true,
    });
    vi.spyOn(document, "hasFocus").mockReturnValue(mode === "visible");
    vi.mocked(fetchDataRefreshStatus).mockResolvedValue({
      using_bundled_fallback: mode === "bundle",
      active_generation: mode === "bundle" ? null :
        { generation_id: "g1", using_previous_generation: mode === "previous" },
      sources: [{
        source_id: "openfootball-england", health: "current", active_ref: "a",
        observed_ref: mode === "stale" ? "b" : "a",
      }],
    } as never);
    try {
      await act(async () => root.render(
        createElement(ControllerHarness, { backendReady: true, ref: controller }),
      ));
      expect(controller.current?.kickoffReminders).toBe(false);
      await act(async () => vi.advanceTimersByTimeAsync(30_000));
      expect(reconcileFollows).toHaveBeenCalledExactlyOnceWith(false);
      act(() => controller.current?.setKickoffReminders(true));
      vi.mocked(reconcileFollows).mockResolvedValueOnce({ reminders: [{
        event_id: "r1", event_type: "kickoff_reminder", effective_at_utc: kickoff,
        follow_id: "f1", generation_id: mode === "bundle" ? null : "g1", source: { source_ref: "a" },
      }] } as never);
      if (mode === "unavailable") {
        vi.mocked(claimFollowNotifications).mockClear();
        vi.mocked(fetchDataRefreshStatus).mockRejectedValueOnce(new Error("status unavailable"));
      }
      if (mode === "denied") vi.mocked(localNotificationPermission).mockResolvedValue("denied");
      if (mode === "unfollowed") vi.mocked(fetchFollows).mockResolvedValue({ items: [], total: 0 } as never);
      if (mode === "revoked") vi.mocked(fetchFollowSettings).mockResolvedValue({
        schema_version: "0.1.0", notifications_opt_in: false, notifications_supported: true,
      });
      await act(async () => vi.advanceTimersByTimeAsync(30_000));
      expect(reconcileFollows).toHaveBeenLastCalledWith(true);
      if (mode === "unavailable") {
        expect(claimFollowNotifications).not.toHaveBeenCalled();
        expect(submitFollowNotification).not.toHaveBeenCalled();
      } else if (mode === "granted" || mode === "bundle") {
        expect(submitFollowNotification).toHaveBeenCalledExactlyOnceWith(true);
        expect(updateFollowNotification).toHaveBeenCalledWith("r1", "submitted");
      } else {
        expect(submitFollowNotification).not.toHaveBeenCalled();
        expect(updateFollowNotification).toHaveBeenCalled();
      }
      act(() => controller.current?.setKickoffReminders(false));
      await act(async () => vi.advanceTimersByTimeAsync(30_000));
      expect(reconcileFollows).toHaveBeenCalledTimes(2);
    } finally {
      act(() => root.unmount());
      localStorage.removeItem("golavo.plKickoffReminders");
      vi.restoreAllMocks();
      vi.useRealTimers();
    }
  },
);
