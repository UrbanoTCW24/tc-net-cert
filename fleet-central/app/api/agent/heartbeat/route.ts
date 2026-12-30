import { NextRequest, NextResponse } from "next/server";
import { authenticateAgent } from "@/lib/agent-auth";
import { supabaseAdmin } from "@/lib/supabase-admin";

const OFFLINE_MINUTES = Number(process.env.FLEET_OFFLINE_MINUTES || "6");

export async function POST(req: NextRequest) {
  const auth = await authenticateAgent(req);
  if (!auth.ok) return NextResponse.json(auth, { status: 401 });

  const body = await req.json();
  const report = body.report || {};

  const sb = supabaseAdmin();
  const { error } = await sb
    .from("fleet_station_agents")
    .update({
      last_heartbeat_at: new Date().toISOString(),
      online: true,
      installed_version: String(report.app_version || report.installed_version || ""),
      bench_layout: String(report.bench_layout || ""),
      port_count: Number(report.port_count || 0),
      management_mac: String(report.management_mac || ""),
      tool_number: String(report.tool_number || ""),
      last_report: report,
    })
    .eq("station_code", auth.station_code);

  if (error) return NextResponse.json({ ok: false, error: error.message }, { status: 500 });

  await sb.from("lab_stations").update({
    last_seen_at: new Date().toISOString(),
    app_version: String(report.app_version || ""),
    bench_layout: String(report.bench_layout || ""),
  }).eq("station_code", auth.station_code);

  const { data: agent } = await sb
    .from("fleet_station_agents")
    .select("target_version, installed_version")
    .eq("station_code", auth.station_code)
    .maybeSingle();

  return NextResponse.json({
    ok: true,
    target_version: agent?.target_version || "",
    installed_version: agent?.installed_version || "",
    offline_threshold_minutes: OFFLINE_MINUTES,
  });
}