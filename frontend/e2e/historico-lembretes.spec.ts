import AxeBuilder from '@axe-core/playwright';
import { type Page, createAccount, expect, test } from './test';

const SHOT_DIR = process.env.E2E_SHOT_DIR || '';

let page: Page;
let headers: Record<string, string> = {};

const auth = () => headers;

function isoDay(monthsAgo: number, day: number): string {
  const now = new Date();
  const date = new Date(now.getFullYear(), now.getMonth() - monthsAgo, day);
  const mm = String(date.getMonth() + 1).padStart(2, '0');
  return `${date.getFullYear()}-${mm}-${String(day).padStart(2, '0')}`;
}

async function finishWorkout(title: string, logDate: string, exerciseId: string) {
  const set = { durationSec: null, distanceM: null, rpe: null, completed: true };
  const res = await page.request.post('/api/v1/workouts/sessions/finish', {
    headers: auth(),
    data: {
      title,
      logDate,
      startedAt: `${logDate}T12:00:00Z`,
      finishedAt: `${logDate}T12:42:00Z`,
      durationSec: 2520,
      exercises: [
        {
          exerciseId,
          restSeconds: 90,
          sets: [
            { ...set, setNumber: 1, setType: 'warmup', weightKg: 20, reps: 15 },
            { ...set, setNumber: 2, setType: 'working', weightKg: 62.5, reps: 8 }
          ]
        }
      ]
    }
  });
  expect(res.ok(), await res.text()).toBe(true);
}

async function expectAccessible(label: string) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
    .analyze();
  const serious = violations.filter((v) => v.impact === 'critical' || v.impact === 'serious');
  expect(serious, `${label}: ${JSON.stringify(serious, null, 2)}`).toEqual([]);
}

async function capture(name: string) {
  if (SHOT_DIR && test.info().project.name === 'iphone-14') {
    await page.screenshot({ path: `${SHOT_DIR}/${name}.png`, animations: 'disabled' });
  }
}

// Conta nova por teste. O cookie de sessão é o do próprio navegador: o app já abre conectado.
test.beforeEach(async ({ page: testPage }) => {
  page = testPage;
  ({ headers } = await createAccount(page, 'Pessoa Teste'));
});

test.afterEach(async () => {
  await page.request.delete('/api/v1/account', { headers: auth() });
});

