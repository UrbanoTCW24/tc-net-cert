import { NextRequest, NextResponse } from "next/server";
import { authenticateAgent } from "@/lib/agent-auth";
import { supabaseAdmin } from "@/lib/supabase-admin";

export async function GET(req: NextRequest) {
  const auth = await authenticateAgent(req);
  if (!auth.ok) return NextResponse.json(auth, { status: 401 });

  const sb = supabaseAdmin();
  const leaseUntil = new Date(Date.now() + 5 * 60 * 1000).toISOString();

  const { data: pending, error } = await sb
    .from("fleet_commands")
    .select("id, kind, payload, idempotency_key, status")
    .eq("station_code", auth.station_code)
    .in("status", ["pending", "deferred"])
    .order("created_at", { ascending: true })
    .limit(3);

  if (error) return NextResponse.json({ ok: false, error: error.message }, { status: 500 });

  const commands = pending || [];
  for (const cmd of commands) {
    await sb
      .from("fleet_commands")
      .update({ status: "leased", lease_until: leaseUntil })
      .eq("id", cmd.id)
      .in("status", ["pending", "deferred"]);
  }

  return NextResponse.json({ ok: true, commands });
}