import AxeBuilder from '@axe-core/playwright';
import { type Page, createAccount, expect, test } from './test';

test.describe.configure({ mode: 'parallel' });

const tab = (page: Page, name: string) =>
  page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button', { name });
const title = (page: Page, name: string) => page.getByRole('heading', { name, level: 1 });
const next = (page: Page) => page.getByRole('button', { name: 'Continuar', exact: true }).click();
/** Toca no cartão da opção, como a pessoa faz. */
async function choose(page: Page, name: string | RegExp) {
  const radio = page.getByRole('radio', { name });
  await page.locator('label', { has: radio }).click();
  await expect(radio).toBeChecked();
}

/** Acessibilidade nos dois temas, nada passando da lateral e, se pedido, a imagem da tela. */
async function audit(page: Page, shot: string) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme });
    await page.waitForTimeout(450);
    const result = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
    expect(result.violations, `${shot} ${colorScheme}`).toEqual([]);
    const wide = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
    expect(wide, `${shot} passa da lateral`).toBe(false);
    const dir = process.env.E2E_SHOT_DIR;
    if (dir) await page.screenshot({ path: `${dir}/config-${shot}-${page.viewportSize()?.width}-${colorScheme}.png` });
  }
  await page.emulateMedia({ colorScheme: 'light' });
}

/** Listas de escolha não têm como quebrar linha: a maior opção precisa caber até em tela de 320 px. */
async function expectWholeOptions(page: Page) {
  const size = page.viewportSize()!;
  await page.setViewportSize({ width: 320, height: 700 });
  const cut = await page.evaluate(() =>
    [...document.querySelectorAll('select:not(.opacity-0)')].flatMap((el) => {
      const css = getComputedStyle(el);
      const pen = document.createElement('canvas').getContext('2d')!;
      pen.font = css.font;
      const room = el.clientWidth - parseFloat(css.paddingLeft) - parseFloat(css.paddingRight) - 18; // seta
      return [...el.options].filter((o) => pen.measureText(o.text).width > room).map((o) => o.text);
    })
  );
  expect(cut).toEqual([]);
  await page.setViewportSize(size);
}

