/** Alineado con FLEET_OTA_PROTECTED_STATIONS (default LAB-005). */
export const OTA_PROTECTED_STATIONS = (process.env.NEXT_PUBLIC_FLEET_OTA_PROTECTED_STATIONS || "LAB-005")
  .split(",")
  .map((s) => s.trim().toUpperCase())
  .filter(Boolean);

export function isOtaProtectedStation(code: string): boolean {
  return OTA_PROTECTED_STATIONS.includes(code.trim().toUpperCase());
}

export function otaSkipReasonMessage(reason: string): string {
  switch (reason) {
    case "estación_protegida_piloto":
      return "estación protegida — requiere clave admin (no operador)";
    case "estación_protegida_piloto_admin_force":
      return "estación protegida — falta autorización explícita (allow_protected_ota)";
    case "ya_en_version_objetivo":
      return "ya está en la versión del manifiesto";
    case "idempotency_duplicada":
      return "orden duplicada (idempotency)";
    default:
      return reason || "omitida";
  }
}

export type SkippedCommand = { station_code: string; reason: string };

export function formatSkippedCommands(skipped: SkippedCommand[]): string {
  if (!skipped.length) return "";
  return skipped
    .map((s) => `${s.station_code}: ${otaSkipReasonMessage(s.reason)}`)
    .join(" · ");
}