<script lang="ts">
  import { tick } from 'svelte';
  import BmiMeter from '../components/BmiMeter.svelte';
  import ChoiceGroup from '../components/ChoiceGroup.svelte';
  import Icon from '../components/Icon.svelte';
  import MorphButton, { type MorphButtonState } from '../components/MorphButton.svelte';
  import PlanNote from '../components/PlanNote.svelte';
  import PlanSummary from '../components/PlanSummary.svelte';
  import SegmentedControl from '../components/SegmentedControl.svelte';
  import { SETUP_KEY, app } from '../state/appState.svelte';
  import { workout } from '../state/workoutState.svelte';
  import type { SetupAnswers } from '../types';
  import { ageFrom, fmtDec } from '../utils/format';
  import {
    activityFrom,
    brFromIso,
    GOALS,
    healthyWeights,
    isoFromBr,
    loseBlocked,
    maskDate,
    MAX_AGE,
    MIN_AGE,
    numberFrom,
    ROUTINES,
    targetProblem
  } from '../utils/plan';
  import type { Accessory, Equipment } from '../workout-generator/rules';
  import { ACCESSORY_ORDER, ACCESSORY_TEXT, EQUIPMENT_TEXT, LEVEL_TEXT } from '../workout-generator/texts';

  type Step = 'about' | 'body' | 'goal' | 'target' | 'routine' | 'training' | 'experience' | 'equipment' | 'result';

  const TITLES: Record<Step, string> = {
    about: 'Sobre você',
    body: 'Sua altura e seu peso',
    goal: 'O que você quer agora?',
    target: 'Que peso você quer alcançar?',
    routine: 'Como é o seu dia, fora do treino?',
    training: 'Quantos dias por semana você quer treinar?',
    experience: 'Como é o seu treino?',
    equipment: 'Onde você treina?',
    result: 'Seu plano está pronto'
  };
  const EQUIPMENT = (Object.keys(EQUIPMENT_TEXT) as Equipment[]).filter((e) => e !== 'bodyweight');
  const DAYS = [0, 1, 2, 3, 4, 5, 6, 7].map((n) => ({ value: n, title: n === 0 ? 'Nenhum' : String(n) }));
  const MINUTES = ['20', '30', '45', '60'] as const;

  /** Continua de onde parou. Sem rascunho, aproveita o que a pessoa já informou, nunca números de exemplo. */
  function initial(): { step: Step; a: SetupAnswers } {
    const p = app.profile;
    const known = p.onboardingCompleted;
    const prefs = workout.prefs;
    const gear = prefs.availableAccessories ?? [];
    const start: SetupAnswers = {
      name: p.displayName === 'Visitante' ? (app.user?.displayName ?? '') : p.displayName,
      birth: known ? brFromIso(p.birthDate) : '',
      sex: known ? p.sex : '',
      height: known ? fmtDec(p.heightCm, 0) : '',
      weight: known ? fmtDec(p.currentWeightKg, 1) : '',
      goal: known ? p.goalType : '',
      target: known && p.targetWeightKg ? fmtDec(p.targetWeightKg, 1) : '',
      routine: p.dailyRoutine ?? '',
      days: p.trainingDaysPerWeek ?? null,
      level: prefs.trainingLevel ?? '',
      minutes: (prefs.trainingMinutes as SetupAnswers['minutes'] | null | undefined) ?? 45,
      place: gear.includes('gym') ? 'gym' : '',
      equipment: prefs.availableEquipment.filter((e) => e !== 'bodyweight'),
      accessories: gear.filter((e) => e !== 'gym')
    };
    try {
      const saved = JSON.parse(localStorage.getItem(SETUP_KEY) ?? 'null');
      if (saved?.a) return { step: saved.step in TITLES ? saved.step : 'about', a: { ...start, ...saved.a } };
    } catch {
      // rascunho ilegível: começa do início
    }
    return { step: 'about', a: { ...start, ...app.simulation } };
  }

  const first = initial();
  let step = $state<Step>(first.step);
  let a = $state<SetupAnswers>(first.a);
  let errors = $state<Record<string, string>>({});
  let saving = $state<MorphButtonState>('idle');
  let heading: HTMLHeadingElement | undefined = $state();

  $effect(() => {
    localStorage.setItem(SETUP_KEY, JSON.stringify({ step, a }));
  });

  const height = $derived(numberFrom(a.height));
  const weight = $derived(numberFrom(a.weight));
  const target = $derived(numberFrom(a.target));
  const birthIso = $derived(isoFromBr(a.birth));
  const age = $derived(birthIso ? ageFrom(birthIso) : NaN);
  const bodyOk = $derived(height >= 100 && height <= 250 && weight >= 25 && weight <= 350);
  const blocked = $derived(bodyOk ? loseBlocked(age, height, weight) : null);
  const healthy = $derived(bodyOk ? healthyWeights(height, age) : null);
  const goals = $derived(GOALS.map((g) => ({ ...g, disabled: g.value === 'lose' && blocked !== null })));

  const steps = $derived<Step[]>([
    'about',
    'body',
    'goal',
    ...(a.goal === 'maintain' ? [] : (['target'] as const)),
    'routine',
    'training',
    ...(a.days === 0 ? [] : (['experience', 'equipment'] as const)),
    'result'
  ]);
  const position = $derived(Math.max(0, steps.indexOf(step)));

  function check(of: Step): Record<string, string> {
    const found: Record<string, string> = {};
    if (of === 'about') {
      if (!a.name.trim()) found.name = 'Escreva como quer ser chamado.';
      if (!birthIso) found.birth = 'Escreva a data completa, como 15/04/1997.';
      else if (age < MIN_AGE) found.birth = `O GrandFit é para quem tem ${MIN_AGE} anos ou mais.`;
      else if (age > MAX_AGE) found.birth = 'Confira o ano de nascimento.';
      if (!a.sex) found.sex = 'Escolha uma opção. O gasto de calorias muda com o sexo biológico.';
    } else if (of === 'body') {
      if (!(height >= 100 && height <= 250)) found.height = 'Informe a altura em centímetros, como 176.';
      if (!(weight >= 25 && weight <= 350)) found.weight = 'Informe o peso em quilos, como 78,4.';
    } else if (of === 'goal') {
      if (!a.goal || (a.goal === 'lose' && blocked)) found.goal = 'Escolha uma opção para continuar.';
    } else if (of === 'target') {
      const problem = a.goal && targetProblem({ goal: a.goal, age, heightCm: height, weightKg: weight, target });
      if (problem) found.target = problem;
    } else if (of === 'routine') {
      if (!a.routine) found.routine = 'Escolha a opção mais parecida com o seu dia.';
    } else if (of === 'training') {
      if (a.days === null) found.days = 'Escolha quantos dias. Pode ser nenhum.';
    } else if (of === 'experience') {
      if (!a.level) found.level = 'Escolha sua experiência para continuar.';
    } else if (of === 'equipment') {
      if (!a.place) found.place = 'Escolha onde você treina.';
    }
    return found;
  }

  async function go(to: Step) {
    step = to;
    errors = {};
    await tick();
    scrollTo(0, 0);
    heading?.focus({ preventScroll: true });
  }

  async function next(e: Event) {
    e.preventDefault();
    if (step === 'result') return finish();
    errors = check(step);
    const [wrong] = Object.keys(errors);
    if (wrong) {
      await tick();
      const field = document.getElementById(`setup-${wrong}`);
      (field?.querySelector<HTMLElement>('input, button') ?? field)?.focus();
      return;
    }
    await go(steps[position + 1]);
  }

  async function finish() {
    // Um rascunho antigo pode ter um passo incompleto: volta para ele.
    const pending = steps.find((s) => Object.keys(check(s)).length > 0);
    if (pending) {
      await go(pending);
      errors = check(pending);
      return;
    }
    if (saving !== 'idle' || !a.goal || !a.routine || !a.sex || !birthIso || a.days === null) return;
    saving = 'loading';
    const saved = await app.updateProfile({
      displayName: a.name.trim(),
      sex: a.sex,
      birthDate: birthIso,
      heightCm: height,
      currentWeightKg: weight,
      targetWeightKg: a.goal === 'maintain' ? weight : target,
      goalType: a.goal,
      dailyRoutine: a.routine,
      trainingDaysPerWeek: a.days,
      activityLevel: activityFrom(a.routine, a.days),
      recalculate: true,
      onboardingCompleted: true
    });
    if (!saved) {
      saving = 'idle';
      return;
    }
    if (a.days > 0) {
      const gym = a.place === 'gym';
      await workout.updatePrefs({
        trainingLevel: a.level || null,
        trainingMinutes: a.minutes,
        trainingGoal: workout.prefs.trainingGoal ?? (a.goal === 'gain' ? 'muscle' : 'health'),
        availableEquipment: ['bodyweight', ...(gym ? EQUIPMENT : a.equipment)],
        availableAccessories: gym ? ['gym'] : a.accessories
      });
    }
    // O primeiro ponto do gráfico de peso.
    if (app.weights.length === 0) await app.logWeight({ weightKg: weight });
    localStorage.removeItem(SETUP_KEY);
    app.simulation = null;
    app.closeSetup(true);
    app.showToast('Plano salvo na sua conta', { durationMs: 2600 });
  }

  const toggled = (list: string[], id: string) => (list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);
