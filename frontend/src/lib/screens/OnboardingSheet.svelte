<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import MorphButton, { type MorphButtonState } from '../components/MorphButton.svelte';
  import SegmentedControl from '../components/SegmentedControl.svelte';
  import { app } from '../state/appState.svelte';
  import type { DailyRoutine } from '../types';
  import { ageFrom, calculateMifflinStJeor, fmtInt } from '../utils/format';
  import { activityFrom, loseBlocked, MAX_AGE, MIN_AGE, ROUTINES, targetProblem } from '../utils/plan';

  let displayName = $state('');
  let sex = $state<'male' | 'female'>('male');
  let birthDate = $state('1996-05-10');
  let heightCm = $state(176);
  let currentWeightKg = $state(78.4);
  let targetWeightKg = $state(74.0);
  let routine = $state<DailyRoutine | ''>('');
  let trainingDays = $state<number | null>(null);
  let goalType = $state<'lose' | 'maintain' | 'gain'>('lose');
  let submitState = $state<MorphButtonState>('idle');

  $effect(() => {
    if (app.showOnboardingSheet) {
      displayName = app.profile.displayName;
      sex = app.profile.sex;
      birthDate = app.profile.birthDate;
      heightCm = app.profile.heightCm;
      currentWeightKg = app.profile.currentWeightKg;
      targetWeightKg = app.profile.targetWeightKg ?? app.profile.currentWeightKg;
      routine = app.profile.dailyRoutine ?? '';
      trainingDays = app.profile.trainingDaysPerWeek ?? null;
      goalType = app.profile.goalType;
      submitState = 'idle';
    }
  });

  const age = $derived(birthDate ? ageFrom(birthDate) : NaN);
  const activityLevel = $derived(
    routine && trainingDays !== null ? activityFrom(routine, trainingDays) : app.profile.activityLevel
  );
  const problem = $derived.by(() => {
    if (!(age >= MIN_AGE && age <= MAX_AGE)) return `Confira a data de nascimento: a idade vai de ${MIN_AGE} a ${MAX_AGE} anos.`;
    if (!(heightCm >= 100 && heightCm <= 250)) return 'Informe a altura em centímetros, como 176.';
    if (!(currentWeightKg >= 25 && currentWeightKg <= 350)) return 'Informe o peso em quilos, como 78,4.';
    if (goalType === 'lose') {
      const blocked = loseBlocked(age, heightCm, currentWeightKg);
      if (blocked) return blocked;
    }
    return targetProblem({ goal: goalType, age, heightCm, weightKg: currentWeightKg, target: targetWeightKg });
  });

  const preview = $derived.by(() => {
    return calculateMifflinStJeor({
      sex,
      age,
      heightCm: Number(heightCm) || 175,
      weightKg: Number(currentWeightKg) || 75,
      activityLevel,
      goalType
    });
  });

  async function save() {
    if (submitState !== 'idle' || problem) return;
    submitState = 'loading';
    try {
      const saved = await app.updateProfile({
        displayName: displayName.trim() || 'Visitante',
        sex,
        birthDate,
        heightCm: Number(heightCm),
        currentWeightKg: Number(currentWeightKg),
        targetWeightKg: goalType === 'maintain' ? Number(currentWeightKg) : Number(targetWeightKg),
        activityLevel,
        ...(routine && { dailyRoutine: routine }),
        ...(trainingDays !== null && { trainingDaysPerWeek: trainingDays }),
        goalType,
        recalculate: true,
        onboardingCompleted: true
      });
      if (!saved) {
        submitState = 'idle';
        return;
      }
      submitState = 'success';
      app.showOnboardingSheet = false;
      app.showToast('Plano nutricional atualizado', { durationMs: 2600 });
    } catch {
      submitState = 'idle';
    }
  }
</script>

<!-- F24 & F25: Onboarding guiado e calibragem Mifflin-St Jeor -->
<GlassModalSheet
  open={app.showOnboardingSheet}
  title="Dados e objetivo"
  subtitle="Calculamos sua meta diária automaticamente"
  onClose={() => (app.showOnboardingSheet = false)}
