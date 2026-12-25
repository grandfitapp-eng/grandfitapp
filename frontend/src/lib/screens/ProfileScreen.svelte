<script lang="ts">
  import AccountInvite from '../components/AccountInvite.svelte';
  import Icon from '../components/Icon.svelte';
  import SegmentedControl from '../components/SegmentedControl.svelte';
  import type { IconName } from '../icons/paths';
  import { app } from '../state/appState.svelte';
  import type { ThemePreference } from '../types';
  import { fmtDec, fmtInt } from '../utils/format';

  const p = $derived(app.profile);

  const initials = $derived(
    (p.displayName || 'GF')
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((w) => w[0]?.toUpperCase() ?? '')
      .join('')
  );

  const goalLabel = $derived(
    p.goalType === 'lose' ? 'Perder peso' : p.goalType === 'gain' ? 'Ganhar massa' : 'Manter peso'
  );

  const activeReminders = $derived(app.reminders.filter((r) => r.enabled).length);
  const needsEmail = $derived(app.user?.emailVerified === false);

  const sync = $derived.by(() => {
    switch (app.syncStatus) {
      case 'synced':
        return 'Em dia';
      case 'syncing':
        return 'Sincronizando...';
      case 'pending':
        return app.pendingSyncCount === 1 ? '1 item a enviar' : `${app.pendingSyncCount} itens a enviar`;
      default:
        return app.isOnline ? 'Conectando...' : 'Sem internet';
    }
  });

  const targets = $derived([
    { label: 'Proteína', value: `${Math.round(p.proteinGTarget)} g`, color: 'var(--macro-protein)' },
    { label: 'Carbo', value: `${Math.round(p.carbsGTarget)} g`, color: 'var(--macro-carb)' },
    { label: 'Gordura', value: `${Math.round(p.fatGTarget)} g`, color: 'var(--macro-fat)' },
    { label: 'Água', value: `${fmtInt(p.waterMlTarget)} ml`, color: 'var(--signal-water)' }
  ]);

  const themeOptions: ReadonlyArray<{ value: ThemePreference; label: string }> = [
    { value: 'light', label: 'Claro' },
    { value: 'dark', label: 'Escuro' },
    { value: 'system', label: 'Auto' }
  ];

  function openReminders() {
    void app.loadReminders();
    app.showRemindersSheet = true;
  }
</script>

