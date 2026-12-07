import { defineConfig, devices } from '@playwright/test';
import path from 'node:path';
import { tmpdir } from 'node:os';
import { randomUUID } from 'node:crypto';

const repo = process.cwd();
const runId = process.env.SOLAR_E2E_RUN_ID || randomUUID();
const apiPort = Number(process.env.SOLAR_E2E_API_PORT || 8000);
const uiPort = Number(process.env.SOLAR_E2E_UI_PORT || 5173);
const apiBaseUrl = `http://127.0.0.1:${apiPort}/api`;
const e2eUploadDir = path.join(tmpdir(), `solar-inspect-playwright-uploads-${runId}`);
process.env.SOLAR_E2E_RUN_ID = runId;
process.env.SOLAR_E2E_DB_NAME = `solar_inspect_playwright_${runId.replaceAll('-', '')}`;
process.env.SOLAR_E2E_UPLOAD_DIR = e2eUploadDir;
process.env.SOLAR_E2E_API_BASE_URL = apiBaseUrl;
const python = process.platform === 'win32'
  ? path.join(repo, 'backend', '.venv', 'Scripts', 'python.exe')
  : path.join(repo, 'backend', '.venv', 'bin', 'python');

export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  outputDir: path.join(tmpdir(), `solar-inspect-playwright-results-${runId}`),
  reporter: 'list',
  globalTeardown: './tests/e2e/global-teardown.js',
  use: {
    baseURL: `http://127.0.0.1:${uiPort}`,
    ...devices['Desktop Chrome'],
    headless: true,
    trace: 'on',
    screenshot: 'only-on-failure',
  },
  webServer: [
    {
      command: `"${python}" -m uvicorn main:app --host 127.0.0.1 --port ${apiPort}`,
      cwd: path.join(repo, 'backend'),
      url: `${apiBaseUrl}/health`,
      reuseExistingServer: false,
      timeout: 120_000,
      env: {
        AUTH_ENABLED: 'false',
        ALLOW_IN_MEMORY_DEVELOPMENT: 'false',
        DB_NAME: process.env.SOLAR_E2E_DB_NAME,
        MONGO_URI: 'mongodb://127.0.0.1:27017',
        UPLOAD_DIR: e2eUploadDir,
        HYBRID_THERMAL_ENABLED: 'false',
      },
    },
    {
      command: `npm run dev -- --host 127.0.0.1 --port ${uiPort} --strictPort --bypass-lock`,
      cwd: repo,
      url: `http://127.0.0.1:${uiPort}`,
      reuseExistingServer: false,
      timeout: 120_000,
      env: { VITE_API_BASE_URL: apiBaseUrl },
    },
  ],
});
