import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './specs',
  testMatch: '**/*.spec.ts',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 15000,
  forbidOnly: true,
  use: { baseURL: 'https://cart-lab.invalid', browserName: 'chromium' },
  projects: [{ name: 'cart-chromium' }],
});
