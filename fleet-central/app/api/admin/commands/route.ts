import { NextRequest, NextResponse } from "next/server";
import { assertOperatorOrAdmin } from "@/lib/admin-auth";
import { cancelDuplicatePending, versionAtLeast } from "@/lib/fleet-queue";
import { loadFleetManifest } from "@/lib/manifest";
import { supabaseAdmin } from "@/lib/supabase-admin";

const DEFAULT_MANIFEST =
  process.env.FLEET_PILOT_MANIFEST_URL ||
  "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json";

export async function GET(req: NextRequest) {
  const auth = assertOperatorOrAdmin(req);
  if (!auth.ok) return NextResponse.json(auth, { status: 401 });

  const station = req.nextUrl.searchParams.get("station")?.toUpperCase() || "";
  const status = req.nextUrl.searchParams.get("status") || "";
  const limit = Math.min(Number(req.nextUrl.searchParams.get("limit") || "50"), 200);

  const sb = supabaseAdmin();
  let q = sb
    .from("fleet_commands")
    .select(
      "id, station_code, kind, status, payload, error_message, result, created_at, updated_at, lease_until, idempotency_key, created_by",
    )
    .order("created_at", { ascending: false })
    .limit(limit);

  if (station) q = q.eq("station_code", station);
  if (status) q = q.eq("status", status);

  const { data, error } = await q;
  if (error) return NextResponse.json({ ok: false, error: error.message }, { status: 500 });

  return NextResponse.json({ ok: true, commands: data || [] });
}

export async function POST(req: NextRequest) {
  const auth = assertOperatorOrAdmin(req);
  if (!auth.ok) return NextResponse.json(auth, { status: 401 });

  const body = await req.json();
  const kind = String(body.kind || "ota_update");
  if (auth.role === "operator" && kind === "fleet_revoke") {
    return NextResponse.json({ ok: false, error: "revocación solo admin" }, { status: 403 });
  }
  const stationCodes: string[] = (body.station_codes || []).map((c: string) => c.toUpperCase());
  const idempotency = String(body.idempotency_key || `cmd-${Date.now()}`);
  const actor = String(body.actor || "dashboard");

  if (!stationCodes.length) {
    return NextResponse.json({ ok: false, error: "station_codes requerido" }, { status: 400 });
  }

  let payload: Record<string, string> = body.payload || {};
  if (kind === "ota_update") {
    const manifestUrl = String(body.manifest_url || DEFAULT_MANIFEST);
    payload = (await loadFleetManifest(manifestUrl)) as Record<string, string>;
    payload.kind = "ota_update";
  }

  const sb = supabaseAdmin();
  const targetVersion = String(payload.version || "");
  const created: { id: string; station_code: string }[] = [];
  const skipped: { station_code: string; reason: string }[] = [];
  const protectedStations = (process.env.FLEET_OTA_PROTECTED_STATIONS || "LAB-005")
    .split(",")
    .map((s) => s.trim().toUpperCase())
    .filter(Boolean);

  for (const code of stationCodes) {
    if (kind === "ota_update" && protectedStations.includes(code) && auth.role !== "admin") {
      skipped.push({ station_code: code, reason: "estación_protegida_piloto" });
      continue;
    }
    if (kind === "ota_update" && protectedStations.includes(code) && auth.role === "admin") {
      const force = Boolean(body.allow_protected_ota);
      if (!force) {
        skipped.push({ station_code: code, reason: "estación_protegida_piloto_admin_force" });
        continue;
      }
    }
    if (kind === "ota_update" && targetVersion) {
      const { data: agent } = await sb
        .from("fleet_station_agents")
        .select("installed_version")
        .eq("station_code", code)
        .maybeSingle();
      const installed = String(agent?.installed_version || "");
      if (installed && versionAtLeast(installed, targetVersion)) {
        skipped.push({ station_code: code, reason: "ya_en_version_objetivo" });
        continue;
      }
    }

    const idem = `${idempotency}:${code}`;
    await cancelDuplicatePending(sb, code, kind, idem);

    const { data, error } = await sb
      .from("fleet_commands")
      .insert({
        station_code: code,
        kind,
        payload,
        idempotency_key: idem,
        status: "pending",
        created_by: actor,
      })
      .select("id, station_code")
      .single();

    if (error) {
      if (error.code === "23505") {
        skipped.push({ station_code: code, reason: "idempotency_duplicada" });
        continue;
      }
      return NextResponse.json({ ok: false, error: error.message }, { status: 500 });
    }
    if (data) created.push(data);

    if (targetVersion) {
      await sb.from("fleet_station_agents").update({ target_version: targetVersion }).eq("station_code", code);
    }
  }

  await sb.from("fleet_admin_audit").insert({
    actor,
    action: "enqueue_commands",
    station_code: stationCodes.join(","),
    detail: { kind, created: created.length, skipped, idempotency, targetVersion },
  });

  return NextResponse.json({
    ok: true,
    commands: created,
    skipped,
    target_version: targetVersion,
  });
}