import { NextRequest, NextResponse } from "next/server";
import { assertOperatorOrAdmin } from "@/lib/admin-auth";
import { loadFleetManifest } from "@/lib/manifest";
import { supabaseAdmin } from "@/lib/supabase-admin";

const DEFAULT_MANIFEST =
  process.env.FLEET_PILOT_MANIFEST_URL ||
  "https://raw.githubusercontent.com/UrbanoTCW24/tc-net-cert/release/1.3.3/release/fleet-manifest.pilot.json";

export async function POST(req: NextRequest) {
  const auth = assertOperatorOrAdmin(req);
  if (!auth.ok) return NextResponse.json(auth, { status: 401 });

  const body = await req.json();
  const kind = String(body.kind || "ota_update");
  if (auth.role === "operator" && kind === "fleet_revoke") {
    return NextResponse.json({ ok: false, error: "revocación solo admin" }, { status: 403 });
  }
  const stationCodes: string[] = body.station_codes || [];
  const idempotency = String(body.idempotency_key || `cmd-${Date.now()}`);
  const actor = String(body.actor || "dashboard");

  if (!stationCodes.length) {
    return NextResponse.json({ ok: false, error: "station_codes requerido" }, { status: 400 });
  }

  let payload: Record<string, string> = body.payload || {};
  if (kind === "ota_update") {
    const manifestUrl = String(body.manifest_url || DEFAULT_MANIFEST);
    payload = await loadFleetManifest(manifestUrl);
    payload.kind = "ota_update";
  }

  const sb = supabaseAdmin();
  const inserts = stationCodes.map((code: string) => ({
    station_code: code.toUpperCase(),
    kind,
    payload,
    idempotency_key: `${idempotency}:${code}`,
    status: "pending",
    created_by: actor,
  }));

  const { data, error } = await sb.from("fleet_commands").insert(inserts).select("id, station_code");
  if (error) return NextResponse.json({ ok: false, error: error.message }, { status: 500 });

  const targetVersion = payload.version || "";
  if (targetVersion) {
    for (const code of stationCodes) {
      await sb
        .from("fleet_station_agents")
        .update({ target_version: targetVersion })
        .eq("station_code", code.toUpperCase());
    }
  }

  await sb.from("fleet_admin_audit").insert({
    actor,
    action: "enqueue_commands",
    station_code: stationCodes.join(","),
    detail: { kind, count: inserts.length, idempotency, targetVersion },
  });

  return NextResponse.json({ ok: true, commands: data, target_version: targetVersion });
}