import { test, expect } from "@playwright/test";

// API simulada: estas pruebas no envían órdenes reales a ninguna estación.
const ago = (minutes: number) => new Date(Date.now() - minutes * 60000).toISOString();
const station = (code: string) => ({
  station_code: code, tool_number: "TOOL-002", installed_version: "1.3.11", target_version: "1.3.11",
  bench_layout: "8lan", port_count: 8, online: true, connection_status: "ONLINE",
  last_heartbeat_at: ago(1), management_mac: "",
});
const command = (id: string, kind: string, status: string, minutes: number, extra = {}) => ({
  id, station_code: "LAB-006", kind, status, error_message: "", created_at: ago(minutes), updated_at: ago(minutes), result: null, ...extra,
});

test("Sync encola la reparación y los fallos muestran su detalle", async ({ page }) => {
  const posted: Record<string, unknown>[] = [];
  await page.route("**/api/admin/**", async (route) => {
    const req = route.request();
    if (req.method() === "POST") {
      posted.push(req.postDataJSON());
      return route.fulfill({ json: { ok: true, commands: [{ id: "new" }], skipped: [] } });
    }
    if (req.url().includes("/stations")) return route.fulfill({ json: { ok: true, stations: [station("LAB-005"), station("LAB-006")] } });
    if (req.url().includes("/audit")) return route.fulfill({ json: { ok: true, audit: [] } });
    return route.fulfill({ json: { ok: true, commands: [
      command("a", "ota_update", "leased", 65),
      command("b", "ota_update", "leased", 2),
      command("c", "fleet_sync_modules", "failed", 5, { error_message: "fleet_sync_modules falló", result: { exit_code: 2, stdout_tail: "" } }),
      command("d", "fleet_sync_modules", "failed", 6, { error_message: "parcial", result: { errors: ["fleet/idle_guard.py:HTTP 404"] } }),
      command("e", "ota_update", "completed", 9, { result: { exit_code: 0, stdout_tail: "Actualización aplicada." } }),
    ] } });
  });

  await page.goto("/");
  await page.locator('input[type="password"]').fill("clave-de-prueba");
  await page.getByRole("button", { name: "Actualizar ahora" }).click();

  const row = (i: number) => page.locator("table").first().locator("tbody tr").nth(i);
  await expect(row(0)).toContainText("Sin respuesta del agente (65 min");
  await expect(row(1)).not.toContainText("Sin respuesta");
  await row(2).locator("summary").click();
  await expect(row(2).locator("pre")).toHaveText("Código de salida: 2, sin ninguna salida");
  await row(3).locator("summary").click();
  await expect(row(3).locator("pre")).toContainText("fleet/idle_guard.py:HTTP 404");
  await expect(row(4).locator("details")).toHaveCount(0);

  if (process.env.FLEET_E2E_SHOT) await page.screenshot({ path: process.env.FLEET_E2E_SHOT, fullPage: true });

  await page.locator("article", { hasText: "LAB-006" }).getByRole("button", { name: "Sync" }).click();
  await expect.poll(() => posted.length).toBe(1);
  expect(posted[0]).toMatchObject({ kind: "fleet_sync_modules", station_codes: ["LAB-006"] });
  expect(posted[0]).not.toHaveProperty("allow_protected_ota");
});
