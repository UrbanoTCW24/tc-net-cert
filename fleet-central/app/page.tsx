"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { commandDetail, commandSummary } from "@/lib/command-detail";
import { formatSkippedCommands, isOtaProtectedStation } from "@/lib/ota-protected";

type Station = {
  station_code: string;
  tool_number: string;
  installed_version: string;
  target_version: string;
  bench_layout: string;
  port_count: number;
  online: boolean;
  connection_status?: "ONLINE" | "TELEMETRIA_INCOMPLETA" | "OFFLINE";
  telemetry_ok?: boolean;
  release_manifest_url?: string;
  last_heartbeat_at: string | null;
  management_mac: string;
};

type FleetCommand = {
  id: string;
  station_code: string;
  kind: string;
  status: string;
  error_message: string;
  result?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
};

type AuditRow = {
  id: number;
  at: string;
  actor: string;
  action: string;
  station_code: string;
};

const REFRESH_MS = 2 * 60 * 1000;
const CMD_PAGE_SIZE = 12;
const AUDIT_PAGE_SIZE = 10;

const C = {
  bg: "#f0f4f8",
  surface: "#ffffff",
  border: "#e2e8f0",
  text: "#0f172a",
  muted: "#64748b",
  primary: "#1565c0",
  primarySoft: "#e3f2fd",
  success: "#2e7d32",
  successBg: "#e8f5e9",
  danger: "#c62828",
  dangerBg: "#ffebee",
  warning: "#ed6c02",
  warningBg: "#fff3e0",
  shadow: "0 1px 3px rgba(15,23,42,0.08), 0 4px 12px rgba(15,23,42,0.04)",
};

function IconStation() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden>
      <rect x="3" y="4" width="18" height="14" rx="2" stroke={C.primary} strokeWidth="1.8" />
      <path d="M8 20h8" stroke={C.primary} strokeWidth="1.8" strokeLinecap="round" />
      <circle cx="12" cy="11" r="2.5" fill={C.primarySoft} stroke={C.primary} strokeWidth="1.2" />
    </svg>
  );
}

function IconKind({ kind }: { kind: string }) {
  const stroke = C.muted;
  if (kind === "ota_update") {
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden>
        <path d="M12 4v12m0 0l-4-4m4 4l4-4M4 20h16" stroke={C.primary} strokeWidth="2" strokeLinecap="round" />
      </svg>
    );
  }
  if (kind === "lan_autoconfig") {
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden>
        <circle cx="6" cy="12" r="2" stroke={stroke} strokeWidth="1.6" />
        <circle cx="18" cy="6" r="2" stroke={stroke} strokeWidth="1.6" />
        <circle cx="18" cy="18" r="2" stroke={stroke} strokeWidth="1.6" />
        <path d="M8 12h5M15 8l2-2M15 16l2 2" stroke={stroke} strokeWidth="1.4" />
      </svg>
    );
  }
  if (kind === "diagnostics") {
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden>
        <path d="M9 11l3 3L22 4" stroke={C.success} strokeWidth="2" strokeLinecap="round" />
        <path d="M21 12v7a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2h11" stroke={stroke} strokeWidth="1.6" />
      </svg>
    );
  }
  if (kind === "fleet_sync_modules") {
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden>
        <path
          d="M20 11a8 8 0 00-14.3-4M4 4v4h4M4 13a8 8 0 0014.3 4M20 20v-4h-4"
          stroke={C.primary}
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    );
  }
  if (kind === "identity_inspect") {
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden>
        <circle cx="12" cy="8" r="3" stroke={C.primary} strokeWidth="1.6" />
        <path d="M6 20v-1a6 6 0 0112 0v1" stroke={stroke} strokeWidth="1.6" />
      </svg>
    );
  }
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden>
      <circle cx="12" cy="12" r="8" stroke={stroke} strokeWidth="1.6" />
    </svg>
  );
}

function statusStyle(status: string): { bg: string; color: string } {
  switch (status) {
    case "completed":
      return { bg: C.successBg, color: C.success };
    case "pending":
    case "deferred":
      return { bg: C.warningBg, color: C.warning };
    case "leased":
      return { bg: C.primarySoft, color: C.primary };
    case "failed":
      return { bg: C.dangerBg, color: C.danger };
    case "cancelled":
      return { bg: "#f1f5f9", color: C.muted };
    default:
      return { bg: "#f8fafc", color: C.text };
  }
}

