<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import MorphButton, { type MorphButtonState } from '../components/MorphButton.svelte';
  import SegmentedControl from '../components/SegmentedControl.svelte';
  import { app } from '../state/appState.svelte';
  import { fmtInt } from '../utils/format';

  let kcal = $state(2000);
  let macroUnit = $state<'pct' | 'g'>('pct');
  let proteinG = $state(140);
  let carbsG = $state(210);
  let fatG = $state(62);
  let proteinPct = $state(30);
  let carbsPct = $state(42);
  let fatPct = $state(28);
  let water = $state(2600);
  let varyWeekend = $state(false);
  let weekendKcal = $state(2250);
  let addExercise = $state(false);
  let submitState = $state<MorphButtonState>('idle');
  let closeTimer: ReturnType<typeof setTimeout> | null = null;

  $effect(() => {
    return () => {
      if (closeTimer) clearTimeout(closeTimer);
    };
  });

  const unitOptions = [
    { value: 'pct', label: 'Porcentagem (%)' },
    { value: 'g', label: 'Gramas (g)' }
  ] as const;

  function syncPctsFromGrams() {
    const total = Math.max(1, proteinG * 4 + carbsG * 4 + fatG * 9);
    proteinPct = Math.round(((proteinG * 4) / total) * 100);
    fatPct = Math.round(((fatG * 9) / total) * 100);
    carbsPct = Math.max(0, 100 - proteinPct - fatPct);
  }

  function syncGramsFromPcts() {
    proteinG = Math.max(20, Math.round((kcal * (proteinPct / 100)) / 4));
    carbsG = Math.max(20, Math.round((kcal * (carbsPct / 100)) / 4));
    fatG = Math.max(15, Math.round((kcal * (fatPct / 100)) / 9));
  }

  $effect(() => {
    if (app.showGoalsSheet) {
      kcal = app.profile.dailyKcalTarget;
      proteinG = Math.round(app.profile.proteinGTarget);
      carbsG = Math.round(app.profile.carbsGTarget);
      fatG = Math.round(app.profile.fatGTarget);
      water = app.profile.waterMlTarget;
      varyWeekend = Boolean(app.profile.weekendKcalTarget);
      weekendKcal = app.profile.weekendKcalTarget ?? Math.min(8000, kcal + 300);
      addExercise = app.profile.addExerciseToGoal;
      submitState = 'idle';
      syncPctsFromGrams();
    }
  });

  const pctTotal = $derived(Math.round(proteinPct + carbsPct + fatPct));
  const macroKcalTotal = $derived(Math.round(proteinG * 4 + carbsG * 4 + fatG * 9));
  const weeklyAvgKcal = $derived(
    varyWeekend ? Math.round((kcal * 5 + weekendKcal * 2) / 7) : kcal
  );
  const adaptiveKcalTone = $derived(
    kcal <= 1700
      ? 'var(--signal-exercise)'
      : kcal >= 2900
        ? 'var(--meal-amber)'
        : 'var(--accent)'
  );
  const adaptiveKcalLabel = $derived(
    kcal <= 1700 ? 'Déficit focado' : kcal >= 2900 ? 'Superávit ativo' : 'Faixa equilibrada'
  );

  function switchUnit(next: 'pct' | 'g') {
    if (next === macroUnit) return;
    if (next === 'pct') syncPctsFromGrams();
    else syncGramsFromPcts();
    macroUnit = next;
  }

  function onPctChange() {
    syncGramsFromPcts();
  }

  function onGramChange() {
    syncPctsFromGrams();
  }

  async function save() {
    if (submitState !== 'idle') return;
    submitState = 'loading';
    try {
      if (macroUnit === 'pct') syncGramsFromPcts();
      await app.updateProfile({
        dailyKcalTarget: Math.round(kcal),
        weekendKcalTarget: varyWeekend ? Math.round(weekendKcal) : null,
        proteinGTarget: Math.round(proteinG),
        carbsGTarget: Math.round(carbsG),
        fatGTarget: Math.round(fatG),
        waterMlTarget: Math.round(water),
        addExerciseToGoal: addExercise
      });
      submitState = 'success';
      closeTimer = setTimeout(() => {
        app.showGoalsSheet = false;
        submitState = 'idle';
        app.showToast('Meta diária atualizada', { durationMs: 2400 });
      }, 210);
    } catch {
      submitState = 'idle';
    }
  }

  async function recalcAuto() {
    await app.updateProfile({ recalculate: true });
    kcal = app.profile.dailyKcalTarget;
    proteinG = Math.round(app.profile.proteinGTarget);
    carbsG = Math.round(app.profile.carbsGTarget);
    fatG = Math.round(app.profile.fatGTarget);
    water = app.profile.waterMlTarget;
    syncPctsFromGrams();
    app.showToast('Metas recalculadas automaticamente', { durationMs: 2400 });
  }
