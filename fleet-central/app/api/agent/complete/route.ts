import { NextRequest, NextResponse } from "next/server";
import { authenticateAgent } from "@/lib/agent-auth";
import { supabaseAdmin } from "@/lib/supabase-admin";

export async function POST(req: NextRequest) {
  const auth = await authenticateAgent(req);
  if (!auth.ok) return NextResponse.json(auth, { status: 401 });

  const body = await req.json();
  const id = String(body.command_id || "");
  const ok = Boolean(body.ok);
  const result = body.result || {};
  const err = String(body.error || "");
  const deferred = Boolean(result.deferred);

  let status = ok ? "completed" : deferred ? "deferred" : "failed";
  const sb = supabaseAdmin();

  const { data: row } = await sb
    .from("fleet_commands")
    .select("station_code, status")
    .eq("id", id)
    .maybeSingle();

  if (!row || row.station_code !== auth.station_code) {
    return NextResponse.json({ ok: false, error: "comando no encontrado" }, { status: 404 });
  }

  if (row.status !== "leased" && row.status !== "pending" && row.status !== "deferred") {
    return NextResponse.json({ ok: false, error: "comando no ejecutable" }, { status: 409 });
  }

  const { error } = await sb
    .from("fleet_commands")
    .update({
      status,
      result,
      error_message: err,
      lease_until: null,
    })
    .eq("id", id)
    .in("status", ["leased", "pending", "deferred"]);

  if (error) return NextResponse.json({ ok: false, error: error.message }, { status: 500 });

  await sb.from("fleet_admin_audit").insert({
    actor: `agent:${auth.station_code}`,
    action: `command_${status}`,
    station_code: auth.station_code,
    detail: { command_id: id, ok, error: err },
  });

  return NextResponse.json({ ok: true, status });
}