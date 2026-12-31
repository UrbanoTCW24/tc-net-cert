import { NextRequest, NextResponse } from "next/server";
import { authenticateAgent } from "@/lib/agent-auth";
import { mergeAgentTelemetry } from "@/lib/agent-telemetry";
import { supabaseAdmin } from "@/lib/supabase-admin";

const OFFLINE_MINUTES = Number(process.env.FLEET_OFFLINE_MINUTES || "6");

export async function POST(req: NextRequest) {
  const auth = await authenticateAgent(req);
  if (!auth.ok) return NextResponse.json(auth, { status: 401 });

  const body = await req.json();
  const report = (body.report || {}) as Record<string, unknown>;

  const sb = supabaseAdmin();
  const { data: prev } = await sb
    .from("fleet_station_agents")
    .select("tool_number, installed_version, bench_layout, port_count, management_mac")
    .eq("station_code", auth.station_code)
    .maybeSingle();

  const merged = mergeAgentTelemetry(prev, report);
  const enriched = {
    ...report,
    registry_station_code: auth.station_code,
    telemetry_ok: merged.telemetry_ok,
  };

  const { error } = await sb
    .from("fleet_station_agents")
    .update({
      last_heartbeat_at: new Date().toISOString(),
      online: true,
      installed_version: merged.installed_version,
      bench_layout: merged.bench_layout,
      port_count: merged.port_count,
      management_mac: merged.management_mac,
      tool_number: merged.tool_number,
      last_report: enriched,
    })
    .eq("station_code", auth.station_code);

  if (error) return NextResponse.json({ ok: false, error: error.message }, { status: 500 });

  if (merged.installed_version) {
    await sb
      .from("lab_stations")
      .update({
        last_seen_at: new Date().toISOString(),
        app_version: merged.installed_version,
        ...(merged.bench_layout ? { bench_layout: merged.bench_layout } : {}),
      })
      .eq("station_code", auth.station_code);
  } else {
    await sb
      .from("lab_stations")
      .update({ last_seen_at: new Date().toISOString() })
      .eq("station_code", auth.station_code);
  }

  const { data: agent } = await sb
    .from("fleet_station_agents")
    .select("target_version, installed_version")
    .eq("station_code", auth.station_code)
    .maybeSingle();

  return NextResponse.json({
    ok: true,
    target_version: agent?.target_version || "",
    installed_version: agent?.installed_version || "",
    telemetry_ok: merged.telemetry_ok,
    offline_threshold_minutes: OFFLINE_MINUTES,
  });
}