</script>

<!-- F25, F26 & v2 Bloco D: Meta Diária com alternância % <-> gramas e variação de fim de semana -->
<GlassModalSheet
  open={app.showGoalsSheet}
  title="Meta diária"
  subtitle="Calibre calorias, macros (% ou g) e rotina semanal"
  onClose={() => (app.showGoalsSheet = false)}
>
  <div class="space-y-4">
    <div class="flex items-end gap-2.5">
      <div class="flex-1">
        <label for="goal-kcal" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
          {varyWeekend ? 'Calorias base (seg–sex)' : 'Meta de calorias (kcal)'}
        </label>
        <input
          id="goal-kcal"
          type="number"
          inputmode="numeric"
          min="1000"
          max="8000"
          step="50"
          bind:value={kcal}
          oninput={() => { if (macroUnit === 'pct') syncGramsFromPcts(); }}
          class="tnum w-full h-[50px] px-4 rounded-[14px] border text-[20px] font-bold"
          style:background="var(--bg-surface)"
        />
      </div>
      <button
        type="button"
        onclick={recalcAuto}
        class="pressable h-[50px] px-3.5 rounded-[14px] text-[13px] font-semibold shrink-0"
        style:background="var(--accent-soft)"
        style:color="var(--accent)"
      >
        Recalcular
      </button>
    </div>

    <!-- Watermelon `scrub-slider` + `adaptive-slider` fine calorie calibration bar -->
    <div class="rounded-[16px] px-3.5 py-2.5 space-y-1" style:background="var(--bg-well)">
      <div class="flex items-center justify-between text-[11.5px] tnum" style:color="var(--ink-secondary)">
        <span>1.200</span>
        <span class="font-semibold transition-colors" style:color={adaptiveKcalTone}>
          {fmtInt(kcal)} kcal · {adaptiveKcalLabel}
        </span>
        <span>4.000</span>
      </div>
      <input
        type="range"
        min="1200"
        max="4000"
        step="50"
        aria-label="Ajuste deslizante da meta calórica"
        value={Math.min(4000, Math.max(1200, Number(kcal) || 2000))}
        oninput={(e) => {
          kcal = Number(e.currentTarget.value);
          if (macroUnit === 'pct') syncGramsFromPcts();
        }}
        class="scrub-range"
      />
    </div>

    <div class="space-y-2.5">
      <div class="flex items-center justify-between">
        <span class="text-[13.5px] font-semibold">Divisão de macros</span>
        <span
          class="tnum text-[12px] font-semibold"
          style:color={macroUnit === 'pct' && pctTotal !== 100 ? 'var(--signal-over)' : 'var(--ink-secondary)'}
        >
          {macroUnit === 'pct' ? `Total: ${pctTotal}%` : `Total: ${fmtInt(macroKcalTotal)} kcal`}
        </span>
      </div>

      <SegmentedControl
        options={unitOptions}
        value={macroUnit}
        onChange={switchUnit}
        ariaLabel="Unidade dos macronutrientes"
      />

      <!-- Live proportional P / C / G visual split -->
      <div class="flex h-2 w-full rounded-full overflow-hidden gap-0.5" style:background="var(--bg-well)" aria-hidden="true">
        <div
          class="h-full transition-all duration-200"
          style:flex-grow={Math.max(1, proteinPct)}
          style:background="var(--macro-protein)"
        ></div>
        <div
          class="h-full transition-all duration-200"
          style:flex-grow={Math.max(1, carbsPct)}
          style:background="var(--macro-carb)"
        ></div>
        <div
          class="h-full transition-all duration-200"
          style:flex-grow={Math.max(1, fatPct)}
          style:background="var(--macro-fat)"
        ></div>
      </div>

      {#if macroUnit === 'pct'}
        <div class="grid grid-cols-3 gap-2.5">
          <div>
            <label for="goal-p-pct" class="block text-[12px] font-semibold mb-1" style:color="var(--macro-protein)">
              Proteína (%)
            </label>
            <input
              id="goal-p-pct"
              type="number"
              inputmode="numeric"
              min="10"
              max="65"
              bind:value={proteinPct}
              oninput={onPctChange}
              class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px] font-semibold"
              style:background="var(--bg-surface)"
            />
            <span class="tnum block text-[11.5px] mt-1 px-1" style:color="var(--ink-tertiary)">{proteinG} g</span>
          </div>
          <div>
            <label for="goal-c-pct" class="block text-[12px] font-semibold mb-1" style:color="var(--macro-carb)">
              Carbo (%)
            </label>
            <input
              id="goal-c-pct"
              type="number"
              inputmode="numeric"
              min="5"
              max="75"
              bind:value={carbsPct}
              oninput={onPctChange}
              class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px] font-semibold"
              style:background="var(--bg-surface)"
            />
            <span class="tnum block text-[11.5px] mt-1 px-1" style:color="var(--ink-tertiary)">{carbsG} g</span>
          </div>
          <div>
            <label for="goal-f-pct" class="block text-[12px] font-semibold mb-1" style:color="var(--macro-fat)">
              Gordura (%)
            </label>
            <input
              id="goal-f-pct"
              type="number"
              inputmode="numeric"
              min="10"
              max="60"
              bind:value={fatPct}
              oninput={onPctChange}
              class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px] font-semibold"
              style:background="var(--bg-surface)"
            />
            <span class="tnum block text-[11.5px] mt-1 px-1" style:color="var(--ink-tertiary)">{fatG} g</span>
          </div>
        </div>
      {:else}
        <div class="grid grid-cols-3 gap-2.5">
          <div>
            <label for="goal-p" class="block text-[12px] font-semibold mb-1" style:color="var(--macro-protein)">
              Proteína (g)
            </label>
            <input
              id="goal-p"
              type="number"
              inputmode="numeric"
              bind:value={proteinG}
              oninput={onGramChange}
              class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px] font-semibold"
              style:background="var(--bg-surface)"
            />
            <span class="tnum block text-[11.5px] mt-1 px-1" style:color="var(--ink-tertiary)">{proteinPct}%</span>
          </div>
          <div>
            <label for="goal-c" class="block text-[12px] font-semibold mb-1" style:color="var(--macro-carb)">
              Carbo (g)
            </label>
            <input
              id="goal-c"
              type="number"
              inputmode="numeric"
              bind:value={carbsG}
              oninput={onGramChange}
              class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px] font-semibold"
              style:background="var(--bg-surface)"
            />
            <span class="tnum block text-[11.5px] mt-1 px-1" style:color="var(--ink-tertiary)">{carbsPct}%</span>
          </div>
          <div>
            <label for="goal-f" class="block text-[12px] font-semibold mb-1" style:color="var(--macro-fat)">
              Gordura (g)
            </label>
            <input
              id="goal-f"
              type="number"
              inputmode="numeric"
              bind:value={fatG}
              oninput={onGramChange}
              class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px] font-semibold"
              style:background="var(--bg-surface)"
            />
            <span class="tnum block text-[11.5px] mt-1 px-1" style:color="var(--ink-tertiary)">{fatPct}%</span>
          </div>
        </div>
      {/if}
    </div>

    <!-- Weekend calorie flexibility toggle -->
    <div class="ios-group p-3.5 space-y-3">
      <div class="flex items-center justify-between gap-3">
        <div>
          <span class="block text-[14.5px] font-semibold">Variar no fim de semana</span>
          <span class="block text-[12px]" style:color="var(--ink-secondary)">
            Mais flexibilidade no sábado e domingo
          </span>
        </div>
        <button
          type="button"
          role="switch"
          aria-checked={varyWeekend}
          aria-label="Variar meta calórica no fim de semana"
          onclick={() => (varyWeekend = !varyWeekend)}
          class="relative inline-flex items-center w-[50px] h-[30px] rounded-full shrink-0 transition-colors p-0.5"
          style:background={varyWeekend ? 'var(--toggle-on)' : 'var(--bg-well)'}
        >
          <span
            class="block w-[26px] h-[26px] rounded-full shadow-sm transition-transform"
            style:background="#FFFFFF"
            style:transform={varyWeekend ? 'translateX(20px)' : 'translateX(0)'}
          ></span>
        </button>
      </div>

      {#if varyWeekend}
        <div class="space-y-2 pt-1 border-t">
          <div>
            <label for="goal-wknd" class="block text-[12px] font-semibold mb-1" style:color="var(--ink-secondary)">
              Meta de sábado e domingo (kcal)
            </label>
            <input
              id="goal-wknd"
              type="number"
              inputmode="numeric"
              min="1000"
              max="8000"
              step="50"
              bind:value={weekendKcal}
              class="tnum w-full h-[46px] px-3.5 rounded-[12px] border text-[16px] font-semibold"
              style:background="var(--bg-canvas)"
            />
          </div>
          <p class="tnum text-[12px]" style:color="var(--ink-secondary)">
            Média semanal equilibrada: <strong style:color="var(--ink-primary)">{fmtInt(weeklyAvgKcal)} kcal/dia</strong>
          </p>
        </div>
      {/if}
    </div>

    <div class="ios-group p-4 flex items-center justify-between gap-3">
      <div class="min-w-0">
        <span class="block text-[14.5px] font-semibold">Somar exercícios à meta</span>
        <span class="block text-[12px]" style:color="var(--ink-secondary)">
          O que você gasta no treino aumenta a meta do dia
        </span>
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={addExercise}
        aria-label="Somar exercícios à meta diária"
        onclick={() => (addExercise = !addExercise)}
        class="relative inline-flex items-center w-[50px] h-[30px] rounded-full shrink-0 transition-colors p-0.5"
        style:background={addExercise ? 'var(--toggle-on)' : 'var(--bg-well)'}
      >
        <span
          class="block w-[26px] h-[26px] rounded-full shadow-sm transition-transform"
          style:background="#FFFFFF"
          style:transform={addExercise ? 'translateX(20px)' : 'translateX(0)'}
        ></span>
      </button>
    </div>

    <div>
      <label for="goal-w" class="block text-[13px] font-semibold mb-1.5" style:color="var(--signal-water)">
        Meta de água (ml)
      </label>
      <input
        id="goal-w"
        type="number"
        inputmode="numeric"
        step="100"
        bind:value={water}
        class="tnum w-full h-[48px] px-4 rounded-[14px] border text-[16px] font-semibold"
        style:background="var(--bg-surface)"
      />
    </div>
  </div>

  {#snippet footer()}
    <MorphButton
      state={submitState}
      onclick={save}
      label="Salvar metas"
      loadingLabel="Salvando..."
      successLabel="Metas salvas"
    />
  {/snippet}
</GlassModalSheet>
