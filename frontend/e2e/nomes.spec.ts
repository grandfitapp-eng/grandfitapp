import AxeBuilder from '@axe-core/playwright';
import { type Page, createAccount, expect, test } from './test';

const FOOD = 'IOGURTE BATAVO PENSÉ ZERO LACTOSE ZERO GORDURA SABOR MORANGO COM PEDAÇOS E COLÁGENO';
const MEAL = 'Lanche reforçado de depois do treino';

/** Nenhum texto da tela pode ficar escondido, cortado com reticências ou sair pela lateral. */
async function expectWhole(page: Page, where: string) {
  await page.waitForTimeout(350);
  const cut = await page.evaluate(() => {
    const bad: string[] = [];
    for (const el of document.querySelectorAll<HTMLElement>('body *')) {
      const ownText = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent?.trim());
      if (!ownText || !el.checkVisibility() || el.closest('.sr-only')) continue;
      const css = getComputedStyle(el);
      const range = document.createRange();
      range.selectNodeContents(el);
      const text = range.getBoundingClientRect();
      const clipped = css.overflow !== 'visible' && el.scrollWidth > el.clientWidth + 1;
      const scroller = el.closest('.overflow-x-auto');
      const outside = !scroller && (text.right > innerWidth + 1 || text.left < -1);
      const button = el.closest<HTMLElement>('button');
      const box = button?.getBoundingClientRect();
      const overButton = box ? text.bottom > box.bottom + 1 || text.right > box.right + 1 : false;
      if (clipped || outside || overButton) bad.push(el.textContent!.trim().slice(0, 60));
    }
    return bad;
  });
  expect(cut, where).toEqual([]);
  const dir = process.env.E2E_SHOT_DIR;
  if (dir) await page.screenshot({ path: `${dir}/nomes-${where}-${page.viewportSize()?.width}.png` });
}

test('nomes compridos aparecem inteiros em todas as telas da refeição', async ({ page }) => {
  await createAccount(page, 'Pessoa Nomes');
  await page.goto('/');
  await page.getByRole('button', { name: /Abrir Lanches/ }).click();
  await page.getByRole('button', { name: 'Renomear', exact: true }).click();
  const rename = page.getByRole('dialog', { name: 'Renomear refeição' });
  await rename.getByLabel('Nome da refeição').fill(MEAL);
  await rename.getByRole('button', { name: 'Salvar nome' }).click();

  await page.getByRole('button', { name: 'Adicionar alimento', exact: true }).click();
  await page.getByRole('button', { name: 'Criar alimento' }).click();
  await page.locator('#cf-name').fill(FOOD);
  await page.locator('#cf-srv-label').fill('1 portion (100gm)');
  await page.locator('#cf-srv-grams').fill('100');
  await page.locator('#cf-kcal').fill('26');
  await page.getByRole('button', { name: 'Salvar e adicionar' }).click();
  await expect(page.getByRole('main').getByText(FOOD)).toBeVisible();
  await expectWhole(page, '1-diario');

  await page.getByRole('button', { name: new RegExp(`Abrir ${MEAL}`) }).click();
  await expect(page.getByRole('dialog').getByText(FOOD)).toBeVisible();
  await expect(page.getByRole('dialog').getByText(/1 porção \(100 g\)/)).toBeVisible();
  await expectWhole(page, '2-refeicao');

  await page.getByRole('button', { name: 'Adicionar alimento', exact: true }).click();
  await page.getByRole('searchbox').or(page.getByPlaceholder(/Buscar/i)).first().fill('Batavo Pensé');
  const result = page.getByRole('list').getByRole('button', { name: new RegExp(`^${FOOD}`) });
  await expect(result).toBeVisible();
  await expectWhole(page, '3-busca');
  await page.waitForLoadState('networkidle');
  await result.click();
  await expect(page.getByRole('dialog', { name: FOOD })).toBeVisible();
  await expectWhole(page, '4-porcao');
  const audit = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
  expect(audit.violations).toEqual([]);
});

for (const who of ['sem conta', 'com conta']) test(`as abas não cortam nem espremem texto, até em celular estreito, ${who}`, async ({ page }) => {
  if (who === 'com conta') await createAccount(page, 'Pessoa Nomes');
  for (const width of [320, 360, 412]) {
    await page.setViewportSize({ width, height: 780 });
    await page.goto('/');
    for (const name of who === 'com conta' ? ['Diário', 'Treino', 'Progresso', 'Comunidade', 'Perfil'] : ['Treino', 'Perfil']) {
      await page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button', { name }).click();
      await expect(page.getByRole('main').getByRole('heading', { level: 1 })).toBeVisible();
      await expectWhole(page, `aba-${name}-${who.replace(' ', '-')}`);
    }
  }
});

test('listas de escolha mostram o nome inteiro ao criar exercício', async ({ page }) => {
  await createAccount(page, 'Pessoa Nomes');
  await page.setViewportSize({ width: 320, height: 720 });
  await page.goto('/');
  const tab = (name: string) =>
    page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button', { name }).click();
  await tab('Treino');
  await page.getByRole('button', { name: 'Exercícios' }).click();
  await page.getByRole('button', { name: 'Criar', exact: true }).click();
  await page.getByLabel('Equipamento', { exact: true }).selectOption('bodyweight');
  await page.getByLabel('Tipo de registro').selectOption('bodyweight_reps');
  await expect(page.getByLabel('Tipo de registro')).toHaveValue('bodyweight_reps');
  await expectWhole(page, '5-criar-exercicio');
  const audit = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
  expect(audit.violations).toEqual([]);
});
