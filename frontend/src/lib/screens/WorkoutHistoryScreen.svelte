<script lang="ts">
  import { untrack } from 'svelte';
  import Icon from '../components/Icon.svelte';
  import { workout } from '../state/workoutState.svelte';
  import { MONTH_NAMES_PT, fmtInt, fmtSets, monthGrid, ptWeekdayShort, todayIso } from '../utils/format';

  // Abre no mês do treino mais recente, para nunca começar em um calendário vazio.
  const start = workout.sessions[0]?.logDate ?? todayIso();
  let year = $state(Number(start.slice(0, 4)));
  let month = $state(Number(start.slice(5, 7)));
  let selectedDay = $state<string | null>(null);
  let onlyLocal = $state(false);

  const monthKey = $derived(`${year}-${String(month).padStart(2, '0')}`);
  const isCurrentMonth = $derived(monthKey === todayIso().slice(0, 7));
  const monthLabel = $derived(`${MONTH_NAMES_PT[month - 1]} ${year}`);
  const monthSessions = $derived(workout.sessions.filter((s) => s.logDate.startsWith(monthKey)));
  const trainedDays = $derived(new Set(monthSessions.map((s) => s.logDate)));
  const visibleSessions = $derived(
    selectedDay ? monthSessions.filter((s) => s.logDate === selectedDay) : monthSessions
  );
  const listTitle = $derived.by(() => {
    if (selectedDay) return `Dia ${Number(selectedDay.slice(8))}`;
    const total = monthSessions.length;
    if (total === 0) return monthLabel;
    return total === 1 ? '1 treino no mês' : `${total} treinos no mês`;
  });

  async function loadMonth() {
    const requested = monthKey;
    const synced = await workout.loadSessionsBetween(`${requested}-01`, monthGrid(year, month).at(-1)!);
    if (requested === monthKey) onlyLocal = !synced;
  }

  function goToMonth(nextYear: number, nextMonth: number) {
    year = nextYear;
    month = nextMonth;
    selectedDay = null;
    void loadMonth();
  }

  function shiftMonth(delta: number) {
    const next = new Date(year, month - 1 + delta, 1);
    goToMonth(next.getFullYear(), next.getMonth() + 1);
  }

  // Busca ao abrir e de novo quando a conta termina de carregar com esta tela aberta.
  $effect(() => {
    void workout.serverLoads;
    untrack(() => void loadMonth());
  });
</script>

