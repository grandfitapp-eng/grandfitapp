import AxeBuilder from '@axe-core/playwright';
import { type Page, PASSWORD, createAccount, expect, test } from './test';

test.describe.configure({ mode: 'parallel' });

const SHOTS = process.env.E2E_SHOT_DIR;

async function signIn(page: Page) {
  const { email } = await createAccount(page, 'Pessoa Gerador');
  await nav(page, 'Perfil');
  await page.getByRole('button', { name: 'Já tenho conta', exact: true }).click();
  const dialog = page.getByRole('dialog', { name: 'Entrar' });
  await dialog.getByLabel('E-mail').fill(email);
  await dialog.getByLabel('Senha', { exact: true }).fill(PASSWORD);
  await dialog.getByRole('button', { name: 'Entrar', exact: true }).click();
  await expect(dialog).toBeHidden();
}

const nav = (page: Page, name: string) =>
  page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button', { name }).click();

async function openGenerator(page: Page) {
  await nav(page, 'Treino');
  await page.getByRole('button', { name: 'Gerar treino' }).click();
  await expect(page.getByRole('heading', { name: 'Gerar treino', level: 1 })).toBeVisible();
}

const cta = (page: Page) => page.getByRole('button', { name: 'Gerar treino', exact: true });
const pick = (page: Page, name: string) => page.getByRole('button', { name, exact: true }).click();
const exercises = (page: Page) => page.getByRole('list').getByRole('button', { name: /^Ver como fazer / });
const names = (page: Page) =>
  exercises(page).evaluateAll((els) => els.map((el) => el.getAttribute('aria-label')?.slice(15)));

/** Confere acessibilidade nos dois temas e, se pedido, guarda a imagem da tela. */
async function audit(page: Page, shot: string) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme });
    await page.waitForTimeout(400);
    const result = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(result.violations, `${shot} ${colorScheme}`).toEqual([]);
    if (SHOTS) {
      const size = page.viewportSize();
      await page.screenshot({ path: `${SHOTS}/${shot}-${size?.width}-${colorScheme}.png` });
    }
  }
  await page.emulateMedia({ colorScheme: 'light' });
}

