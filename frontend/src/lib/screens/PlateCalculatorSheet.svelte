<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import { workout } from '../state/workoutState.svelte';
  import { fmtDec } from '../utils/format';

  const BAR_OPTIONS = [20, 15, 12, 10] as const;
  const PLATE_SIZES = [25, 20, 15, 10, 5, 2.5, 1.25] as const;

  let barKg = $state<number>(20);
  const targetKg = $derived(workout.plateTargetKg || 60);

  const breakdown = $derived.by(() => {
    const perSideRaw = Math.max(0, (targetKg - barKg) / 2);
    let rem = perSideRaw;
    const plates: Array<{ kg: number; height: number; tone: string }> = [];

    for (const p of PLATE_SIZES) {
      while (rem >= p - 0.001 && plates.length < 10) {
        rem -= p;
        const height =
          p >= 20 ? 58 : p >= 15 ? 52 : p >= 10 ? 46 : p >= 5 ? 38 : p >= 2.5 ? 32 : 26;
        const tone =
          p >= 20
            ? 'var(--signal-exercise)'
            : p >= 10
              ? 'var(--signal-success)'
              : p >= 5
                ? 'var(--meal-amber)'
                : 'var(--ink-secondary)';
        plates.push({ kg: p, height, tone });
      }
    }

    const sideLoaded = plates.reduce((s, p) => s + p.kg, 0);
    const achieved = barKg + sideLoaded * 2;
    return { plates, sideLoaded, achieved, diff: Math.round((targetKg - achieved) * 100) / 100 };
  });
</script>

<GlassModalSheet
  open={workout.showPlateCalculator}
  title="Calculadora de anilhas"
  subtitle="Veja quanto colocar em cada lado da barra"
  onClose={() => (workout.showPlateCalculator = false)}
>
  <div class="space-y-4">
    <!-- Target Total Load -->
    <div class="space-y-1.5">
      <label for="plate-target-kg" class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
        Carga total desejada (kg)
      </label>
      <div class="flex items-center gap-2">
        <button
          type="button"
          onclick={() =>
            (workout.plateTargetKg = Math.max(barKg, Math.round((targetKg - 5) * 10) / 10))}
          class="pressable w-12 h-12 rounded-[13px] text-[15px] font-bold tnum"
          style:background="var(--bg-well)"
        >
          -5
        </button>
        <input
          id="plate-target-kg"
          type="number"
          inputmode="decimal"
          step="2.5"
          min="0"
          max="400"
          bind:value={workout.plateTargetKg}
          class="tnum flex-1 min-h-[48px] px-3 rounded-[13px] text-[22px] font-bold text-center border"
          style:background="var(--bg-surface)"
        />
        <button
          type="button"
          onclick={() =>
            (workout.plateTargetKg = Math.min(400, Math.round((targetKg + 5) * 10) / 10))}
          class="pressable w-12 h-12 rounded-[13px] text-[15px] font-bold tnum"
          style:background="var(--bg-well)"
        >
          +5
        </button>
      </div>
    </div>

    <!-- Bar Weight Selector -->
    <div class="space-y-1.5">
      <span class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
        Peso da barra
      </span>
      <div class="grid grid-cols-4 gap-2 tnum">
        {#each BAR_OPTIONS as b (b)}
          {@const active = barKg === b}
          <button
            type="button"
            onclick={() => (barKg = b)}
            aria-pressed={active}
            class="pressable min-h-[42px] rounded-[12px] text-[13.5px] font-semibold"
            style:background={active ? 'var(--accent-fill)' : 'var(--bg-well)'}
            style:color={active ? 'var(--on-accent)' : 'var(--ink-primary)'}
          >
            {b} kg
          </button>
        {/each}
      </div>
    </div>

    <!-- Visual Barbell Stack (One Side) -->
    <div class="rounded-[18px] p-4 space-y-3" style:background="var(--bg-surface)">
      <div class="flex items-baseline justify-between">
        <span class="text-[13px] font-semibold" style:color="var(--ink-secondary)">Por lado</span>
        <span class="tnum text-[17px] font-bold" style:color="var(--accent)">
          {fmtDec(breakdown.sideLoaded, 2)} kg / lado
        </span>
      </div>

      <div class="flex items-center justify-center min-h-[72px] px-2">
        <!-- Bar sleeve left -->
        <div class="h-3 w-12 rounded-l-full" style:background="var(--ink-tertiary)"></div>
        <div class="h-6 w-2 rounded-[2px]" style:background="var(--ink-secondary)"></div>

        {#if breakdown.plates.length === 0}
          <span class="px-3 text-[13px]" style:color="var(--ink-secondary)">Apenas a barra ({barKg} kg)</span>
        {:else}
          <div class="flex items-center gap-1 px-1">
            {#each breakdown.plates as pl, idx (idx)}
              <div
                class="tnum flex items-center justify-center rounded-[5px] text-[10.5px] font-bold px-1.5 min-w-[26px]"
                style:height="{pl.height}px"
                style:background={pl.tone}
                style:color="var(--bg-surface)"
              >
                {pl.kg}
              </div>
            {/each}
          </div>
        {/if}

        <div class="h-3 w-8 rounded-r-full" style:background="var(--ink-tertiary)"></div>
      </div>

      <p class="tnum text-center text-[12.5px]" style:color="var(--ink-secondary)">
        Total montado: <strong style:color="var(--ink-primary)">{fmtDec(breakdown.achieved, 2)} kg</strong>
        {#if Math.abs(breakdown.diff) >= 0.1}
          · diferença de {fmtDec(Math.abs(breakdown.diff), 2)} kg
        {/if}
      </p>
    </div>
  </div>
</GlassModalSheet>
