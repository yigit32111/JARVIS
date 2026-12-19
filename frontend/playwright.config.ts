import { defineConfig } from '@playwright/test'
export default defineConfig({
  testDir: 'e2e',
  testMatch: '*.pw.ts',
  workers: 1,
  outputDir: '../artifacts/results',
  use: { channel: 'msedge', headless: true, baseURL: 'http://127.0.0.1:8876', serviceWorkers: 'block' },
  webServer: {
    command:
      '..\\.venv\\Scripts\\python.exe -m uvicorn tests.browser:app --app-dir .. --port 8876 --host 127.0.0.1',
    url: 'http://127.0.0.1:8876',
    reuseExistingServer: false,
    timeout: 30000,
  },
})
