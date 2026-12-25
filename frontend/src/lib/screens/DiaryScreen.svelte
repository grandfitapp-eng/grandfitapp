<script lang="ts">
  import Icon from '../components/Icon.svelte';
  import MealSummaryRow from '../components/MealSummaryRow.svelte';
  import SplitAccordion from '../components/SplitAccordion.svelte';
  import { app } from '../state/appState.svelte';
  import { fmtInt, ptDateHeader } from '../utils/format';

  const header = $derived(ptDateHeader(app.selectedDate));
  const d = $derived(app.diary);

  let calendarOpen = $state(false);
  let showMicroDetails = $state(false);
  let waterJustAdded = $state(false);
  let waterTimer: ReturnType<typeof setTimeout> | null = null;
  let calYear = $state(Number(app.selectedDate.slice(0, 4)));
  let calMonth = $state(Number(app.selectedDate.slice(5, 7))); // 1..12

  $effect(() => {
    return () => {
      if (waterTimer) clearTimeout(waterTimer);
    };
  });

  async function handleQuickWater() {
    await app.addWater(250);
    waterJustAdded = true;
    if (waterTimer) clearTimeout(waterTimer);
    waterTimer = setTimeout(() => {
      waterJustAdded = false;
      waterTimer = null;
    }, 650);
  }

  /** Carregado depois da tela: não pesa na abertura do app. */
  function holdToReorder(list: HTMLElement) {
    void import('./MealDetailModal.svelte'); // já pronta quando a pessoa tocar numa refeição
    let stop: (() => void) | undefined;
    let gone = false;
    void Promise.all([import('../utils/reorder'), import('../state/mealActions')]).then(([drag, actions]) => {
      if (gone) return;
      stop = drag.reorderable(list, (from, to) =>
        void actions.orderMeals(drag.moved(app.meals.map((m) => m.id), from, to))
      );
    });
    return () => {
      gone = true;
      stop?.();
    };
  }

  const MONTHS_PT = [
    'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
    'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'
  ];

  $effect(() => {
    if (calendarOpen) {
      void app.loadMonthLoggedDates(calYear, calMonth);
    }
  });

  function toggleCalendar() {
    if (!calendarOpen) {
      calYear = Number(app.selectedDate.slice(0, 4));
      calMonth = Number(app.selectedDate.slice(5, 7));
    }
    calendarOpen = !calendarOpen;
  }

  function shiftMonth(delta: number) {
    let m = calMonth + delta;
    let y = calYear;
    if (m < 1) {
      m = 12;
      y -= 1;
    } else if (m > 12) {
      m = 1;
      y += 1;
    }
    calYear = y;
    calMonth = m;
  }

  const monthCells = $derived.by(() => {
    const first = new Date(calYear, calMonth - 1, 1);
    const startWeekday = first.getDay(); // 0=Sun
    const daysInMonth = new Date(calYear, calMonth, 0).getDate();
    const cells: Array<{ iso: string | null; day: number | null; logged: boolean }> = [];
    for (let i = 0; i < startWeekday; i++) {
      cells.push({ iso: null, day: null, logged: false });
    }
    const mm = String(calMonth).padStart(2, '0');
    for (let day = 1; day <= daysInMonth; day++) {
      const iso = `${calYear}-${mm}-${String(day).padStart(2, '0')}`;
      cells.push({ iso, day, logged: app.monthLoggedDates.has(iso) });
    }
    return cells;
  });

  function pickCalendarDate(iso: string) {
    void app.selectDate(iso);
    calendarOpen = false;
  }

  // Compact optical calorie ring geometry (reveals more meals above fold on Android/iOS Chrome!)
  const RING_R = 46;
  const RING_CIRC = 2 * Math.PI * RING_R;
  const kcalRatio = $derived(
    d.effectiveKcalTarget > 0 ? Math.min(1, d.consumedKcal / d.effectiveKcalTarget) : 0
  );
  const ringOffset = $derived(RING_CIRC * (1 - kcalRatio));
  const isOver = $derived(d.remainingKcal < 0);

  const macroRows = $derived([
    {
      label: 'Proteína',
      value: d.proteinG,
      target: d.proteinTargetG,
      color: 'var(--macro-protein)'
    },
    {
      label: 'Carbo',
      value: d.carbsG,
      target: d.carbsTargetG,
      color: 'var(--macro-carb)'
    },
    {
      label: 'Gordura',
      value: d.fatG,
      target: d.fatTargetG,
      color: 'var(--macro-fat)'
    }
  ]);

  const fiberPct = $derived(Math.min(100, Math.round((d.fiberG / 28) * 100)));
  const sodiumPct = $derived(Math.min(100, Math.round((d.sodiumMg / 2300) * 100)));