</script>

{#snippet problem(id: string)}
  {#if errors[id]}
    <p id="setup-{id}-error" role="alert" class="text-[13px] font-medium mt-1.5" style:color="var(--signal-over)">
      {errors[id]}
    </p>
  {/if}
{/snippet}

{#snippet field(
  id: 'name' | 'birth' | 'height' | 'weight' | 'target',
  label: string,
  hint: string,
  mode: 'text' | 'numeric' | 'decimal',
  complete?: 'name' | 'bday'
)}
  <div>
    <label for="setup-{id}" class="block text-[14px] font-semibold mb-1.5">{label}</label>
    <input
      id="setup-{id}"
      type="text"
      inputmode={mode}
      autocomplete={complete ?? 'off'}
      maxlength={id === 'name' ? 40 : 10}
      placeholder={hint}
      value={a[id]}
      oninput={(e) => {
        a[id] = id === 'birth' ? maskDate(e.currentTarget.value) : e.currentTarget.value;
        e.currentTarget.value = a[id];
        delete errors[id];
      }}
      aria-invalid={errors[id] ? 'true' : undefined}
      aria-describedby={errors[id] ? `setup-${id}-error` : undefined}
      class="tnum w-full min-h-[52px] px-3.5 rounded-[14px] border text-[17px]"
      style:background="var(--bg-surface)"
      style:border-color={errors[id] ? 'var(--signal-over)' : undefined}
    />
    {@render problem(id)}
  </div>
{/snippet}

{#snippet chips(ids: readonly string[], names: Record<string, string>, chosen: string[], labelledby: string, set: (next: string[]) => void)}
  <div class="flex flex-wrap gap-2" role="group" aria-labelledby={labelledby}>
    {#each ids as id (id)}
      {@const active = chosen.includes(id)}
      <button
        type="button"
        aria-pressed={active}
        onclick={() => set(toggled(chosen, id))}
        class="pressable inline-flex items-center gap-1.5 min-h-[44px] px-3.5 rounded-full text-[14px] font-semibold border"
        style:background={active ? 'var(--accent-soft)' : 'var(--bg-surface)'}
        style:color={active ? 'var(--accent)' : 'var(--ink-secondary)'}
        style:border-color={active ? 'var(--accent)' : undefined}
      >
        {#if active}<Icon name="check-bold" size={11} />{/if}
        <span>{names[id]}</span>
      </button>
    {/each}
  </div>
{/snippet}

<!-- Primeira configuração: uma pergunta por vez, com rascunho guardado a cada resposta (T-2704) -->
<section aria-label="Primeira configuração" class="setup flex flex-col">
  <header class="flex items-center justify-between gap-2">
    {#if position > 0}
      <button
        type="button"
        onclick={() => go(steps[position - 1])}
        class="pressable inline-flex items-center gap-1.5 min-h-[44px] pr-3 text-[14.5px] font-semibold"
        style:color="var(--ink-secondary)"
      >
        <Icon name="arrow-left-bold" size={14} />
        <span>Voltar</span>
      </button>
    {:else}
      <span></span>
    {/if}
    <button
      type="button"
      onclick={() => app.closeSetup(false)}
      class="pressable min-h-[44px] pl-3 text-[14.5px] font-semibold"
      style:color="var(--ink-secondary)"
    >
      Continuar depois
    </button>
  </header>

  <div class="mt-1.5 h-1.5 rounded-full overflow-hidden" style:background="var(--bg-well)" aria-hidden="true">
    <div
      class="motion-bar-x h-full w-full rounded-full"
      style:transform="scaleX({(position + 1) / steps.length})"
      style:background="var(--accent)"
    ></div>
  </div>

  <form onsubmit={next} novalidate class="flex-1 flex flex-col">
    {#key step}
      <div class="motion-reveal-y flex-1 pt-5 space-y-5">
        <div>
          <p class="tnum text-[13px] font-semibold" style:color="var(--accent)">Passo {position + 1} de {steps.length}</p>
          <h1
            id="setup-title"
            bind:this={heading}
            tabindex="-1"
            class="text-[25px] font-bold tracking-[-0.025em] leading-tight text-balance outline-none mt-0.5"
          >
            {TITLES[step]}
          </h1>
        </div>

        {#if step === 'about'}
          {@render field('name', 'Como quer ser chamado', 'Seu nome', 'text', 'name')}
          {@render field('birth', 'Data de nascimento', 'dd/mm/aaaa', 'numeric', 'bday')}
          <div id="setup-sex">
            <p class="text-[14px] font-semibold mb-1.5">Sexo biológico</p>
            <SegmentedControl
              options={[
                { value: 'female', label: 'Feminino' },
                { value: 'male', label: 'Masculino' }
              ] as const}
              value={a.sex as 'male' | 'female'}
              onChange={(v) => {
                a.sex = v;
                delete errors.sex;
              }}
              ariaLabel="Sexo biológico"
            />
            {@render problem('sex')}
          </div>
        {:else if step === 'body'}
          <div class="grid grid-cols-2 gap-3 items-start">
            {@render field('height', 'Altura (cm)', '176', 'decimal')}
            {@render field('weight', 'Peso (kg)', '78,4', 'decimal')}
          </div>
          {#if bodyOk}
            <BmiMeter heightCm={height} weightKg={weight} {age} />
          {/if}
        {:else if step === 'goal'}
          <div id="setup-goal">
            <ChoiceGroup
              name="setup-goal"
              labelledby="setup-title"
              options={goals}
              value={blocked && a.goal === 'lose' ? '' : a.goal}
              onChange={(v) => {
                a.goal = v;
                errors = {};
              }}
            />
            {@render problem('goal')}
          </div>
          {#if blocked}
            <p class="text-[13.5px] leading-snug" style:color="var(--ink-secondary)">{blocked}</p>
          {/if}
        {:else if step === 'target'}
          {@render field('target', 'Peso desejado (kg)', a.goal === 'gain' ? '82' : '72', 'decimal')}
          <p class="tnum text-[13.5px] leading-snug" style:color="var(--ink-secondary)">
            Hoje você pesa {fmtDec(weight, 1)} kg.{#if healthy}{' '}Para a sua altura, o peso adequado vai de {fmtDec(healthy.min, 1)} a {fmtDec(healthy.max, 1)} kg.{/if}
          </p>
        {:else if step === 'routine'}
          <div id="setup-routine">
            <ChoiceGroup
              name="setup-routine"
              labelledby="setup-title"
              options={ROUTINES}
              value={a.routine}
              onChange={(v) => {
                a.routine = v;
                errors = {};
              }}
            />
            {@render problem('routine')}
          </div>
        {:else if step === 'training'}
          <div id="setup-days">
            <ChoiceGroup
              name="setup-days"
              labelledby="setup-title"
              compact
              options={DAYS}
              value={a.days}
              onChange={(v) => {
                a.days = v;
                errors = {};
              }}
            />
            {@render problem('days')}
          </div>
          <p class="text-[13.5px] leading-snug" style:color="var(--ink-secondary)">
            Pense numa semana comum. Vira sua meta de treinos na aba Treino e entra na conta das calorias.
          </p>
        {:else if step === 'experience'}
          <div id="setup-level">
            <h2 id="setup-level-title" class="text-[14px] font-semibold mb-1.5">Sua experiência</h2>
            <ChoiceGroup
              name="setup-level"
              labelledby="setup-level-title"
              options={(['beginner', 'intermediate', 'advanced'] as const).map((v) => ({
                value: v,
                title: LEVEL_TEXT[v].name,
                detail: LEVEL_TEXT[v].detail
              }))}
              value={a.level}
              onChange={(v) => {
                a.level = v;
                errors = {};
              }}
            />
            {@render problem('level')}
          </div>
          <div>
            <h2 class="text-[14px] font-semibold mb-1.5">Minutos por treino</h2>
            <SegmentedControl
              options={MINUTES.map((m) => ({ value: m, label: m }))}
              value={String(a.minutes) as (typeof MINUTES)[number]}
              onChange={(m) => (a.minutes = Number(m) as SetupAnswers['minutes'])}
              ariaLabel="Minutos por treino"
            />
          </div>
        {:else if step === 'equipment'}
          <div id="setup-place">
            <ChoiceGroup
              name="setup-place"
              labelledby="setup-title"
              options={[
                { value: 'gym', title: 'Academia completa', detail: 'Máquinas, barras, halteres e polias' },
                { value: 'other', title: 'Em casa ou outro lugar', detail: 'Só com o corpo ou com o que você tiver' }
              ] as const}
              value={a.place}
              onChange={(v) => {
                a.place = v;
                errors = {};
              }}
            />
            {@render problem('place')}
          </div>
          {#if a.place === 'other'}
            <div class="space-y-2">
              <h2 id="setup-gear" class="text-[14px] font-semibold">O que você tem? <span class="font-normal" style:color="var(--ink-secondary)">Pode ser nada.</span></h2>
              {@render chips(EQUIPMENT, EQUIPMENT_TEXT, a.equipment, 'setup-gear', (v) => (a.equipment = v))}
              <h2 id="setup-support" class="text-[14px] font-semibold pt-2">E de apoio?</h2>
              {@render chips(
                ACCESSORY_ORDER.filter((x: Accessory) => x !== 'gym'),
                ACCESSORY_TEXT,
                a.accessories,
                'setup-support',
                (v) => (a.accessories = v)
              )}
            </div>
          {/if}
        {:else if bodyOk && a.goal && a.routine && a.sex && a.days !== null}
          <PlanSummary
            sex={a.sex}
            {age}
            heightCm={height}
            weightKg={weight}
            activityLevel={activityFrom(a.routine, a.days)}
            goal={a.goal}
            {target}
          />
          <BmiMeter heightCm={height} weightKg={weight} {age} />
          <p class="text-[13.5px] leading-snug px-1">Você pode mudar tudo depois em Perfil.</p>
          <PlanNote />
        {/if}
      </div>
    {/key}

    <div class="pt-6">
      <MorphButton
        type="submit"
        state={saving}
        label={step === 'result' ? 'Salvar e começar' : 'Continuar'}
        loadingLabel="Salvando..."
      />
    </div>
  </form>
</section>

<style>
  /* Ocupa a tela toda (a barra de abas fica escondida) e deixa o botão sempre embaixo. */
  .setup {
    min-height: calc(100dvh - max(12px, var(--sat)) - 24px - var(--sab));
    margin-bottom: -84px;
  }
</style>
