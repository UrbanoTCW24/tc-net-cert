"use client";

import { useCallback, useEffect, useState } from "react";

type Station = {
  station_code: string;
  tool_number: string;
  installed_version: string;
  target_version: string;
  bench_layout: string;
  port_count: number;
  online: boolean;
  last_heartbeat_at: string | null;
  management_mac: string;
};

type FleetCommand = {
  id: string;
  station_code: string;
  kind: string;
  status: string;
  error_message: string;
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

const styles = {
  page: {
    fontFamily: "'Segoe UI', system-ui, sans-serif",
    margin: "0 auto",
    maxWidth: 1100,
    padding: "1.5rem 1rem 3rem",
    background: "#0f1419",
    color: "#e8eaed",
    minHeight: "100vh",
  } as const,
  header: {
    borderBottom: "2px solid #1e88e5",
    paddingBottom: "1rem",
    marginBottom: "1.25rem",
  } as const,
  title: { margin: 0, fontSize: "1.75rem", color: "#fff" } as const,
  subtitle: { margin: "0.35rem 0 0", color: "#9aa0a6", fontSize: "0.95rem" } as const,
  card: {
    background: "#1a2332",
    borderRadius: 8,
    padding: "1rem",
    marginBottom: "1rem",
    border: "1px solid #2a3544",
  } as const,
  input: {
    width: "100%",
    marginTop: 6,
    padding: 10,
    borderRadius: 6,
    border: "1px solid #3c4a5c",
    background: "#0f1419",
    color: "#fff",
  } as const,
  btn: {
    padding: "8px 14px",
    borderRadius: 6,
    border: "none",
    cursor: "pointer",
    fontWeight: 600,
    fontSize: "0.9rem",
  } as const,
  btnPrimary: { background: "#1e88e5", color: "#fff" } as const,
  btnDanger: { background: "#c62828", color: "#fff" } as const,
  btnGhost: { background: "#2a3544", color: "#e8eaed" } as const,
  online: { color: "#4caf50", fontWeight: 700 } as const,
  offline: { color: "#ef5350", fontWeight: 700 } as const,
  table: { width: "100%", borderCollapse: "collapse" as const, fontSize: "0.9rem" },
  th: { textAlign: "left" as const, padding: "8px 6px", borderBottom: "1px solid #3c4a5c", color: "#9aa0a6" },
  td: { padding: "10px 6px", borderBottom: "1px solid #2a3544", verticalAlign: "middle" as const },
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

  const keyTrimmed = adminKey.trim();
  const headers = useCallback(() => ({ "x-fleet-admin-key": keyTrimmed }), [keyTrimmed]);

  const refresh = useCallback(async () => {
    if (!keyTrimmed) return;
    setLoading(true);
    try {
      const [stRes, cmdRes, audRes] = await Promise.all([
        fetch("/api/admin/stations", { headers: headers() }),
        fetch(`/api/admin/commands?limit=80${selectedStation ? `&station=${selectedStation}` : ""}`, {
          headers: headers(),
        }),
        fetch("/api/admin/audit?limit=25", { headers: headers() }),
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
      setMessage(`Actualizado ${new Date().toLocaleTimeString()}`);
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
    const t = setInterval(() => void refresh(), 30_000);
    return () => clearInterval(t);
  }, [keyTrimmed, autoRefresh, refresh]);

  const enqueue = async (codes: string[], kind: string, payload: Record<string, string> = {}) => {
    if (kind === "ota_update" && codes.length > 1) {
      if (!window.confirm(`¿Encolar OTA en ${codes.length} estaciones?`)) return;
    }
    const res = await fetch("/api/admin/commands", {
      method: "POST",
      headers: { ...headers(), "Content-Type": "application/json" },
      body: JSON.stringify({
        kind,
        payload,
        station_codes: codes,
        idempotency_key: `${kind}-${Date.now()}`,
        actor: "dashboard",
      }),
    });
    const data = await res.json();
    if (!data.ok) setMessage(data.error || "falló");
    else {
      const skip = data.skipped?.length ? ` (${data.skipped.length} omitidas)` : "";
      setMessage(`${kind} encolado: ${data.commands?.length || 0}${skip}`);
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

  return (
    <main style={styles.page}>
      <header style={styles.header}>
        <h1 style={styles.title}>TC-LAB Fleet Central</h1>
        <p style={styles.subtitle}>TechCorp · Administración OTA por cola HTTPS · Sin SSH post-enrolamiento</p>
      </header>

      <section style={styles.card}>
        <label>
          Clave administrativa
          <input
            type="password"
            style={styles.input}
            value={adminKey}
            onChange={(e) => {
              const v = e.target.value;
              setAdminKey(v);
              sessionStorage.setItem("fleet_admin_key", v.trim());
            }}
          />
        </label>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 12 }}>
          <button
            type="button"
            style={{ ...styles.btn, ...styles.btnPrimary }}
            onClick={() => void refresh()}
            disabled={!keyTrimmed || loading}
          >
            {loading ? "Cargando…" : "Actualizar inventario"}
          </button>
          <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: "0.9rem" }}>
            <input type="checkbox" checked={autoRefresh} onChange={(e) => setAutoRefresh(e.target.checked)} />
            Auto 30s
          </label>
          <select
            value={selectedStation}
            onChange={(e) => setSelectedStation(e.target.value)}
            style={{ ...styles.input, width: "auto", marginTop: 0 }}
          >
            <option value="">Todas las colas</option>
            {stations.map((s) => (
              <option key={s.station_code} value={s.station_code}>
                {s.station_code}
              </option>
            ))}
          </select>
        </div>
        {message ? <p style={{ marginTop: 10, color: "#90caf9" }}>{message}</p> : null}
      </section>

      <section style={styles.card}>
        <h2 style={{ margin: "0 0 12px", fontSize: "1.1rem" }}>Inventario</h2>
        <table style={styles.table}>
          <thead>
            <tr>
              <th style={styles.th}>Estación</th>
              <th style={styles.th}>TOOL</th>
              <th style={styles.th}>Estado</th>
              <th style={styles.th}>Versión</th>
              <th style={styles.th}>Objetivo</th>
              <th style={styles.th}>LAN</th>
              <th style={styles.th}>Último heartbeat</th>
              <th style={styles.th}>Cola</th>
              <th style={styles.th}>Acción</th>
            </tr>
          </thead>
          <tbody>
            {stations.map((s) => (
              <tr key={s.station_code}>
                <td style={styles.td}>{s.station_code}</td>
                <td style={styles.td}>{s.tool_number || "—"}</td>
                <td style={styles.td}>
                  <span style={s.online ? styles.online : styles.offline}>{s.online ? "ONLINE" : "OFFLINE"}</span>
                </td>
                <td style={styles.td}>{s.installed_version || "—"}</td>
                <td style={styles.td}>{s.target_version || "—"}</td>
                <td style={styles.td}>
                  {s.bench_layout || "—"}/{s.port_count}
                </td>
                <td style={{ ...styles.td, fontSize: "0.8rem" }}>{formatHb(s.last_heartbeat_at)}</td>
                <td style={styles.td}>{pendingFor(s.station_code).length}</td>
                <td style={styles.td}>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                    <button
                      type="button"
                      style={{ ...styles.btn, ...styles.btnGhost, padding: "4px 8px" }}
                      disabled={!keyTrimmed}
                      onClick={() => void enqueue([s.station_code], "diagnostics")}
                    >
                      Diag
                    </button>
                    <button
                      type="button"
                      style={{ ...styles.btn, ...styles.btnGhost, padding: "4px 8px" }}
                      disabled={!keyTrimmed}
                      onClick={() => void enqueue([s.station_code], "ota_update")}
                    >
                      OTA
                    </button>
                    <button
                      type="button"
                      style={{ ...styles.btn, ...styles.btnGhost, padding: "4px 8px" }}
                      disabled={!keyTrimmed}
                      onClick={() => void enqueue([s.station_code], "lan_autoconfig", { layout: "8lan" })}
                    >
                      8 LAN
                    </button>
                    {pendingFor(s.station_code).length > 0 ? (
                      <button
                        type="button"
                        style={{ ...styles.btn, ...styles.btnDanger, padding: "4px 8px" }}
                        disabled={!keyTrimmed}
                        onClick={() => void cancelPending(s.station_code)}
                      >
                        Cancelar cola
                      </button>
                    ) : null}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section style={styles.card}>
        <h2 style={{ margin: "0 0 12px", fontSize: "1.1rem" }}>Cola de instrucciones</h2>
        <table style={styles.table}>
          <thead>
            <tr>
              <th style={styles.th}>Estación</th>
              <th style={styles.th}>Tipo</th>
              <th style={styles.th}>Estado</th>
              <th style={styles.th}>Creado</th>
              <th style={styles.th}>Error</th>
            </tr>
          </thead>
          <tbody>
            {commands.slice(0, 40).map((c) => (
              <tr key={c.id}>
                <td style={styles.td}>{c.station_code}</td>
                <td style={styles.td}>{c.kind}</td>
                <td style={styles.td}>{c.status}</td>
                <td style={{ ...styles.td, fontSize: "0.8rem" }}>{formatHb(c.created_at)}</td>
                <td style={{ ...styles.td, fontSize: "0.8rem", color: "#ef9a9a" }}>
                  {c.error_message?.slice(0, 80) || "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section style={styles.card}>
        <h2 style={{ margin: "0 0 12px", fontSize: "1.1rem" }}>Auditoría reciente</h2>
        <table style={styles.table}>
          <thead>
            <tr>
              <th style={styles.th}>Hora</th>
              <th style={styles.th}>Actor</th>
              <th style={styles.th}>Acción</th>
              <th style={styles.th}>Estación</th>
            </tr>
          </thead>
          <tbody>
            {audit.map((a) => (
              <tr key={a.id}>
                <td style={{ ...styles.td, fontSize: "0.8rem" }}>{formatHb(a.at)}</td>
                <td style={styles.td}>{a.actor}</td>
                <td style={styles.td}>{a.action}</td>
                <td style={styles.td}>{a.station_code}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </main>
  );
}