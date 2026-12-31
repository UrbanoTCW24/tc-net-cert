import { connectionStatus, mergeAgentTelemetry } from "./agent-telemetry";

describe("mergeAgentTelemetry", () => {
  it("does not wipe installed_version when report version empty", () => {
    const merged = mergeAgentTelemetry(
      { installed_version: "1.3.9", tool_number: "TOOL-002", port_count: 8, bench_layout: "8lan" },
      { app_version: "" },
    );
    expect(merged.installed_version).toBe("1.3.9");
    expect(merged.tool_number).toBe("TOOL-002");
  });
});

describe("connectionStatus", () => {
  it("returns TELEMETRIA_INCOMPLETA when heartbeat fresh but telemetry incomplete", () => {
    const now = new Date().toISOString();
    expect(connectionStatus(now, 6 * 60 * 1000, false)).toBe("TELEMETRIA_INCOMPLETA");
  });
});