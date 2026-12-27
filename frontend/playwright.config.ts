import { defineConfig } from '@playwright/test';

// Prérequis : base migrée et remplie par le seed, API sur le port 8000, `npm run dev`.
export default defineConfig({
  testDir: 'e2e',
  testMatch: '*.e2e.ts',
  workers: 1,
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://localhost:5173',
    launchOptions: { executablePath: process.env.E2E_CHROME_PATH },
  },
});