test('da aba Treino ao treino pronto: escolhe, entende, troca, desfaz e salva', async ({ page }) => {
  await page.goto('/');
  await signIn(page);
  await nav(page, 'Treino');
  await page.getByText('Fichas prontas').scrollIntoViewIfNeeded();
  await audit(page, 'g0-entrada');
  await page.getByRole('button', { name: 'Gerar treino' }).click();

  // Cada escolha que falta é explicada, uma de cada vez
  await cta(page).click();
  await expect(page.getByRole('alert')).toHaveText('Escolha pelo menos uma parte do corpo.');
  await pick(page, 'Peito');
  await expect(page.getByText('Empurrar: uma porta, um carrinho, o próprio corpo do chão.')).toBeVisible();
  await pick(page, 'Tríceps');
  await cta(page).click();
  await expect(page.getByRole('alert')).toContainText('Marque com o que você vai treinar.');
  await pick(page, 'Halteres');
  await expect(page.getByRole('button', { name: 'Barra fixa', exact: true })).toBeHidden();
  await pick(page, 'Banco que inclina');
  await cta(page).click();
  await expect(page.getByRole('alert')).toContainText('Conte a sua experiência.');
  await audit(page, 'g1-experiencia');
  await page.getByRole('button', { name: /^Iniciante/ }).click();
  await pick(page, 'Ganhar massa muscular');
  await page.evaluate(() => window.scrollTo(0, 0));
  await audit(page, 'g2-escolhas');
  await cta(page).click();

  // O resultado explica para que serve e traz os cuidados abertos na primeira vez
  await expect(page.getByRole('heading', { name: 'Peito e tríceps' })).toBeFocused();
  await expect(page.getByText('Este treino trabalha o peito e o tríceps.')).toBeVisible();
  await expect(page.getByText('não substitui a orientação de um profissional')).toBeVisible();
  await expect(exercises(page)).toHaveCount(6);
  await audit(page, 'g3-treino');
  await page.getByRole('heading', { name: 'Exercícios' }).evaluate((el) => el.scrollIntoView());
  await audit(page, 'g4-lista');

  // Trocar um exercício e desfazer
  const before = await names(page);
  await page.getByRole('button', { name: `Trocar ${before[1]}`, exact: true }).click();
  const dialog = page.getByRole('dialog', { name: 'Trocar exercício' });
  await audit(page, 'g5-trocar');
  await dialog.getByRole('button').filter({ hasText: 'Halteres' }).first().click();
  await expect(dialog).toBeHidden();
  await expect.poll(() => names(page)).not.toEqual(before);
  await page.getByRole('button', { name: 'Desfazer' }).click();
  await expect.poll(() => names(page)).toEqual(before);

  // Gerar outro muda ao menos metade, e também se desfaz
  await page.getByRole('button', { name: 'Gerar outro' }).click();
  await expect.poll(() => names(page)).not.toEqual(before);
  const other = await names(page);
  expect(other.filter((n) => before.includes(n)).length).toBeLessThanOrEqual(3);

  await page.getByRole('button', { name: 'Salvar como ficha' }).click();
  await expect(page.getByLabel('Nome da ficha')).toHaveValue('Peito e tríceps');
  await page.getByRole('button', { name: 'Salvar ficha' }).click();
  await expect(page.getByRole('heading', { name: 'Minhas fichas' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Iniciar Peito e tríceps' })).toBeVisible();

  // A segunda vez lembra as respostas
  await page.getByRole('button', { name: 'Gerar treino' }).click();
  await expect(page.getByRole('button', { name: 'Peito', exact: true })).toHaveAttribute('aria-pressed', 'true');
  await expect(page.getByText('Iniciante · Ganhar massa muscular · 45 minutos')).toBeVisible();
});

test('faltou equipamento: explica e oferece a saída', async ({ page }) => {
  await page.goto('/');
  await signIn(page);
  await openGenerator(page);
  await pick(page, 'Glúteos');
  await pick(page, 'Kettlebell');
  await page.getByRole('button', { name: /^Ajustes/ }).click();
  await page.getByRole('button', { name: /^Ajustes/ }).click();
  await page.getByRole('button', { name: /^Iniciante/ }).click();
  await cta(page).click();
  await expect(
    page.getByText('Não há exercícios de glúteos só com kettlebell no nível iniciante.')
  ).toBeVisible();
  await audit(page, 'g6-faltou');
  await page.getByRole('button', { name: 'Incluir peso do corpo' }).click();
  await expect(exercises(page).first()).toBeVisible();
});

test('depois de preparado, gera e começa o treino sem internet', async ({ page, context }) => {
  await page.goto('/');
  await signIn(page);
  await openGenerator(page);
  await expect(cta(page)).toBeEnabled();
  await context.setOffline(true);
  await pick(page, 'Abdômen');
  await pick(page, 'Peso do corpo');
  await page.getByRole('button', { name: /^Iniciante/ }).click();
  await cta(page).click();
  await expect(exercises(page)).toHaveCount(3);
  await page.getByRole('button', { name: 'Começar agora' }).click();
  await expect(page.getByRole('region', { name: 'Execução de treino ao vivo' })).toBeVisible();
  await expect(page.getByText('Abdômen').first()).toBeVisible();
});

test('sem conta, diz o que fazer em vez de falhar', async ({ page }) => {
  await page.goto('/');
  await openGenerator(page);
  await expect(page.getByText('Entre na sua conta para baixar os exercícios.')).toBeVisible();
  await expect(cta(page)).toBeDisabled();
});

/** Abre o app já com a conta conectada e devolve o acesso à API. */
const account = async (page: Page) => (await createAccount(page, 'Pessoa Gerador')).headers;

interface CatalogRow {
  id: string;
  muscleGroup: string;
  equipment: string;
  trackingMode: string;
}

async function pastWorkout(page: Page, headers: Record<string, string>, daysAgo: number, ids: string[]) {
  const date = new Date();
  date.setDate(date.getDate() - daysAgo);
  const logDate = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
  const res = await page.request.post('/api/v1/workouts/sessions/finish', {
    headers,
    data: {
      title: 'Treino passado',
      logDate,
      startedAt: `${logDate}T12:00:00Z`,
      finishedAt: `${logDate}T12:40:00Z`,
      durationSec: 2400,
      exercises: ids.map((exerciseId) => ({
        exerciseId,
        restSeconds: 60,
        sets: [{ setNumber: 1, setType: 'working', weightKg: 17, reps: 12, completed: true }]
      }))
    }
  });
  expect(res.ok(), await res.text()).toBe(true);
}

test('usa os treinos da pessoa: sugere o que faltou, avisa o que foi ontem e repete a carga', async ({ page }) => {
  const headers = await account(page);
  const catalog = (await (
    await page.request.get('/api/v1/workouts/generator/catalog', { headers })
  ).json()) as { items: CatalogRow[] };
  const ids = (part: string) =>
    catalog.items
      .filter((i) => i.muscleGroup === part && i.equipment === 'dumbbell' && i.trackingMode === 'weight_reps')
      .map((i) => i.id);
  // Antebraços ficam fora dos exercícios que o aparelho baixa: a carga tem de vir do histórico.
  await pastWorkout(page, headers, 5, ids('forearms'));
  await pastWorkout(page, headers, 1, [ids('quads')[0], ids('chest')[0]]);

  await page.goto('/');
  await openGenerator(page);
  const include = page.getByRole('button', { name: 'Incluir costas e posterior de coxa' });
  await expect(
    page.getByText('Nos últimos 7 dias, você não fez exercícios de costas nem de posterior de coxa.')
  ).toBeVisible();
  await audit(page, 'h1-sugestao');
  await include.click();
  await expect(include).toBeHidden();
  await expect(page.getByRole('button', { name: 'Costas', exact: true })).toHaveAttribute('aria-pressed', 'true');
  await expect(page.getByRole('heading', { name: 'O que você quer treinar?' })).toBeFocused();

  await pick(page, 'Costas');
  await pick(page, 'Posterior de coxa');
  await pick(page, 'Peito');
  await pick(page, 'Quadríceps');
  await pick(page, 'Antebraços');
  await pick(page, 'Halteres');
  await pick(page, 'Banco que inclina');
  await page.getByRole('button', { name: /^Iniciante/ }).click();
  await cta(page).click();
  await expect(
    page.getByText('Você treinou quadríceps e peito ontem. Pode valer dar mais um dia de descanso.')
  ).toBeVisible();
  await audit(page, 'h2-aviso');

  await page.getByRole('button', { name: 'Escolhas' }).click();
  await pick(page, 'Peito');
  await pick(page, 'Quadríceps');
  await cta(page).click();
  await page.getByRole('button', { name: 'Começar agora' }).click();
  await expect(page.getByRole('region', { name: 'Execução de treino ao vivo' })).toBeVisible();
  await expect(page.getByLabel(/^Carga/).first()).toHaveValue('17');
});

test('as respostas da conta valem mesmo quando chegam com a tela aberta', async ({ page }) => {
  const headers = await account(page);
  const saved = await page.request.patch('/api/v1/workouts/prefs', {
    headers,
    data: { trainingLevel: 'intermediate', trainingGoal: 'strength', trainingMinutes: 30, availableEquipment: ['dumbbell'] }
  });
  expect(saved.ok(), await saved.text()).toBe(true);
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.route('**/api/v1/workouts/prefs', async (route) => {
    await held;
    await route.continue();
  });
  await page.goto('/');
  await openGenerator(page);
  await expect(page.getByText('Conte a sua experiência · Saúde e disposição · 45 minutos')).toBeVisible();
  release();
  await expect(page.getByText('Intermediário · Ganhar força · 30 minutos')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Halteres', exact: true })).toHaveAttribute('aria-pressed', 'true');
});

test('Treino guarda as respostas do gerador, e elas voltam depois de recarregar', async ({ page }) => {
  await account(page);
  await page.goto('/');
  await nav(page, 'Treino');
  await page.getByRole('button', { name: /^Equipamentos e treino/ }).click();
  const sheet = page.getByRole('dialog', { name: 'Equipamentos e treino' });
  await sheet.getByRole('button', { name: 'Acessórios', exact: true }).click();
  await sheet.getByRole('button', { name: 'Halteres', exact: true }).click();
  await sheet.getByRole('button', { name: 'Banco', exact: true }).click();
  await expect(sheet.getByText('Conte a sua experiência · Saúde e disposição · 45 minutos')).toBeVisible();
  await audit(page, 'h3-perfil-fechado');
  await sheet.getByRole('button', { name: /^Para gerar treinos/ }).click();
  await sheet.getByRole('button', { name: /^Avançado/ }).click();
  await sheet.getByRole('button', { name: 'Ganhar força', exact: true }).click();
  const synced = page.waitForResponse((r) => r.url().includes('/api/v1/') && r.request().method() !== 'GET' && r.ok());
  await sheet.getByRole('radio', { name: '20', exact: true }).click();
  await synced;
  await sheet.getByRole('button', { name: /^Avançado/ }).scrollIntoViewIfNeeded();
  await audit(page, 'h4-perfil-aberto');

  await page.reload();
  await openGenerator(page);
  await expect(page.getByText('Avançado · Ganhar força · 20 minutos')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Halteres', exact: true })).toHaveAttribute('aria-pressed', 'true');
  await expect(page.getByRole('button', { name: 'Banco', exact: true })).toHaveAttribute('aria-pressed', 'true');
});

test('biblioteca filtra antebraços e acessórios', async ({ page }) => {
  await account(page);
  await page.goto('/');
  await nav(page, 'Treino');
  await page.getByRole('button', { name: 'Exercícios' }).click();
  const filters = page.getByRole('region', { name: 'Biblioteca de exercícios' });
  await filters.getByRole('button', { name: 'Antebraços', exact: true }).click();
  await expect(filters.getByText('22 exercícios')).toBeVisible();
  await filters.getByRole('button', { name: 'Acessórios', exact: true }).click();
  await expect(filters.getByText('Antebraços · Acessório').first()).toBeVisible();
  await expect(filters.getByText(/· (Halteres|Barra|Polia)$/)).toHaveCount(0);
  await audit(page, 'h5-biblioteca');
});
