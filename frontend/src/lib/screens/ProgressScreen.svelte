<script lang="ts">
  import Icon from '../components/Icon.svelte';
  import SegmentedControl from '../components/SegmentedControl.svelte';
  import { app } from '../state/appState.svelte';
  import { fmtDec, fmtInt } from '../utils/format';

  const rangeOptions = [
    { value: '7d', label: '7 dias' },
    { value: '30d', label: '30 dias' },
    { value: '90d', label: '90 dias' }
  ] as const;

  type ProgressView = 'calories' | 'weight' | 'strength' | 'nutrients';
  const progressTabs: Array<{ id: ProgressView; label: string }> = [
    { id: 'calories', label: 'Calorias' },
    { id: 'weight', label: 'Peso' },
    { id: 'strength', label: 'Força' },
    { id: 'nutrients', label: 'Nutrientes' }
  ];
  let subView = $state<ProgressView>('calories');
  const activeSubIdx = $derived(Math.max(0, progressTabs.findIndex((t) => t.id === subView)));

  const summary = $derived(app.analytics);

  function mealColor(slug: string): string {
    switch (slug) {
      case 'breakfast':
        return 'var(--meal-amber)';
      case 'lunch':
        return 'var(--accent)';
      case 'snacks':
        return 'var(--meal-green)';
      case 'dinner':
        return 'var(--meal-indigo)';
      default:
        return 'var(--ink-secondary)';
    }
  }

  // Pure SVG Weight Chart calculations (320 x 132 viewBox)
  const weightChart = $derived.by(() => {
    const pts = summary?.weightSeries ?? [];
    const target = summary?.targetWeightKg ?? null;
    const cur = summary?.currentWeightKg ?? app.profile.currentWeightKg;

    const series =
      pts.length >= 2
        ? pts.map((p) => ({ label: p.logDate.slice(5).split('-').reverse().join('/'), value: p.weightKg }))
        : pts.length === 1
          ? [
              { label: 'Início', value: pts[0].weightKg },
              { label: 'Hoje', value: pts[0].weightKg }
            ]
          : [
              { label: 'Início', value: cur },
              { label: 'Hoje', value: cur }
            ];

    const values = series.map((s) => s.value);
    if (target !== null) values.push(target);
    const rawMin = Math.min(...values);
    const rawMax = Math.max(...values);
    const pad = Math.max(0.8, (rawMax - rawMin) * 0.25);
    const minY = Math.floor((rawMin - pad) * 10) / 10;
    const maxY = Math.ceil((rawMax + pad) * 10) / 10;
    const spanY = Math.max(0.5, maxY - minY);

    const x0 = 38;
    const x1 = 306;
    const y0 = 14;
    const y1 = 104;

    const coords = series.map((s, i) => {
      const t = series.length === 1 ? 1 : i / (series.length - 1);
      const x = x0 + t * (x1 - x0);
      const y = y1 - ((s.value - minY) / spanY) * (y1 - y0);
      return { x, y, label: s.label, value: s.value };
    });

    const linePath = coords
      .map((c, idx) => `${idx === 0 ? 'M' : 'L'} ${c.x.toFixed(1)} ${c.y.toFixed(1)}`)
      .join(' ');
    const areaPath = `${linePath} L ${coords.at(-1)!.x.toFixed(1)} ${y1} L ${coords[0].x.toFixed(1)} ${y1} Z`;
    const targetY = target !== null ? y1 - ((target - minY) / spanY) * (y1 - y0) : null;

    return {
      coords,
      linePath,
      areaPath,
      targetY,
      minY,
      midY: Math.round(((minY + maxY) / 2) * 10) / 10,
      maxY,
      last: coords.at(-1)!,
      firstLabel: series[0]?.label ?? '',
      lastLabel: series.at(-1)?.label ?? ''
    };
  });

  // Slim annotated calorie bars calculations (320 x 128 viewBox)
  const calChart = $derived.by(() => {
    const series = summary?.calorieSeries ?? [];
    const goal = summary?.dailyKcalTarget ?? app.profile.dailyKcalTarget;
    const maxVal = Math.max(goal * 1.25, ...series.map((s) => s.kcal), 1000);
    const topY = 22;
    const baseY = 104;
    const plotH = baseY - topY;
    const goalY = baseY - (goal / maxVal) * plotH;

    const bars = series.map((pt, i) => {
      const cx = 24 + i * 45.3;
      const barH = pt.kcal > 0 ? Math.max(4, (pt.kcal / maxVal) * plotH) : 3;
      const y = baseY - barH;
      const shortVal =
        pt.kcal === 0
          ? ''
          : pt.kcal >= 1000
            ? `${(pt.kcal / 1000).toFixed(1).replace('.', ',')}k`
            : `${Math.round(pt.kcal)}`;
      return { ...pt, x: cx - 7, cx, y, h: barH, shortVal };
    });

    return { bars, goal, goalY, baseY };
  });

  const weightJourneyPct = $derived.by(() => {
    if (!summary || summary.targetWeightKg === null) return 0;
    const initial = summary.initialWeightKg ?? summary.currentWeightKg;
    const totalNeeded = Math.abs(initial - summary.targetWeightKg);
    if (totalNeeded < 0.1) return 100;
    const done = Math.abs(initial - summary.currentWeightKg);
    return Math.min(100, Math.max(0, Math.round((done / totalNeeded) * 100)));
  });

  const maxTopFoodKcal = $derived(
    Math.max(1, ...(summary?.topFoods?.map((f) => f.totalKcal) ?? [1]))
  );

  const recentWeightsDesc = $derived.by(() => {
    const pts = [...(summary?.weightSeries ?? [])].reverse();
    return pts.slice(0, 8).map((p, idx) => {
      const older = pts[idx + 1];
      const diff = older ? Math.round((p.weightKg - older.weightKg) * 10) / 10 : 0;
      return { ...p, diff };
    });
  });

  const rangeLabel = $derived(
    app.analyticsRange === '7d' ? '7 dias' : app.analyticsRange === '90d' ? '90 dias' : '30 dias'
  );
  const achievedMilestones = $derived(app.milestones.filter((m) => m.achieved).length);
