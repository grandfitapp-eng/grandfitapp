import { type Page, createAccount, expect, test } from './test';

test.describe.configure({ mode: 'parallel' });

const tab = (page: Page, name: string) =>
  page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button', { name }).click();

test('Dieta só tem comida, Treino só tem exercício e Corpo guarda o peso', async ({ page }) => {
  const { headers } = await createAccount(page, 'Marina');
  await page.goto('/');
  const main = page.getByRole('main');

  await expect(page.getByRole('heading', { name: 'Dieta', level: 1 })).toBeVisible();
  await expect(main.getByRole('heading', { name: 'Refeições' })).toBeVisible();
  await expect(main.getByRole('button', { name: /atividade|treino|peso/i })).toHaveCount(0);
  await page.getByRole('radio', { name: 'Evolução' }).click();
  await expect(main.getByText('Aderência calórica')).toBeVisible();
  await expect(main.getByText('Distribuição de macros')).toBeVisible();
  await expect(main.getByText(/Peso atual|treino de força/i)).toHaveCount(0);

  await tab(page, 'Treino');
  await expect(main.getByRole('button', { name: /^Outra atividade/ })).toBeVisible();
  await expect(main.getByText(/Refeições|Água|Proteína/)).toHaveCount(0);
  await page.getByRole('radio', { name: 'Evolução' }).click();
  await expect(main.getByText('Nenhum treino de força registrado neste período')).toBeVisible();

  await tab(page, 'Corpo');
  await expect(main.getByRole('heading', { name: 'Peso atual' })).toBeVisible();
  await expect(main.getByText('IMC', { exact: true })).toBeVisible();
  await expect(main.getByRole('button', { name: /^Marcos de consistência/ })).toBeVisible();
  await page.request.delete('/api/v1/account', { headers });
});

test('a atividade registrada no Treino soma no dia certo da Dieta', async ({ page }) => {
  const { headers } = await createAccount(page, 'Marina');
  await page.goto('/');
  await tab(page, 'Treino');
  const row = page.getByRole('button', { name: /^Outra atividade/ });
  await row.click();
  const dialog = page.getByRole('dialog', { name: 'Outra atividade' });
  await expect(dialog.getByText('Hoje', { exact: false }).first()).toBeVisible();
  await expect(dialog.getByRole('button', { name: 'Próximo dia' })).toBeDisabled();

  await expect(dialog.getByLabel('Atividade', { exact: true })).toHaveValue(/^caminhada/);

  // Uma caminhada de ontem, lembrada hoje.
  await dialog.getByRole('button', { name: 'Dia anterior' }).click();
  await expect(dialog.getByText(/^Ontem/)).toBeVisible();
  await dialog.getByRole('radio', { name: 'Calorias manuais' }).click();
  await dialog.getByLabel('Nome do treino').fill('Caminhada no parque');
  await dialog.getByLabel('Calorias gastas (kcal)').fill('123');
  await dialog.getByRole('button', { name: 'Registrar atividade' }).click();
  await expect(dialog).toBeHidden();
  await expect(row).toContainText('Caminhada, corrida, bike');

  await tab(page, 'Dieta');
  await expect(page.getByRole('radio', { name: 'Ontem' })).toBeChecked();
  await expect(page.getByRole('main').getByText('123', { exact: false }).first()).toBeVisible();

  // De volta ao Treino, a janela abre em hoje, que continua sem gasto.
  await tab(page, 'Treino');
  await row.click();
  await expect(dialog.getByText('0 kcal gastas hoje')).toBeVisible();
  await page.request.delete('/api/v1/account', { headers });
});

test('sem conta, o Treino tem evolução e não oferece o que só soma na Dieta', async ({ page }) => {
  await page.goto('/');
  await tab(page, 'Treino');
  await expect(page.getByRole('heading', { name: 'Fichas prontas' })).toBeVisible();
  await expect(page.getByRole('button', { name: /^Outra atividade/ })).toHaveCount(0);
  await page.getByRole('radio', { name: 'Evolução' }).click();
  await expect(page.getByText('Nenhum treino de força registrado neste período')).toBeVisible();
});
