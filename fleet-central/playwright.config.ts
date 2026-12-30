import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "tests",
  timeout: 60000,
  use: {
    baseURL: process.env.FLEET_E2E_BASE_URL || "https://fleet-central-seven.vercel.app",
  },
});