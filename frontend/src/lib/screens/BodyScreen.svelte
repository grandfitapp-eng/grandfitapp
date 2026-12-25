<script lang="ts">
  import { onMount } from 'svelte';
  import Icon from '../components/Icon.svelte';
  import PeriodPicker from '../components/PeriodPicker.svelte';
  import { app } from '../state/appState.svelte';
  import { fmtDec } from '../utils/format';

  onMount(() => {
    void app.loadAnalytics(app.analyticsRange);
    void app.loadMilestones();
  });

  const summary = $derived(app.analytics);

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

  const weightJourneyPct = $derived.by(() => {
    if (!summary || summary.targetWeightKg === null) return 0;
    const initial = summary.initialWeightKg ?? summary.currentWeightKg;
    const totalNeeded = Math.abs(initial - summary.targetWeightKg);
    if (totalNeeded < 0.1) return 100;
    const done = Math.abs(initial - summary.currentWeightKg);
    return Math.min(100, Math.max(0, Math.round((done / totalNeeded) * 100)));
  });

  const recentWeightsDesc = $derived.by(() => {
    const pts = [...(summary?.weightSeries ?? [])].reverse();
    return pts.slice(0, 8).map((p, idx) => {
      const older = pts[idx + 1];
      const diff = older ? Math.round((p.weightKg - older.weightKg) * 10) / 10 : 0;
      return { ...p, diff };
    });
  });

  const goalLabel = $derived(
    app.profile.goalType === 'lose' ? 'Perder peso' : app.profile.goalType === 'gain' ? 'Ganhar massa' : 'Manter peso'
  );
  const achievedMilestones = $derived(app.milestones.filter((m) => m.achieved).length);
</script>

<!--
  05 · Corpo (aprovado em 2026-12-25): o resultado da Dieta e do Treino.
  Peso com o único CTA da tela → IMC e meta → histórico → marcos.
-->
<section aria-label="Corpo" class="space-y-4">
  <header class="flex items-center min-h-[44px] pt-1">
    <h1 class="text-[28px] font-bold tracking-[-0.03em] leading-tight">Corpo</h1>
  </header>

  <PeriodPicker />

  {#if summary}
    <article class="ios-group p-4 space-y-3.5">
      <div class="flex items-end justify-between gap-3">
        <div>
          <h2 class="text-[13px] font-semibold" style:color="var(--ink-secondary)">Peso atual</h2>
          <p class="tnum text-[30px] font-bold tracking-[-0.03em] leading-tight">{fmtDec(summary.currentWeightKg, 1)} kg</p>
        </div>
        {#if summary.weeklyPaceKg !== 0}
          <p
            class="tnum text-[12.5px] font-semibold text-right pb-1"
            style:color={summary.weeklyPaceKg < 0 ? 'var(--signal-success)' : 'var(--accent)'}
          >
            {summary.weeklyPaceKg > 0 ? '+' : ''}{fmtDec(summary.weeklyPaceKg, 2)} kg por semana
          </p>
        {/if}
      </div>

      {#key app.analyticsRange}
        <svg
          viewBox="0 0 320 128"
          class="w-full h-auto overflow-visible"
          role="img"
          aria-label="Gráfico de evolução do peso corporal"
        >
          <defs>
            <linearGradient id="weightAreaGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="var(--ring-2)" stop-opacity="0.22" />
              <stop offset="100%" stop-color="var(--ring-2)" stop-opacity="0.01" />
            </linearGradient>
            <linearGradient id="weightLineGrad" x1="38" y1="0" x2="306" y2="0" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="var(--ring-1)" />
              <stop offset="55%" stop-color="var(--ring-2)" />
              <stop offset="100%" stop-color="var(--ring-3)" />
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
            stroke="url(#weightLineGrad)"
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
      {/key}

      {#if summary.targetWeightKg !== null}
        <div class="space-y-1.5 tnum">
          <div class="h-1.5 w-full rounded-full overflow-hidden" style:background="var(--bg-well)">
            <div
              class="motion-bar-x h-full w-full rounded-full"
              style:transform="scaleX({weightJourneyPct / 100})"
              style:background="var(--accent)"
            ></div>
          </div>
          <div class="flex items-center justify-between gap-2 text-[12.5px]" style:color="var(--ink-secondary)">
            <span>
              Variação: <strong style:color="var(--ink-primary)">
                {(summary.lostWeightKg ?? 0) > 0 ? '-' : (summary.lostWeightKg ?? 0) < 0 ? '+' : ''}{fmtDec(
                  Math.abs(summary.lostWeightKg ?? 0),
                  1
                )} kg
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

      <button
        type="button"
        onclick={() => (app.showWeightSheet = true)}
        class="pressable w-full min-h-[50px] rounded-[14px] text-[15.5px] font-semibold flex items-center justify-center gap-2"
        style:background="var(--accent-fill)"
        style:color="var(--on-accent)"
      >
        <Icon name="plus-bold" size={14} />
        <span>Registrar peso</span>
      </button>
    </article>

    <div class="ios-group overflow-hidden divide-y">
      <div class="flex items-center justify-between gap-3 px-4 py-3 min-h-[60px]">
        <div class="min-w-0">
          <span class="block text-[15px] font-medium">IMC</span>
          <span class="block text-[12.5px]" style:color="var(--ink-secondary)">{summary.bmiLabel}</span>
        </div>
        <p class="tnum text-[17px] font-bold shrink-0">{fmtDec(summary.bmi, 1)}</p>
      </div>
      <div class="flex items-center justify-between gap-3 px-4 py-3 min-h-[60px]">
        <div class="min-w-0">
          <span class="block text-[15px] font-medium">Meta</span>
          <span class="tnum block text-[12.5px]" style:color="var(--ink-secondary)">
            {goalLabel}, começando em {fmtDec(summary.initialWeightKg ?? summary.currentWeightKg, 1)} kg
          </span>
        </div>
        {#if summary.targetWeightKg}
          <p class="tnum text-[17px] font-bold shrink-0">{fmtDec(summary.targetWeightKg, 1)} kg</p>
        {/if}
      </div>
    </div>

    {#if recentWeightsDesc.length > 0}
      <article class="ios-group p-4 space-y-2.5">
        <div class="flex items-baseline justify-between gap-2">
          <h2 class="text-[15.5px] font-semibold">Histórico de pesagens</h2>
          <span class="tnum text-[12px]" style:color="var(--ink-secondary)">{summary.weightSeries.length} no período</span>
        </div>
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
                    style:color={pt.diff < 0 ? 'var(--signal-success)' : 'var(--ink-tertiary)'}
                  >
                    {pt.diff < 0 ? '↓' : '↑'} {fmtDec(Math.abs(pt.diff), 1)}
                  </span>
                {/if}
                <strong class="font-bold">{fmtDec(pt.weightKg, 1)} kg</strong>
              </span>
            </li>
          {/each}
        </ul>
      </article>
    {/if}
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