</script>

<section aria-label="Diário alimentar" class="space-y-3.5">
  <!-- Header: Large Title + Integrated Passive Streak + Top-Right [Calendar] & [Search] Utilities -->
  <header class="flex items-start justify-between gap-3 pt-1">
    <div class="min-w-0">
      <h1 class="text-[28px] font-bold tracking-[-0.03em] leading-tight">
        {header.title}
      </h1>
      <div class="flex items-center gap-2 mt-0.5 flex-wrap">
        <p class="text-[13px] font-medium" style:color="var(--ink-secondary)">
          {header.subtitle}
        </p>
        <span
          class="inline-flex items-center gap-1 text-[12.5px] font-semibold"
          style:color="var(--signal-fire)"
          aria-label="Sequência de {d.streakDays} dias"
        >
          <Icon name="fire-duotone" size={14} />
          <span class="tnum">{d.streakDays} {d.streakDays === 1 ? 'dia' : 'dias'}</span>
        </span>
      </div>
    </div>

    <!-- Clean 44x44 Utility Triggers: Monthly Calendar + Quick Search -->
    <div class="flex items-center gap-2 shrink-0">
      <button
        type="button"
        onclick={toggleCalendar}
        aria-expanded={calendarOpen}
        aria-label={calendarOpen ? 'Recolher calendário mensal' : 'Abrir calendário mensal'}
        class="pressable flex items-center justify-center w-[44px] h-[44px] rounded-full border transition-colors"
        style:background={calendarOpen ? 'var(--accent-soft)' : 'var(--bg-surface)'}
        style:color={calendarOpen ? 'var(--accent)' : 'var(--ink-primary)'}
        style:border-color={calendarOpen ? 'transparent' : 'var(--line-hairline)'}
      >
        <Icon name="calendar-dots-duotone" size={20} />
      </button>

      <button
        type="button"
        onclick={() => app.openSearchSmart()}
        aria-label="Buscar alimentos"
        class="pressable flex items-center justify-center w-[44px] h-[44px] rounded-full border transition-colors"
        style:background="var(--bg-surface)"
        style:color="var(--ink-primary)"
        style:border-color="var(--line-hairline)"
      >
        <Icon name="magnifying-glass-duotone" size={20} />
      </button>
    </div>
  </header>

  <!-- Expandable Monthly Calendar OR Interactive 7-Day Week Strip (Watermelon `calendar-widget`) -->
  {#if calendarOpen}
    <div class="ios-group motion-reveal-y p-3.5 space-y-2.5" role="region" aria-label="Calendário mensal">
      <div class="flex items-center justify-between">
        <button
          type="button"
          onclick={() => shiftMonth(-1)}
          aria-label="Mês anterior"
          class="pressable flex items-center justify-center w-9 h-9 rounded-full"
          style:background="var(--bg-well)"
          style:color="var(--ink-primary)"
        >
          <Icon name="arrow-left-bold" size={14} />
        </button>
        {#key `${calYear}-${calMonth}`}
          <span class="motion-reveal-y text-[14.5px] font-semibold">
            {MONTHS_PT[calMonth - 1]} {calYear}
          </span>
        {/key}
        <button
          type="button"
          onclick={() => shiftMonth(1)}
          aria-label="Próximo mês"
          class="pressable flex items-center justify-center w-9 h-9 rounded-full"
          style:background="var(--bg-well)"
          style:color="var(--ink-primary)"
        >
          <Icon name="caret-right-bold" size={14} />
        </button>
      </div>

      {#key `${calYear}-${calMonth}`}
        <div class="motion-reveal-y grid grid-cols-7 gap-1 text-center">
          {#each ['D', 'S', 'T', 'Q', 'Q', 'S', 'S'] as wd, idx (idx)}
            <span class="text-[11px] font-semibold py-1" style:color="var(--ink-tertiary)">{wd}</span>
          {/each}
          {#each monthCells as cell, idx (idx)}
            {#if cell.iso && cell.day !== null}
              {@const selected = cell.iso === app.selectedDate}
              <button
                type="button"
                onclick={() => pickCalendarDate(cell.iso!)}
                aria-current={selected ? 'date' : undefined}
                class="pressable flex flex-col items-center justify-center h-[38px] rounded-[11px] text-[13px] tnum transition-colors"
                style:background={selected ? 'var(--accent)' : 'transparent'}
                style:color={selected ? 'var(--on-accent)' : 'var(--ink-primary)'}
                style:font-weight={selected ? '700' : '500'}
              >
                <span>{cell.day}</span>
                <span
                  class="w-1 h-1 rounded-full mt-0.5"
                  style:background={cell.logged
                    ? selected
                      ? 'var(--on-accent)'
                      : 'var(--accent)'
                    : 'transparent'}
                ></span>
              </button>
            {:else}
              <span class="h-[38px]"></span>
            {/if}
          {/each}
        </div>
      {/key}
    </div>
  {:else}
    <div class="motion-reveal-y grid grid-cols-7 gap-1.5" role="group" aria-label="Dias da semana">
      {#each d.weekDays as day (day.date)}
        {@const active = day.date === app.selectedDate}
        <button
          type="button"
          onclick={() => app.selectDate(day.date)}
          aria-current={active ? 'date' : undefined}
          aria-label="Dia {day.dayNum}"
          class="pressable flex flex-col items-center justify-center gap-0.5 py-1.5 min-h-[48px] rounded-[14px] transition-colors"
          style:background={active ? 'var(--accent)' : 'var(--bg-surface)'}
          style:color={active ? 'var(--on-accent)' : 'var(--ink-primary)'}
          style:border={active ? '1px solid transparent' : '1px solid var(--line-hairline)'}
        >
          <span
            class="text-[10.5px] font-semibold leading-none"
            style:opacity={active ? 0.86 : 0.62}
          >
            {day.dayLabel}
          </span>
          <span class="tnum text-[14px] font-bold leading-none">{day.dayNum}</span>
          <span
            class="w-1.5 h-1.5 rounded-full"
            style:background={day.hasLogs
              ? active
                ? 'var(--on-accent)'
                : 'var(--accent)'
              : 'transparent'}
            aria-hidden="true"
          ></span>
        </button>
      {/each}
    </div>
  {/if}

  <!-- Compact Hero Calorie Card (fits Refeições cleanly above the fold on mobile browsers) -->
  <div class="ios-group p-4 space-y-3.5">
    <div class="flex items-center gap-4">
      <!-- Optical Calorie Ring (SVG) -->
      <div class="relative w-[112px] h-[112px] shrink-0 flex items-center justify-center">
        <svg viewBox="0 0 112 112" class="w-full h-full -rotate-90" aria-hidden="true">
          <circle
            cx="56"
            cy="56"
            r={RING_R}
            fill="none"
            stroke="var(--bg-well)"
            stroke-width="9"
          />
          <circle
            cx="56"
            cy="56"
            r={RING_R}
            fill="none"
            stroke={isOver ? 'var(--signal-over)' : 'var(--accent)'}
            stroke-width="9"
            stroke-linecap="round"
            stroke-dasharray={RING_CIRC}
            stroke-dashoffset={ringOffset}
            style="transition: stroke-dashoffset 320ms var(--ease-apple);"
          />
        </svg>
        <div class="absolute inset-0 flex flex-col items-center justify-center text-center px-2">
          <span
            class="tnum text-[27px] font-bold tracking-[-0.04em] leading-none"
            style:color={isOver ? 'var(--signal-over)' : 'var(--ink-primary)'}
          >
            {fmtInt(Math.abs(d.remainingKcal))}
          </span>
          <span class="text-[11px] font-medium mt-1" style:color="var(--ink-secondary)">
            {isOver ? 'acima' : 'restantes'}
          </span>
        </div>
      </div>

      <!-- Telemetry Column -->
      <div class="flex-1 min-w-0 space-y-2">
        <div class="flex items-baseline justify-between gap-2">
          <span class="text-[13px]" style:color="var(--ink-secondary)">Meta</span>
          <span class="tnum text-[14.5px] font-semibold">
            {fmtInt(d.effectiveKcalTarget)} <span class="text-[11px] font-normal" style:color="var(--ink-tertiary)">kcal</span>
          </span>
        </div>
        <div class="flex items-baseline justify-between gap-2">
          <span class="text-[13px]" style:color="var(--ink-secondary)">Consumido</span>
          <span class="tnum text-[14.5px] font-semibold" style:color="var(--accent)">
            {fmtInt(d.consumedKcal)} <span class="text-[11px] font-normal" style:color="var(--ink-tertiary)">kcal</span>
          </span>
        </div>
        <div class="flex items-baseline justify-between gap-2">
          <span class="text-[13px]" style:color="var(--ink-secondary)">Exercício</span>
          <span class="tnum text-[14.5px] font-semibold" style:color="var(--signal-exercise)">
            {fmtInt(d.exerciseKcal)} <span class="text-[11px] font-normal" style:color="var(--ink-tertiary)">kcal</span>
          </span>
        </div>
      </div>
    </div>

    <!-- 3 Macro Progress Bars (Watermelon `labeled-progress-indicator`, GPU scaleX only) -->
    <div class="grid grid-cols-3 gap-2.5 pt-1 border-t">
      {#each macroRows as m (m.label)}
        {@const ratio = m.target > 0 ? Math.min(1, m.value / m.target) : 0}
        {@const pct = Math.round(ratio * 100)}
        <div class="pt-2.5 space-y-1">
          <div class="flex items-center justify-between text-[11.5px]">
            <span class="font-medium" style:color="var(--ink-secondary)">{m.label}</span>
            <span class="tnum font-semibold" style:color="var(--ink-tertiary)">{pct}%</span>
          </div>
          <div class="h-1.5 w-full rounded-full overflow-hidden" style:background="var(--bg-well)">
            <div
              class="motion-bar-x h-full w-full rounded-full"
              style:transform="scaleX({ratio})"
              style:background={m.color}
            ></div>
          </div>
          <p class="tnum text-[11.5px]" style:color="var(--ink-secondary)">
            <strong class="font-semibold" style:color="var(--ink-primary)">{Math.round(m.value)}</strong>/{Math.round(m.target)} g
          </p>
        </div>
      {/each}
    </div>

    <!-- F31: Subtle, actionable daily insight -->
    {#if d.insight}
      <div
        class="flex items-start gap-2 rounded-[13px] px-3 py-2 text-[12.5px] leading-snug"
        style:background="var(--bg-well)"
        style:color="var(--ink-secondary)"
      >
        <span class="mt-0.5 shrink-0" style:color="var(--accent)">
          <Icon name="sparkle-duotone" size={15} />
        </span>
        <span>{d.insight}</span>
      </div>
    {/if}

    <!-- Gestalt Common Region: Fibras & Sódio INSIDE the same Nutritional Hero Card (SplitAccordion) -->
    <div class="pt-1 border-t">
      <SplitAccordion
        id="hero-micro-details"
        bind:open={showMicroDetails}
        collapsedLabel="Detalhes"
        expandedLabel="Ocultar"
      >
        {#snippet summary()}
          <span class="tnum text-[12.5px]" style:color="var(--ink-secondary)">
            Fibras <strong style:color="var(--ink-primary)">{Math.round(d.fiberG)}/28 g</strong>
            · Sódio <strong style:color="var(--ink-primary)">{fmtInt(d.sodiumMg)}/2.300 mg</strong>
          </span>
        {/snippet}

        <div class="grid grid-cols-2 gap-3 tnum">
          <div class="space-y-1">
            <div class="flex items-center justify-between text-[11.5px]">
              <span class="font-medium" style:color="var(--ink-secondary)">Fibras</span>
              <span class="font-semibold" style:color="var(--ink-tertiary)">{fiberPct}%</span>
            </div>
            <div class="h-1.5 rounded-full overflow-hidden" style:background="var(--bg-surface)">
              <div
                class="motion-bar-x h-full w-full rounded-full"
                style:transform="scaleX({fiberPct / 100})"
                style:background="var(--signal-exercise)"
              ></div>
            </div>
            <p class="text-[11.5px]" style:color="var(--ink-secondary)">
              <strong class="font-semibold" style:color="var(--ink-primary)">{Math.round(d.fiberG)}</strong>/28 g
            </p>
          </div>

          <div class="space-y-1">
            <div class="flex items-center justify-between text-[11.5px]">
              <span class="font-medium" style:color="var(--ink-secondary)">Sódio</span>
              <span class="font-semibold" style:color="var(--ink-tertiary)">{sodiumPct}%</span>
            </div>
            <div class="h-1.5 rounded-full overflow-hidden" style:background="var(--bg-surface)">
              <div
                class="motion-bar-x h-full w-full rounded-full"
                style:transform="scaleX({sodiumPct / 100})"
                style:background={d.sodiumMg > 2300 ? 'var(--signal-over)' : 'var(--accent)'}
              ></div>
            </div>
            <p class="text-[11.5px]" style:color="var(--ink-secondary)">
              <strong class="font-semibold" style:color="var(--ink-primary)">{fmtInt(d.sodiumMg)}</strong>/2.300 mg
            </p>
          </div>
        </div>
      </SplitAccordion>
    </div>
  </div>

  <!-- Refeições (CLEAN rows — NEVER inline stretched food list!) -->
  <div class="space-y-1.5">
    <div class="flex items-center justify-between px-1">
      <h2 class="text-[16.5px] font-semibold tracking-[-0.015em]">Refeições</h2>
      <div class="flex items-center">
        <button
          type="button"
          onclick={() => (app.showOrganizeMeals = true)}
          class="pressable inline-flex items-center gap-1 min-h-[44px] px-2.5 rounded-full text-[13px] font-semibold"
          style:color="var(--ink-secondary)"
        >
          <Icon name="list-bullets-duotone" size={15} />
          <span>Organizar</span>
        </button>
        <button
          type="button"
          onclick={() => (app.showNewMealSlotSheet = true)}
          class="pressable inline-flex items-center gap-1 min-h-[44px] px-2.5 rounded-full text-[13px] font-semibold"
          style:color="var(--accent)"
        >
          <Icon name="plus-bold" size={12} />
          <span>Nova</span>
        </button>
      </div>
    </div>

    <!-- Segurar e arrastar muda a ordem (as setas ficam em `Organizar`) -->
    <div class="ios-group overflow-hidden" {@attach holdToReorder}>
      {#each app.meals as meal, idx (meal.id)}
        <MealSummaryRow
          {meal}
          isLast={idx === app.meals.length - 1}
          onOpenModal={(id) => app.openMealModal(id)}
          onQuickAdd={(id) => app.openSearchForMeal(id)}
        />
      {/each}
    </div>
  </div>

  <!-- Symmetric Bottom Quick-Tracker Pair: Água +250 ml | Exercício + Treino -->
  <div class="grid grid-cols-2 gap-3">
    <div class="ios-group p-3 flex flex-col justify-between gap-3">
      <button
        type="button"
        onclick={() => (app.showWaterSheet = true)}
        class="pressable flex items-center gap-2 text-left"
        aria-label="Abrir detalhes de hidratação"
      >
        <span
          class="flex items-center justify-center w-9 h-9 rounded-[12px] shrink-0"
          style:background="var(--signal-water-soft)"
          style:color="var(--signal-water)"
        >
          <Icon name="drop-duotone" size={19} />
        </span>
        <span class="min-w-0">
          <span class="block text-[14.5px] font-semibold leading-tight">Água</span>
          <span class="tnum block text-[12px] wrap-break-word mt-0.5" style:color="var(--ink-secondary)">
            {fmtInt(d.waterMl)} / {fmtInt(d.waterTargetMl)} ml
          </span>
        </span>
      </button>

      <button
        type="button"
        onclick={handleQuickWater}
        class="pressable w-full min-h-[44px] rounded-[13px] text-[13.5px] font-semibold flex items-center justify-center gap-1.5 transition-colors"
        style:background="var(--signal-water-soft)"
        style:color="var(--signal-water)"
        style:box-shadow={waterJustAdded ? 'inset 0 0 0 1.5px var(--signal-water)' : 'none'}
      >
        {#key waterJustAdded}
          <span class="inline-action-icon inline-flex">
            <Icon name={waterJustAdded ? 'check-bold' : 'plus-bold'} size={13} />
          </span>
        {/key}
        <span>250 ml</span>
      </button>
    </div>

    <div class="ios-group p-3 flex flex-col justify-between gap-3">
      <button
        type="button"
        onclick={() => (app.showExerciseSheet = true)}
        class="pressable flex items-center gap-2 text-left"
        aria-label="Abrir registros de exercício"
      >
        <span
          class="flex items-center justify-center w-9 h-9 rounded-[12px] shrink-0"
          style:background="var(--signal-exercise-soft)"
          style:color="var(--signal-exercise)"
        >
          <Icon name="person-simple-run-duotone" size={19} />
        </span>
        <span class="min-w-0">
          <span class="block text-[14.5px] font-semibold leading-tight">Exercício</span>
          {#key `${d.exercises.length}-${d.exerciseKcal}`}
            <span class="motion-pop-value tnum block text-[12px] wrap-break-word mt-0.5" style:color="var(--ink-secondary)">
              {d.exercises.length === 0
                ? 'Nenhum hoje'
                : d.exercises.length === 1
                  ? `${d.exercises[0].activityName} · ${fmtInt(d.exerciseKcal)} kcal`
                  : `${fmtInt(d.exerciseKcal)} kcal (${d.exercises.length})`}
            </span>
          {/key}
        </span>
      </button>

      <button
        type="button"
        onclick={() => (app.showExerciseSheet = true)}
        class="pressable w-full min-h-[44px] rounded-[13px] text-[13.5px] font-semibold flex items-center justify-center gap-1.5"
        style:background="var(--signal-exercise-soft)"
        style:color="var(--signal-exercise)"
      >
        <Icon name="plus-bold" size={12} />
        <span>Treino</span>
      </button>
    </div>
  </div>
</section>
