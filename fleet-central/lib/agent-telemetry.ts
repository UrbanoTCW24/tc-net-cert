export type AgentRow = {
  station_code?: string;
  tool_number?: string;
  installed_version?: string;
  bench_layout?: string;
  port_count?: number;
  management_mac?: string;
  last_report?: Record<string, unknown>;
};

export type ConnectionStatus = "ONLINE" | "TELEMETRIA_INCOMPLETA" | "OFFLINE";

export function versionFromReport(report: Record<string, unknown>): string {
  const raw = String(report.app_version || report.installed_version || "").trim();
  if (/^\d+\.\d+/.test(raw)) return raw;
  return "";
}

export function isTelemetryComplete(report: Record<string, unknown>): boolean {
  if (report.telemetry_ok === true) return true;
  const ver = versionFromReport(report);
  const station = String(report.station_code || report.registry_station_code || "").trim();
  const fleet = String(report.fleet_station_code || station).trim();
  if (!ver || !station) return false;
  if (fleet && station.toUpperCase() !== fleet.toUpperCase()) return false;
  const layout = String(report.bench_layout || "").trim();
  const ports = Number(report.port_count || 0);
  return Boolean(layout || ports > 0);
}

/** Inventario persistido en fleet_station_agents (no pisa por last_report vacío). */
export function isAgentRowTelemetryComplete(row: {
  station_code?: string;
  installed_version?: string;
  bench_layout?: string;
  port_count?: number;
}): boolean {
  const ver = String(row.installed_version || "").trim();
  if (!/^\d+\.\d+/.test(ver)) return false;
  const layout = String(row.bench_layout || "").trim();
  const ports = Number(row.port_count || 0);
  return Boolean(layout || ports > 0);
}

export function mergeAgentTelemetry(
  existing: AgentRow | null | undefined,
  report: Record<string, unknown>,
): {
  tool_number: string;
  installed_version: string;
  bench_layout: string;
  port_count: number;
  management_mac: string;
  telemetry_ok: boolean;
} {
  const prev = existing || {};
  const ver = versionFromReport(report) || String(prev.installed_version || "").trim();

  const pickStr = (key: string, fallback: string) => {
    const next = String(report[key] ?? "").trim();
    if (next) return next;
    const from = String((prev as Record<string, unknown>)[key] ?? fallback).trim();
    return from;
  };

  const nextPorts = Number(report.port_count || 0);
  const port_count = nextPorts > 0 ? nextPorts : Number(prev.port_count || 0);
  const bench_layout = pickStr("bench_layout", prev.bench_layout || "");
  const tool_number = pickStr("tool_number", prev.tool_number || "");
  const management_mac = pickStr("management_mac", prev.management_mac || "");
  const station_code = String(
    report.station_code || report.registry_station_code || prev.station_code || "",
  ).trim();

  const synthetic: Record<string, unknown> = {
    ...report,
    app_version: ver,
    installed_version: ver,
    station_code,
    fleet_station_code: String(report.fleet_station_code || station_code),
    bench_layout,
    port_count,
    tool_number,
  };

  const telemetry_ok =
    isTelemetryComplete(synthetic) ||
    isAgentRowTelemetryComplete({
      station_code,
      installed_version: ver,
      bench_layout,
      port_count,
    });

  return {
    tool_number,
    installed_version: ver,
    bench_layout,
    port_count,
    management_mac,
    telemetry_ok,
  };
}

export function connectionStatus(
  heartbeatAt: string | null | undefined,
  thresholdMs: number,
  telemetryOk: boolean,
): ConnectionStatus {
  if (!heartbeatAt || new Date(heartbeatAt).getTime() < Date.now() - thresholdMs) {
    return "OFFLINE";
  }
  if (!telemetryOk) return "TELEMETRIA_INCOMPLETA";
  return "ONLINE";
}