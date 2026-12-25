import { randomInt } from 'node:crypto';
import { type Page, test as base, expect } from '@playwright/test';

export { type Page, expect } from '@playwright/test';

export const PASSWORD = 'SenhaSegura123!';

/**
 * Cada teste chega à API como uma pessoa diferente, com seu próprio limite de acessos por minuto.
 * Em produção o Nginx sobrescreve este cabeçalho com o IP real.
 */
export const test = base.extend({
  extraHTTPHeaders: async ({}, use) => {
    await use({ 'x-forwarded-for': `198.18.${randomInt(256)}.${randomInt(256)}` });
  }
});

/**
 * Conta nova direto na API. O cookie da sessão é o do próprio navegador: o app já abre conectado.
 * Com `configured`, a primeira configuração já foi feita e o passo a passo não aparece.
 */
export async function createAccount(page: Page, displayName: string, configured = true) {
  const email = `e2e-${Date.now()}-${Math.random().toString(36).slice(2)}@grandfit.test`;
  const res = await page.request.post('/api/v1/auth/register', { data: { email, password: PASSWORD, displayName } });
  expect(res.ok(), await res.text()).toBe(true);
  const { accessToken } = (await res.json()) as { accessToken: string };
  const headers = { Authorization: `Bearer ${accessToken}` };
  if (configured) {
    const saved = await page.request.patch('/api/v1/profile', {
      headers,
      data: { trainingDaysPerWeek: 3, dailyRoutine: 'seated', onboardingCompleted: true }
    });
    expect(saved.ok(), await saved.text()).toBe(true);
  }
  return { email, headers };
}

/** Espera as animações de entrada: no meio delas o texto está meio transparente e o contraste medido não é o real. */
export async function settled(page: Page): Promise<void> {
  await page.waitForFunction(() =>
    document
      .getAnimations()
      .every((a) => a.playState !== 'running' || a.effect?.getComputedTiming().iterations === Infinity)
  );
}
