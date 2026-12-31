export type IdentitySnapshot = {
  station_code?: string;
  install_fingerprint?: string;
  hostname?: string;
  hardware_product_uuid?: string;
  hardware_product_serial?: string;
  agent_token_id?: string;
  tool_number?: string;
  config_station?: string;
  cached_station_code?: string;
  fleet_station_code?: string;
  identity_conflicts?: string[];
  app_version?: string;
  management_mac?: string;
  last_updated?: string;
};

export type IdentityFinding = {
  severity: "critical" | "warning" | "info";
  code: string;
  message: string;
  stations: string[];
};

export function pickSnapshot(result: unknown): IdentitySnapshot {
  if (!result || typeof result !== "object") return {};
  const r = result as Record<string, unknown>;
  return {
    station_code: str(r.station_code),
    install_fingerprint: str(r.install_fingerprint),
    hostname: str(r.hostname),
    hardware_product_uuid: str(r.hardware_product_uuid),
    hardware_product_serial: str(r.hardware_product_serial),
    agent_token_id: str(r.agent_token_id),
    tool_number: str(r.tool_number),
    config_station: str(r.config_station),
    cached_station_code: str(r.cached_station_code),
    fleet_station_code: str(r.fleet_station_code),
    identity_conflicts: Array.isArray(r.identity_conflicts)
      ? r.identity_conflicts.map((x) => String(x))
      : [],
    app_version: str(r.app_version),
    management_mac: str(r.management_mac),
  };
}

function str(v: unknown): string {
  return v == null ? "" : String(v).trim();
}

export function analyzeIdentity(stations: Record<string, IdentitySnapshot>): {
  findings: IdentityFinding[];
  snapshots: Record<string, IdentitySnapshot>;
} {
  const findings: IdentityFinding[] = [];
  const codes = Object.keys(stations);

  const byFp = new Map<string, string[]>();
  const byHost = new Map<string, string[]>();
  const byDmi = new Map<string, string[]>();

  for (const code of codes) {
    const s = stations[code];
    const fp = s.install_fingerprint;
    if (fp) {
      const list = byFp.get(fp) || [];
      list.push(code);
      byFp.set(fp, list);
    }
    const host = s.hostname?.toLowerCase();
    if (host) {
      const list = byHost.get(host) || [];
      list.push(code);
      byHost.set(host, list);
    }
    const dmi = s.hardware_product_uuid || s.hardware_product_serial;
    if (dmi) {
      const list = byDmi.get(dmi) || [];
      list.push(code);
      byDmi.set(dmi, list);
    }

    for (const c of s.identity_conflicts || []) {
      findings.push({
        severity: c.includes("mismatch") ? "critical" : "warning",
        code: c,
        message: `Conflicto local en ${code}: ${c}`,
        stations: [code],
      });
    }

    if (s.fleet_station_code && s.fleet_station_code !== code) {
      findings.push({
        severity: "critical",
        code: "fleet_station_code_mismatch",
        message: `Fleet agent reporta ${s.fleet_station_code} pero la tarjeta HQ es ${code}`,
        stations: [code],
      });
    }
  }

  for (const [fp, list] of byFp) {
    if (list.length > 1) {
      findings.push({
        severity: "critical",
        code: "duplicate_fingerprint",
        message: `Misma huella en múltiples LAB-ID: ${fp.slice(0, 12)}…`,
        stations: list,
      });
    }
  }

  for (const [host, list] of byHost) {
    if (list.length > 1) {
      const fps = new Set(list.map((c) => stations[c].install_fingerprint).filter(Boolean));
      findings.push({
        severity: fps.size > 1 ? "critical" : "warning",
        code: fps.size > 1 ? "hostname_clone_different_fingerprint" : "hostname_shared",
        message:
          fps.size > 1
            ? `Hostname clonado (${host}) con huellas distintas — posible imagen duplicada o machine-id regenerado`
            : `Hostname compartido: ${host}`,
        stations: list,
      });
    }
  }

  for (const [, list] of byDmi) {
    if (list.length > 1) {
      findings.push({
        severity: "critical",
        code: "duplicate_hardware_id",
        message: "Mismo UUID/serial DMI en varias estaciones Fleet",
        stations: list,
      });
    }
  }

  const tools = new Map<string, string[]>();
  for (const code of codes) {
    const tool = stations[code].tool_number;
    if (tool) {
      const list = tools.get(tool) || [];
      list.push(code);
      tools.set(tool, list);
    }
  }
  for (const [tool, list] of tools) {
    if (list.length > 1) {
      findings.push({
        severity: "critical",
        code: "tool_id_conflict",
        message: `TOOL ${tool} asociado a más de un LAB-ID`,
        stations: list,
      });
    }
  }

  const byAgent = new Map<string, string[]>();
  for (const code of codes) {
    const aid = stations[code].agent_token_id;
    if (aid) {
      const list = byAgent.get(aid) || [];
      list.push(code);
      byAgent.set(aid, list);
    }
  }
  for (const [aid, list] of byAgent) {
    if (list.length > 1) {
      findings.push({
        severity: "critical",
        code: "duplicate_agent_token_id",
        message: `Mismo agent_token_id en varios LAB (${aid.slice(0, 8)}…)`,
        stations: list,
      });
    }
  }

  const withFp = codes.filter((c) => stations[c].install_fingerprint);
  if (withFp.length < codes.length) {
    findings.push({
      severity: "warning",
      code: "missing_fingerprint_in_report",
      message: "Algún informe no incluye install_fingerprint (agente sin módulo identity_inspect)",
      stations: codes.filter((c) => !stations[c].install_fingerprint),
    });
  }

  return { findings, snapshots: stations };
}