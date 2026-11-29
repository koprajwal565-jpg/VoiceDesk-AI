import { defineConfig, devices } from '@playwright/test'

const testDatabaseUrl = process.env.VOICEDESK_TEST_DATABASE_URL
if (!testDatabaseUrl) {
  throw new Error('VOICEDESK_TEST_DATABASE_URL is required for Playwright E2E tests')
}

export default defineConfig({
  testDir: './e2e',
  timeout: 45_000,
  fullyParallel: false,
  workers: 1,
  reporter: [['list']],
  use: {
    baseURL: 'http://127.0.0.1:5173',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: [
    {
      command: 'py -3.12 -m uvicorn app.main:app --host 127.0.0.1 --port 8000',
      cwd: '../backend',
      url: 'http://127.0.0.1:8000/health',
      reuseExistingServer: false,
      timeout: 60_000,
      env: {
        APP_ENV: 'development',
        DATABASE_URL: testDatabaseUrl,
        AUTH_RATE_LIMIT_ENABLED: 'false',
      },
    },
    {
      command: 'npm run dev -- --host 127.0.0.1',
      cwd: '.',
      url: 'http://127.0.0.1:5173',
      reuseExistingServer: false,
      timeout: 60_000,
      env: {
        VITE_API_BASE_URL: 'http://127.0.0.1:8000',
      },
    },
  ],
})
