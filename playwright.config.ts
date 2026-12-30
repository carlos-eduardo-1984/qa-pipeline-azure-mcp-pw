import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/generated',
  fullyParallel: true,
  forbidOnly: true,
  retries: 0, // o pass rate não pode esconder testes instáveis
  timeout: 30_000,
  reporter: [
    ['list'],
    ['json', { outputFile: 'artifacts/results.json' }],
    ['allure-playwright', { resultsDir: 'allure-results' }],
  ],
  use: {
    headless: process.env.HEADLESS?.trim().toLowerCase() !== 'false',
    baseURL: process.env.BASE_URL,
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
