import {
  connectionStatus,
  isAgentRowTelemetryComplete,
  mergeAgentTelemetry,
} from "./agent-telemetry";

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

describe("isAgentRowTelemetryComplete", () => {
  it("accepts sustained inventory when last_report was empty", () => {
    expect(
      isAgentRowTelemetryComplete({
        station_code: "LAB-006",
        installed_version: "1.3.9",
        bench_layout: "8lan",
        port_count: 8,
      }),
    ).toBe(true);
  });
});

describe("mergeAgentTelemetry", () => {
  it("marks telemetry_ok when row sustains version and LAN", () => {
    const merged = mergeAgentTelemetry(
      {
        station_code: "LAB-006",
        installed_version: "1.3.9",
        tool_number: "TOOL-002",
        port_count: 8,
        bench_layout: "8lan",
      },
      { telemetry_ok: false },
    );
    expect(merged.telemetry_ok).toBe(true);
  });
});