function Paginator({
  page,
  totalPages,
  onPage,
  label,
}: {
  page: number;
  totalPages: number;
  onPage: (p: number) => void;
  label: string;
}) {
  if (totalPages <= 1) return null;
  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        marginTop: 12,
        flexWrap: "wrap",
        gap: 8,
      }}
    >
      <span style={{ fontSize: "0.85rem", color: C.muted }}>
        {label} · página {page} de {totalPages}
      </span>
      <div style={{ display: "flex", gap: 6 }}>
        <button
          type="button"
          disabled={page <= 1}
          onClick={() => onPage(page - 1)}
          style={pagerBtn}
        >
          ← Anterior
        </button>
        <button
          type="button"
          disabled={page >= totalPages}
          onClick={() => onPage(page + 1)}
          style={pagerBtn}
        >
          Siguiente →
        </button>
      </div>
    </div>
  );
}

const pagerBtn: React.CSSProperties = {
  padding: "6px 12px",
  borderRadius: 6,
  border: `1px solid ${C.border}`,
  background: C.surface,
  color: C.text,
  cursor: "pointer",
  fontSize: "0.85rem",
  fontWeight: 600,
};

export default function FleetDashboard() {
  const [adminKey, setAdminKey] = useState("");
  const [stations, setStations] = useState<Station[]>([]);
  const [commands, setCommands] = useState<FleetCommand[]>([]);
  const [audit, setAudit] = useState<AuditRow[]>([]);
  const [selectedStation, setSelectedStation] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [cmdPage, setCmdPage] = useState(1);
  const [auditPage, setAuditPage] = useState(1);

  const keyTrimmed = adminKey.trim();
  const headers = useCallback(() => ({ "x-fleet-admin-key": keyTrimmed }), [keyTrimmed]);

  const refresh = useCallback(async () => {
    if (!keyTrimmed) return;
    setLoading(true);
    try {
      const [stRes, cmdRes, audRes] = await Promise.all([
        fetch("/api/admin/stations", { headers: headers() }),
        fetch(`/api/admin/commands?limit=120${selectedStation ? `&station=${selectedStation}` : ""}`, {
          headers: headers(),
        }),
        fetch("/api/admin/audit?limit=60", { headers: headers() }),
      ]);
      const st = await stRes.json();
      const cmd = await cmdRes.json();
      const aud = await audRes.json();
      if (!st.ok) {
        setMessage(st.error || "Error inventario");
        return;
      }
      setStations(st.stations || []);
      setCommands(cmd.ok ? cmd.commands || [] : []);
      setAudit(aud.ok ? aud.audit || [] : []);
      setLastUpdated(new Date());
      setMessage("");
    } finally {
      setLoading(false);
    }
  }, [keyTrimmed, headers, selectedStation]);

  useEffect(() => {
    const saved = sessionStorage.getItem("fleet_admin_key");
    if (saved) setAdminKey(saved.trim());
  }, []);

  useEffect(() => {
    if (!keyTrimmed || !autoRefresh) return;
    const t = setInterval(() => void refresh(), REFRESH_MS);
    return () => clearInterval(t);
  }, [keyTrimmed, autoRefresh, refresh]);

  useEffect(() => {
    setCmdPage(1);
    setAuditPage(1);
  }, [selectedStation, commands.length, audit.length]);

  const cmdTotalPages = Math.max(1, Math.ceil(commands.length / CMD_PAGE_SIZE));
  const auditTotalPages = Math.max(1, Math.ceil(audit.length / AUDIT_PAGE_SIZE));

  const cmdSlice = useMemo(() => {
    const start = (cmdPage - 1) * CMD_PAGE_SIZE;
    return commands.slice(start, start + CMD_PAGE_SIZE);
  }, [commands, cmdPage]);

  const auditSlice = useMemo(() => {
    const start = (auditPage - 1) * AUDIT_PAGE_SIZE;
    return audit.slice(start, start + AUDIT_PAGE_SIZE);
  }, [audit, auditPage]);

  const compareIdentity = async (codes: string[], enqueueFirst: boolean) => {
    if (enqueueFirst) {
      const enq = await fetch("/api/admin/identity/compare", {
        method: "POST",
        headers: { ...headers(), "Content-Type": "application/json" },
        body: JSON.stringify({ station_codes: codes, enqueue: true }),
      });
      const enqData = await enq.json();
      if (!enqData.ok) {
        setMessage(enqData.error || "No se pudo encolar identity_inspect");
        return;
      }
      setMessage(`identity_inspect encolado (${enqData.enqueued?.length || 0}). Espere ~2 min…`);
      await new Promise((r) => setTimeout(r, 90000));
    }
    const res = await fetch("/api/admin/identity/compare", {
      method: "POST",
      headers: { ...headers(), "Content-Type": "application/json" },
      body: JSON.stringify({ station_codes: codes, enqueue: false }),
    });
    const data = await res.json();
    if (!data.ok) {
      setMessage(data.error || "Comparación falló");
      return;
    }
    const critical = (data.findings || []).filter((f: { severity: string }) => f.severity === "critical");
    const summary =
      critical.length > 0
        ? `Identidad: ${critical.length} hallazgo(s) crítico(s) — ver consola`
        : `Identidad: sin duplicados críticos (${codes.join(", ")})`;
    console.info("identity-compare", data);
    setMessage(summary);
    await refresh();
  };

  const enqueue = async (
    codes: string[],
    kind: string,
    payload: Record<string, string> = {},
    opts?: { allowProtectedOta?: boolean },
  ) => {
    const normalized = codes.map((c) => c.toUpperCase());
    let allowProtectedOta = Boolean(opts?.allowProtectedOta);

    if (kind === "ota_update") {
      const protectedHits = normalized.filter((c) => isOtaProtectedStation(c));

      if (protectedHits.length && !allowProtectedOta) {
        const list = protectedHits.join(", ");
        const authorized = window.confirm(
          `AUTORIZACIÓN ADMINISTRATIVA — OTA EN ESTACIÓN PROTEGIDA\n\n` +
            `Las siguientes estaciones están en la lista de protección (piloto / estabilidad): ${list}.\n\n` +
            `Solo proceda si HQ autorizó explícitamente esta actualización.\n\n` +
            `¿Confirmar encolado de OTA con allow_protected_ota?`,
        );
        if (!authorized) {
          setMessage(`OTA no encolada: ${list} protegida(s) sin confirmación admin.`);
          return;
        }
        allowProtectedOta = true;
      }

      if (normalized.length > 1) {
        if (!window.confirm(`¿Encolar OTA en ${normalized.length} estaciones?`)) return;
      }
    }

    const res = await fetch("/api/admin/commands", {
      method: "POST",
      headers: { ...headers(), "Content-Type": "application/json" },
      body: JSON.stringify({
        kind,
        payload,
        station_codes: normalized,
        idempotency_key: `${kind}-${Date.now()}`,
        actor: "dashboard",
        ...(kind === "ota_update" && allowProtectedOta ? { allow_protected_ota: true } : {}),
      }),
    });
    const data = await res.json();
    if (!data.ok) setMessage(data.error || "falló");
    else {
      const skipDetail = formatSkippedCommands(data.skipped || []);
      const created = data.commands?.length || 0;
      if (created && skipDetail) {
        setMessage(`OTA encolada: ${created}. Omitidas: ${skipDetail}`);
      } else if (skipDetail && !created) {
        setMessage(`OTA no encolada. Omitidas: ${skipDetail}`);
      } else {
        setMessage(`${kind} encolado: ${created}${data.target_version ? ` → v${data.target_version}` : ""}`);
      }
    }
    await refresh();
  };

  const cancelPending = async (station: string) => {
    if (!window.confirm(`¿Cancelar órdenes pendientes en ${station}? (requiere admin)`)) return;
    const res = await fetch("/api/admin/commands/cancel", {
      method: "POST",
      headers: { ...headers(), "Content-Type": "application/json" },
      body: JSON.stringify({
        station_codes: [station],
        reason: "cancelación autorizada HQ",
        actor: "dashboard",
      }),
    });
    const data = await res.json();
    setMessage(data.ok ? `Canceladas: ${data.cancelled}` : data.error || "falló");
    await refresh();
  };

  const pendingFor = (code: string) =>
    commands.filter((c) => c.station_code === code && ["pending", "leased", "deferred"].includes(c.status));

  const formatHb = (s: string | null) => {
    if (!s) return "—";
    try {
      return new Date(s).toLocaleString();
    } catch {
      return s;
    }
  };

  const updatedLabel = lastUpdated
    ? `Actualizado ${lastUpdated.toLocaleTimeString()}`
    : "Sin datos — introduzca clave y actualice";

  return (
    <main
      style={{
        fontFamily: "'Segoe UI', system-ui, sans-serif",
        margin: "0 auto",
        maxWidth: 1180,
        padding: "1.25rem 1rem 3rem",
        background: C.bg,
        color: C.text,
        minHeight: "100vh",
      }}
    >
      <header
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "flex-end",
          justifyContent: "space-between",
          gap: 12,
          marginBottom: "1.25rem",
          paddingBottom: "1rem",
          borderBottom: `2px solid ${C.primary}`,
        }}
      >
        <div>
          <h1 style={{ margin: 0, fontSize: "1.65rem", color: C.text, fontWeight: 700 }}>TC-LAB Fleet Central</h1>
          <p style={{ margin: "0.35rem 0 0", color: C.muted, fontSize: "0.95rem" }}>
            TechCorp · OTA por cola HTTPS · Piloto LAB
          </p>
        </div>
        <span
          style={{
            background: C.primarySoft,
            color: C.primary,
            padding: "8px 14px",
            borderRadius: 8,
            fontSize: "0.9rem",
            fontWeight: 600,
            border: `1px solid ${C.border}`,
          }}
        >
          {loading ? "Sincronizando…" : updatedLabel}
        </span>
      </header>

      <section style={card}>
        <label style={{ fontSize: "0.9rem", fontWeight: 600 }}>
          Clave administrativa
          <input
            type="password"
            style={input}
            value={adminKey}
            onChange={(e) => {
              const v = e.target.value;
              setAdminKey(v);
              sessionStorage.setItem("fleet_admin_key", v.trim());
            }}
          />
        </label>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 12, alignItems: "center" }}>
          <button type="button" style={btnPrimary} onClick={() => void refresh()} disabled={!keyTrimmed || loading}>
            {loading ? "Cargando…" : "Actualizar ahora"}
          </button>
          <button
            type="button"
            style={btnGhost}
            disabled={!keyTrimmed}
            title="Encola identity_inspect en LAB-005 y LAB-006 y compara huellas"
            onClick={() => void compareIdentity(["LAB-005", "LAB-006"], true)}
          >
            Conciliar 005+006
          </button>
          <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: "0.9rem", color: C.muted }}>
            <input type="checkbox" checked={autoRefresh} onChange={(e) => setAutoRefresh(e.target.checked)} />
            Auto cada 2 min
          </label>
          <select value={selectedStation} onChange={(e) => setSelectedStation(e.target.value)} style={select}>
            <option value="">Todas las colas</option>
            {stations.map((s) => (
              <option key={s.station_code} value={s.station_code}>
                {s.station_code}
              </option>
            ))}
          </select>
        </div>
        {message ? (
          <p style={{ marginTop: 10, color: C.primary, fontSize: "0.9rem", fontWeight: 500 }}>{message}</p>
        ) : null}
      </section>

      <section>
        <h2 style={sectionTitle}>
          <IconStation /> Inventario
        </h2>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))",
            gap: 14,
          }}
        >
          {stations.map((s) => {
            const pending = pendingFor(s.station_code).length;
            return (
              <article key={s.station_code} style={stationCard}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                  <div>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <IconStation />
                      <strong style={{ fontSize: "1.15rem" }}>{s.station_code}</strong>
                    </div>
                    <p style={{ margin: "6px 0 0", fontSize: "0.85rem", color: C.muted }}>
                      TOOL: {s.tool_number || "—"}
                    </p>
                  </div>
                  {(() => {
                    const conn =
                      s.connection_status || (s.online ? "ONLINE" : "OFFLINE");
                    const warn = conn === "TELEMETRIA_INCOMPLETA";
                    const ok = conn === "ONLINE";
                    return (
                      <span
                        style={{
                          padding: "4px 10px",
                          borderRadius: 20,
                          fontSize: "0.7rem",
                          fontWeight: 700,
                          background: ok ? C.successBg : warn ? C.warningBg : C.dangerBg,
                          color: ok ? C.success : warn ? C.warning : C.danger,
                        }}
                        title={warn ? "Heartbeat reciente pero telemetría incompleta" : undefined}
                      >
                        {conn}
                      </span>
                    );
                  })()}
                </div>
                <dl
                  style={{
                    display: "grid",
                    gridTemplateColumns: "1fr 1fr",
                    gap: "8px 12px",
                    margin: "14px 0",
                    fontSize: "0.88rem",
                  }}
                >
                  <div>
                    <dt style={dt}>Versión</dt>
                    <dd style={dd}>{s.installed_version || "—"}</dd>
                  </div>
                  <div>
                    <dt style={dt}>Objetivo</dt>
                    <dd style={dd}>{s.target_version || "—"}</dd>
                  </div>
                  <div>
                    <dt style={dt}>LAN</dt>
                    <dd style={dd}>
                      {s.bench_layout || "—"}/{s.port_count}
                    </dd>
                  </div>
                  <div>
                    <dt style={dt}>Cola</dt>
                    <dd style={dd}>{pending}</dd>
                  </div>
                </dl>
                <p style={{ margin: 0, fontSize: "0.78rem", color: C.muted }}>HB: {formatHb(s.last_heartbeat_at)}</p>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 12 }}>
                  <button
                    type="button"
                    style={btnGhost}
                    disabled={!keyTrimmed}
                    onClick={() => void enqueue([s.station_code], "identity_inspect")}
                    title="Huella, LAB/TOOL, hardware, LAN (solo lectura)"
                  >
                    ID
                  </button>
                  <button
                    type="button"
                    style={btnGhost}
                    disabled={!keyTrimmed}
                    onClick={() => void enqueue([s.station_code], "diagnostics")}
                  >
                    Diag
                  </button>
                  <button
                    type="button"
                    style={btnGhost}
                    disabled={!keyTrimmed}
                    onClick={() => void enqueue([s.station_code], "ota_update")}
                  >
                    OTA
                  </button>
                  <button
                    type="button"
                    style={btnGhost}
                    disabled={!keyTrimmed}
                    onClick={() => void enqueue([s.station_code], "lan_autoconfig", { layout: "8lan" })}
                  >
                    8 LAN
                  </button>
                  <button
                    type="button"
                    style={btnGhost}
                    disabled={!keyTrimmed}
                    onClick={() => void enqueue([s.station_code], "fleet_sync_modules")}
                    title="Repara el agente con los módulos de release/1.3.3 (no cambia la versión instalada)"
                  >
                    Sync
                  </button>
                  {pending > 0 ? (
                    <button
                      type="button"
                      style={btnDanger}
                      disabled={!keyTrimmed}
                      onClick={() => void cancelPending(s.station_code)}
                    >
                      Cancelar cola
                    </button>
                  ) : null}
                </div>
              </article>
            );
          })}
        </div>
        {stations.length === 0 ? (
          <p style={{ color: C.muted, fontSize: "0.9rem" }}>No hay estaciones enroladas o falta clave válida.</p>
        ) : null}
      </section>

      <section style={{ ...card, marginTop: 18 }}>
        <h2 style={{ ...sectionTitle, marginTop: 0 }}>Cola de instrucciones</h2>
        <div style={{ overflowX: "auto" }}>
          <table style={table}>
            <thead>
              <tr>
                <th style={th}> </th>
                <th style={th}>Estación</th>
                <th style={th}>Tipo</th>
                <th style={th}>Estado</th>
                <th style={th}>Creado</th>
                <th style={th}>Error</th>
              </tr>
            </thead>
            <tbody>
              {cmdSlice.map((c) => {
                const st = statusStyle(c.status);
                const summary = commandSummary(c).slice(0, 72) || "—";
                const detail = commandDetail(c);
                return (
                  <tr key={c.id}>
                    <td style={td}>
                      <IconKind kind={c.kind} />
                    </td>
                    <td style={td}>{c.station_code}</td>
                    <td style={td}>{c.kind}</td>
                    <td style={td}>
                      <span
                        style={{
                          padding: "2px 8px",
                          borderRadius: 6,
                          fontSize: "0.8rem",
                          fontWeight: 600,
                          background: st.bg,
                          color: st.color,
                        }}
                      >
                        {c.status}
                      </span>
                    </td>
                    <td style={{ ...td, fontSize: "0.82rem", whiteSpace: "nowrap" }}>{formatHb(c.created_at)}</td>
                    <td style={{ ...td, fontSize: "0.82rem", color: C.danger, maxWidth: 320 }}>
                      {detail ? (
                        <details>
                          <summary style={{ cursor: "pointer" }}>{summary}</summary>
                          <pre
                            style={{
                              margin: "6px 0 0",
                              padding: 8,
                              maxHeight: 220,
                              overflow: "auto",
                              whiteSpace: "pre-wrap",
                              overflowWrap: "anywhere",
                              borderRadius: 6,
                              background: C.bg,
                              color: C.text,
                              fontSize: "0.75rem",
                            }}
                          >
                            {detail}
                          </pre>
                        </details>
                      ) : (
                        summary
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <Paginator
          page={cmdPage}
          totalPages={cmdTotalPages}
          onPage={setCmdPage}
          label={`${commands.length} instrucciones`}
        />
      </section>

      <section style={{ ...card, marginTop: 18 }}>
        <h2 style={{ ...sectionTitle, marginTop: 0 }}>Auditoría reciente</h2>
        <div style={{ overflowX: "auto" }}>
          <table style={table}>
            <thead>
              <tr>
                <th style={th}>Hora</th>
                <th style={th}>Actor</th>
                <th style={th}>Acción</th>
                <th style={th}>Estación</th>
              </tr>
            </thead>
            <tbody>
              {auditSlice.map((a) => (
                <tr key={a.id}>
                  <td style={{ ...td, fontSize: "0.82rem", whiteSpace: "nowrap" }}>{formatHb(a.at)}</td>
                  <td style={td}>{a.actor}</td>
                  <td style={td}>
                    <code style={{ fontSize: "0.85rem", background: "#f1f5f9", padding: "2px 6px", borderRadius: 4 }}>
                      {a.action}
                    </code>
                  </td>
                  <td style={td}>{a.station_code}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Paginator
          page={auditPage}
          totalPages={auditTotalPages}
          onPage={setAuditPage}
          label={`${audit.length} eventos`}
        />
      </section>
    </main>
  );
}

const card: React.CSSProperties = {
  background: C.surface,
  borderRadius: 12,
  padding: "1.1rem 1.15rem",
  marginBottom: "1rem",
  border: `1px solid ${C.border}`,
  boxShadow: C.shadow,
};

const stationCard: React.CSSProperties = {
  ...card,
  marginBottom: 0,
};

const input: React.CSSProperties = {
  display: "block",
  width: "100%",
  maxWidth: 420,
  marginTop: 6,
  padding: "10px 12px",
  borderRadius: 8,
  border: `1px solid ${C.border}`,
  background: "#fafbfc",
  color: C.text,
  fontSize: "0.95rem",
};

const select: React.CSSProperties = {
  padding: "8px 12px",
  borderRadius: 8,
  border: `1px solid ${C.border}`,
  background: C.surface,
  color: C.text,
  fontSize: "0.9rem",
};

const btnBase: React.CSSProperties = {
  padding: "8px 14px",
  borderRadius: 8,
  border: "none",
  cursor: "pointer",
  fontWeight: 600,
  fontSize: "0.85rem",
};

const btnPrimary: React.CSSProperties = { ...btnBase, background: C.primary, color: "#fff" };
const btnGhost: React.CSSProperties = {
  ...btnBase,
  background: "#f1f5f9",
  color: C.text,
  border: `1px solid ${C.border}`,
  padding: "6px 10px",
};
const btnDanger: React.CSSProperties = {
  ...btnBase,
  background: C.danger,
  color: "#fff",
  padding: "6px 10px",
};

const sectionTitle: React.CSSProperties = {
  margin: "0 0 12px",
  fontSize: "1.05rem",
  fontWeight: 700,
  display: "flex",
  alignItems: "center",
  gap: 8,
  color: C.text,
};

const dt: React.CSSProperties = { margin: 0, color: C.muted, fontSize: "0.75rem", fontWeight: 600 };
const dd: React.CSSProperties = { margin: "2px 0 0", fontWeight: 600 };

const table: React.CSSProperties = { width: "100%", borderCollapse: "collapse", fontSize: "0.9rem" };
const th: React.CSSProperties = {
  textAlign: "left",
  padding: "10px 8px",
  borderBottom: `2px solid ${C.border}`,
  color: C.muted,
  fontSize: "0.8rem",
  fontWeight: 700,
  textTransform: "uppercase",
  letterSpacing: "0.02em",
};
const td: React.CSSProperties = {
  padding: "10px 8px",
  borderBottom: `1px solid ${C.border}`,
  verticalAlign: "middle",
};