{#snippet label(icon: IconName, tone: string, title: string)}
  <span
    class="flex items-center justify-center w-8 h-8 rounded-[10px] shrink-0"
    style:background="var(--{tone}-soft)"
    style:color="var(--{tone})"
  >
    <Icon name={icon} size={17} />
  </span>
  <span class="text-[15px] font-medium">{title}</span>
{/snippet}

{#snippet row(icon: IconName, tone: string, title: string, value: string, onclick: () => void, alert = false)}
  <button type="button" {onclick} class="w-full flex items-center gap-3 px-4 min-h-[54px] text-left">
    {@render label(icon, tone, title)}
    <span
      class="tnum ml-auto text-[13.5px] text-right"
      style:color={alert ? 'var(--meal-amber)' : 'var(--ink-secondary)'}
      class:font-semibold={alert}
    >
      {value}
    </span>
    <span class="shrink-0" style:color="var(--ink-tertiary)"><Icon name="caret-right-bold" size={13} /></span>
  </button>
{/snippet}

{#snippet appearance()}
  <div class="flex items-center gap-3 pl-4 pr-3 min-h-[60px]">
    {@render label('moon-stars-duotone', 'meal-indigo', 'Tema')}
    <div class="ml-auto w-[196px] shrink-0">
      <SegmentedControl
        options={themeOptions}
        value={app.themePreference}
        onChange={(v) => app.setTheme(v)}
        ariaLabel="Escolher tema de aparência"
      />
    </div>
  </div>
{/snippet}

{#snippet install()}
  {#if !app.isStandalonePwa}
    {@render row('device-mobile-duotone', 'accent', 'Instalar no celular', '', () => app.promptInstallPwa())}
  {/if}
{/snippet}

{#snippet privacy()}
  {@render row('shield-check-duotone', 'signal-exercise', 'Privacidade e dados', '', () => (app.showLgpdSheet = true))}
{/snippet}

<!--
  06 · Perfil: quem eu sou, minha meta e as configurações.
  Sem conta, é a tela inicial: o único convite para entrar, a simulação e os ajustes do aparelho.
  Comunidade e álbum ficam na aba Comunidade; peso e marcos, em Corpo; equipamentos, em Treino.
-->
<section aria-label="Perfil" class="space-y-4">
  <header class="pt-1">
    <h1 class="text-[28px] font-bold tracking-[-0.03em] leading-tight">Perfil</h1>
  </header>

  {#if !app.hasAccount}
    <AccountInvite />
    <div class="ios-group overflow-hidden divide-y">
      {@render row('calculator-duotone', 'accent', 'Simular IMC e calorias', '', () => (app.showSimulationSheet = true))}
      {@render appearance()}
      {@render install()}
      {@render privacy()}
    </div>
  {:else}
    <button
      type="button"
      onclick={() => (app.showOnboardingSheet = true)}
      class="ios-group pressable w-full p-4 flex items-center gap-3.5 text-left"
    >
      <span
        class="flex items-center justify-center w-12 h-12 rounded-full text-[16px] font-bold shrink-0"
        style:background="var(--accent-soft)"
        style:color="var(--accent)"
      >
        {initials}
      </span>
      <span class="flex-1 min-w-0">
        <span class="block text-[16.5px] font-bold wrap-break-word">{p.displayName}</span>
        <span class="tnum block text-[13px] wrap-break-word mt-0.5" style:color="var(--ink-secondary)">
          {fmtDec(p.currentWeightKg, 1)} kg, {Math.round(p.heightCm)} cm
        </span>
      </span>
      <span class="shrink-0 text-[13.5px] font-semibold" style:color="var(--accent)">Meus dados</span>
      <span class="shrink-0" style:color="var(--ink-tertiary)"><Icon name="caret-right-bold" size={13} /></span>
    </button>

    <div class="ios-group p-4">
      <div class="flex items-center justify-between gap-3">
        <h2 class="text-[16px] font-semibold">Meta diária</h2>
        <button
          type="button"
          onclick={() => (app.showGoalsSheet = true)}
          class="pressable min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold"
          style:background="var(--accent-soft)"
          style:color="var(--accent)"
        >
          Editar
        </button>
      </div>
      <p class="flex items-baseline gap-1.5">
        <span class="tnum text-[34px] font-bold tracking-[-0.03em] leading-none">{fmtInt(p.dailyKcalTarget)}</span>
        <span class="text-[13.5px] font-medium" style:color="var(--ink-secondary)">kcal por dia</span>
      </p>
      <p class="tnum text-[13px] mt-1.5" style:color="var(--ink-secondary)">
        {goalLabel}{#if p.goalType !== 'maintain' && p.targetWeightKg}, até {fmtDec(p.targetWeightKg, 1)} kg{/if}{#if p.weekendKcalTarget}.
          Fim de semana: {fmtInt(p.weekendKcalTarget)} kcal{/if}
      </p>
      <dl class="grid grid-cols-4 gap-1 mt-3.5 pt-3 border-t text-center">
        {#each targets as t (t.label)}
          <div>
            <dt class="text-[11.5px]" style:color="var(--ink-secondary)">{t.label}</dt>
            <dd class="tnum text-[14.5px] font-bold whitespace-nowrap" style:color={t.color}>{t.value}</dd>
          </div>
        {/each}
      </dl>
    </div>

    <div class="space-y-1.5">
      <h2 class="text-[13.5px] font-semibold px-2" style:color="var(--ink-secondary)">Configurações</h2>
      <div class="ios-group overflow-hidden divide-y">
        {@render row(
          'bell-duotone',
          'meal-amber',
          'Lembretes',
          activeReminders === 0 ? 'Desligados' : `${activeReminders} ${activeReminders === 1 ? 'ativo' : 'ativos'}`,
          openReminders
        )}
        {@render appearance()}
        {@render install()}
        {@render row(
          'lock-key-duotone',
          'accent',
          'Conta e segurança',
          needsEmail ? 'Confirmar e-mail' : '',
          () => app.openAccountSecurity(),
          needsEmail
        )}
        {@render privacy()}
      </div>
    </div>

    <div class="flex items-center justify-between gap-3 px-2">
      <button
        type="button"
        onclick={() => app.flushSyncQueue()}
        aria-label="Sincronização: {sync}"
        class="pressable inline-flex items-center gap-1.5 min-h-[44px] text-[13.5px]"
        style:color="var(--ink-secondary)"
      >
        <span style:color={app.isOnline ? 'var(--signal-exercise)' : 'var(--ink-tertiary)'}>
          <Icon name={app.isOnline ? 'cloud-check-duotone' : 'cloud-slash-duotone'} size={17} />
        </span>
        <span>{sync}</span>
      </button>
      <button
        type="button"
        onclick={() => app.logoutAccount()}
        class="pressable min-h-[44px] text-[13.5px] font-semibold"
        style:color="var(--signal-over)"
      >
        Sair da conta
      </button>
    </div>
  {/if}
</section>
