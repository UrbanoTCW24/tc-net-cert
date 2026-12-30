import { SupabaseClient } from "@supabase/supabase-js";

const LEASE_MS = 5 * 60 * 1000;
const STALE_PENDING_HOURS = Number(process.env.FLEET_STALE_COMMAND_HOURS || "24");

export type FleetCommandRow = {
  id: string;
  kind: string;
  payload: Record<string, unknown>;
  idempotency_key: string;
  status: string;
};

function parseVersion(v: string): number[] {
  return String(v || "0")
    .split(".")
    .slice(0, 3)
    .map((p) => parseInt(p.replace(/\D/g, "") || "0", 10));
}

export function versionAtLeast(installed: string, target: string): boolean {
  const a = parseVersion(installed);
  const b = parseVersion(target);
  for (let i = 0; i < 3; i++) {
    if ((a[i] || 0) > (b[i] || 0)) return true;
    if ((a[i] || 0) < (b[i] || 0)) return false;
  }
  return true;
}

export async function releaseExpiredLeases(sb: SupabaseClient, stationCode: string) {
  const now = new Date().toISOString();
  await sb
    .from("fleet_commands")
    .update({ status: "pending", lease_until: null })
    .eq("station_code", stationCode)
    .eq("status", "leased")
    .lt("lease_until", now);
}

export async function expireStalePending(sb: SupabaseClient, stationCode: string) {
  const cutoff = new Date(Date.now() - STALE_PENDING_HOURS * 3600 * 1000).toISOString();
  await sb
    .from("fleet_commands")
    .update({
      status: "cancelled",
      error_message: "expirado (stale pending)",
      lease_until: null,
    })
    .eq("station_code", stationCode)
    .in("status", ["pending", "deferred"])
    .lt("created_at", cutoff);
}

export async function autoCompleteOtaIfCurrent(
  sb: SupabaseClient,
  stationCode: string,
  installedVersion: string,
): Promise<void> {
  const { data: pendingOta } = await sb
    .from("fleet_commands")
    .select("id, payload")
    .eq("station_code", stationCode)
    .eq("kind", "ota_update")
    .in("status", ["pending", "deferred", "leased"]);

  for (const row of pendingOta || []) {
    const payload = (row.payload || {}) as Record<string, unknown>;
    const target = String(payload.version || "");
    if (target && versionAtLeast(installedVersion, target)) {
      await sb
        .from("fleet_commands")
        .update({
          status: "completed",
          result: { skipped: true, reason: "ya_en_version_objetivo", version: installedVersion },
          error_message: "",
          lease_until: null,
        })
        .eq("id", row.id);
    }
  }
}

/** Toma un solo comando con lease atómico (pending/deferred). */
export async function leaseNextCommand(
  sb: SupabaseClient,
  stationCode: string,
): Promise<FleetCommandRow | null> {
  const { data: candidates } = await sb
    .from("fleet_commands")
    .select("id, kind, payload, idempotency_key, status, created_at")
    .eq("station_code", stationCode)
    .in("status", ["pending", "deferred"])
    .order("created_at", { ascending: true })
    .limit(5);

  if (!candidates?.length) return null;

  const leaseUntil = new Date(Date.now() + LEASE_MS).toISOString();

  for (const cmd of candidates) {
    const { data: leased, error } = await sb
      .from("fleet_commands")
      .update({ status: "leased", lease_until: leaseUntil })
      .eq("id", cmd.id)
      .in("status", ["pending", "deferred"])
      .select("id, kind, payload, idempotency_key, status");

    if (!error && leased?.length === 1) {
      return leased[0] as FleetCommandRow;
    }
  }
  return null;
}

export async function cancelDuplicatePending(
  sb: SupabaseClient,
  stationCode: string,
  kind: string,
  keepIdempotency: string,
): Promise<number> {
  const { data: dups } = await sb
    .from("fleet_commands")
    .select("id, idempotency_key")
    .eq("station_code", stationCode)
    .eq("kind", kind)
    .in("status", ["pending", "deferred"])
    .neq("idempotency_key", keepIdempotency);

  if (!dups?.length) return 0;

  const ids = dups.map((d) => d.id);
  await sb
    .from("fleet_commands")
    .update({
      status: "cancelled",
      error_message: "deduplicado por cola",
      lease_until: null,
    })
    .in("id", ids);

  return ids.length;
}