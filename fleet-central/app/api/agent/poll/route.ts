import { NextRequest, NextResponse } from "next/server";
import { authenticateAgent } from "@/lib/agent-auth";
import {
  autoCompleteOtaIfCurrent,
  expireStalePending,
  leaseNextCommand,
  releaseExpiredLeases,
} from "@/lib/fleet-queue";
import { supabaseAdmin } from "@/lib/supabase-admin";

export async function GET(req: NextRequest) {
  const auth = await authenticateAgent(req);
  if (!auth.ok) return NextResponse.json(auth, { status: 401 });

  const sb = supabaseAdmin();
  const station = auth.station_code;

  await releaseExpiredLeases(sb, station);
  await expireStalePending(sb, station);

  const { data: agent } = await sb
    .from("fleet_station_agents")
    .select("installed_version")
    .eq("station_code", station)
    .maybeSingle();

  const installed = String(agent?.installed_version || "");
  if (installed) {
    await autoCompleteOtaIfCurrent(sb, station, installed);
  }

  const leased = await leaseNextCommand(sb, station);
  const commands = leased ? [leased] : [];

  return NextResponse.json({ ok: true, commands });
}