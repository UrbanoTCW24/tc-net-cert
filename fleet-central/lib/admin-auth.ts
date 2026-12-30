import { NextRequest } from "next/server";

export function assertAdmin(req: NextRequest): { ok: true } | { ok: false; error: string } {
  const key = process.env.FLEET_ADMIN_API_KEY;
  if (!key) return { ok: false, error: "FLEET_ADMIN_API_KEY no configurada" };
  const header = req.headers.get("x-fleet-admin-key") || "";
  if (header !== key) return { ok: false, error: "no autorizado" };
  return { ok: true };
}