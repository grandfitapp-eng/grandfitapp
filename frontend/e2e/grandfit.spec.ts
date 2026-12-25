import AxeBuilder from '@axe-core/playwright';
import { expect, settled, test } from './test';

const SHOT_DIR = process.env.E2E_SHOT_DIR || '';

test.describe('GrandFit PWA — Mobile E2E, Locked Flows, Offline Sync & WCAG 2.2 AA', () => {
  test('full nutrition workflow + locked UX contract + Light/Dark axe-core audit', async ({
    page,
    context
  }, testInfo) => {
    const capture = async (name: string) => {
      if (SHOT_DIR && testInfo.project.name === 'iphone-14') {
        await page.screenshot({ path: `${SHOT_DIR}/${name}.png`, fullPage: false });
      }
    };

    const consoleErrors: string[] = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });

    await page.goto('/');

    // 0. Sem conta, o Perfil convida a criar uma e não mostra dados de exemplo
    const nav = page.getByRole('navigation', { name: 'Navegação principal' });
    await expect(page.getByRole('heading', { name: 'Perfil', exact: true })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Com uma conta, você ganha' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Meta diária' })).toBeHidden();
    await capture('06-perfil-sem-conta');

    // Register real account against running Rust backend + verify real OTP delivered via Mailpit!
    const uniq = `${Date.now()}-${testInfo.project.name}`;
    const testEmail = `e2e.${uniq}@grandfit.test`;
    await page.getByRole('button', { name: 'Criar conta', exact: true }).click();
    const authDialog = page.getByRole('dialog', { name: 'Criar conta' });
    await expect(authDialog).toBeVisible();

    // Verify hybrid login links (OTP passwordless & forgot password) exist cleanly
    await authDialog.getByRole('radio', { name: 'Já tenho conta' }).click();
    await expect(page.getByRole('button', { name: /Entrar com código por e-mail/i })).toBeVisible();
    await expect(page.getByRole('button', { name: /Esqueci minha senha/i })).toBeVisible();
    await page.getByRole('radio', { name: 'Criar conta' }).click();

    await authDialog.getByLabel('Seu nome').fill('Marina E2E');
    await authDialog.getByLabel('E-mail').fill(testEmail);
    await authDialog.getByLabel(/Senha/i).fill('SenhaSegura123!');
    await authDialog.getByRole('button', { name: /Criar conta e continuar/i }).click();

    // Transitions straight into 6-digit email verification step inside the same sheet
    const verifyDialog = page.getByRole('dialog', { name: 'Confirmar e-mail' });
    await expect(verifyDialog).toBeVisible({ timeout: 10_000 });

    // Fetch real 6-digit OTP from local Mailpit API (delivered by Rust email_outbox worker!)
    let otpCode = '';
    for (let attempt = 0; attempt < 20; attempt++) {
      const listRes = await page.request.get('http://127.0.0.1:8026/api/v1/messages');
      if (listRes.ok()) {
        const listJson = (await listRes.json()) as {
          messages?: Array<{ ID: string; To?: Array<{ Address: string }> }>;
        };
        const hit = listJson.messages?.find((m) =>
          m.To?.some((t) => t.Address.toLowerCase() === testEmail.toLowerCase())
        );
        if (hit) {
          const detailRes = await page.request.get(`http://127.0.0.1:8026/api/v1/message/${hit.ID}`);
          if (detailRes.ok()) {
            const detail = (await detailRes.json()) as { Text?: string };
            const match = detail.Text?.match(/Seu código:\s*(\d{6})/);
            if (match?.[1]) {
              otpCode = match[1];
              break;
            }
          }
        }
      }
      await page.waitForTimeout(250);
    }
    expect(otpCode).toMatch(/^\d{6}$/);

    await verifyDialog.getByLabel('Código de 6 dígitos').fill(otpCode);
    await verifyDialog.getByRole('button', { name: 'Confirmar e-mail', exact: true }).click();
    await expect(verifyDialog).toBeHidden({ timeout: 10_000 });

    // A primeira configuração tem teste próprio (configuracao.spec.ts); aqui a pessoa deixa para depois.
    await expect(page.getByRole('heading', { name: 'Sobre você' })).toBeVisible({ timeout: 10_000 });
    await page.getByRole('button', { name: 'Continuar depois' }).click();

    // 1. 01 · Dieta renders cleanly with barra de 5 abas (Dieta, Treino, Corpo, Comunidade, Perfil) + [Calendar] & [Search] top-right
    await expect(page.getByRole('heading', { name: 'Dieta' })).toBeVisible();
    const navButtons = page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button');
    await expect(navButtons).toHaveCount(5);
    await expect(page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button', { name: 'Dieta' })).toHaveAttribute('aria-current', 'page');

    // Monthly calendar expand & collapse (Bloco A)
    await page.getByRole('button', { name: /Abrir calendário mensal/i }).click();
    await expect(page.getByRole('region', { name: 'Calendário mensal' })).toBeVisible();
    await page.getByRole('button', { name: /Recolher calendário mensal/i }).click();

    // Quick water add (+250 ml) + SplitAccordion (Fibras & Sódio inside Hero Card)
    await page.getByRole('button', { name: '250 ml' }).click();
    await expect(page.getByText('250 de')).toBeVisible();

    const microToggle = page.getByRole('button', { name: /Fibras.*Sódio/i });
    await microToggle.click();
    await expect(microToggle).toHaveAttribute('aria-expanded', 'true');
    await expect(page.locator('#hero-micro-details')).toHaveAttribute('aria-hidden', 'false');

    // 2. WCAG 2.2 AA audit on Light Mode Diary (with SplitAccordion expanded)
    await settled(page);
    const axeLight = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(
      axeLight.violations.filter((v) => v.impact === 'critical' || v.impact === 'serious'),
      `Light mode WCAG violations: ${JSON.stringify(axeLight.violations, null, 2)}`
    ).toEqual([]);
    await microToggle.click();
    await expect(microToggle).toHaveAttribute('aria-expanded', 'false');

    // 3. 02 · Modal da Refeição — LOCKED CONTRACT: 1 CTA "+ Adicionar alimento", ZERO "Escanear" inside!
    await page.getByRole('button', { name: /Abrir Almoço/i }).click();
    const mealDialog = page.getByRole('dialog', { name: 'Almoço' });
    await expect(mealDialog).toBeVisible();
    await expect(mealDialog.getByRole('button', { name: /Adicionar alimento/i })).toBeVisible();
    await expect(mealDialog.getByRole('button', { name: /Escanear/i })).toHaveCount(0);

    // 4. Linear transition: Meal Modal CTA -> 03 · Buscar targeting Almoço
    await mealDialog.getByRole('button', { name: /Adicionar alimento/i }).click();
    await expect(page.getByRole('heading', { name: 'Buscar' })).toBeVisible();
    await expect(page.getByRole('button', { name: /Escanear código de barras/i })).toBeVisible();
    await capture('03-buscar-light');

    // Accent-insensitive PT-BR search ("acai" -> "Açaí") + PortionSheet pop-stepper + MorphButton
    const searchInput = page.getByRole('searchbox', { name: /Buscar alimento ou marca/i });
    await searchInput.fill('acai');
    await expect(page.getByText(/Açaí/i).first()).toBeVisible();
    await page.getByRole('button', { name: /Açaí/i }).first().click();
    const portionDialog = page.getByRole('dialog', { name: /Açaí/i });
    await expect(portionDialog).toBeVisible();
    await portionDialog.getByRole('button', { name: 'Aumentar quantidade' }).click();
    await expect(portionDialog.getByRole('button', { name: '1,5', exact: true })).toHaveAttribute(
      'aria-pressed',
      'true'
    );
    await portionDialog.getByRole('button', { name: /Adicionar em Almoço/i }).click();
    await expect(portionDialog).toBeHidden();

    // Instant quick-add (+) inline-action check on a second food ("banana")
    await searchInput.fill('banana');
    await expect(page.getByText(/Banana/i).first()).toBeVisible();
    await page.getByRole('button', { name: /Adicionar Banana.*em Almoço/i }).first().click();

    // Multi-select checkbox adds floating batch bar cleanly
    await searchInput.fill('');
    const firstChk = page.getByRole('checkbox').first();
    await firstChk.click();
    await expect(page.getByRole('button', { name: /Adicionar 1 item em Almoço/i })).toBeVisible();
    await page.getByRole('button', { name: 'Limpar seleção múltipla' }).click();

    // 5. 04 · Scanner screen -> Manual code entry fallback ("Digitar código") -> live Postgres barcode hit!
    await page.getByRole('button', { name: /Escanear código de barras/i }).click();
    const scannerDialog = page.getByRole('dialog', { name: 'Leitor de código de barras' });
    await expect(scannerDialog).toBeVisible();
    await scannerDialog.getByRole('button', { name: /Digitar código/i }).click();
    const manualInput = scannerDialog.getByLabel('Código de barras');
    await expect(manualInput).toBeVisible();
    await manualInput.fill('7891000100103');
    await scannerDialog.getByRole('button', { name: 'Buscar' }).click();
    await expect(scannerDialog.getByText(/Iogurte/i)).toBeVisible();
    await capture('04-scanner-detected');
    await scannerDialog.getByRole('button', { name: /Adicionar em Almoço/i }).click();

    // Back on Diary -> screenshot populated Diary + Meal Modal!
    await expect(page.getByRole('heading', { name: 'Dieta' })).toBeVisible();
    await capture('01-dieta-light');

    await page.getByRole('button', { name: /Abrir Almoço/i }).click();
    await expect(mealDialog.getByText(/Açaí/i)).toBeVisible();
    await expect(mealDialog.getByText(/Iogurte/i)).toBeVisible();
    await capture('02-modal-refeicao-light');

    // Delete item & test Undo Toast (F06)
    await mealDialog.getByRole('button', { name: /Remover.*Açaí/i }).click();
    await expect(page.getByRole('button', { name: 'Desfazer' })).toBeVisible();
    await page.getByRole('button', { name: 'Desfazer' }).click();
    await expect(mealDialog.getByText(/Açaí/i)).toBeVisible();
    await mealDialog.getByRole('button', { name: 'Fechar', exact: true }).click();

    // 6. 07 · Cadastrar custom food (via top-right Search button -> footer "Criar alimento")
    await page.getByRole('button', { name: 'Buscar alimentos' }).click();
    await page.getByRole('button', { name: /Criar alimento/i }).click();
    const createDialog = page.getByRole('dialog', { name: /Cadastrar alimento/i });
    await expect(createDialog).toBeVisible();
    await capture('07-cadastrar-light');
    await createDialog.getByLabel('Nome do alimento').fill('Vitamina Caseira E2E');
    await createDialog.getByLabel(/Calorias/i).fill('240');
    await createDialog.getByLabel(/Proteína/i).fill('18');
    await createDialog.getByRole('button', { name: 'Salvar e adicionar' }).click();
    await expect(page.getByRole('heading', { name: 'Dieta' })).toBeVisible();

    // 7. Outra atividade fica no Treino, com a janela já no dia de hoje
    const toastDismiss = page.getByRole('status').getByRole('button', { name: 'Fechar', exact: true });
    if (await toastDismiss.isVisible().catch(() => false)) {
      await toastDismiss.click();
    }
    await nav.getByRole('button', { name: 'Treino' }).click();
    await page.getByRole('button', { name: /^Outra atividade/ }).click();
    const exDialog = page.getByRole('dialog', { name: 'Outra atividade' });
    await expect(exDialog).toBeVisible();
    await exDialog.getByRole('button', { name: 'Registrar atividade' }).click();
    await expect(page.getByRole('button', { name: /^Outra atividade.*kcal gastas hoje/ })).toBeVisible();

    // 7.5. 10–14 · Módulo Treino Fitness (Biblioteca Animada + Ficha BR + Execução ao Vivo + Timer + Dieta + Força)
    await expect(page.getByRole('heading', { name: 'Treino', exact: true })).toBeVisible();
    await expect(page.getByText('Fichas prontas')).toBeVisible();
    await capture('10-treino-hub-light');

    // Open Biblioteca de Exercícios -> filter "Sem equip." -> clear -> search "supino" -> inspect detail modal
    await page.getByRole('button', { name: 'Exercícios' }).click();
    await expect(page.getByRole('heading', { name: 'Exercícios', exact: true })).toBeVisible();
    await page.getByRole('button', { name: 'Sem equip.' }).click();
    await expect(page.getByText(/Flexão de braço/i).first()).toBeVisible();
    await capture('11-biblioteca-light');
    await page.getByRole('button', { name: 'Limpar filtros' }).click();
    await page.getByRole('searchbox', { name: 'Buscar exercícios' }).fill('supino');
    await expect(page.getByText(/Supino reto com barra/i).first()).toBeVisible();
    await page.getByRole('button', { name: /Supino reto com barra/i }).first().click();
    const exDetailDialog = page.getByRole('dialog', { name: /Supino reto com barra/i });
    await expect(exDetailDialog).toBeVisible();
    await expect(exDetailDialog.getByText('Como executar')).toBeVisible();
    await expect(exDetailDialog.getByText('Erros comuns a evitar')).toBeVisible();
    await capture('11b-detalhe-exercicio-light');
    await exDetailDialog.getByRole('button', { name: 'Fechar', exact: true }).click();
    await page.getByRole('button', { name: 'Voltar' }).click();

    // Clone curated BR template ("Hipertrofia ABC Clássica") -> Start live workout -> Check set -> Rest timer -> Finish
    await page.getByRole('button', { name: /Adicionar modelo Hipertrofia ABC Clássica/i }).click();
    await expect(page.getByText('Minhas fichas')).toBeVisible();
    const startTodayBtn = page.getByRole('button', { name: 'Iniciar treino', exact: true });
    await expect(startTodayBtn).toBeVisible();
    await startTodayBtn.click();
    await expect(page.getByRole('button', { name: 'Finalizar', exact: true })).toBeVisible();

    // Fill weight + check first set -> Rest Timer Liquid Glass triggers automatically!
    const firstKgInput = page.getByLabel(/Carga em kg da série 1/i).first();
    await firstKgInput.fill('60');
    await page.getByRole('button', { name: /Concluir série 1/i }).first().click();
    await expect(page.getByText('Descanso', { exact: true })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Pular' })).toBeVisible();
    await capture('12-treino-ativo-light');
    await page.getByRole('button', { name: 'Pular' }).click();

    // Plate Calculator (W23)
    await page.getByRole('button', { name: 'Anilhas' }).first().click();
    const plateDialog = page.getByRole('dialog', { name: 'Calculadora de anilhas' });
    await expect(plateDialog).toBeVisible();
    await expect(plateDialog.getByText(/20,00 kg \/ lado/i)).toBeVisible();
    await plateDialog.getByRole('button', { name: 'Fechar', exact: true }).click();

    // Finish workout -> Summary Modal with synced kcal to Diary!
    await page.getByRole('button', { name: 'Finalizar' }).click();
    const summaryDialog = page.getByRole('dialog', { name: 'Treino concluído' });
    await expect(summaryDialog).toBeVisible();
    await expect(summaryDialog.getByText(/registradas na Dieta/i)).toBeVisible();
    await summaryDialog.getByRole('button', { name: 'Concluir' }).click();
    await expect(summaryDialog).toBeHidden();

    // WCAG 2.2 AA audit on Light Mode Workout Hub
    await settled(page);
    const axeLightWorkout = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(
      axeLightWorkout.violations.filter((v) => v.impact === 'critical' || v.impact === 'serious'),
      `Light mode Workout WCAG violations: ${JSON.stringify(axeLightWorkout.violations, null, 2)}`
    ).toEqual([]);

    // 8. 05 · Evolução de cada área: força no Treino, calorias e nutrientes na Dieta, peso no Corpo
    await page.getByRole('radio', { name: 'Evolução' }).click();
    await expect(page.getByText('Volume semanal por músculo')).toBeVisible();
    await capture('05-treino-evolucao-light');
    await nav.getByRole('button', { name: 'Dieta' }).click();
    await page.getByRole('radio', { name: 'Evolução' }).click();
    await expect(page.getByText('Alimentos que mais pesaram')).toBeVisible();
    await expect(page.getByText('Realizado vs. Meta')).toBeVisible();
    await capture('05-dieta-evolucao-light');
    await settled(page);
    const axeTrends = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(axeTrends.violations).toEqual([]);
    await nav.getByRole('button', { name: 'Corpo' }).click();
    await expect(page.getByRole('heading', { name: 'Corpo' })).toBeVisible();
    await page.getByRole('button', { name: /Registrar peso/i }).click();
    const wtDialog = page.getByRole('dialog', { name: 'Registrar peso' });
    await wtDialog.getByLabel(/Peso \(kg\)/i).fill('77.6');
    await wtDialog.getByRole('button', { name: 'Salvar registro' }).click();
    await expect(page.getByText('77,6 kg', { exact: true }).first()).toBeVisible();
    await capture('05-corpo-light');
    await settled(page);
    const axeBody = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(axeBody.violations).toEqual([]);

    // 9. Perfil com a conta
    await nav.getByRole('button', { name: 'Perfil' }).click();
    await expect(page.getByText('Em dia')).toBeVisible({ timeout: 10_000 });

    // Perfil com conta: só a pessoa, a meta e as configurações
    await expect(page.getByRole('heading', { name: 'Configurações' })).toBeVisible();
    for (const moved of [/Comunidade & Jornal/, /Álbum de refeições/, /Marcos de consistência/, /Equipamentos e treino/]) {
      await expect(page.getByRole('main').getByText(moved)).toHaveCount(0);
    }
    await capture('06-perfil-light');
    await page.getByRole('button', { name: 'Editar', exact: true }).click();
    const goalsDialog = page.getByRole('dialog', { name: 'Meta diária' });
    await goalsDialog.getByRole('radio', { name: 'Gramas (g)' }).click();
    await expect(goalsDialog.getByLabel('Proteína (g)')).toBeVisible();
    await goalsDialog.getByRole('switch', { name: 'Somar exercícios à meta diária' }).click();
    await goalsDialog.getByRole('button', { name: 'Salvar metas' }).click();
    await expect(goalsDialog).toBeHidden();
    await page.getByRole('button', { name: 'Editar', exact: true }).click();
    await expect(goalsDialog.getByRole('switch', { name: 'Somar exercícios à meta diária' })).toBeChecked();
    await goalsDialog.getByRole('button', { name: 'Fechar', exact: true }).click();

    // Marcos ficam em Corpo; jornal e álbum, em Comunidade
    await nav.getByRole('button', { name: 'Corpo' }).click();
    await page.getByRole('button', { name: /^Marcos de consistência/ }).click();
    await page.getByRole('dialog', { name: 'Marcos de consistência' }).getByRole('button', { name: 'Fechar', exact: true }).click();
    await nav.getByRole('button', { name: 'Comunidade' }).click();
    await page.getByRole('radio', { name: 'Meu Jornal' }).click();
    await expect(page.getByText('Quem pode ver seu perfil social')).toBeVisible();
    await capture('09-comunidade-jornal');
    await page.getByRole('radio', { name: 'Álbum' }).click();
    await expect(page.getByText('Álbum de refeições')).toBeVisible();
    await settled(page);
    const axeCommunity = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(axeCommunity.violations).toEqual([]);
    await nav.getByRole('button', { name: 'Perfil' }).click();

    // Open Conta e segurança sheet -> verify verified badge + active device session + WCAG AA
    await page.getByRole('button', { name: /Conta e segurança/i }).click();
    const secDialog = page.getByRole('dialog', { name: 'Conta e segurança' });
    await expect(secDialog).toBeVisible();
    await expect(secDialog.getByText('Verificado', { exact: true })).toBeVisible();
    await secDialog.getByRole('radio', { name: 'Sessões' }).click();
    await expect(secDialog.getByText('Este aparelho', { exact: true })).toBeVisible({ timeout: 10_000 });
    await settled(page);
    const axeSecurity = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(
      axeSecurity.violations.filter((v) => v.impact === 'critical' || v.impact === 'serious'),
      `Account Security WCAG violations: ${JSON.stringify(axeSecurity.violations, null, 2)}`
    ).toEqual([]);
    await secDialog.getByRole('button', { name: 'Fechar', exact: true }).click();

    // Switch to Dark Mode + WCAG 2.2 AA audit in Dark Mode!
    await page.getByRole('radio', { name: 'Escuro' }).click();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    await capture('06-perfil-dark');

    await settled(page);

    const axeDarkProfile = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(
      axeDarkProfile.violations.filter((v) => v.impact === 'critical' || v.impact === 'serious'),
      `Dark mode Profile WCAG violations: ${JSON.stringify(axeDarkProfile.violations, null, 2)}`
    ).toEqual([]);

    // Dark mode Workout Hub audit + screenshot
    await page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button', { name: 'Treino' }).click();
    await expect(page.getByRole('heading', { name: 'Treino', exact: true })).toBeVisible();
    await capture('10-treino-hub-dark');
    await settled(page);
    const axeDarkWorkout = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(
      axeDarkWorkout.violations.filter((v) => v.impact === 'critical' || v.impact === 'serious'),
      `Dark mode Workout WCAG violations: ${JSON.stringify(axeDarkWorkout.violations, null, 2)}`
    ).toEqual([]);

    // Offline -> add water -> Online -> syncs cleanly to "Em dia" without duplicates!
    await page.getByRole('navigation', { name: 'Navegação principal' }).getByRole('button', { name: 'Dieta' }).click();
    await capture('01-dieta-dark');

    await settled(page);

    const axeDarkDiary = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(
      axeDarkDiary.violations.filter((v) => v.impact === 'critical' || v.impact === 'serious'),
      `Dark mode Diary WCAG violations: ${JSON.stringify(axeDarkDiary.violations, null, 2)}`
    ).toEqual([]);

    await context.setOffline(true);
    await page.getByRole('button', { name: '250 ml' }).click();
    await expect(page.getByText('500 de')).toBeVisible();
    await context.setOffline(false);

    // Confirm offline outbox flushed cleanly back to "Em dia"
    await page.getByRole('button', { name: 'Perfil' }).click();
    await expect(page.getByText('Em dia')).toBeVisible({ timeout: 10_000 });

    // Cleanup test account via LGPD Delete Account UI (F35)!
    await page.getByRole('button', { name: /Privacidade e dados/i }).click();
    const lgpdDialog = page.getByRole('dialog', { name: 'Privacidade e dados' });
    await lgpdDialog.getByRole('button', { name: /Quero excluir meus dados/i }).click();
    await lgpdDialog.getByRole('button', { name: /Confirmar exclusão/i }).click();
    await expect(lgpdDialog).toBeHidden({ timeout: 10_000 });

    // Zero horizontal overflow on mobile viewports!
    const hasOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth
    );
    expect(hasOverflow).toBe(false);

    const unexpectedErrors = consoleErrors.filter(
      (e) =>
        !e.includes('ERR_INTERNET_DISCONNECTED') &&
        !e.includes('Failed to fetch') &&
        !e.includes('401 (Unauthorized)')
    );
    expect(unexpectedErrors).toEqual([]);
  });
});
