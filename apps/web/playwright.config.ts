import {defineConfig, devices} from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  timeout: 60_000,
  use: {
    baseURL: 'http://localhost:3000',
    trace: 'retain-on-failure',
    // Permite usar um Chromium já instalado (ex.: servidores sem acesso ao CDN do Playwright).
    launchOptions: process.env.PW_CHROMIUM ? {executablePath: process.env.PW_CHROMIUM} : {},
  },
  webServer: [
    {command: 'uv run uvicorn jarvis.api.server:app --port 8000', cwd: '../..', url: 'http://localhost:8000/health', reuseExistingServer: true, timeout: 120_000},
    {command: 'pnpm start', url: 'http://localhost:3000', reuseExistingServer: true, timeout: 120_000},
  ],
  projects: [
    {name: 'desktop-chromium', use: {...devices['Desktop Chrome']}},
    // Emulação de iPhone (viewport/touch/UA). O motor real do Safari (WebKit) é testado com `--project=iphone-webkit`
    // quando o navegador WebKit do Playwright estiver instalado.
    {name: 'iphone-emulado', use: {...devices['iPhone 15'], browserName: 'chromium'}},
    {name: 'iphone-webkit', use: {...devices['iPhone 15']}},
  ],
});
