import { defineConfig } from "@playwright/test";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const prototypeDirectory = dirname(fileURLToPath(import.meta.url));
const repositoryRoot = resolve(prototypeDirectory, "../../..");

export default defineConfig({
  testDir: ".",
  testMatch: "prototype.spec.mjs",
  timeout: 30_000,
  use: {
    baseURL: "http://127.0.0.1:8807",
    screenshot: "only-on-failure",
  },
  webServer: {
    command: "python3 -m http.server 8807 --bind 127.0.0.1",
    cwd: repositoryRoot,
    url: "http://127.0.0.1:8807/prototype/archive/desktop-review-grid-detail-2026-07-27/",
    reuseExistingServer: !process.env.CI,
    timeout: 10_000,
  },
});
