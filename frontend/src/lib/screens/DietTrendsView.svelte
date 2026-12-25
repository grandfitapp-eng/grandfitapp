<script lang="ts">
  import { onMount } from 'svelte';
  import PeriodPicker from '../components/PeriodPicker.svelte';
  import { app } from '../state/appState.svelte';
  import { fmtInt } from '../utils/format';

  onMount(() => {
    void app.loadAnalytics(app.analyticsRange);
  });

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

  const maxTopFoodKcal = $derived(
    Math.max(1, ...(summary?.topFoods?.map((f) => f.totalKcal) ?? [1]))
  );

  const rangeLabel = $derived(
    app.analyticsRange === '7d' ? '7 dias' : app.analyticsRange === '90d' ? '90 dias' : '30 dias'
  );
</script>

<!-- 05 · Evolução da Dieta: calorias e nutrientes do período -->
<PeriodPicker />

{#if summary}
  {#key app.analyticsRange}
    <div class="motion-reveal-y space-y-4">
      <!-- Calorie Adherence Bars (Pure SVG) -->
      <article class="ios-group p-4 space-y-3">
        <div class="flex items-baseline justify-between gap-2">
          <div>
            <h2 class="text-[15.5px] font-semibold">Aderência calórica</h2>
            <p class="tnum text-[12.5px]" style:color="var(--ink-secondary)">
              {summary.daysOnTarget} de {Math.max(summary.totalDaysTracked, 7)} dias na meta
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
            Registre refeições para ver quais delas concentram mais calorias.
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
    </div>
  {/key}
{/if}
