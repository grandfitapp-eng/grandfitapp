<script lang="ts">
  import BmiMeter from '../components/BmiMeter.svelte';
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import PlanNote from '../components/PlanNote.svelte';
  import PlanSummary from '../components/PlanSummary.svelte';
  import SegmentedControl from '../components/SegmentedControl.svelte';
  import { app } from '../state/appState.svelte';
  import type { DailyRoutine } from '../types';
  import { activityFrom, loseBlocked, MAX_AGE, MIN_AGE, numberFrom, ROUTINES } from '../utils/plan';

  let sex = $state<'male' | 'female' | ''>('');
  let ageText = $state('');
  let heightText = $state('');
  let weightText = $state('');
  let goal = $state<'lose' | 'maintain' | 'gain'>('maintain');
  let routine = $state<DailyRoutine>('seated');
  let days = $state(3);

  const age = $derived(numberFrom(ageText));
  const height = $derived(numberFrom(heightText));
  const weight = $derived(numberFrom(weightText));
  const ready = $derived(
    age >= MIN_AGE && age <= MAX_AGE && height >= 100 && height <= 250 && weight >= 25 && weight <= 350
  );
  const blocked = $derived(ready && goal === 'lose' ? loseBlocked(age, height, weight) : null);

  /** Campo preenchido com um valor que não dá para usar. */
  const problem = $derived.by(() => {
    if (ageText.length > 1 && !(age >= MIN_AGE && age <= MAX_AGE)) return `A simulação é para quem tem de ${MIN_AGE} a ${MAX_AGE} anos.`;
    if (heightText.length > 2 && !(height >= 100 && height <= 250)) return 'Informe a altura em centímetros, como 176.';
    if (weightText.length > 2 && !(weight >= 25 && weight <= 350)) return 'Informe o peso em quilos, como 78,4.';
    return null;
  });

  function createAccount() {
    app.simulation = { sex, height: heightText, weight: weightText, goal: blocked ? '' : goal, routine, days };
    app.showSimulationSheet = false;
    app.openAuthSheet('register');
  }
</script>

{#snippet field(id: string, label: string, hint: string, value: string, set: (v: string) => void)}
  <div>
    <label for="sim-{id}" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">{label}</label>
    <input
      id="sim-{id}"
      type="text"
      inputmode={id === 'age' ? 'numeric' : 'decimal'}
      autocomplete="off"
      maxlength="6"
      placeholder={hint}
      {value}
      oninput={(e) => set(e.currentTarget.value)}
      class="tnum w-full min-h-[48px] px-3 rounded-[14px] border text-[16px]"
      style:background="var(--bg-surface)"
    />
  </div>
{/snippet}

<!-- IMC e calorias por dia para quem não tem conta. Nada é guardado (T-2702). -->
<GlassModalSheet
  open={app.showSimulationSheet}
  title="Simular IMC e calorias"
  subtitle="Nada fica guardado"
  onClose={() => (app.showSimulationSheet = false)}
>
  <div class="space-y-4">
    <SegmentedControl
      options={[
        { value: 'female', label: 'Feminino' },
        { value: 'male', label: 'Masculino' }
      ] as const}
      value={sex as 'male' | 'female'}
      onChange={(v) => (sex = v)}
      ariaLabel="Sexo biológico"
    />
    <div class="grid grid-cols-3 gap-2.5">
      {@render field('age', 'Idade', '29', ageText, (v) => (ageText = v))}
      {@render field('height', 'Altura (cm)', '176', heightText, (v) => (heightText = v))}
      {@render field('weight', 'Peso (kg)', '78,4', weightText, (v) => (weightText = v))}
    </div>
    {#if problem}
      <p role="alert" class="text-[13px] font-medium" style:color="var(--signal-over)">{problem}</p>
    {/if}
    <div>
      <label for="sim-routine" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">Seu dia, fora do treino</label>
      <select id="sim-routine" bind:value={routine} class="w-full min-h-[48px] px-3 rounded-[14px] border text-[15px]" style:background="var(--bg-surface)">
        {#each ROUTINES as r (r.value)}<option value={r.value}>{r.title}</option>{/each}
      </select>
    </div>
    <div class="flex items-center justify-between gap-3">
      <label for="sim-days" class="text-[13px] font-semibold" style:color="var(--ink-secondary)">Dias de treino por semana</label>
      <select id="sim-days" bind:value={days} class="tnum shrink-0 min-h-[48px] px-3 rounded-[14px] border text-[15px]" style:background="var(--bg-surface)">
        {#each [0, 1, 2, 3, 4, 5, 6, 7] as n (n)}<option value={n}>{n === 0 ? 'Nenhum' : n}</option>{/each}
      </select>
    </div>
    <div>
      <p class="text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">Objetivo para o peso</p>
      <SegmentedControl
        options={[
          { value: 'lose', label: 'Perder' },
          { value: 'maintain', label: 'Manter' },
          { value: 'gain', label: 'Ganhar' }
        ] as const}
        value={goal}
        onChange={(v) => (goal = v)}
        ariaLabel="Objetivo para o peso"
      />
    </div>

    <div aria-live="polite" class="space-y-3">
      {#if ready}
        <BmiMeter heightCm={height} weightKg={weight} {age} />
        {#if !sex}
          <p class="text-[13.5px]" style:color="var(--ink-secondary)">Escolha o sexo biológico para ver as calorias.</p>
        {:else}
          {#if blocked}
            <p class="text-[13.5px] leading-snug" style:color="var(--ink-secondary)">{blocked} Mostramos as calorias para manter o peso.</p>
          {/if}
          <PlanSummary
            {sex}
            {age}
            heightCm={height}
            weightKg={weight}
            activityLevel={activityFrom(routine, days)}
            goal={blocked ? 'maintain' : goal}
          />
        {/if}
        <PlanNote />
      {:else if !problem}
        <p class="text-[13.5px]" style:color="var(--ink-secondary)">Preencha idade, altura e peso para ver o resultado.</p>
      {/if}
    </div>
  </div>

  {#snippet footer()}
    <button
      type="button"
      onclick={createAccount}
      class="pressable w-full min-h-[50px] rounded-[14px] text-[15.5px] font-semibold"
      style:background="var(--accent-fill)"
      style:color="var(--on-accent)"
    >
      Criar conta com estes dados
    </button>
  {/snippet}
</GlassModalSheet>
