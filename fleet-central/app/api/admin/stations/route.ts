import { NextRequest, NextResponse } from "next/server";
import { assertOperatorOrAdmin } from "@/lib/admin-auth";
import { supabaseAdmin } from "@/lib/supabase-admin";

export async function GET(req: NextRequest) {
  const admin = assertOperatorOrAdmin(req);
  if (!admin.ok) return NextResponse.json(admin, { status: 401 });

  const sb = supabaseAdmin();
  const threshold = new Date(Date.now() - Number(process.env.FLEET_OFFLINE_MINUTES || 6) * 60 * 1000);

  const { data: agents, error } = await sb
    .from("fleet_station_agents")
    .select(
      "station_code, tool_number, installed_version, target_version, bench_layout, port_count, online, last_heartbeat_at, management_mac",
    )
    .order("station_code");

  if (error) return NextResponse.json({ ok: false, error: error.message }, { status: 500 });

  const rows = (agents || []).map((a) => ({
    ...a,
    online:
      a.last_heartbeat_at && new Date(a.last_heartbeat_at) >= threshold
        ? true
        : false,
  }));

  return NextResponse.json({ ok: true, stations: rows });
}