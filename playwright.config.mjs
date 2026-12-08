import { defineConfig } from '@playwright/test';

// Tests own port 8799 (production console owns 8765, the shell 8766). On 8765
// with reuseExistingServer the suite silently tested the PRODUCTION checkout's
// code instead of this tree's — discovered 2026-07-21 when a green run turned
// out to have exercised none of the edits under test. A dedicated port plus
// reuse:false guarantees every run boots THIS tree's serve.py.
export default defineConfig({
  testDir: 'tests',
  timeout: 30_000,
  use: { baseURL: 'http://127.0.0.1:8799' },
  webServer: {
    command: 'PORT=8799 bash serve.sh',
    url: 'http://127.0.0.1:8799/',
    reuseExistingServer: false,
    timeout: 15_000,
  },
});
