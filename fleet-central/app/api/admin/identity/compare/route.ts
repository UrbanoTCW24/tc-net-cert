import { NextRequest, NextResponse } from "next/server";
import { assertOperatorOrAdmin } from "@/lib/admin-auth";
import {
  analyzeIdentity,
  pickSnapshot,
  type IdentitySnapshot,
} from "@/lib/identity-compare";
import { supabaseAdmin } from "@/lib/supabase-admin";

const IDENTITY_KINDS = ["identity_inspect", "diagnostics"];

async function latestIdentityResult(
  station: string,
): Promise<{ snapshot: IdentitySnapshot; command_id: string; kind: string; updated_at: string } | null> {
  const sb = supabaseAdmin();
  const { data } = await sb
    .from("fleet_commands")
    .select("id, kind, status, result, updated_at")
    .eq("station_code", station)
    .eq("status", "completed")
    .in("kind", IDENTITY_KINDS)
    .order("updated_at", { ascending: false })
    .limit(5);

  if (!data?.length) return null;
  for (const row of data) {
    const snap = pickSnapshot(row.result);
    if (snap.install_fingerprint || snap.hostname) {
      return {
        snapshot: { ...snap, station_code: snap.station_code || station },
        command_id: row.id,
        kind: row.kind,
        updated_at: row.updated_at,
      };
    }
  }
  return null;
}

export async function POST(req: NextRequest) {
  const auth = assertOperatorOrAdmin(req);
  if (!auth.ok) return NextResponse.json(auth, { status: 401 });

  const body = await req.json().catch(() => ({}));
  const codes: string[] = (body.station_codes || ["LAB-005", "LAB-006"]).map((c: string) =>
    String(c).toUpperCase(),
  );
  if (!codes.length) {
    return NextResponse.json({ ok: false, error: "station_codes requerido" }, { status: 400 });
  }

  const enqueue = Boolean(body.enqueue);
  const sb = supabaseAdmin();

  if (enqueue) {
    const created: { id: string; station_code: string }[] = [];
    const ts = Date.now();
    for (const code of codes) {
      const idem = `identity-compare-${ts}:${code}`;
      const kind = "identity_inspect";
      const { data, error } = await sb
        .from("fleet_commands")
        .insert({
          station_code: code,
          kind,
          payload: {},
          idempotency_key: idem,
          status: "pending",
          created_by: "identity-compare-api",
        })
        .select("id, station_code")
        .single();
      if (error) {
        return NextResponse.json({ ok: false, error: error.message, station_code: code }, { status: 500 });
      }
      if (data) created.push(data);
    }
    await sb.from("fleet_admin_audit").insert({
      actor: "identity-compare-api",
      action: "enqueue_identity_inspect",
      station_code: codes.join(","),
      detail: { commands: created },
    });
    return NextResponse.json({ ok: true, enqueued: created, message: "Poll ~2 min y vuelva a comparar" });
  }

  const snapshots: Record<string, IdentitySnapshot> = {};
  const sources: Record<string, { command_id: string; kind: string; updated_at: string }> = {};

  for (const code of codes) {
    const latest = await latestIdentityResult(code);
    if (latest) {
      snapshots[code] = latest.snapshot;
      sources[code] = {
        command_id: latest.command_id,
        kind: latest.kind,
        updated_at: latest.updated_at,
      };
    }
  }

  const analysis = analyzeIdentity(snapshots);

  return NextResponse.json({
    ok: true,
    stations_requested: codes,
    sources,
    ...analysis,
  });
}