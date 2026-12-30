import { NextRequest, NextResponse } from "next/server";
import { assertAdmin } from "@/lib/admin-auth";
import { supabaseAdmin } from "@/lib/supabase-admin";

/** Cancelación autorizada de órdenes pendientes (P0 recuperación). */
export async function POST(req: NextRequest) {
  const auth = assertAdmin(req);
  if (!auth.ok) return NextResponse.json(auth, { status: 401 });

  const body = await req.json();
  const stationCodes: string[] = (body.station_codes || []).map((c: string) => c.toUpperCase());
  const commandIds: string[] = body.command_ids || [];
  const kinds: string[] = body.kinds || [];
  const actor = String(body.actor || "dashboard");

  if (!stationCodes.length && !commandIds.length) {
    return NextResponse.json({ ok: false, error: "station_codes o command_ids requerido" }, { status: 400 });
  }

  const sb = supabaseAdmin();
  let q = sb
    .from("fleet_commands")
    .update({
      status: "cancelled",
      error_message: String(body.reason || "cancelado por administrador"),
      lease_until: null,
    })
    .in("status", ["pending", "deferred", "leased"]);

  if (commandIds.length) {
    q = q.in("id", commandIds);
  } else {
    q = q.in("station_code", stationCodes);
    if (kinds.length) q = q.in("kind", kinds);
  }

  const { data, error } = await q.select("id, station_code, kind, status");
  if (error) return NextResponse.json({ ok: false, error: error.message }, { status: 500 });

  await sb.from("fleet_admin_audit").insert({
    actor,
    action: "cancel_commands",
    station_code: stationCodes.join(",") || "by_id",
    detail: { count: data?.length || 0, kinds, commandIds },
  });

  return NextResponse.json({ ok: true, cancelled: data?.length || 0, commands: data || [] });
}