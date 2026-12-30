import { NextRequest } from "next/server";
import { hashAgentToken } from "@/lib/crypto";
import { supabaseAdmin } from "@/lib/supabase-admin";

export async function authenticateAgent(req: NextRequest) {
  const header = req.headers.get("authorization") || "";
  const token = header.startsWith("Bearer ") ? header.slice(7).trim() : "";
  if (!token) return { ok: false as const, error: "token requerido" };

  const hash = hashAgentToken(token);
  const sb = supabaseAdmin();
  const { data, error } = await sb
    .from("fleet_station_agents")
    .select("station_code, revoked_at, install_fingerprint")
    .eq("token_hash", hash)
    .maybeSingle();

  if (error) return { ok: false as const, error: error.message };
  if (!data || data.revoked_at) return { ok: false as const, error: "agente revocado o desconocido" };

  return {
    ok: true as const,
    station_code: data.station_code as string,
    fingerprint: data.install_fingerprint as string,
    token_hash: hash,
  };
}