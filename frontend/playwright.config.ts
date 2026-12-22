import { defineConfig } from "@playwright/test";

// Needs the API (python backend/run.py) and the web app (npm run build && npm start) running.
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 90_000,
  use: { baseURL: "http://localhost:3000", channel: process.env.BROWSER_CHANNEL ?? "msedge", screenshot: "only-on-failure" },
});
