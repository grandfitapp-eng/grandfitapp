<script lang="ts">
  import { onMount } from 'svelte';
  import Icon from '../components/Icon.svelte';
  import PeriodPicker from '../components/PeriodPicker.svelte';
  import SelectField from '../components/SelectField.svelte';
  import { MUSCLE_LABELS } from '../db/workoutSeedFallback';
  import { app } from '../state/appState.svelte';
  import { workout } from '../state/workoutState.svelte';
  import { fmtDec, fmtInt } from '../utils/format';

  const range = $derived(app.analyticsRange);

  onMount(() => {
    void workout.loadStrengthAnalytics(range);
  });

  $effect(() => {
    void workout.loadStrengthAnalytics(range, workout.selectedStrengthExerciseId);
  });

  const data = $derived(workout.strengthAnalytics);

  // Pure SVG 1RM progression chart (320 x 132 viewBox)
  const chart = $derived.by(() => {
    const pts = data?.progression ?? [];
    if (pts.length === 0) return null;
    const series =
      pts.length === 1
        ? [
            { label: pts[0].date.slice(5).split('-').reverse().join('/'), value: pts[0].est1rmKg },
            { label: 'Atual', value: pts[0].est1rmKg }
          ]
        : pts.map((p) => ({
            label: p.date.slice(5).split('-').reverse().join('/'),
            value: p.est1rmKg
          }));

    const vals = series.map((s) => s.value);
    const minRaw = Math.min(...vals);
    const maxRaw = Math.max(...vals);
    const pad = Math.max(2, (maxRaw - minRaw) * 0.25);
    const minY = Math.max(0, Math.floor(minRaw - pad));
    const maxY = Math.ceil(maxRaw + pad);
    const span = Math.max(1, maxY - minY);

    const x0 = 38;
    const x1 = 306;
    const y0 = 14;
    const y1 = 104;

    const coords = series.map((s, i) => {
      const t = series.length === 1 ? 1 : i / (series.length - 1);
      return {
        x: x0 + t * (x1 - x0),
        y: y1 - ((s.value - minY) / span) * (y1 - y0),
        label: s.label,
        value: s.value
      };
    });

    const linePath = coords
      .map((c, idx) => `${idx === 0 ? 'M' : 'L'} ${c.x.toFixed(1)} ${c.y.toFixed(1)}`)
      .join(' ');
    const areaPath = `${linePath} L ${coords.at(-1)!.x.toFixed(1)} ${y1} L ${coords[0].x.toFixed(1)} ${y1} Z`;

    return {
      coords,
      linePath,
      areaPath,
      minY,
      maxY,
      last: coords.at(-1)!,
      firstLabel: series[0].label,
      lastLabel: series.at(-1)!.label
    };
  });

  const maxWeeklySets = $derived(
    Math.max(20, ...(data?.muscleVolume.map((m) => m.weeklySets) ?? [20]))
  );
</script>

<PeriodPicker />

