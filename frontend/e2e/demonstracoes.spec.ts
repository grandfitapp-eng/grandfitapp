import AxeBuilder from '@axe-core/playwright';
import { type Page, PASSWORD, createAccount, expect, test } from './test';

test.describe.configure({ mode: 'parallel' });

const MOTION = /-motion-[0-9a-f]{8}\.webp$/;

/** O catálogo completo vem do servidor; sem conta, o app usa só os exercícios embutidos. */
async function signIn(page: Page) {
  const { email } = await createAccount(page, 'Pessoa Demonstração');
  await page
    .getByRole('navigation', { name: 'Navegação principal' })
    .getByRole('button', { name: 'Perfil' })
    .click();
  await page.getByRole('button', { name: 'Já tenho conta', exact: true }).click();
  const dialog = page.getByRole('dialog', { name: 'Entrar' });
  await dialog.getByLabel('E-mail').fill(email);
  await dialog.getByLabel('Senha', { exact: true }).fill(PASSWORD);
  await dialog.getByRole('button', { name: 'Entrar', exact: true }).click();
  await expect(dialog).toBeHidden();
}

async function openLibrary(page: Page) {
  await page
    .getByRole('navigation', { name: 'Navegação principal' })
    .getByRole('button', { name: 'Treino' })
    .click();
  await page.getByRole('button', { name: 'Exercícios' }).click();
}

/** Abre o exercício pela busca e devolve a miniatura da lista e a imagem grande do detalhe. */
async function openExercise(page: Page, name: string) {
  await page.getByRole('searchbox', { name: 'Buscar exercícios' }).fill(name);
  const card = page.getByRole('button', { name }).first();
  const thumb = card.getByRole('img', { name: `Demonstração de ${name}` });
  await expect(thumb).toBeVisible();
  const thumbSrc = await thumb.getAttribute('src');
  await card.click();
  const dialog = page.getByRole('dialog', { name });
  const image = dialog.getByRole('img', { name: `Demonstração de ${name}` });
  await expect(image).toBeVisible();
  return { thumbSrc, dialog, image };
}

const isLoaded = (el: HTMLElement | SVGElement) =>
  el instanceof HTMLImageElement && el.complete && el.naturalWidth > 0;

test('a demonstração própria é leve na lista, completa no detalhe e pode ser pausada', async ({ page }) => {
  await page.goto('/');
  await openLibrary(page);
  const { thumbSrc, dialog, image } = await openExercise(page, 'Leg press 45°');
  expect(thumbSrc).toMatch(/-motion-[0-9a-f]{8}-mini\.webp$/);
  await expect(image).toHaveAttribute('src', MOTION);
  await expect.poll(() => image.evaluate(isLoaded)).toBe(true);

  await dialog.getByRole('button', { name: 'Pausar demonstração animada' }).click();
  await expect(image).toHaveAttribute('src', /-motion-[0-9a-f]{8}-poster\.webp$/);
  await expect.poll(() => image.evaluate(isLoaded)).toBe(true);

  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme });
    await page.waitForTimeout(400);
    const audit = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
    expect(audit.violations).toEqual([]);
  }
});

test('quem prefere menos movimento vê a imagem parada', async ({ page }) => {
  await page.goto('/');
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await openLibrary(page);
  const { thumbSrc, image } = await openExercise(page, 'Leg press 45°');
  expect(thumbSrc).toMatch(/-poster\.webp$/);
  await expect(image).toHaveAttribute('src', /-poster\.webp$/);
});

test('exercício criado pelo GrandFit aparece na busca com texto e demonstração', async ({ page }) => {
  await page.goto('/');
  await signIn(page);
  await openLibrary(page);
  const { image } = await openExercise(page, 'Panturrilha em pé no chão');
  await expect(image).toHaveAttribute('src', MOTION);
  await expect(page.getByText('Desça devagar até encostar os calcanhares no chão.')).toBeVisible();
});

test('fechar o detalhe antes de ele terminar de carregar não abre a janela de novo', async ({ page }) => {
  await createAccount(page, 'Pessoa Demonstração');
  await page.goto('/');
  await openLibrary(page);
  let answered = 0;
  await page.route(/\/api\/v1\/workouts\/exercises\/[0-9a-f-]{36}$/, async (route) => {
    const response = await route.fetch();
    await page.waitForTimeout(1200);
    await route.fulfill({ response });
    answered += 1;
  });
  const { dialog } = await openExercise(page, 'Leg press 45°');
  await dialog.getByRole('button', { name: 'Fechar', exact: true }).click();
  await expect(dialog).toBeHidden();
  await expect.poll(() => answered).toBe(1);
  await page.waitForTimeout(300);
  await expect(dialog).toBeHidden();
});
