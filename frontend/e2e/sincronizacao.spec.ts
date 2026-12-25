import AxeBuilder from '@axe-core/playwright';
import { type Page, PASSWORD, createAccount, expect, test } from './test';

test.describe.configure({ mode: 'parallel' });

const today = new Date().toLocaleDateString('en-CA');
const newEmail = () => `e2e-sync-${Date.now()}-${Math.random().toString(36).slice(2)}@grandfit.test`;

const tab = (page: Page, name: string) =>
  page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button', { name });

async function login(page: Page, email: string) {
  const res = await page.request.post('/api/v1/auth/login', { data: { email, password: PASSWORD } });
  expect(res.ok(), await res.text()).toBe(true);
  return { Authorization: `Bearer ${((await res.json()) as { accessToken: string }).accessToken}` };
}

const register = async (page: Page, displayName: string) => (await createAccount(page, displayName)).email;

async function shot(page: Page, name: string) {
  const dir = process.env.E2E_SHOT_DIR;
  if (!dir) return;
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${dir}/${test.info().project.name}-${name}.png` });
}

/** Consulta a conta direto no servidor, sem passar pelo app. */
async function readAccount(page: Page, email: string) {
  const headers = await login(page, email);
  const get = async (path: string) => (await page.request.get(path, { headers })).json();
  return {
    headers,
    diary: (await get(`/api/v1/diary?date=${today}`)) as {
      waterMl: number;
      meals: Array<{ slug: string; entries: Array<{ foodName: string; foodId: string | null }> }>;
    },
    routines: (await get('/api/v1/workouts/routines')) as Array<{
      name: string;
      exercises: Array<{ exercise: { namePt: string } }>;
    }>
  };
}

async function signInOnScreen(page: Page, email: string) {
  await tab(page, 'Perfil').click();
  await page.getByRole('button', { name: /^(Já tenho conta|Entrar)$/ }).click();
  const dialog = page.getByRole('dialog', { name: 'Entrar' });
  await dialog.getByLabel('E-mail').fill(email);
  await dialog.getByLabel('Senha', { exact: true }).fill(PASSWORD);
  await dialog.getByRole('button', { name: 'Entrar', exact: true }).click();
}

async function addCustomFood(page: Page, name: string) {
  await page.getByRole('button', { name: /Abrir Almoço/i }).click();
  await page.getByRole('button', { name: 'Adicionar alimento', exact: true }).click();
  await page.getByRole('button', { name: 'Criar alimento' }).click();
  await page.locator('#cf-name').fill(name);
  await page.locator('#cf-srv-label').fill('1 fatia');
  await page.locator('#cf-srv-grams').fill('60');
  await page.locator('#cf-kcal').fill('180');
  await page.getByRole('button', { name: 'Salvar e adicionar' }).click();
  await expect(page.getByRole('heading', { name: 'Hoje' })).toBeVisible();
}

test('o que foi registrado sem conta vai para a conta criada depois', async ({ page }) => {
  // Hoje o Diário pede conta. Quem usava a versão anterior tem registros guardados sem dono no aparelho:
  // o app é aberto como numa sessão que ainda não pôde ser confirmada, e depois sem sessão nenhuma.
  await page.route('**/api/v1/auth/refresh', (route) => route.fulfill({ status: 503, body: '{}' }));
  await page.addInitScript(() => {
    if (!sessionStorage.getItem('antes')) localStorage.setItem('grandfit_signed_in', '1');
    sessionStorage.setItem('antes', '1');
  });
  await page.goto('/');
  await page.getByRole('button', { name: '250 ml' }).click();
  await addCustomFood(page, 'Bolo da casa');
  await tab(page, 'Treino').click();
  await page.getByRole('button', { name: 'Adicionar modelo Casa sem equipamentos' }).click();
  await expect(page.getByRole('heading', { name: 'Minhas fichas' })).toBeVisible();

  await page.unroute('**/api/v1/auth/refresh');
  await page.evaluate(() => localStorage.removeItem('grandfit_signed_in'));
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Com uma conta, você ganha' })).toBeVisible();
  const email = newEmail();
  await tab(page, 'Perfil').click();
  await page.getByRole('button', { name: 'Criar conta', exact: true }).click();
  const dialog = page.getByRole('dialog', { name: 'Criar conta' });
  await dialog.getByLabel('Seu nome').fill('Pessoa Sync');
  await dialog.getByLabel('E-mail').fill(email);
  await dialog.getByLabel(/Senha/i).fill(PASSWORD);
  await dialog.getByRole('button', { name: /Criar conta e continuar/i }).click();
  await expect(page.getByRole('dialog', { name: 'Confirmar e-mail' })).toBeVisible({ timeout: 10_000 });

  const account = await readAccount(page, email);
  expect(account.diary.waterMl).toBe(250);
  const lunch = account.diary.meals.find((m) => m.slug === 'lunch');
  expect(lunch?.entries.map((e) => e.foodName)).toEqual(['Bolo da casa']);
  expect(lunch?.entries[0].foodId).not.toBeNull();
  expect(account.routines).toHaveLength(1);
  expect(account.routines[0].exercises.length).toBeGreaterThan(3);
  await page.request.delete('/api/v1/account', { headers: account.headers });
});

test('exercício próprio e refeição criados sem internet chegam ao voltar', async ({ page, context }) => {
  const email = await register(page, 'Pessoa Offline');
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Hoje' })).toBeVisible();
  await page.waitForFunction(async () => (await navigator.serviceWorker.ready).active?.state === 'activated');
  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 10_000 });

  await context.setOffline(true);
  await tab(page, 'Diário').click();
  await addCustomFood(page, 'Torta sem sinal');
  await tab(page, 'Treino').click();
  await page.getByRole('button', { name: 'Exercícios' }).click();
  await page.getByRole('button', { name: 'Criar', exact: true }).click();
  await page.locator('#custom-ex-name').fill('Remada na toalha');
  await page.getByRole('button', { name: 'Salvar exercício' }).click();
  await expect(page.getByText('Exercício "Remada na toalha" criado')).toBeVisible();
  await page.getByRole('button', { name: 'Voltar' }).click();

  await context.setOffline(false);
  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 10_000 });

  const account = await readAccount(page, email);
  const lunch = account.diary.meals.find((m) => m.slug === 'lunch');
  expect(lunch?.entries.map((e) => e.foodName)).toEqual(['Torta sem sinal']);
  const found = await page.request.get('/api/v1/workouts/exercises?q=remada%20na%20toalha', {
    headers: account.headers
  });
  expect(((await found.json()) as { items: Array<{ namePt: string }> }).items[0]?.namePt).toBe('Remada na toalha');
  await page.request.delete('/api/v1/account', { headers: account.headers });
});

test('duas contas no mesmo aparelho não se misturam', async ({ page, context }) => {
  const first = await register(page, 'Primeira Pessoa');
  await page.goto('/');
  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 10_000 });
  await tab(page, 'Diário').click();

  // A primeira pessoa registra água sem internet e sai antes de sincronizar.
  await context.setOffline(true);
  await page.getByRole('button', { name: '250 ml' }).click();
  await expect(page.getByText('250 /')).toBeVisible();
  await tab(page, 'Perfil').click();
  await page.getByRole('button', { name: 'Sair da conta' }).click();
  await expect(page.getByRole('button', { name: /^(Já tenho conta|Entrar)$/ })).toBeVisible();

  // Com a internet de volta, a sessão também termina no servidor: recarregar não reabre a conta.
  const closed = page.waitForResponse((r) => r.url().endsWith('/api/v1/auth/logout'));
  await context.setOffline(false);
  await closed;
  await page.reload();
  await tab(page, 'Perfil').click();
  await expect(page.getByRole('button', { name: /^(Já tenho conta|Entrar)$/ })).toBeVisible();

  const second = await register(page, 'Segunda Pessoa');
  await page.request.post('/api/v1/auth/logout');
  await signInOnScreen(page, second);
  await expect(page.getByText('Bem-vindo, Segunda Pessoa')).toBeVisible({ timeout: 10_000 });
  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 10_000 });
  await tab(page, 'Diário').click();
  await expect(page.getByText('250 /')).toBeHidden();
  const secondAccount = await readAccount(page, second);
  expect(secondAccount.diary.waterMl).toBe(0);

  // Quando a primeira volta, o registro dela é enviado.
  await tab(page, 'Perfil').click();
  await page.getByRole('button', { name: 'Sair da conta' }).click();
  await signInOnScreen(page, first);
  await expect(page.getByText('Bem-vindo, Primeira Pessoa')).toBeVisible({ timeout: 10_000 });
  await expect(page.getByText('250 /')).toBeVisible({ timeout: 10_000 });
  const firstAccount = await readAccount(page, first);
  expect(firstAccount.diary.waterMl).toBe(250);

  await page.request.delete('/api/v1/account', { headers: firstAccount.headers });
  await page.request.delete('/api/v1/account', { headers: secondAccount.headers });
});

test('excluir a conta só confirma quando os dados saem do servidor', async ({ page, context }) => {
  const email = await register(page, 'Pessoa de Saída');
  await page.goto('/');
  await addCustomFood(page, 'Pão da despedida');
  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 10_000 });

  await context.setOffline(true);
  await page.getByRole('button', { name: 'Privacidade e dados' }).click();
  await page.getByRole('button', { name: 'Quero excluir meus dados' }).click();
  await page.getByRole('button', { name: 'Confirmar exclusão' }).click();
  await expect(page.getByText(/Conecte-se à internet/i)).toBeVisible();

  await context.setOffline(false);
  await page.getByRole('button', { name: 'Confirmar exclusão' }).click();
  await tab(page, 'Perfil').click();
  await expect(page.getByRole('button', { name: /^(Já tenho conta|Entrar)$/ })).toBeVisible({
    timeout: 10_000
  });
  await expect(tab(page, 'Diário')).toBeHidden();
  await expect(page.getByText('Pão da despedida')).toBeHidden();

  const res = await page.request.post('/api/v1/auth/login', { data: { email, password: PASSWORD } });
  expect(res.status()).toBe(401);
});

test('a refeição escolhida continua a mesma quando a conta termina de carregar', async ({ page }) => {
  const email = await register(page, 'Pessoa Rápida');
  // Segura a resposta do diário para a pessoa abrir o Jantar antes de a conta carregar.
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.route(/\/api\/v1\/diary\?/, async (route) => {
    await held;
    await route.continue();
  });
  await page.goto('/');
  await page.getByRole('button', { name: /Abrir Jantar/i }).click();
  const loaded = page.waitForResponse(/\/api\/v1\/diary\?/);
  release();
  await loaded;
  await expect(page.getByRole('dialog', { name: 'Jantar' })).toBeVisible();
  await page.getByRole('button', { name: 'Adicionar alimento', exact: true }).click();
  await page.getByRole('button', { name: 'Criar alimento' }).click();
  await page.locator('#cf-name').fill('Sopa da noite');
  await page.locator('#cf-srv-label').fill('1 prato');
  await page.locator('#cf-srv-grams').fill('300');
  await page.locator('#cf-kcal').fill('210');
  await page.getByRole('button', { name: 'Salvar e adicionar' }).click();
  await expect(page.getByRole('button', { name: /Abrir Jantar, 210 calorias/ })).toBeVisible();
  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 10_000 });
  const account = await readAccount(page, email);
  const dinner = account.diary.meals.find((m) => m.slug === 'dinner');
  expect(dinner?.entries.map((e) => e.foodName)).toEqual(['Sopa da noite']);
  await page.request.delete('/api/v1/account', { headers: account.headers });
});

test('a conta volta sozinha quando o servidor falha ao abrir o app', async ({ page }) => {
  const email = await register(page, 'Pessoa Paciente');
  let failures = 0;
  await page.route('**/api/v1/auth/refresh', async (route) => {
    if (failures > 0) return route.continue();
    failures += 1;
    return route.fulfill({ status: 503, contentType: 'application/json', body: '{}' });
  });
  await page.goto('/');
  await page.getByRole('button', { name: '250 ml' }).click();
  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 15_000 });
  const account = await readAccount(page, email);
  expect(account.diary.waterMl).toBe(250);
  await page.request.delete('/api/v1/account', { headers: account.headers });
});

test('nenhuma resposta da conta fica guardada no cache do navegador', async ({ page }) => {
  const email = await register(page, 'Pessoa Reservada');
  await page.goto('/');
  await page.waitForFunction(async () => (await navigator.serviceWorker.ready).active?.state === 'activated');
  await page.reload();
  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 10_000 });
  await tab(page, 'Treino').click();
  await expect(page.getByRole('heading', { name: 'Treino', exact: true })).toBeVisible();
  const cached = await page.evaluate(async () => {
    const urls: string[] = [];
    for (const name of await caches.keys()) {
      for (const request of await (await caches.open(name)).keys()) urls.push(new URL(request.url).pathname);
    }
    return urls.filter((url) => url.startsWith('/api/'));
  });
  expect(cached.filter((url) => !/\/(foods\/search|exercises\/catalog)$/.test(url))).toEqual([]);
  const { headers } = await readAccount(page, email);
  await page.request.delete('/api/v1/account', { headers });
});

test('recarregar durante a renovação da sessão não tira a pessoa da conta', async ({ page }) => {
  const email = await register(page, 'Pessoa Apressada');
  for (let i = 0; i < 3; i += 1) {
    const renewing = page.waitForRequest('**/api/v1/auth/refresh');
    await page.goto('/', { waitUntil: 'commit' });
    await renewing;
  }
  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 15_000 });
  const { headers } = await readAccount(page, email);
  await page.request.delete('/api/v1/account', { headers });
});

test('renomear uma refeição vale para todos os dias e chega à conta', async ({ page, context }) => {
  const email = await register(page, 'Pessoa Organizada');
  await page.goto('/');
  await page.waitForFunction(async () => (await navigator.serviceWorker.ready).active?.state === 'activated');
  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 10_000 });
  await tab(page, 'Diário').click();

  await context.setOffline(true);
  await page.getByRole('button', { name: /Abrir Jantar/ }).click();
  await shot(page, 'renomear-1-vazia');
  await page.getByRole('button', { name: 'Renomear', exact: true }).click();
  const sheet = page.getByRole('dialog', { name: 'Renomear refeição' });
  await expect(sheet.getByLabel('Nome da refeição')).toHaveValue('Jantar');
  await shot(page, 'renomear-2-folha');
  const audit = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
  expect(audit.violations).toEqual([]);
  await sheet.getByLabel('Nome da refeição').fill('Ceia leve');
  await sheet.getByRole('button', { name: 'Salvar nome' }).click();
  await expect(page.getByRole('dialog', { name: 'Ceia leve' })).toBeVisible();
  await context.setOffline(false);
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: 'Abrir Ceia leve, sem registros' })).toBeVisible();

  await tab(page, 'Perfil').click();
  await expect(page.getByText('Em dia')).toBeVisible({ timeout: 10_000 });
  const { headers, diary } = await readAccount(page, email);
  const meals = diary.meals as Array<{ slug: string; name?: string }>;
  expect(meals.find((m) => m.slug === 'dinner')?.name).toBe('Ceia leve');
  await page.request.delete('/api/v1/account', { headers });
});
