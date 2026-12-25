<script lang="ts">
  import { onMount } from 'svelte';
  import { ApiError } from '../api/client';
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import SegmentedControl from '../components/SegmentedControl.svelte';
  import { app } from '../state/appState.svelte';
  import { type PushStatus, detachDevice, enablePush, getPushStatus } from '../utils/push';

  let mealName = $state('');
  let timeHhmm = $state('12:30');
  let daysMask = $state<'all' | 'weekdays' | 'weekends'>('all');

  const daysOptions = [
    { value: 'all', label: 'Todos' },
    { value: 'weekdays', label: 'Seg–Sex' },
    { value: 'weekends', label: 'Sáb–Dom' }
  ] as const;

  function daysLabel(mask: 'all' | 'weekdays' | 'weekends'): string {
    if (mask === 'weekdays') return 'Seg a sex';
    if (mask === 'weekends') return 'Sáb e dom';
    return 'Todos os dias';
  }

  async function addNew() {
    if (!mealName.trim()) return;
    await app.addReminder({
      mealName: mealName.trim(),
      timeHhmm,
      daysMask,
      enabled: true
    });
    mealName = '';
  }

  // `undefined` enquanto o navegador ainda não respondeu.
  let pushStatus = $state<PushStatus>();
  let pushBusy = $state(false);

  onMount(() => {
    void app.loadReminders();
    void getPushStatus().then((status) => (pushStatus = status));
  });

  const pushHint = $derived.by(() => {
    if (!app.user) return 'Os alertas são enviados pela sua conta. Entre para receber neste aparelho.';
    switch (pushStatus) {
      case 'on':
        return 'Você recebe os lembretes ligados acima mesmo com o app fechado.';
      case 'denied':
        return 'As notificações do GrandFit estão bloqueadas. Libere nos ajustes do navegador ou do celular.';
      case 'needs-install':
        return 'No iPhone, instale o GrandFit na tela de início e ative as notificações por lá.';
      case 'unsupported':
        return 'Este navegador não recebe notificações. Abra o GrandFit no Chrome, Edge, Firefox ou Safari.';
      default:
        return 'Ative para receber os lembretes mesmo com o app fechado.';
    }
  });

  function signIn() {
    app.showRemindersSheet = false;
    app.openAuthSheet('login');
  }

  async function togglePush() {
    pushBusy = true;
    try {
      if (pushStatus === 'on') {
        await detachDevice();
        pushStatus = 'off';
        app.showToast('Notificações desativadas neste aparelho', { durationMs: 2800 });
      } else {
        pushStatus = await enablePush();
        if (pushStatus === 'on') {
          await app.publishReminders();
          app.showToast('Notificações ativadas neste aparelho', { durationMs: 2800 });
        }
      }
    } catch (error) {
      pushStatus = await getPushStatus();
      app.showToast(
        error instanceof ApiError
          ? error.message
          : 'Não foi possível ativar as notificações. Verifique a conexão e tente de novo.',
        { durationMs: 3600 }
      );
    } finally {
      pushBusy = false;
    }
  }
</script>

<GlassModalSheet
  open={app.showRemindersSheet}
  title="Lembretes de refeição"
  subtitle="Rotina configurável para não esquecer seus registros"
  onClose={() => (app.showRemindersSheet = false)}
