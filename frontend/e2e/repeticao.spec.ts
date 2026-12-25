import { type Page, createAccount, expect, test } from './test';

test.describe.configure({ mode: 'parallel' });

/** Títulos, frases e botões que a pessoa lê na tela, sem números nem palavras soltas. */
const phrases = (page: Page) =>
  page.getByRole('main').evaluate((main) => {
    const found = new Set<string>();
    for (const el of main.querySelectorAll<HTMLElement>('h1, h2, h3, p, button, a, li')) {
      if (!el.checkVisibility()) continue;
      const text = el.innerText.replace(/\s+/g, ' ').trim();
      if (text.split(' ').length > 1 && !/\d/.test(text)) found.add(text);
    }
    return [...found];
  });

/** Passa por todas as abas da barra, como a pessoa faz, e procura o que se repete entre elas. */
async function expectNoRepetition(page: Page, tabs: string[]) {
  const nav = page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button');
  await expect(nav).toHaveText(tabs);
  const seen = new Map<string, string>();
  const repeated: string[] = [];
  for (const name of tabs) {
    await nav.filter({ hasText: name }).click();
    await expect(nav.filter({ hasText: name })).toHaveAttribute('aria-current', 'page');
    await page.waitForTimeout(600);
    for (const phrase of await phrases(page)) {
      const before = seen.get(phrase);
      if (before) repeated.push(`${phrase} → ${before} e ${name}`);
      else seen.set(phrase, name);
    }
  }
  expect(seen.size).toBeGreaterThan(tabs.length);
  expect(repeated).toEqual([]);
}

test('sem conta, nenhuma aba repete o que outra já disse', async ({ page }) => {
  await page.goto('/');
  await expectNoRepetition(page, ['Treino', 'Perfil']);
});

test('com conta, nenhuma aba repete o que outra já disse', async ({ page }) => {
  const { headers } = await createAccount(page, 'Marina');
  await page.goto('/');
  await expectNoRepetition(page, ['Diário', 'Treino', 'Progresso', 'Comunidade', 'Perfil']);
  await page.request.delete('/api/v1/account', { headers });
});

test('ao entrar, as cinco abas aparecem e o app abre no Diário', async ({ page }) => {
  const { email, headers } = await createAccount(page, 'Marina');
  await page.context().clearCookies();
  await page.goto('/');
  await page.getByRole('button', { name: 'Já tenho conta', exact: true }).click();
  const dialog = page.getByRole('dialog', { name: 'Entrar' });
  await dialog.getByLabel('E-mail').fill(email);
  await dialog.getByLabel('Senha', { exact: true }).fill('SenhaSegura123!');
  await dialog.getByRole('button', { name: 'Entrar', exact: true }).click();
  await expect(dialog).toBeHidden();
  const nav = page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button');
  await expect(nav).toHaveCount(5);
  await expect(nav.filter({ hasText: 'Diário' })).toHaveAttribute('aria-current', 'page');
  await page.request.delete('/api/v1/account', { headers });
});
