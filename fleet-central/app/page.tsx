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
};

export default function FleetDashboard() {
  const [adminKey, setAdminKey] = useState("");
  const [stations, setStations] = useState<Station[]>([]);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  const keyTrimmed = adminKey.trim();

  const headers = useCallback(() => ({ "x-fleet-admin-key": keyTrimmed }), [keyTrimmed]);

  const refresh = useCallback(async () => {
    if (!keyTrimmed) return;
    setLoading(true);
    const res = await fetch("/api/admin/stations", { headers: headers() });
    const data = await res.json();
    setLoading(false);
    if (!data.ok) {
      setMessage(data.error || "Error cargando inventario");
      return;
    }
    setStations(data.stations || []);
    setMessage(`Actualizado: ${new Date().toLocaleTimeString()}`);
  }, [keyTrimmed, headers]);

  useEffect(() => {
    const saved = sessionStorage.getItem("fleet_admin_key");
    if (saved) setAdminKey(saved.trim());
  }, []);

  const enqueue = async (codes: string[], kind: string, payload: Record<string, string> = {}) => {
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
    setMessage(data.ok ? `${kind} encolado` : data.error || "falló");
    await refresh();
  };

  const enqueueOta = async (codes: string[]) => {
    await enqueue(codes, "ota_update");
  };

  return (
    <main style={{ fontFamily: "system-ui", margin: "2rem auto", maxWidth: 960, padding: "0 1rem" }}>
      <h1>TC-LAB Fleet Central</h1>
      <p>Administración OTA por cola HTTPS (sin SSH). Clave solo en sesión del navegador.</p>

      <label style={{ display: "block", marginBottom: "1rem" }}>
        Clave administrativa
        <input
          type="password"
          value={adminKey}
          onChange={(e) => {
            const v = e.target.value;
            setAdminKey(v);
            sessionStorage.setItem("fleet_admin_key", v.trim());
          }}
          style={{ display: "block", width: "100%", marginTop: 4, padding: 8 }}
        />
      </label>

      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
        <button type="button" onClick={refresh} disabled={!keyTrimmed || loading}>
          Actualizar inventario
        </button>
        <button
          type="button"
          disabled={!keyTrimmed}
          onClick={() => enqueueOta(stations.map((s) => s.station_code))}
        >
          OTA masiva (manifiesto piloto)
        </button>
      </div>

      {message ? <p>{message}</p> : null}

      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr>
            <th align="left">Estación</th>
            <th align="left">TOOL</th>
            <th align="left">Online</th>
            <th align="left">Versión</th>
            <th align="left">Objetivo</th>
            <th align="left">LAN</th>
            <th align="left">Acción</th>
          </tr>
        </thead>
        <tbody>
          {stations.map((s) => (
            <tr key={s.station_code} style={{ borderTop: "1px solid #ddd" }}>
              <td>{s.station_code}</td>
              <td>{s.tool_number}</td>
              <td>{s.online ? "sí" : "no"}</td>
              <td>{s.installed_version}</td>
              <td>{s.target_version || "—"}</td>
              <td>
                {s.bench_layout}/{s.port_count}
              </td>
              <td style={{ display: "flex", gap: 4 }}>
                <button type="button" disabled={!keyTrimmed} onClick={() => enqueueOta([s.station_code])}>
                  OTA
                </button>
                <button type="button" disabled={!keyTrimmed} onClick={() => enqueue([s.station_code], "diagnostics")}>
                  Diag
                </button>
                <button
                  type="button"
                  disabled={!keyTrimmed}
                  onClick={() => enqueue([s.station_code], "lan_autoconfig", { layout: "8lan" })}
                >
                  8 LAN
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </main>
  );
}