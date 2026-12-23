import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchHealth, riderStatusLabel } from "@/lib/api";

describe("riderStatusLabel", () => {
  it("names the four execution steps and the failure", () => {
    expect(riderStatusLabel("picked_up")).toBe("Picked up");
    expect(riderStatusLabel("in_transit")).toBe("In transit");
    expect(riderStatusLabel("arrived")).toBe("Arrived");
    expect(riderStatusLabel("delivered")).toBe("Delivered");
    expect(riderStatusLabel("delivery_failed")).toBe("Delivery failed");
  });

  it("falls back to the raw value for a status it does not know", () => {
    expect(riderStatusLabel("something_new")).toBe("something_new");
  });
});

describe("fetchHealth", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("returns the payload when the API answers 200", async () => {
    const payload = {
      success: true,
      message: "ok",
      data: {
        status: "ok",
        service: "wami-api",
        version: "0.1.0",
        environment: "test",
        timestamp: "2026-12-22T00:00:00Z",
        dependencies: { database: "ready" },
      },
    };
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(payload), {
        status: 200,
        headers: { "content-type": "application/json" },
      }),
    );

    const result = await fetchHealth();

    expect(result.ok).toBe(true);
    if (result.ok) {
      expect(result.payload.success).toBe(true);
      if (result.payload.success) {
        expect(result.payload.data.dependencies.database).toBe("ready");
      }
    }
  });

  it("reports the status code instead of throwing on a non-200", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("nope", { status: 503 }));

    const result = await fetchHealth();

    expect(result).toEqual({ ok: false, reason: "API responded with HTTP 503" });
  });

  it("reports the network error instead of throwing when the API is unreachable", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("fetch failed"));

    const result = await fetchHealth();

    expect(result).toEqual({ ok: false, reason: "fetch failed" });
  });
});
