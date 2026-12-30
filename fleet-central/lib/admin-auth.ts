import { NextRequest } from "next/server";

export type FleetRole = "admin" | "operator";

export function resolveFleetRole(
  req: NextRequest,
): { ok: true; role: FleetRole } | { ok: false; error: string } {
  const header = req.headers.get("x-fleet-admin-key") || "";
  if (!header) return { ok: false, error: "clave requerida" };

  const adminKey = process.env.FLEET_ADMIN_API_KEY || "";
  const operatorKey = process.env.FLEET_OPERATOR_API_KEY || "";

  if (adminKey && header === adminKey) return { ok: true, role: "admin" };
  if (operatorKey && header === operatorKey) return { ok: true, role: "operator" };

  return { ok: false, error: "no autorizado" };
}

export function assertAdmin(req: NextRequest): { ok: true } | { ok: false; error: string } {
  const auth = resolveFleetRole(req);
  if (!auth.ok) return auth;
  return { ok: true };
}

export function assertOperatorOrAdmin(
  req: NextRequest,
): { ok: true; role: FleetRole } | { ok: false; error: string } {
  return resolveFleetRole(req);
}