>
  <!-- Watermelon `progressive-input-stack` staggered form layers -->
  <div class="space-y-4">
    <div class="motion-item-in" style:--stagger-i={0}>
      <label for="ob-name" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
        Como prefere ser chamado
      </label>
      <input
        id="ob-name"
        type="text"
        bind:value={displayName}
        class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
        style:background="var(--bg-surface)"
      />
    </div>

    <div class="space-y-1.5">
      <span class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">Objetivo</span>
      <SegmentedControl
        options={[
          { value: 'lose', label: 'Perder peso' },
          { value: 'maintain', label: 'Manter' },
          { value: 'gain', label: 'Ganhar massa' }
        ] as const}
        value={goalType}
        onChange={(v) => (goalType = v)}
        ariaLabel="Objetivo nutricional"
      />
    </div>

    <div class="space-y-1.5">
      <span class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">Sexo biológico</span>
      <SegmentedControl
        options={[
          { value: 'male', label: 'Masculino' },
          { value: 'female', label: 'Feminino' }
        ] as const}
        value={sex}
        onChange={(v) => (sex = v)}
        ariaLabel="Sexo biológico para cálculo basal"
      />
    </div>

    <div class="motion-item-in grid grid-cols-3 gap-2.5" style:--stagger-i={2}>
      <div>
        <label for="ob-h" class="block text-[12px] font-semibold mb-1" style:color="var(--ink-secondary)">
          Altura (cm)
        </label>
        <input
          id="ob-h"
          type="number"
          inputmode="numeric"
          bind:value={heightCm}
          class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px]"
          style:background="var(--bg-surface)"
        />
      </div>
      <div>
        <label for="ob-w" class="block text-[12px] font-semibold mb-1" style:color="var(--ink-secondary)">
          Peso (kg)
        </label>
        <input
          id="ob-w"
          type="number"
          inputmode="decimal"
          step="0.1"
          bind:value={currentWeightKg}
          class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px]"
          style:background="var(--bg-surface)"
        />
      </div>
      <div>
        <label for="ob-tw" class="block text-[12px] font-semibold mb-1" style:color="var(--ink-secondary)">
          Meta (kg)
        </label>
        <input
          id="ob-tw"
          type="number"
          inputmode="decimal"
          step="0.1"
          bind:value={targetWeightKg}
          class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px]"
          style:background="var(--bg-surface)"
        />
      </div>
    </div>

    <div>
      <label for="ob-birth" class="block text-[12.5px] font-semibold mb-1" style:color="var(--ink-secondary)">
        Nascimento
      </label>
      <input
        id="ob-birth"
        type="date"
        bind:value={birthDate}
        class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[15px]"
        style:background="var(--bg-surface)"
      />
    </div>

    <div>
      <label for="ob-routine" class="block text-[12.5px] font-semibold mb-1" style:color="var(--ink-secondary)">
        Seu dia, fora do treino
      </label>
      <select
        id="ob-routine"
        bind:value={routine}
        class="w-full h-[46px] px-3 rounded-[14px] border text-[15px]"
        style:background="var(--bg-surface)"
      >
        {#if !app.profile.dailyRoutine}<option value="">Escolha</option>{/if}
        {#each ROUTINES as r (r.value)}<option value={r.value}>{r.title}</option>{/each}
      </select>
    </div>

    <div>
      <label for="ob-days" class="block text-[12.5px] font-semibold mb-1" style:color="var(--ink-secondary)">
        Dias de treino por semana
      </label>
      <select
        id="ob-days"
        bind:value={trainingDays}
        class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[15px]"
        style:background="var(--bg-surface)"
      >
        {#if app.profile.trainingDaysPerWeek == null}<option value={null}>Escolha</option>{/if}
        {#each [0, 1, 2, 3, 4, 5, 6, 7] as n (n)}<option value={n}>{n === 0 ? 'Nenhum' : n}</option>{/each}
      </select>
    </div>

    {#if problem}
      <p role="alert" class="text-[13px] font-medium leading-snug" style:color="var(--signal-over)">{problem}</p>
    {/if}

    <!-- Live Recommended Preview -->
    <div
      class="motion-item-in rounded-[16px] p-3.5 space-y-1"
      style:--stagger-i={3}
      style:background="var(--accent-soft)"
      style:color="var(--accent)"
    >
      <div class="flex items-baseline justify-between">
        <span class="text-[13px] font-semibold">Meta sugerida</span>
        {#key preview.dailyKcalTarget}
          <span class="motion-pop-value tnum text-[20px] font-bold">{fmtInt(preview.dailyKcalTarget)} kcal/dia</span>
        {/key}
      </div>
      <p class="tnum text-[12.5px] opacity-90">
        Proteína {preview.proteinGTarget} g · Carbo {preview.carbsGTarget} g · Gordura {preview.fatGTarget} g · Água {fmtInt(preview.waterMlTarget)} ml
      </p>
    </div>
  </div>

  {#snippet footer()}
    <MorphButton
      state={submitState}
      onclick={save}
      disabled={problem !== null}
      label="Aplicar plano"
      loadingLabel="Calculando..."
      successLabel="Plano aplicado"
    />
  {/snippet}
</GlassModalSheet>
