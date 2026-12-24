import { createRequire } from "node:module";
const require = createRequire(
  new URL("../../src/netatlas/web/package.json", import.meta.url),
);
const { defineConfig } = require("@playwright/test");

export default defineConfig({
  testDir: ".",
  testMatch: "**/*.spec.mjs",
  workers: 1,
  timeout: 30000,
  reporter: "list",
  use: {
    browserName: "chromium",
    viewport: { width: 1440, height: 1000 },
    serviceWorkers: "block",
    launchOptions: {
      ...(process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH
        ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH }
        : {}),
      args: [
        "--disable-background-networking",
        "--disable-component-update",
        "--disable-domain-reliability",
        "--disable-sync",
        "--no-first-run",
        "--metrics-recording-only",
        "--disable-features=MediaRouter,OptimizationHints,AutofillServerCommunication",
        "--host-resolver-rules=MAP * ~NOTFOUND",
      ],
    },
  },
});