{#if !data || data.totalSessions === 0}
  <div class="ios-group p-6 text-center space-y-3">
    <p class="text-[15.5px] font-semibold">Nenhum treino de força registrado neste período</p>
    <p class="text-[13px]" style:color="var(--ink-secondary)">
      Conclua um treino para acompanhar evolução de carga (1RM), volume semanal por músculo e recordes pessoais.
    </p>
  </div>
{:else}
  <div class="space-y-4">
    <!-- Summary KPI Strip -->
    <div class="grid grid-cols-3 gap-2.5 tnum text-center">
      <div class="ios-group p-3">
        <span class="block text-[11.5px]" style:color="var(--ink-secondary)">Sessões</span>
        <span class="block text-[20px] font-bold mt-0.5">{data.totalSessions}</span>
      </div>
      <div class="ios-group p-3">
        <span class="block text-[11.5px]" style:color="var(--ink-secondary)">Volume total</span>
        <span class="block text-[18px] font-bold mt-0.5" style:color="var(--accent)">
          {fmtInt(data.totalVolumeKg)} kg
        </span>
      </div>
      <div class="ios-group p-3">
        <span class="block text-[11.5px]" style:color="var(--ink-secondary)">Recordes</span>
        <span class="block text-[20px] font-bold mt-0.5" style:color="var(--meal-amber)">
          {data.totalPrs}
        </span>
      </div>
    </div>

    <!-- 1RM Progression Chart (Pure SVG) -->
    {#if data.trackedExercises.length > 0}
      <article class="ios-group p-4 space-y-3">
        <div class="flex items-center justify-between gap-2">
          <div>
            <h2 class="text-[15.5px] font-semibold">Evolução de força (1RM)</h2>
            <p class="text-[12px]" style:color="var(--ink-secondary)">Estimativa Epley das séries válidas</p>
          </div>
          {#if chart}
            <span class="tnum text-[17px] font-bold" style:color="var(--accent)">
              {fmtDec(chart.last.value, 1)} kg
            </span>
          {/if}
        </div>

        <SelectField
          ariaLabel="Escolher exercício para gráfico de força"
          options={data.trackedExercises.map((ex) => ({
            value: ex.exerciseId,
            label: `${ex.namePt} (${ex.sessionsCount} ${ex.sessionsCount === 1 ? 'treino' : 'treinos'})`
          }))}
          value={workout.selectedStrengthExerciseId ?? ''}
          onChange={(v) => {
            workout.selectedStrengthExerciseId = v || null;
            void workout.loadStrengthAnalytics(range, v || null);
          }}
        />

        {#if chart}
          <svg
            viewBox="0 0 320 132"
            class="w-full h-auto overflow-visible"
            role="img"
            aria-label="Curva de evolução de 1RM estimado"
          >
            <defs>
              <linearGradient id="strengthAreaGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stop-color="var(--ring-2)" stop-opacity="0.24" />
                <stop offset="100%" stop-color="var(--ring-2)" stop-opacity="0.01" />
              </linearGradient>
              <linearGradient id="strengthLineGrad" x1="38" y1="0" x2="306" y2="0" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="var(--ring-1)" />
                <stop offset="55%" stop-color="var(--ring-2)" />
                <stop offset="100%" stop-color="var(--ring-3)" />
              </linearGradient>
            </defs>
            <text x="30" y="18" text-anchor="end" font-size="9.5" fill="var(--ink-tertiary)">{chart.maxY}</text>
            <text x="30" y="106" text-anchor="end" font-size="9.5" fill="var(--ink-tertiary)">{chart.minY}</text>
            <path d={chart.areaPath} fill="url(#strengthAreaGrad)" />
            <path
              d={chart.linePath}
              fill="none"
              stroke="url(#strengthLineGrad)"
              stroke-width="2.5"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
            {#each chart.coords as pt, idx (idx)}
              <circle cx={pt.x} cy={pt.y} r={idx === chart.coords.length - 1 ? 4.2 : 2.8} fill="var(--accent)" />
            {/each}
            <text x="38" y="124" font-size="9.5" fill="var(--ink-tertiary)">{chart.firstLabel}</text>
            <text x="306" y="124" text-anchor="end" font-size="9.5" fill="var(--ink-tertiary)">{chart.lastLabel}</text>
          </svg>
        {/if}
      </article>
    {/if}

    <!-- Weekly Volume by Muscle Group (10-20 sets/week ideal band) -->
    {#if data.muscleVolume.length > 0}
      <article class="ios-group p-4 space-y-3">
        <div>
          <h2 class="text-[15.5px] font-semibold">Volume semanal por músculo</h2>
          <p class="text-[12px]" style:color="var(--ink-secondary)">
            Média de séries válidas/semana (referência hipertrofia: 10–20)
          </p>
        </div>
        <div class="space-y-2.5 tnum">
          {#each data.muscleVolume as m (m.muscleGroup)}
            {@const ratio = Math.min(1, m.weeklySets / maxWeeklySets)}
            {@const inSweetSpot = m.weeklySets >= 10 && m.weeklySets <= 20}
            <div class="space-y-1">
              <div class="flex items-center justify-between text-[13px]">
                <span class="font-medium">{MUSCLE_LABELS[m.muscleGroup] ?? m.muscleGroup}</span>
                <span class="font-semibold" style:color={inSweetSpot ? 'var(--signal-success)' : 'var(--ink-primary)'}>
                  {fmtDec(m.weeklySets, 1)} séries/sem
                </span>
              </div>
              <div class="h-2 w-full rounded-full overflow-hidden" style:background="var(--bg-well)">
                <div
                  class="motion-bar-x h-full w-full rounded-full"
                  style:transform="scaleX({ratio})"
                  style:background={inSweetSpot ? 'var(--signal-success)' : 'var(--ink-tertiary)'}
                ></div>
              </div>
            </div>
          {/each}
        </div>
      </article>
    {/if}

    <!-- Recent PRs -->
    {#if data.recentPrs.length > 0}
      <article class="ios-group p-4 space-y-2.5">
        <div class="flex items-center gap-1.5">
          <span style:color="var(--meal-amber)">
            <Icon name="trophy-duotone" size={18} />
          </span>
          <h2 class="text-[15.5px] font-semibold">Recordes pessoais recentes</h2>
        </div>
        <div class="divide-y">
          {#each data.recentPrs as pr, idx (pr.exerciseId + pr.date + idx)}
            <div class="flex items-center justify-between gap-2 py-2.5 text-[13.5px]">
              <div class="min-w-0">
                <span class="block font-semibold wrap-break-word">{pr.exerciseNamePt}</span>
                <span class="tnum text-[11.5px]" style:color="var(--ink-secondary)">
                  {pr.date.split('-').reverse().join('/')}
                </span>
              </div>
              <div class="text-right tnum shrink-0">
                <span class="block font-bold" style:color="var(--accent)">
                  {fmtDec(pr.weightKg, 1)} kg · {pr.reps} reps
                </span>
                <span class="text-[11.5px]" style:color="var(--ink-secondary)">
                  1RM {fmtDec(pr.est1rmKg, 1)} kg
                </span>
              </div>
            </div>
          {/each}
        </div>
      </article>
    {/if}
  </div>
{/if}