<section aria-label="Histórico de treinos" class="space-y-4 pb-6">
  <header class="grid grid-cols-[1fr_auto_1fr] items-center gap-2 pt-1">
    <button
      type="button"
      onclick={() => workout.goHub()}
      class="pressable justify-self-start inline-flex items-center gap-1.5 min-h-[44px] pr-3 text-[15px] font-semibold"
      style:color="var(--accent)"
    >
      <Icon name="arrow-left-bold" size={16} />
      <span>Voltar</span>
    </button>
    <h1 class="text-[18px] font-bold tracking-[-0.02em]">Histórico</h1>
  </header>

  <div class="ios-group p-3.5 space-y-2.5" role="group" aria-label="Calendário de treinos">
    <div class="flex items-center justify-between">
      <button
        type="button"
        onclick={() => shiftMonth(-1)}
        aria-label="Mês anterior"
        class="pressable flex items-center justify-center w-11 h-11 rounded-full"
        style:background="var(--bg-well)"
        style:color="var(--ink-primary)"
      >
        <Icon name="arrow-left-bold" size={14} />
      </button>
      <span class="text-[14.5px] font-semibold" aria-live="polite">{monthLabel}</span>
      <button
        type="button"
        onclick={() => shiftMonth(1)}
        disabled={isCurrentMonth}
        aria-label="Próximo mês"
        class="pressable flex items-center justify-center w-11 h-11 rounded-full disabled:opacity-40"
        style:background="var(--bg-well)"
        style:color="var(--ink-primary)"
      >
        <Icon name="caret-right-bold" size={14} />
      </button>
    </div>

    <div class="grid grid-cols-7 gap-1 text-center">
      {#each ['D', 'S', 'T', 'Q', 'Q', 'S', 'S'] as weekday, idx (idx)}
        <span aria-hidden="true" class="text-[11px] font-semibold py-1" style:color="var(--ink-secondary)">
          {weekday}
        </span>
      {/each}
      {#each monthGrid(year, month) as iso, idx (iso ?? idx)}
        {#if iso && trainedDays.has(iso)}
          {@const selected = iso === selectedDay}
          <button
            type="button"
            onclick={() => (selectedDay = selected ? null : iso)}
            aria-pressed={selected}
            aria-label={`Dia ${Number(iso.slice(8))}, com treino`}
            class="pressable h-[44px] rounded-[12px] text-[13.5px] tnum font-bold"
            style:background={selected ? 'var(--accent-fill)' : 'var(--accent-soft)'}
            style:color={selected ? 'var(--on-accent)' : 'var(--accent)'}
          >
            {Number(iso.slice(8))}
          </button>
        {:else if iso}
          <span
            class="flex items-center justify-center h-[44px] text-[13.5px] tnum"
            style:color="var(--ink-secondary)"
          >
            {Number(iso.slice(8))}
          </span>
        {:else}
          <span class="h-[44px]"></span>
        {/if}
      {/each}
    </div>
  </div>

  <div class="space-y-1.5">
    <div class="flex items-center justify-between gap-2 px-1 min-h-[44px]">
      <h2 class="text-[16px] font-semibold tracking-[-0.015em]">{listTitle}</h2>
      {#if selectedDay}
        <button
          type="button"
          onclick={() => (selectedDay = null)}
          class="pressable min-h-[44px] pl-3 text-[13.5px] font-semibold"
          style:color="var(--accent)"
        >
          Ver o mês todo
        </button>
      {/if}
    </div>

    {#if onlyLocal}
      <p class="text-[12.5px] px-1 pb-1" style:color="var(--ink-secondary)">
        Sem conexão. Aqui estão só os treinos salvos neste aparelho.
      </p>
    {/if}

    {#if visibleSessions.length > 0}
      <div class="ios-group overflow-hidden divide-y">
        {#each visibleSessions as s (s.id)}
          <button
            type="button"
            onclick={() => (workout.openedSession = s)}
            class="pressable w-full flex items-center gap-3 px-4 py-3 min-h-[64px] text-left"
          >
            <span class="flex-1 min-w-0">
              <span class="block text-[14.5px] font-semibold wrap-break-word">{s.title}</span>
              <span class="tnum block text-[12.5px] wrap-break-word mt-0.5" style:color="var(--ink-secondary)">
                {ptWeekdayShort(s.logDate)}, {Number(s.logDate.slice(8))} · {Math.max(1, Math.round(s.durationSec / 60))} min · {fmtSets(s.totalSets)} · {fmtInt(s.totalVolumeKg)} kg
              </span>
            </span>
            <span style:color="var(--ink-tertiary)"><Icon name="caret-right-bold" size={12} /></span>
          </button>
        {/each}
      </div>
    {:else}
      <div class="ios-group px-5 py-6 text-center space-y-3">
        <p class="text-[14px]" style:color="var(--ink-secondary)">Nenhum treino concluído neste mês.</p>
        {#if workout.sessions[0]}
          <button
            type="button"
            onclick={() => goToMonth(Number(start.slice(0, 4)), Number(start.slice(5, 7)))}
            class="pressable min-h-[44px] px-4 rounded-[13px] text-[14px] font-semibold"
            style:background="var(--bg-well)"
            style:color="var(--accent)"
          >
            Ir para o último treino
          </button>
        {/if}
      </div>
    {/if}
  </div>
</section>