test('histórico abre treinos antigos com cada série e navega pelos meses', async () => {
  const list = await page.request.get('/api/v1/workouts/exercises?q=supino%20reto%20com%20barra', {
    headers: auth()
  });
  const exercise = ((await list.json()) as { items: Array<{ id: string; namePt: string }> }).items[0];
  await finishWorkout('Treino antigo', isoDay(2, 10), exercise.id);
  await finishWorkout('Treino do mês', isoDay(0, 1), exercise.id);

  await page.goto('/');
  const nav = page.getByRole('navigation', { name: 'Navegação principal' });
  await nav.getByRole('button', { name: 'Treino' }).click();
  await page.getByRole('button', { name: 'Ver histórico' }).click();
  await expect(page.getByRole('heading', { name: 'Histórico', exact: true })).toBeVisible();
  await expect(page.getByRole('heading', { name: '1 treino no mês' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Próximo mês' })).toBeDisabled();
  await capture('15-historico-light');
  await expectAccessible('Histórico claro');

  // Mês sem treino oferece um caminho de volta; dois meses atrás traz o treino do servidor.
  await page.getByRole('button', { name: 'Mês anterior' }).click();
  await expect(page.getByText('Nenhum treino concluído neste mês.')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Ir para o último treino' })).toBeVisible();
  await page.getByRole('button', { name: 'Mês anterior' }).click();
  await page.getByRole('button', { name: 'Dia 10, com treino' }).click();
  await expect(page.getByRole('heading', { name: 'Dia 10', exact: true })).toBeVisible();
  await page.getByRole('button', { name: /Treino antigo/ }).click();

  const dialog = page.getByRole('dialog', { name: 'Treino antigo' });
  await expect(dialog.getByRole('heading', { name: exercise.namePt })).toBeVisible();
  await expect(dialog.getByText('Série 1 · Aquecimento')).toBeVisible();
  await expect(dialog.getByText('20 kg · 15 reps')).toBeVisible();
  await expect(dialog.getByText('62,5 kg · 8 reps')).toBeVisible();
  await page.waitForTimeout(300);
  await capture('16-treino-antigo-light');
  await expectAccessible('Detalhe do treino claro');

  await page.emulateMedia({ colorScheme: 'dark' });
  await page.evaluate(() => document.documentElement.classList.add('dark'));
  await capture('16-treino-antigo-dark');

  // Repetir leva à execução; um segundo treino não apaga as séries já marcadas.
  await dialog.getByRole('button', { name: 'Repetir treino' }).click();
  await page.getByRole('button', { name: /Concluir série 1/i }).first().click();
  await page.getByRole('button', { name: 'Minimizar treino' }).click();
  await page.getByRole('button', { name: 'Repetir Treino do mês' }).click();
  await expect(page.getByText('Finalize o treino em andamento antes de começar outro')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Finalizar', exact: true })).toBeVisible();

  expect(
    await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth)
  ).toBe(false);
});

test('treinos da conta aparecem mesmo quando a aba abre antes de a sessão voltar', async () => {
  const list = await page.request.get('/api/v1/workouts/exercises?q=supino%20reto%20com%20barra', {
    headers: auth()
  });
  const exercise = ((await list.json()) as { items: Array<{ id: string }> }).items[0];
  await finishWorkout('Treino do mês', isoDay(0, 1), exercise.id);

  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.route('**/api/v1/auth/refresh', async (route) => {
    await held;
    await route.continue();
  });
  await page.goto('/');
  await page
    .getByRole('navigation', { name: 'Navegação principal' })
    .getByRole('button', { name: 'Treino' })
    .click();
  await expect(page.getByRole('heading', { name: 'Fichas prontas' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Ver histórico' })).toBeHidden();
  release();
  await expect(page.getByRole('button', { name: 'Ver histórico' })).toBeVisible();
});

test('ativar notificações registra o aparelho e envia os lembretes ao servidor', async () => {
  // O navegador de teste não fala com o serviço de push: simula só a assinatura do navegador.
  await page.addInitScript(() => {
    let active = false;
    const endpoint = `https://fcm.googleapis.com/fcm/send/e2e-${crypto.randomUUID()}`;
    const subscription = {
      endpoint,
      options: { applicationServerKey: null },
      toJSON: () => ({ endpoint, keys: { p256dh: 'p', auth: 'a' } }),
      unsubscribe: async () => {
        active = false;
        return true;
      }
    };
    const proto = PushManager.prototype as unknown as Record<string, unknown>;
    proto.getSubscription = async () => (active ? subscription : null);
    proto.subscribe = async () => {
      active = true;
      return subscription;
    };
    Object.defineProperty(Notification, 'permission', {
      configurable: true,
      get: () => (window as unknown as { granted?: boolean }).granted ? 'granted' : 'default'
    });
    Notification.requestPermission = async () => {
      (window as unknown as { granted?: boolean }).granted = true;
      return 'granted';
    };
  });
  const calls: string[] = [];
  await page.route('**/api/v1/push/subscriptions', async (route) => {
    calls.push(route.request().method());
    await route.fulfill({ status: 204 });
  });

  await page.goto('/');
  await page.waitForFunction(async () => Boolean((await navigator.serviceWorker.getRegistration())?.active));
  await page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button', { name: 'Perfil' }).click();
  await page.getByRole('button', { name: /Lembretes/ }).click();
  const dialog = page.getByRole('dialog', { name: 'Lembretes de refeição' });
  await dialog.getByRole('button', { name: 'Ativar notificações neste aparelho' }).click();
  await expect(dialog.getByRole('button', { name: 'Desativar notificações neste aparelho' })).toBeVisible();
  await expect(dialog.getByText('mesmo com o app fechado')).toBeVisible();
  await capture('17-lembretes-ativos');
  await expectAccessible('Lembretes');

  await expect
    .poll(async () => {
      const res = await page.request.get('/api/v1/reminders', { headers: auth() });
      return ((await res.json()) as Array<{ mealName: string }>).map((r) => r.mealName).sort();
    })
    .toEqual(['Almoço', 'Jantar', 'Lanches']);

  await dialog.getByRole('button', { name: 'Desativar notificações neste aparelho' }).click();
  await expect(dialog.getByRole('button', { name: 'Ativar notificações neste aparelho' })).toBeVisible();
  expect(calls).toEqual(['POST', 'DELETE']);
});
