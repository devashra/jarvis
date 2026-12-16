import {expect, test} from '@playwright/test';

test('central de comando carrega, conecta na API e executa um comando', async ({page}) => {
  await page.goto('/');
  await expect(page.getByTestId('holo-core')).toBeVisible();
  await expect(page.getByTestId('api-status')).toHaveText(/online/, {timeout: 20_000});
  await expect(page.getByText('scriptwriter')).toBeVisible();
  await page.getByRole('textbox', {name: 'Comando'}).fill('Pesquise fatos sobre a Lua para um vídeo');
  await page.getByRole('button', {name: 'Enviar comando'}).click();
  await expect(page.getByText(/agentes entregaram resultado/).first()).toBeVisible({timeout: 30_000});
  await page.screenshot({path: `test-results/${test.info().project.name}.png`, fullPage: true});
});

test('layout responsivo sem rolagem horizontal', async ({page}) => {
  await page.goto('/');
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(1);
});
