import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  // As máquinas do GitHub são mais lentas que um computador comum.
  timeout: process.env.CI ? 180_000 : 65_000,
  expect: { timeout: process.env.CI ? 12_000 : 5_000 },
  forbidOnly: !!process.env.CI,
  retries: 0,
  reporter: [['list']],
  use: {
    baseURL: process.env.E2E_BASE_URL || 'http://127.0.0.1:4173',
    trace: 'retain-on-failure',
    launchOptions: process.env.PLAYWRIGHT_CHROME_EXECUTABLE
      ? { executablePath: process.env.PLAYWRIGHT_CHROME_EXECUTABLE }
      : undefined
  },
  projects: [
    {
      name: 'iphone-14',
      use: {
        browserName: 'chromium',
        viewport: { width: 390, height: 844 },
        hasTouch: true,
        isMobile: true
      }
    },
    {
      name: 'android-compact',
      use: {
        browserName: 'chromium',
        viewport: { width: 360, height: 800 },
        hasTouch: true,
        isMobile: true
      }
    }
  ]
});
