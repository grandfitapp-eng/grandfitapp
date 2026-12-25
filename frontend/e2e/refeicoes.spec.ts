import AxeBuilder from '@axe-core/playwright';
import { type Page, PASSWORD, createAccount, expect, test } from './test';

test.describe.configure({ mode: 'parallel' });

const today = new Date().toLocaleDateString('en-CA');
const tab = (page: Page, name: string) =>
  page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button', { name });
const rows = (page: Page) => page.getByRole('button', { name: /^Abrir (?!detalhes|registros|calendário)/ });
const mealNames = (page: Page) =>
  rows(page).evaluateAll((all) => all.map((b) => b.getAttribute('aria-label')!.replace(/^Abrir (.*), .*$/, '$1')));

async function shot(page: Page, name: string) {
  const dir = process.env.E2E_SHOT_DIR;
  if (!dir) return;
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${dir}/${test.info().project.name}-${name}.png` });
}

/** Dedo de verdade: toca em `from`, espera `holdMs` e desliza `dy`. */
async function finger(page: Page, from: { x: number; y: number }, dy: number, holdMs: number, midShot?: string) {
  const cdp = await page.context().newCDPSession(page);
  const send = (type: 'touchStart' | 'touchMove' | 'touchEnd', y?: number) =>
    cdp.send('Input.dispatchTouchEvent', { type, touchPoints: y === undefined ? [] : [{ x: from.x, y }] });
  await send('touchStart', from.y);
  await page.waitForTimeout(holdMs);
  for (let i = 1; i <= 10; i += 1) {
    await send('touchMove', from.y + (dy * i) / 10);
    await page.waitForTimeout(16);
  }
  await page.waitForTimeout(250);
  if (midShot) await shot(page, midShot);
  await send('touchEnd');
  await cdp.detach();
}

async function centerOf(page: Page, name: string) {
  const box = (await page.getByRole('button', { name: new RegExp(`^Abrir ${name}`) }).boundingBox())!;
  return { x: box.x + 90, y: box.y + box.height / 2 };
}

test('segurar e arrastar muda a ordem, vale para outro dia e continua depois de recarregar', async ({ page }) => {
  await createAccount(page, 'Pessoa Arrasta');
  await page.goto('/');
  await expect.poll(() => mealNames(page)).toEqual(['Café da manhã', 'Almoço', 'Lanches', 'Jantar']);
  // A lista troca quando a conta termina de carregar: o dedo só entra depois.
  await page.waitForLoadState('networkidle');
  await page.evaluate(() => scrollTo(0, 260));
  await page.waitForTimeout(300);

  // Passar o dedo sem segurar só rola a tela.
  const before = await page.evaluate(() => scrollY);
  await finger(page, await centerOf(page, 'Café da manhã'), 90, 0);
  await expect.poll(() => page.evaluate(() => scrollY)).not.toBe(before);
  expect(await mealNames(page)).toEqual(['Café da manhã', 'Almoço', 'Lanches', 'Jantar']);

  await page.evaluate(() => scrollTo(0, 260));
  await page.waitForTimeout(300);
  const dinner = await centerOf(page, 'Jantar');
  const top = await centerOf(page, 'Café da manhã');
  await finger(page, dinner, top.y - dinner.y - 6, 450, 'refeicoes-1-arrastando');
  await expect.poll(() => mealNames(page)).toEqual(['Jantar', 'Café da manhã', 'Almoço', 'Lanches']);
  await expect(page.getByRole('dialog')).toHaveCount(0); // soltar não abre a refeição

  await page.reload();
  await expect.poll(() => mealNames(page)).toEqual(['Jantar', 'Café da manhã', 'Almoço', 'Lanches']);
  await page.getByRole('group', { name: 'Dias da semana' }).getByRole('button').first().click();
  await expect.poll(() => mealNames(page)).toEqual(['Jantar', 'Café da manhã', 'Almoço', 'Lanches']);
  // O toque normal continua abrindo.
  await page.getByRole('button', { name: /^Abrir Almoço/ }).click();
  await expect(page.getByRole('dialog', { name: 'Almoço' })).toBeVisible();
});

test('organizar sem internet: setas, apagar, desfazer, criar e trazer de volta chegam à conta', async ({ page, context }) => {
  const { email } = await createAccount(page, 'Pessoa Livre');
  await page.goto('/');
  await page.waitForFunction(async () => (await navigator.serviceWorker.ready).active?.state === 'activated');
  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 15_000 });
  await tab(page, 'Dieta').click();

  // Um alimento em Lanches: apagada, ela continua só neste dia.
  await page.getByRole('button', { name: 'Adicionar alimento em Lanches' }).click();
  await page.getByRole('button', { name: /^Adicionar .* rapidamente|^Adicionar/ }).first().click();
  await page.getByRole('button', { name: /Voltar|Fechar/ }).first().click();
  await expect(page.getByRole('button', { name: /^Abrir Lanches, .* calorias/ })).toBeVisible();

  await context.setOffline(true);
  await page.getByRole('button', { name: 'Organizar', exact: true }).click();
  const sheet = page.getByRole('dialog', { name: 'Organizar refeições' });
  await sheet.getByRole('button', { name: 'Subir Jantar' }).click();
  await sheet.getByRole('button', { name: 'Subir Jantar' }).click();
  await expect(sheet.getByRole('button', { name: 'Subir Jantar' })).toBeFocused();
  await sheet.getByRole('button', { name: 'Apagar Almoço' }).click();
  await expect(sheet.getByRole('button', { name: 'Trazer Almoço de volta' })).toBeVisible();
  await page.getByRole('button', { name: 'Desfazer' }).click();
  await expect(sheet.getByRole('button', { name: 'Apagar Almoço' })).toBeVisible();
  await sheet.getByRole('button', { name: 'Apagar Café da manhã' }).click();
  await sheet.getByRole('button', { name: 'Apagar Lanches' }).click();
  await expect(page.getByText('Lanches apagada. Neste dia ela continua, porque tem alimentos.')).toBeVisible();
  await shot(page, 'refeicoes-2-organizar');
  const audit = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
  expect(audit.violations).toEqual([]);

  await sheet.getByRole('button', { name: 'Nova refeição' }).click();
  await page.getByLabel('Nome da refeição').fill('Lanche antes do treino de pernas');
  await page.getByRole('button', { name: 'Criar refeição' }).click();
  await expect(sheet.getByRole('button', { name: 'Subir Lanche antes do treino de pernas' })).toBeVisible();
  await shot(page, 'refeicoes-3-nova');
  // Criar com o nome de uma apagada traz a mesma de volta.
  await sheet.getByRole('button', { name: 'Nova refeição' }).click();
  await page.getByLabel('Nome da refeição').fill('café da manhã');
  await page.getByRole('button', { name: 'Criar refeição' }).click();
  await expect(sheet.getByRole('button', { name: 'Apagar Café da manhã' })).toBeVisible();

  await context.setOffline(false);
  await page.keyboard.press('Escape');
  const expected = ['Jantar', 'Café da manhã', 'Almoço', 'Lanches', 'Lanche antes do treino de pernas'];
  const shown = await mealNames(page);
  expect(shown).toHaveLength(5);
  expect([...shown].sort()).toEqual([...expected].sort());
  await shot(page, 'refeicoes-4-diario');
  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 15_000 });

  const login = await page.request.post('/api/v1/auth/login', { data: { email, password: PASSWORD } });
  const headers = { Authorization: `Bearer ${((await login.json()) as { accessToken: string }).accessToken}` };
  const day = (await (await page.request.get(`/api/v1/diary?date=${today}`, { headers })).json()) as {
    meals: Array<{ name: string; isArchived: boolean; entries: unknown[] }>;
  };
  expect(day.meals.map((m) => m.name)).toEqual(shown);
  expect(day.meals.filter((m) => m.isArchived).map((m) => m.name)).toEqual(['Lanches']);
  expect(day.meals.find((m) => m.name === 'Lanches')?.entries).toHaveLength(1);

  // Em outro dia, a apagada não aparece.
  await tab(page, 'Dieta').click();
  await page.getByRole('group', { name: 'Dias da semana' }).getByRole('button').first().click();
  await expect.poll(() => mealNames(page)).toEqual(shown.filter((n) => n !== 'Lanches'));
  await page.request.delete('/api/v1/account', { headers });
});
