import { defineConfig } from '@playwright/test'
export default defineConfig({
  testDir: 'e2e',
  testMatch: '*.pw.ts',
  workers: 1,
  outputDir: '../../artifacts/results',
  use: { channel: 'msedge', headless: true, baseURL: 'https://jarvis.invalid', serviceWorkers: 'block' },
})
