import { defineConfig, devices } from '@playwright/test';

/**
 * E2E_MODE=mock  -> /api/v1 calls are intercepted with contract-conformant fixtures (frontend only needed)
 * E2E_MODE=live  -> real backend (E2E_API_URL); analysis content assertions are relaxed to contract invariants
 * E2E_BASE_URL   -> frontend origin (default Vite dev server)
 * Start servers yourself (npm run dev / uvicorn) or set E2E_START_SERVERS=1 to let Playwright start them.
 */
const baseURL = process.env.E2E_BASE_URL ?? 'http://localhost:5173';
const startServers = process.env.E2E_START_SERVERS === '1';

export default defineConfig({
  testDir: './tests',
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false, // backend rate limiting: keep live runs sequential
  retries: process.env.CI ? 1 : 0,
  workers: 1,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    reducedMotion: 'no-preference',
    // Optional: reuse a preinstalled Chromium when its build differs from this Playwright pin.
    launchOptions: process.env.PW_CHROMIUM_PATH
      ? { executablePath: process.env.PW_CHROMIUM_PATH }
      : undefined,
  },
  projects: [
    { name: 'desktop-chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'mobile-chromium', use: { ...devices['Pixel 7'] }, testMatch: /(a11y|journeys)\.spec\.ts/ },
  ],
  webServer: startServers
    ? [
        { command: 'npm run dev -- --port 5173', cwd: '../../frontend', url: baseURL, reuseExistingServer: true, timeout: 120_000 },
        {
          command: 'python -m uvicorn app.main:app --port 8000',
          cwd: '../../backend',
          url: 'http://localhost:8000/health/live',
          reuseExistingServer: true,
          timeout: 120_000,
        },
      ]
    : undefined,
});