</script>

<!--
  05 · Progresso Nível Pro (LOCKED v2 — AGENTS.md)
  - Primary action "+ Registrar peso" top right
  - Global Segmented Control: 7 dias | 30 dias | 90 dias
  - 3 clean sub-views: Calorias | Peso | Nutrientes
-->
<section aria-label="Progresso e gráficos" class="space-y-4">
  <header class="flex items-center justify-between gap-3 pt-1">
    <h1 class="text-[28px] font-bold tracking-[-0.03em] leading-tight">Progresso</h1>
    <button
      type="button"
      onclick={() => (app.showWeightSheet = true)}
      class="pressable inline-flex items-center gap-1.5 min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold shrink-0"
      style:background="var(--accent)"
      style:color="var(--on-accent)"
    >
      <Icon name="plus-bold" size={13} />
      <span>Registrar peso</span>
    </button>
  </header>

  <!-- Global Time Range Segmented Control -->
  <SegmentedControl
    options={rangeOptions}
    value={app.analyticsRange}
    onChange={(val) => app.loadAnalytics(val)}
    ariaLabel="Período de análise"
  />

  <!-- 4 Clean Sub-views with GPU sliding active indicator (`filter-disclosure`) -->
  <div
    class="relative grid grid-cols-4 p-1 rounded-[14px] border"
    role="tablist"
    aria-label="Visões de progresso"
    style:background="var(--bg-surface)"
  >
    <div aria-hidden="true" class="pointer-events-none absolute inset-1">
      <div
        class="subview-pill h-full rounded-[10px]"
        style:width="25%"
        style:transform="translate3d(calc({activeSubIdx} * 100%), 0, 0)"
      ></div>
    </div>
    {#each progressTabs as tab (tab.id)}
      {@const active = subView === tab.id}
      <button
        type="button"
        role="tab"
        aria-selected={active}
        onclick={() => (subView = tab.id)}
        class="pressable relative z-10 min-h-[38px] rounded-[10px] text-[clamp(11.5px,3.6vw,13px)] font-semibold transition-colors duration-200"
        style:color={active ? 'var(--accent)' : 'var(--ink-secondary)'}
      >
        {tab.label}
      </button>
    {/each}
  </div>

  {#if subView === 'strength'}
    <div class="motion-reveal-y">
      {#await import('./StrengthProgressView.svelte') then mod}
        {@const StrengthView = mod.default}
        <StrengthView range={app.analyticsRange} />
      {/await}
    </div>
  {:else if summary}
    {#key `${subView}-${app.analyticsRange}`}
      <div class="motion-reveal-y space-y-4">
    {#if subView === 'calories'}
      <!-- Calorie Adherence Bars (Pure SVG) -->
      <article class="ios-group p-4 space-y-3">
        <div class="flex items-baseline justify-between gap-2">
          <div>
            <h2 class="text-[15.5px] font-semibold">Aderência calórica</h2>
            <p class="tnum text-[12.5px]" style:color="var(--ink-secondary)">
              {summary.daysOnTarget}/{Math.max(summary.totalDaysTracked, 7)} dias na meta
            </p>
          </div>
          <div class="text-right">
            <span class="tnum text-[19px] font-bold">{fmtInt(summary.avgKcal)}</span>
            <span class="block text-[11.5px]" style:color="var(--ink-secondary)">kcal/dia (média)</span>
          </div>
        </div>

        <svg
          viewBox="0 0 320 128"
          class="w-full h-auto overflow-visible"
          role="img"
          aria-label="Gráfico de barras de calorias nos últimos 7 dias"
        >
          <line
            x1="8"
            y1={calChart.goalY}
            x2="312"
            y2={calChart.goalY}
            stroke="var(--ink-tertiary)"
            stroke-width="1"
            stroke-dasharray="3 3"
            opacity="0.65"
          />
          <text
            x="312"
            y={Math.max(10, calChart.goalY - 4)}
            text-anchor="end"
            font-size="9.5"
            font-weight="600"
            fill="var(--ink-secondary)"
            class="tnum"
          >
            Meta {fmtInt(calChart.goal)}
          </text>

          {#each calChart.bars as bar, barIdx (bar.date)}
            <rect
              x={bar.x}
              y={bar.y}
              width="14"
              height={bar.h}
              rx="7"
              class="motion-bar-y"
              style:--stagger-i={barIdx}
              style:transform-box="fill-box"
              fill={bar.kcal === 0
                ? 'var(--bg-well)'
                : bar.overTarget
                  ? 'var(--signal-over)'
                  : bar.isToday
                    ? 'var(--accent)'
                    : 'color-mix(in oklch, var(--accent) 55%, var(--bg-well))'}
            />
            {#if bar.shortVal}
              <text
                x={bar.cx}
                y={Math.max(12, bar.y - 5)}
                text-anchor="middle"
                font-size="9.5"
                font-weight="600"
                fill={bar.overTarget ? 'var(--signal-over)' : 'var(--ink-secondary)'}
                class="tnum"
              >
                {bar.shortVal}
              </text>
            {/if}
            <text
              x={bar.cx}
              y="121"
              text-anchor="middle"
              font-size="10"
              font-weight={bar.isToday ? '700' : '500'}
              fill={bar.isToday ? 'var(--accent)' : 'var(--ink-tertiary)'}
            >
              {bar.label}
            </text>
          {/each}
        </svg>
      </article>

      <!-- Meal Calorie Share Breakdown -->
      <article class="ios-group p-4 space-y-3">
        <div class="flex items-baseline justify-between">
          <h2 class="text-[15.5px] font-semibold">Onde estão suas calorias</h2>
          <span class="text-[12px]" style:color="var(--ink-secondary)">{rangeLabel}</span>
        </div>

        {#if summary.mealBreakdown && summary.mealBreakdown.length > 0}
          <div class="flex h-2.5 w-full rounded-full overflow-hidden gap-0.5" style:background="var(--bg-well)">
            {#each summary.mealBreakdown as m (m.name)}
              <div
                style:width="{Math.max(3, m.pct)}%"
                style:background={mealColor(m.slug)}
              ></div>
            {/each}
          </div>

          <div class="grid grid-cols-2 gap-x-4 gap-y-2 pt-1 tnum">
            {#each summary.mealBreakdown as m (m.name)}
              <div class="flex items-center justify-between gap-2 text-[13px]">
                <span class="flex items-center gap-2 min-w-0">
                  <span class="w-2.5 h-2.5 rounded-full shrink-0" style:background={mealColor(m.slug)}></span>
                  <span class="wrap-break-word" style:color="var(--ink-secondary)">{m.name}</span>
                </span>
                <span class="font-semibold shrink-0">{m.pct}%</span>
              </div>
            {/each}
          </div>
        {:else}
          <p class="text-[13.5px]" style:color="var(--ink-secondary)">
            Registre refeições no diário para visualizar quais períodos concentram mais calorias.
          </p>
        {/if}
      </article>

      <!-- Top Foods Ranking (Editorial Apple Health — ZERO ugly "×N" shorthand!) -->
      <article class="ios-group p-4 space-y-3">
        <div class="flex items-baseline justify-between">
          <h2 class="text-[15.5px] font-semibold">Alimentos que mais pesaram</h2>
          <span class="text-[12px]" style:color="var(--ink-secondary)">{rangeLabel}</span>
        </div>

        {#if summary.topFoods && summary.topFoods.length > 0}
          <ol class="divide-y tnum">
            {#each summary.topFoods as food, idx (food.name)}
              {@const barPct = Math.max(8, Math.round((food.totalKcal / maxTopFoodKcal) * 100))}
              <li class="flex items-start gap-3 py-2.5 first:pt-0 last:pb-0">
                <span
                  class="flex items-center justify-center w-6 h-6 rounded-[8px] text-[12px] font-bold shrink-0 mt-0.5"
                  style:background={idx === 0 ? 'var(--accent-soft)' : 'var(--bg-well)'}
                  style:color={idx === 0 ? 'var(--accent)' : 'var(--ink-secondary)'}
                >
                  {idx + 1}
                </span>

                <div class="flex-1 min-w-0 space-y-1">
                  <div class="flex items-baseline justify-between gap-2">
                    <span class="text-[14.5px] font-semibold wrap-break-word">{food.name}</span>
                    <span class="text-[14px] font-bold shrink-0">{fmtInt(food.totalKcal)} kcal</span>
                  </div>
                  <div class="flex items-center justify-between text-[12px]" style:color="var(--ink-secondary)">
                    <span>
                      {food.count} {food.count === 1 ? 'registro' : 'registros'} · {fmtInt(food.avgKcal)} kcal/vez
                    </span>
                    <span class="font-semibold">{food.sharePct}%</span>
                  </div>
                  <div class="h-1 w-full rounded-full overflow-hidden" style:background="var(--bg-well)">
                    <div
                      class="motion-bar-x h-full w-full rounded-full"
                      style:transform="scaleX({barPct / 100})"
                      style:background="var(--accent)"
                      style:opacity={idx === 0 ? 1 : idx === 1 ? 0.78 : 0.55}
                    ></div>
                  </div>
                </div>
              </li>
            {/each}
          </ol>
        {:else}
          <p class="text-[13.5px]" style:color="var(--ink-secondary)">
            Seus alimentos mais calóricos do período aparecerão ranqueados aqui automaticamente.
          </p>
        {/if}
      </article>
    {:else if subView === 'weight'}
      <!-- Enriched Weight Journey Card -->
      <article class="ios-group p-4 space-y-3.5">
        <div class="flex items-baseline justify-between gap-2">
          <div>
            <h2 class="text-[15.5px] font-semibold">Jornada de peso</h2>
            <p class="text-[12.5px]" style:color="var(--ink-secondary)">
              {summary.weightSeries.length > 0
                ? `${summary.weightSeries.length} ${summary.weightSeries.length === 1 ? 'pesagem' : 'pesagens'} no período`
                : 'Registre seu peso para acompanhar a tendência'}
            </p>
          </div>
          {#if summary.weeklyPaceKg !== 0}
            <span
              class="tnum text-[12.5px] font-semibold"
              style:color={summary.weeklyPaceKg < 0 ? 'var(--signal-exercise)' : 'var(--accent)'}
            >
              {summary.weeklyPaceKg > 0 ? '+' : ''}{fmtDec(summary.weeklyPaceKg, 2)} kg/sem
            </span>
          {/if}
        </div>

        <div class="grid grid-cols-3 gap-2 tnum">
          <div class="rounded-[13px] px-3 py-2" style:background="var(--bg-well)">
            <span class="block text-[11px]" style:color="var(--ink-secondary)">Inicial</span>
            <span class="text-[15.5px] font-bold">{fmtDec(summary.initialWeightKg ?? summary.currentWeightKg, 1)} kg</span>
          </div>
          <div class="rounded-[13px] px-3 py-2" style:background="var(--accent-soft)">
            <span class="block text-[11px]" style:color="var(--accent)">Atual</span>
            <span class="text-[15.5px] font-bold" style:color="var(--accent)">{fmtDec(summary.currentWeightKg, 1)} kg</span>
          </div>
          <div class="rounded-[13px] px-3 py-2" style:background="var(--bg-well)">
            <span class="block text-[11px]" style:color="var(--ink-secondary)">Alvo</span>
            <span class="text-[15.5px] font-bold">
              {summary.targetWeightKg ? `${fmtDec(summary.targetWeightKg, 1)} kg` : '—'}
            </span>
          </div>
        </div>

        {#if summary.targetWeightKg !== null}
          <div class="space-y-1.5 tnum">
            <div class="h-1.5 w-full rounded-full overflow-hidden" style:background="var(--bg-well)">
              <div
                class="motion-bar-x h-full w-full rounded-full"
                style:transform="scaleX({weightJourneyPct / 100})"
                style:background="var(--accent)"
              ></div>
            </div>
            <div class="flex items-center justify-between text-[12.5px]" style:color="var(--ink-secondary)">
              <span>
                Variação: <strong style:color="var(--ink-primary)">
                  {(summary.lostWeightKg ?? 0) >= 0
                    ? `-${fmtDec(Math.abs(summary.lostWeightKg ?? 0), 1)} kg`
                    : `+${fmtDec(Math.abs(summary.lostWeightKg ?? 0), 1)} kg`}
                </strong>
              </span>
              {#if summary.remainingWeightKg != null}
                <span>
                  Faltam <strong style:color="var(--ink-primary)">{fmtDec(summary.remainingWeightKg, 1)} kg</strong>
                </span>
              {/if}
            </div>
          </div>
        {/if}

        <svg
          viewBox="0 0 320 128"
          class="w-full h-auto overflow-visible"
          role="img"
          aria-label="Gráfico de evolução do peso corporal"
        >
          <defs>
            <linearGradient id="weightAreaGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="var(--accent)" stop-opacity="0.22" />
              <stop offset="100%" stop-color="var(--accent)" stop-opacity="0.01" />
            </linearGradient>
          </defs>

          {#each [
            { y: 14, v: weightChart.maxY },
            { y: 59, v: weightChart.midY },
            { y: 104, v: weightChart.minY }
          ] as tick (tick.y)}
            <line x1="38" y1={tick.y} x2="306" y2={tick.y} stroke="var(--line-hairline)" stroke-width="0.75" />
            <text x="32" y={tick.y + 3.5} text-anchor="end" font-size="9.5" fill="var(--ink-tertiary)" class="tnum">
              {fmtDec(tick.v, 1)}
            </text>
          {/each}

          {#if weightChart.targetY !== null}
            <line
              x1="38"
              y1={weightChart.targetY}
              x2="306"
              y2={weightChart.targetY}
              stroke="var(--signal-exercise)"
              stroke-width="1.2"
              stroke-dasharray="4 4"
            />
            <text
              x="306"
              y={Math.max(10, weightChart.targetY - 4)}
              text-anchor="end"
              font-size="9.5"
              font-weight="600"
              fill="var(--signal-exercise)"
            >
              Meta {fmtDec(summary.targetWeightKg ?? 0, 1)}
            </text>
          {/if}

          <path d={weightChart.areaPath} fill="url(#weightAreaGrad)" />
          <path
            d={weightChart.linePath}
            fill="none"
            stroke="var(--accent)"
            stroke-width="2.4"
            stroke-linecap="round"
            stroke-linejoin="round"
            pathLength="1"
            class="weight-line-draw"
          />
          <circle
            cx={weightChart.last.x}
            cy={weightChart.last.y}
            r="4.5"
            fill="var(--bg-surface)"
            stroke="var(--accent)"
            stroke-width="2.5"
          />

          <text x="38" y="122" font-size="9.5" fill="var(--ink-tertiary)">{weightChart.firstLabel}</text>
          <text x="306" y="122" text-anchor="end" font-size="9.5" fill="var(--ink-tertiary)">{weightChart.lastLabel}</text>
        </svg>

        <div class="flex items-center justify-between pt-2 border-t text-[13px]">
          <span style:color="var(--ink-secondary)">IMC atual</span>
          <span class="tnum font-semibold">{fmtDec(summary.bmi, 1)} · {summary.bmiLabel}</span>
        </div>
      </article>

      <!-- Chronological Weigh-in History -->
      <article class="ios-group p-4 space-y-2.5">
        <h2 class="text-[15.5px] font-semibold">Histórico de pesagens</h2>
        {#if recentWeightsDesc.length > 0}
          <ul class="divide-y tnum">
            {#each recentWeightsDesc as pt, wIdx (pt.id)}
              <li
                class="motion-item-in flex items-center justify-between py-2.5 first:pt-0 last:pb-0 text-[14px]"
                style:--stagger-i={wIdx}
              >
                <span style:color="var(--ink-secondary)">
                  {pt.logDate.split('-').reverse().join('/')}
                </span>
                <span class="flex items-center gap-2">
                  {#if pt.diff !== 0}
                    <span
                      class="text-[12px] font-semibold"
                      style:color={pt.diff < 0 ? 'var(--signal-exercise)' : 'var(--ink-tertiary)'}
                    >
                      {pt.diff < 0 ? '↓' : '↑'} {fmtDec(Math.abs(pt.diff), 1)}
                    </span>
                  {/if}
                  <strong class="font-bold">{fmtDec(pt.weightKg, 1)} kg</strong>
                </span>
              </li>
            {/each}
          </ul>
        {:else}
          <div class="space-y-2.5 pt-1">
            <p class="text-[13.5px]" style:color="var(--ink-secondary)">
              Registre sua primeira pesagem para acompanhar a média móvel de 7 dias e a distância até a meta.
            </p>
            <button
              type="button"
              onclick={() => (app.showWeightSheet = true)}
              class="pressable inline-flex items-center gap-1.5 min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold"
              style:background="var(--accent-soft)"
              style:color="var(--accent)"
            >
              <Icon name="plus-bold" size={13} />
              <span>Registrar primeira pesagem</span>
            </button>
          </div>
        {/if}
      </article>
    {:else}
      <!-- Macros Stacked Bar + Detailed Nutrients Audit Table (Fibras & Sódio included!) -->
      <article class="ios-group p-4 space-y-3">
        <div class="flex items-baseline justify-between">
          <h2 class="text-[15.5px] font-semibold">Distribuição de macros</h2>
          <span class="text-[12px]" style:color="var(--ink-secondary)">Média ({rangeLabel})</span>
        </div>

        <svg
          viewBox="0 0 320 14"
          class="w-full h-[14px] rounded-full overflow-hidden"
          role="img"
          aria-label="Barra empilhada de macronutrientes: {summary.macros.proteinPct}% proteína, {summary.macros.carbsPct}% carboidrato, {summary.macros.fatPct}% gordura"
        >
          <rect x="0" y="0" width={(summary.macros.proteinPct / 100) * 320} height="14" fill="var(--macro-protein)" />
          <rect
            x={(summary.macros.proteinPct / 100) * 320}
            y="0"
            width={(summary.macros.carbsPct / 100) * 320}
            height="14"
            fill="var(--macro-carb)"
          />
          <rect
            x={((summary.macros.proteinPct + summary.macros.carbsPct) / 100) * 320}
            y="0"
            width={(summary.macros.fatPct / 100) * 320}
            height="14"
            fill="var(--macro-fat)"
          />
        </svg>

        <div class="grid grid-cols-3 gap-2 pt-1">
          <div class="flex items-start gap-2">
            <span class="w-2.5 h-2.5 rounded-full mt-1 shrink-0" style:background="var(--macro-protein)"></span>
            <div>
              <span class="block text-[12px]" style:color="var(--ink-secondary)">Proteína</span>
              <span class="tnum text-[14.5px] font-bold">{summary.macros.proteinPct}%</span>
              <span class="tnum block text-[11.5px]" style:color="var(--ink-tertiary)">{Math.round(summary.macros.avgProteinG)} g</span>
            </div>
          </div>
          <div class="flex items-start gap-2">
            <span class="w-2.5 h-2.5 rounded-full mt-1 shrink-0" style:background="var(--macro-carb)"></span>
            <div>
              <span class="block text-[12px]" style:color="var(--ink-secondary)">Carbo</span>
              <span class="tnum text-[14.5px] font-bold">{summary.macros.carbsPct}%</span>
              <span class="tnum block text-[11.5px]" style:color="var(--ink-tertiary)">{Math.round(summary.macros.avgCarbsG)} g</span>
            </div>
          </div>
          <div class="flex items-start gap-2">
            <span class="w-2.5 h-2.5 rounded-full mt-1 shrink-0" style:background="var(--macro-fat)"></span>
            <div>
              <span class="block text-[12px]" style:color="var(--ink-secondary)">Gordura</span>
              <span class="tnum text-[14.5px] font-bold">{summary.macros.fatPct}%</span>
              <span class="tnum block text-[11.5px]" style:color="var(--ink-tertiary)">{Math.round(summary.macros.avgFatG)} g</span>
            </div>
          </div>
        </div>
      </article>

      <article class="ios-group p-4 space-y-3">
        <div class="flex items-baseline justify-between">
          <h2 class="text-[15.5px] font-semibold">Realizado vs. Meta</h2>
          <span class="text-[12px]" style:color="var(--ink-secondary)">Média diária</span>
        </div>

        <div class="tnum divide-y">
          <div class="grid grid-cols-[1.35fr_.8fr_.8fr_.55fr] pb-2 text-[11.5px] font-semibold" style:color="var(--ink-tertiary)">
            <span>Nutriente</span>
            <span class="text-right">Média</span>
            <span class="text-right">Meta</span>
            <span class="text-right">Ating.</span>
          </div>
          {#each summary.nutrients ?? [] as n, nIdx (n.key)}
            {@const warn = n.key === 'sodium' ? n.pct > 100 : n.pct < 75 && n.avgValue > 0}
            {@const fillRatio = Math.min(1, Math.max(0, n.pct / 100))}
            <div class="motion-item-in py-2.5 space-y-1.5" style:--stagger-i={nIdx}>
              <div class="grid grid-cols-[1.35fr_.8fr_.8fr_.55fr] text-[13.5px] items-center">
                <span class="font-semibold">{n.label}</span>
                <span class="text-right">{fmtInt(n.avgValue)} {n.unit}</span>
                <span class="text-right" style:color="var(--ink-secondary)">{fmtInt(n.targetValue)} {n.unit}</span>
                <span
                  class="text-right font-semibold"
                  style:color={warn
                    ? 'var(--signal-over)'
                    : n.avgValue === 0
                      ? 'var(--ink-tertiary)'
                      : 'var(--signal-exercise)'}
                >
                  {n.pct}%
                </span>
              </div>
              <!-- Watermelon `budget-card` inline GPU progress gauge -->
              <div class="h-1 w-full rounded-full overflow-hidden" style:background="var(--bg-well)">
                <div
                  class="motion-bar-x h-full w-full rounded-full"
                  style:transform="scaleX({fillRatio})"
                  style:background={warn
                    ? 'var(--signal-over)'
                    : n.avgValue === 0
                      ? 'transparent'
                      : 'var(--accent)'}
                ></div>
              </div>
            </div>
          {/each}
        </div>
      </article>
    {/if}
      </div>
    {/key}
  {/if}

  <button
    type="button"
    onclick={() => (app.showMilestonesSheet = true)}
    class="ios-group pressable w-full flex items-center gap-3 px-4 min-h-[60px] text-left"
  >
    <span
      class="flex items-center justify-center w-8 h-8 rounded-[10px] shrink-0"
      style:background="var(--signal-fire-soft)"
      style:color="var(--signal-fire)"
    >
      <Icon name="trophy-duotone" size={17} />
    </span>
    <span class="flex-1 min-w-0">
      <span class="block text-[15px] font-medium">Marcos de consistência</span>
      <span class="tnum block text-[12.5px]" style:color="var(--ink-secondary)">
        {achievedMilestones} de {app.milestones.length} conquistados
      </span>
    </span>
    <span class="shrink-0" style:color="var(--ink-tertiary)"><Icon name="caret-right-bold" size={13} /></span>
  </button>
</section>

<style>
  .subview-pill {
    background: var(--accent-soft);
    transition: transform 280ms var(--ease-apple);
    will-change: transform;
  }

  .weight-line-draw {
    stroke-dasharray: 1;
    stroke-dashoffset: 1;
    animation: drawCurve 520ms var(--ease-apple) forwards;
  }

  @keyframes drawCurve {
    to {
      stroke-dashoffset: 0;
    }
  }
</style>