test('sem conta: um convite só, no Perfil, com a simulação e o Treino funcionando', async ({ page }) => {
  await page.goto('/');
  await expect(title(page, 'Perfil')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Com uma conta, você ganha' })).toBeVisible();
  // Nenhuma aba leva a uma tela bloqueada.
  await expect(page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button')).toHaveText(['Treino', 'Perfil']);
  await audit(page, '1-perfil-sem-conta');

  await page.getByRole('button', { name: /^Simular IMC e calorias/ }).click();
  const sheet = page.getByRole('dialog', { name: 'Simular IMC e calorias' });
  await expect(sheet.getByText('Preencha idade, altura e peso para ver o resultado.')).toBeVisible();
  await sheet.getByLabel('Idade').fill('9');
  await sheet.getByLabel('Idade').fill('12');
  await expect(sheet.getByText('A simulação é para quem tem de 14 a 100 anos.')).toBeVisible();
  await sheet.getByLabel('Idade').fill('30');
  await sheet.getByLabel('Altura (cm)').fill('180');
  await sheet.getByLabel('Peso (kg)').fill('80');
  await expect(sheet.getByText('24,7', { exact: true })).toBeVisible();
  await expect(sheet.getByText('Peso adequado', { exact: true })).toBeVisible();
  await sheet.getByRole('radio', { name: 'Masculino' }).click();
  // 10 × 80 + 6,25 × 180 − 5 × 30 + 5 = 1.780; sentado com 3 treinos = 1,375.
  await expect(sheet.getByText(/^2\.4[45]\d$/)).toBeVisible();
  await audit(page, '2-simulacao');
  await expectWholeOptions(page);

  // Quem pesa menos que o adequado não recebe conta para emagrecer.
  await sheet.getByRole('radio', { name: 'Perder' }).click();
  await sheet.getByLabel('Peso (kg)').fill('55');
  await expect(sheet.getByText(/Mostramos as calorias para manter o peso/)).toBeVisible();
  await page.keyboard.press('Escape');

  await tab(page, 'Treino').click();
  await expect(title(page, 'Treino')).toBeVisible();
  await page.reload();
  await expect(title(page, 'Perfil')).toBeVisible();
  await page.getByRole('button', { name: /^Simular IMC e calorias/ }).click();
  await expect(page.getByLabel('Peso (kg)')).toHaveValue('');
});

test('primeira configuração completa: erros claros, volta de onde parou e fica na conta', async ({ page }) => {
  await page.setViewportSize({ width: page.viewportSize()!.width, height: 760 });
  const { headers } = await createAccount(page, 'Pessoa Nova', false);
  await page.goto('/');
  await expect(title(page, 'Sobre você')).toBeVisible();
  await expect(page.getByRole('navigation', { name: 'Navegação principal' })).toBeHidden();
  await expect(page.getByLabel('Como quer ser chamado')).toHaveValue('Pessoa Nova');
  await expect(page.getByText('Passo 1 de 9')).toBeVisible();

  await next(page);
  await expect(page.getByText('Escreva a data completa, como 15/04/1997.')).toBeVisible();
  await expect(page.getByLabel('Data de nascimento')).toBeFocused();
  await page.getByLabel('Data de nascimento').pressSequentially('31022000');
  await next(page);
  await expect(page.getByText('Escreva a data completa, como 15/04/1997.')).toBeVisible();
  await page.getByLabel('Data de nascimento').fill(`0101${new Date().getFullYear() - 10}`);
  await next(page);
  await expect(page.getByText('O GrandFit é para quem tem 14 anos ou mais.')).toBeVisible();
  await expect(page.getByText(/Escolha uma opção\. O gasto/)).toBeVisible();
  await audit(page, '3-sobre-voce');
  await page.getByLabel('Data de nascimento').fill('15041990');
  await expect(page.getByLabel('Data de nascimento')).toHaveValue('15/04/1990');
  await page.getByRole('radio', { name: 'Masculino' }).click();
  await next(page);

  await expect(title(page, 'Sua altura e seu peso')).toBeFocused();
  await next(page);
  await expect(page.getByText('Informe a altura em centímetros, como 176.')).toBeVisible();
  await page.getByLabel('Altura (cm)').fill('180');
  await page.getByLabel('Peso (kg)').fill('92,5');
  await expect(page.getByText('Sobrepeso', { exact: true })).toBeVisible();
  await audit(page, '4-altura-peso');

  // Fechar o app no meio não perde as respostas.
  await page.reload();
  await expect(title(page, 'Sua altura e seu peso')).toBeVisible();
  await expect(page.getByLabel('Peso (kg)')).toHaveValue('92,5');
  await next(page);

  await expect(title(page, 'O que você quer agora?')).toBeVisible();
  await next(page);
  await expect(page.getByText('Escolha uma opção para continuar.')).toBeVisible();
  await choose(page, /^Perder peso/);
  await audit(page, '5-foco');
  await next(page);

  await expect(title(page, 'Que peso você quer alcançar?')).toBeVisible();
  await page.getByLabel('Peso desejado (kg)').fill('95');
  await next(page);
  await expect(page.getByRole('alert')).toBeVisible();
  await page.getByLabel('Peso desejado (kg)').fill('80');
  await audit(page, '6-peso-desejado');
  await next(page);

  await choose(page, /^Quase sempre sentado/);
  await audit(page, '7-rotina');
  await next(page);
  await expect(title(page, 'Quantos dias por semana você quer treinar?')).toBeVisible();
  await choose(page, '4');
  await audit(page, '8-dias');
  await next(page);
  await choose(page, /^Intermediário/);
  await page.getByRole('radio', { name: '60' }).click();
  await audit(page, '9-experiencia');
  await next(page);
  await choose(page, /^Em casa ou outro lugar/);
  await page.getByRole('button', { name: 'Halteres', exact: true }).click();
  await audit(page, '10-equipamentos');

  // Voltar mantém o que foi respondido.
  await page.getByRole('button', { name: 'Voltar' }).click();
  await expect(page.getByRole('radio', { name: /^Intermediário/ })).toBeChecked();
  await next(page);
  await next(page);

  await expect(title(page, 'Seu plano está pronto')).toBeVisible();
  await expect(page.getByText('Passo 9 de 9')).toBeVisible();
  await expect(page.getByText(/chega a 80,0 kg em/)).toBeVisible();
  const shown = Number((await page.getByText(/^\d\.\d{3}$/).first().innerText()).replace('.', ''));
  await audit(page, '11-resultado');
  await page.getByRole('button', { name: 'Salvar e começar' }).click();
  await expect(page.getByRole('heading', { name: 'Hoje' })).toBeVisible();
  await expect(page.getByText('Plano salvo na sua conta')).toBeVisible();

  const get = async (path: string) => (await page.request.get(path, { headers })).json();
  expect(await get('/api/v1/profile')).toMatchObject({
    displayName: 'Pessoa Nova',
    sex: 'male',
    birthDate: '1990-04-15',
    heightCm: 180,
    currentWeightKg: 92.5,
    targetWeightKg: 80,
    goalType: 'lose',
    dailyRoutine: 'seated',
    trainingDaysPerWeek: 4,
    dailyKcalTarget: shown,
    onboardingCompleted: true
  });
  await expect
    .poll(() => get('/api/v1/workouts/prefs'))
    .toMatchObject({ trainingLevel: 'intermediate', trainingMinutes: 60, availableEquipment: ['bodyweight', 'dumbbell'] });

  await tab(page, 'Treino').click();
  await expect(page.getByText('0 de 4 dias de treino nesta semana')).toBeVisible();
  await tab(page, 'Perfil').click();
  await page.getByRole('button', { name: /Meus dados/ }).click();
  await expect(page.getByRole('dialog', { name: 'Dados e objetivo' })).toBeVisible();
  await expectWholeOptions(page);
  await audit(page, '14-meus-dados');
  await page.keyboard.press('Escape');
  await tab(page, 'Progresso').click();
  await page.getByRole('tab', { name: 'Peso' }).click();
  await expect(page.getByText('92,5 kg', { exact: true }).first()).toBeVisible();
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Hoje' })).toBeVisible();
  await page.request.delete('/api/v1/account', { headers });
});

test('deixar para depois abre o app e a configuração volta na próxima vez', async ({ page }) => {
  const { headers } = await createAccount(page, 'Pessoa Apressada', false);
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto('/');
  await page.getByLabel('Data de nascimento').fill('02031960');
  await page.getByRole('radio', { name: 'Feminino' }).click();
  await audit(page, '12-tela-pequena');
  await page.getByRole('button', { name: 'Continuar depois' }).click();
  await expect(page.getByRole('heading', { name: 'Hoje' })).toBeVisible();
  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 10_000 });

  await page.reload();
  await expect(page.getByLabel('Data de nascimento')).toHaveValue('02/03/1960');
  await next(page);
  await page.getByLabel('Altura (cm)').fill('160');
  await page.getByLabel('Peso (kg)').fill('57');
  // A partir dos 60 anos a faixa adequada é outra: perder peso não é oferecido aqui.
  await next(page);
  await choose(page, /^Manter o peso/);
  await next(page);
  // Sem peso desejado e, com nenhum treino, sem as perguntas de treino.
  await expect(title(page, 'Como é o seu dia, fora do treino?')).toBeVisible();
  await choose(page, /^Boa parte em pé/);
  await next(page);
  await choose(page, 'Nenhum');
  await next(page);
  await expect(title(page, 'Seu plano está pronto')).toBeVisible();
  await expect(page.getByText('Passo 6 de 6')).toBeVisible();
  await audit(page, '13-resultado-tela-pequena');
  await page.request.delete('/api/v1/account', { headers });
});
