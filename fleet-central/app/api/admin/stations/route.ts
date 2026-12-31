import { NextRequest, NextResponse } from "next/server";
import { assertOperatorOrAdmin } from "@/lib/admin-auth";
import {
  connectionStatus,
  isAgentRowTelemetryComplete,
  isTelemetryComplete,
} from "@/lib/agent-telemetry";
import { supabaseAdmin } from "@/lib/supabase-admin";

export async function GET(req: NextRequest) {
  const admin = assertOperatorOrAdmin(req);
  if (!admin.ok) return NextResponse.json(admin, { status: 401 });

  const sb = supabaseAdmin();
  const thresholdMs = Number(process.env.FLEET_OFFLINE_MINUTES || "6") * 60 * 1000;

  const { data: agents, error } = await sb
    .from("fleet_station_agents")
    .select(
      "station_code, tool_number, installed_version, target_version, bench_layout, port_count, online, last_heartbeat_at, management_mac, last_report",
    )
    .order("station_code");

  if (error) return NextResponse.json({ ok: false, error: error.message }, { status: 500 });

  const rows = (agents || []).map((a) => {
    const report = (a.last_report || {}) as Record<string, unknown>;
    const telemetry_ok =
      isTelemetryComplete(report) ||
      isAgentRowTelemetryComplete({
        station_code: a.station_code,
        installed_version: a.installed_version,
        bench_layout: a.bench_layout,
        port_count: a.port_count,
      });
    const conn = connectionStatus(a.last_heartbeat_at, thresholdMs, telemetry_ok);
    return {
      station_code: a.station_code,
      tool_number: a.tool_number,
      installed_version: a.installed_version,
      target_version: a.target_version,
      bench_layout: a.bench_layout,
      port_count: a.port_count,
      management_mac: a.management_mac,
      last_heartbeat_at: a.last_heartbeat_at,
      online: conn === "ONLINE",
      connection_status: conn,
      telemetry_ok,
      release_manifest_url: String(report.release_manifest_url || ""),
    };
  });

  return NextResponse.json({ ok: true, stations: rows });
}