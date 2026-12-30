import { test, expect } from "@playwright/test";
import fs from "fs";
import path from "path";

function loadAdminKey(): string {
  const vault = path.join(__dirname, "..", ".secrets", "CREDENTIALS-VAULT.local");
  if (!fs.existsSync(vault)) throw new Error("Missing .secrets/CREDENTIALS-VAULT.local — run configure-vercel-production.ps1");
  const text = fs.readFileSync(vault, "utf8");
  const m = text.match(/^FLEET_ADMIN_API_KEY=(.+)$/m);
  if (!m) throw new Error("FLEET_ADMIN_API_KEY not in vault");
  return m[1].trim();
}

const base = process.env.FLEET_E2E_BASE_URL || "https://fleet-central-seven.vercel.app";

test.describe("TC-LAB Fleet Central platform", () => {
  test("dashboard loads", async ({ page }) => {
    await page.goto(base);
    await expect(page.getByRole("heading", { name: /TC-LAB Fleet Central/i })).toBeVisible();
  });

  test("admin API rejects missing key", async ({ request }) => {
    const res = await request.get(`${base}/api/admin/stations`);
    expect(res.status()).toBe(401);
    const body = await res.json();
    expect(body.ok).toBeFalsy();
  });

  test("admin API accepts vault key and returns inventory", async ({ request }) => {
    const key = loadAdminKey();
    const res = await request.get(`${base}/api/admin/stations`, {
      headers: { "x-fleet-admin-key": key },
    });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.ok).toBe(true);
    expect(Array.isArray(body.stations)).toBe(true);
  });

  test("dashboard refresh with admin key", async ({ page }) => {
    const key = loadAdminKey();
    await page.goto(base);
    await page.getByLabel(/Clave administrativa/i).fill(key);
    await page.getByRole("button", { name: /Actualizar inventario/i }).click();
    await expect(page.getByText(/Actualizado:/i)).toBeVisible({ timeout: 15000 });
  });
});