>
  <div class="space-y-4">
    <!-- Active Reminders List (Watermelon `event-reminders`) -->
    <div class="ios-group overflow-hidden divide-y">
      {#each app.reminders as rem, rIdx (rem.id)}
        <div
          class="motion-item-in flex items-center justify-between gap-3 px-4 py-3 transition-opacity duration-200"
          style:--stagger-i={rIdx}
          style:opacity={rem.enabled ? 1 : 0.68}
        >
          <div class="min-w-0 flex-1">
            <div class="flex items-baseline gap-2">
              <span class="text-[15px] font-semibold wrap-break-word">{rem.mealName}</span>
              <span class="tnum text-[14px] font-bold" style:color="var(--accent)">{rem.timeHhmm}</span>
            </div>
            <span class="text-[12px]" style:color="var(--ink-secondary)">{daysLabel(rem.daysMask)}</span>
          </div>

          <div class="flex items-center gap-2 shrink-0">
            <button
              type="button"
              role="switch"
              aria-checked={rem.enabled}
              aria-label="Ativar lembrete {rem.mealName}"
              onclick={() => app.toggleReminder(rem)}
              class="relative inline-flex items-center w-[46px] h-[28px] rounded-full transition-colors duration-200 p-0.5"
              style:background={rem.enabled ? 'var(--toggle-on)' : 'var(--bg-well)'}
            >
              <span
                class="block w-[24px] h-[24px] rounded-full shadow-sm"
                style:background="#FFFFFF"
                style="transition: transform 220ms var(--ease-spring);"
                style:transform={rem.enabled ? 'translateX(18px)' : 'translateX(0)'}
              ></span>
            </button>
            <button
              type="button"
              onclick={() => app.deleteReminder(rem.id)}
              aria-label="Excluir lembrete {rem.mealName}"
              class="pressable flex items-center justify-center w-9 h-9 rounded-full"
              style:color="var(--ink-tertiary)"
            >
              <Icon name="trash-duotone" size={17} />
            </button>
          </div>
        </div>
      {/each}
    </div>

    <!-- Add New Reminder -->
    <div class="ios-group p-3.5 space-y-3">
      <span class="block text-[13.5px] font-semibold">Novo lembrete</span>
      <div class="grid grid-cols-[minmax(0,1fr)_108px] gap-2">
        <input
          type="text"
          bind:value={mealName}
          placeholder="Ex.: Café da manhã, Água"
          aria-label="Nome do lembrete"
          maxlength="40"
          class="h-[44px] px-3.5 rounded-[12px] border text-[15px]"
          style:background="var(--bg-canvas)"
        />
        <input
          type="time"
          bind:value={timeHhmm}
          aria-label="Horário do lembrete"
          class="tnum h-[44px] px-2.5 rounded-[12px] border text-[15px] font-semibold"
          style:background="var(--bg-canvas)"
        />
      </div>

      <SegmentedControl
        options={daysOptions}
        value={daysMask}
        onChange={(v) => (daysMask = v)}
        ariaLabel="Frequência de dias do lembrete"
      />

      <button
        type="button"
        onclick={addNew}
        disabled={!mealName.trim()}
        class="pressable w-full min-h-[44px] rounded-[12px] text-[14px] font-semibold disabled:opacity-45"
        style:background="var(--accent-fill)"
        style:color="var(--on-accent)"
      >
        Adicionar lembrete
      </button>
    </div>

    <!-- Notificações neste aparelho -->
    <div class="space-y-2">
      {#if !app.user || pushStatus === 'off' || pushStatus === 'on'}
        <button
          type="button"
          onclick={app.user ? togglePush : signIn}
          disabled={pushBusy}
          class="pressable w-full min-h-[44px] rounded-[13px] text-[13.5px] font-semibold flex items-center justify-center gap-2 disabled:opacity-60"
          style:background="var(--bg-well)"
          style:color="var(--ink-primary)"
        >
          <Icon name="bell-duotone" size={17} />
          <span>
            {#if !app.user}
              Entrar para receber alertas
            {:else if pushBusy}
              {pushStatus === 'on' ? 'Desativando…' : 'Ativando…'}
            {:else if pushStatus === 'on'}
              Desativar notificações neste aparelho
            {:else}
              Ativar notificações neste aparelho
            {/if}
          </span>
        </button>
      {/if}
      <p class="px-1 text-[12.5px] leading-snug" style:color="var(--ink-secondary)">{pushHint}</p>
    </div>
  </div>
</GlassModalSheet>
