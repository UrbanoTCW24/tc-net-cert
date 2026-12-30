import { NextRequest, NextResponse } from "next/server";
import { hashAgentToken } from "@/lib/crypto";
import { supabaseAdmin } from "@/lib/supabase-admin";

export async function POST(req: NextRequest) {
  const header = req.headers.get("authorization") || "";
  const token = header.startsWith("Bearer ") ? header.slice(7).trim() : "";
  if (!token) return NextResponse.json({ ok: false, error: "token requerido" }, { status: 401 });

  const body = await req.json();
  const station = String(body.station_code || "").toUpperCase();
  const fp = String(body.install_fingerprint || "").trim();
  if (!station || !fp) {
    return NextResponse.json({ ok: false, error: "station_code y fingerprint requeridos" }, { status: 400 });
  }

  const sb = supabaseAdmin();
  const { data: stationRow } = await sb
    .from("lab_stations")
    .select("install_fingerprint")
    .eq("station_code", station)
    .maybeSingle();

  if (!stationRow || stationRow.install_fingerprint !== fp) {
    return NextResponse.json({ ok: false, error: "huella o estación no válida" }, { status: 403 });
  }

  const { data: existing } = await sb
    .from("fleet_station_agents")
    .select("token_hash, revoked_at")
    .eq("station_code", station)
    .maybeSingle();

  const hash = hashAgentToken(token);
  if (existing?.revoked_at) {
    return NextResponse.json({ ok: false, error: "agente revocado" }, { status: 403 });
  }
  if (existing?.token_hash && existing.token_hash !== hash) {
    return NextResponse.json({ ok: false, error: "token no coincide; re-enrolar con HQ" }, { status: 403 });
  }

  const row = {
    station_code: station,
    install_fingerprint: fp,
    token_hash: hash,
    tool_number: String(body.tool_number || ""),
    installed_version: String(body.installed_version || ""),
    bench_layout: String(body.bench_layout || ""),
    port_count: Number(body.port_count || 0),
    management_mac: String(body.management_mac || ""),
    last_report: body.report || {},
    last_heartbeat_at: new Date().toISOString(),
    online: true,
    revoked_at: null,
  };

  const { error } = await sb.from("fleet_station_agents").upsert(row, { onConflict: "station_code" });
  if (error) return NextResponse.json({ ok: false, error: error.message }, { status: 500 });
  return NextResponse.json({ ok: true, station_code: station });
}