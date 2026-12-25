<script lang="ts">
  import { onMount, tick } from 'svelte';
  import Icon from '../components/Icon.svelte';
  import MuscleMapSvg from '../components/MuscleMapSvg.svelte';
  import TrainingProfileFields from '../components/TrainingProfileFields.svelte';
  import { localDb } from '../db/idb';
  import { app } from '../state/appState.svelte';
  import { workout } from '../state/workoutState.svelte';
  import type { WorkoutExercise } from '../types';
  import { todayIso } from '../utils/format';
  import {
    fetchCatalog,
    loadStoredCatalog,
    toWorkoutExercise,
    type CatalogItem,
    type GeneratorCatalog
  } from '../workout-generator/catalog';
  import { partsMissedThisWeek, readHistory } from '../workout-generator/history';
  import { generate, swap, type Choices, type Context, type Plan } from '../workout-generator/generate';
  import {
    ACCESSORIES,
    EQUIPMENT,
    PARTS,
    type Accessory,
    type Equipment,
    type Goal,
    type Level,
    type Minutes,
    type Part
  } from '../workout-generator/rules';
  import {
    ACCESSORY_ORDER,
    ACCESSORY_TEXT,
    EQUIPMENT_TEXT,
    GOAL_TEXT,
    LEVEL_TEXT,
    PART_TEXT,
    SHORTCUTS,
    includePartsText,
    missedText,
    sameParts
  } from '../workout-generator/texts';
  import GeneratedWorkout from './GeneratedWorkout.svelte';

  interface SavedChoices {
    parts: Part[];
    equipment: Equipment[];
  }

  let catalog = $state.raw<GeneratorCatalog | null>(null);
  let loadState = $state<'loading' | 'ready' | 'offline' | 'account' | 'failed'>('loading');

  let parts = $state<Part[]>([]);
  let saved = $state.raw<SavedChoices | null>(null);

  // As respostas da conta podem chegar com a tela já aberta. O que a pessoa muda aqui só é trocado
  // se a resposta guardada mudar de verdade, por isso cada valor simples fica no seu próprio $derived.
  const prefs = $derived(workout.prefs);
  const savedLevel = $derived(prefs.trainingLevel ?? null);
  const savedGoal = $derived(prefs.trainingGoal ?? 'health');
  const savedMinutes = $derived((prefs.trainingMinutes as Minutes | null | undefined) ?? 45);
  const savedAccessories = $derived((prefs.availableAccessories ?? []).join());
  const savedEquipment = $derived((saved?.equipment.length ? saved.equipment : prefs.availableEquipment).join());

  let equipment = $derived<Equipment[]>(EQUIPMENT.filter((e) => savedEquipment.split(',').includes(e)));
  let accessories = $derived<Accessory[]>(ACCESSORIES.filter((a) => savedAccessories.split(',').includes(a)));
  let level = $derived<Level | null>(savedLevel);
  let goal = $derived<Goal>(savedGoal);
  let minutes = $derived<Minutes>(savedMinutes);

  let lastPart = $state<Part | null>(null);
  /** A experiência é perguntada antes do primeiro treino: o bloco só nasce fechado depois da resposta. */
  let settingsOpen = $derived(savedLevel === null);
  let problem = $state<'parts' | 'equipment' | 'level' | null>(null);
  let seed = $state(0);
  let plan = $state.raw<Plan | null>(null);
  let firstTime = $state(false);

  const items = $derived(new Map((catalog?.items ?? []).map((i) => [i.slug, i])));
  const partInFocus = $derived(lastPart && parts.includes(lastPart) ? lastPart : (parts.at(-1) ?? null));

  const history = $derived(readHistory(workout.sessions, todayIso()));
  const missedParts = $derived(partsMissedThisWeek(history).filter((p) => !parts.includes(p)));

  /** Só pergunta por um apoio quando existe exercício que depende dele com o que está marcado. */
  const usefulAccessories = $derived.by<Accessory[]>(() => {
    if (!catalog || equipment.length === 0) return [];
    const needed = new Set(
      catalog.items
        .filter((i) => equipment.includes(i.equipment as Equipment))
        .filter((i) => parts.length === 0 || parts.includes(i.muscleGroup as Part))
        .flatMap((i) => i.requirements)
    );
    const useful = ACCESSORY_ORDER.filter((a) => needed.has(a));
    return accessories.includes('gym') && useful.length > 0 ? ['gym'] : useful;
  });

  const context = $derived<Context>({
    lastDone: history.lastDone,
    lastTrained: history.lastTrained,
    favorites: workout.exercises.filter((e) => e.isFavorite).map((e) => e.id),
    isMinor: (app.profile?.age ?? 18) < 18
  });

  const choices = $derived<Choices>({
    parts,
    equipment,
    accessories,
    level: level ?? 'beginner',
    goal,
    minutes
  });

  onMount(async () => {
    const last = await localDb.getGeneratorData<SavedChoices>('generator-choices');
    if (last) {
      parts = PARTS.filter((p) => last.parts.includes(p));
      saved = last;
    } else {
      firstTime = true;
    }
    await loadCatalog();
  });

  async function loadCatalog() {
    loadState = 'loading';
    const stored = catalog ?? (await loadStoredCatalog());
    if (stored) {
      catalog = stored;
      loadState = 'ready';
    }
    if (!app.isOnline || !app.user) {
      if (!stored) loadState = app.isOnline ? 'account' : 'offline';
      return;
    }
    try {
      catalog = await fetchCatalog(stored);
      loadState = 'ready';
    } catch {
      if (!stored) loadState = 'failed';
    }
  }

  // A conta pode terminar de abrir, ou a internet voltar, com esta tela já na frente.
  $effect(() => {
    if (app.user && app.isOnline && (loadState === 'account' || loadState === 'offline')) void loadCatalog();
  });

  function toggle<T>(list: readonly T[], value: T): T[] {
    return list.includes(value) ? list.filter((v) => v !== value) : [...list, value];
  }

  function togglePart(part: Part) {
    parts = toggle(parts, part);
    if (parts.includes(part)) lastPart = part;
    if (problem === 'parts') problem = null;
  }

  async function includeMissed() {
    parts = [...parts, ...missedParts];
    lastPart = parts.at(-1) ?? null;
    if (problem === 'parts') problem = null;
    // O botão some depois do toque: o foco volta para o título do bloco.
    await tick();
    document.getElementById('generator-parts')?.focus({ preventScroll: true });
  }

  function toggleEquipment(item: Equipment) {
    equipment = toggle(equipment, item);
    // Máquina e polia só existem em academia: já marca a estrutura, à vista e fácil de desmarcar.
    if (equipment.includes(item) && (item === 'machine' || item === 'cable') && accessories.length === 0) {
      accessories = ['gym'];
    }
    if (problem === 'equipment') problem = null;
  }

  async function focusOn(id: string) {
    await tick();
    const target = document.getElementById(id);
    target?.scrollIntoView({ block: 'center' });
    target?.focus({ preventScroll: true });
  }

  function build(nextSeed: number, justShown?: string[]): Plan | null {
    if (!catalog) return null;
    return generate(catalog.items, choices, { ...context, justShown }, nextSeed);
  }

  async function handleGenerate() {
    problem =
      parts.length === 0 ? 'parts' : equipment.length === 0 ? 'equipment' : level === null ? 'level' : null;
    if (problem) {
      if (problem === 'level') settingsOpen = true;
      await focusOn(`generator-${problem}`);
      return;
    }
    // Sorteio novo a cada pedido: quem volta amanhã com as mesmas escolhas recebe outro treino.
    seed = Math.floor(Math.random() * 1_000_000);
    plan = build(seed);
    if (!plan) return;
    settingsOpen = false;
    void localDb.saveGeneratorData('generator-choices', { parts, equipment } satisfies SavedChoices);
    if (
      prefs.trainingLevel !== level ||
      prefs.trainingGoal !== goal ||
      prefs.trainingMinutes !== minutes ||
      [...(prefs.availableAccessories ?? [])].sort().join() !== [...accessories].sort().join()
    ) {
      void workout.updatePrefs({
        trainingLevel: level,
        trainingGoal: goal,
        trainingMinutes: minutes,
        availableAccessories: [...accessories]
      });
    }
    window.scrollTo({ top: 0 });
    await focusOn('generated-title');
  }

  function generateAnother() {
    const before = plan;
    if (!before) return;
    seed += 1;
    plan = build(
      seed,
      before.items.map((i) => i.slug)
    );
    app.showToast('Treino trocado', { undoLabel: 'Desfazer', onUndo: () => (plan = before) });
  }

  function handleSwap(slug: string, replacement: CatalogItem) {
    const before = plan;
    if (!before || !catalog) return;
    plan = swap(catalog.items, choices, before, slug, replacement, context.isMinor);
    app.showToast('Exercício trocado', { undoLabel: 'Desfazer', onUndo: () => (plan = before) });
  }

  function includeEquipment(item: Equipment) {
    equipment = [...equipment, item];
    plan = build(seed);
  }

  function exerciseFor(slug: string): WorkoutExercise | null {
    const item = items.get(slug);
    if (!item) return null;
    return toWorkoutExercise(
      item,
      workout.exercises.find((e) => e.id === item.id),
      history.lastSets[item.id]
    );
  }

  const chip = 'pressable min-h-[44px] px-3.5 rounded-full text-[13.5px] font-semibold border inline-flex items-center gap-1.5';
</script>

{#snippet choice(label: string, active: boolean, onclick: () => void)}
  <button
    type="button"
    {onclick}
    aria-pressed={active}
    class={chip}
    style:background={active ? 'var(--accent-soft)' : 'var(--bg-surface)'}
    style:color={active ? 'var(--accent)' : 'var(--ink-secondary)'}
    style:border-color={active ? 'var(--accent)' : undefined}
  >
    {#if active}<Icon name="check-bold" size={11} />{/if}
    <span>{label}</span>
  </button>
{/snippet}

{#snippet errorText(id: string, text: string)}
  <p {id} role="alert" class="text-[13px] font-medium" style:color="var(--signal-over)">{text}</p>
{/snippet}

{#if plan && catalog}
  <GeneratedWorkout
    {plan}
    {choices}
    {context}
    catalog={catalog.items}
    {firstTime}
    {exerciseFor}
    onBack={() => (plan = null)}
    onAnother={generateAnother}
    onSwap={handleSwap}
    onInclude={includeEquipment}
  />
{:else}
  <section aria-label="Gerar treino" class="space-y-4 pb-28">
    <header class="flex items-center gap-1 pt-1">
      <button
        type="button"
        onclick={() => workout.goHub()}
        aria-label="Voltar para Treino"
        class="pressable flex items-center justify-center w-11 h-11 -ml-2 rounded-full"
        style:color="var(--ink-primary)"
      >
        <Icon name="arrow-left-bold" size={18} />
      </button>
      <h1 class="text-[22px] font-bold tracking-[-0.025em]">Gerar treino</h1>
    </header>

    <div class="ios-group p-4 space-y-3.5">
      <h2 id="generator-parts" tabindex="-1" class="text-[16px] font-semibold tracking-[-0.015em] outline-none">
        O que você quer treinar?
      </h2>
      <div class="flex flex-wrap gap-2" role="group" aria-label="Atalhos">
        {#each SHORTCUTS as shortcut (shortcut.name)}
          {@const active = sameParts(parts, shortcut.parts)}
          <button
            type="button"
            aria-pressed={active}
            onclick={() => {
              parts = active ? [] : [...shortcut.parts];
              if (problem === 'parts') problem = null;
            }}
            class="pressable min-h-[44px] px-3.5 rounded-full text-[13.5px] font-semibold"
            style:background={active ? 'var(--accent-soft)' : 'var(--bg-well)'}
            style:color={active ? 'var(--accent)' : 'var(--ink-primary)'}
          >
            {shortcut.name}
          </button>
        {/each}
      </div>
      <div class="flex flex-wrap gap-2 pt-1" role="group" aria-label="Partes do corpo">
        {#each PARTS as part (part)}
          {@render choice(PART_TEXT[part].name, parts.includes(part), () => togglePart(part))}
        {/each}
      </div>
      {#if problem === 'parts'}
        {@render errorText('generator-parts-error', 'Escolha pelo menos uma parte do corpo.')}
      {/if}
      {#if missedParts.length > 0}
        <div class="space-y-2 pt-1">
          <p class="text-[13.5px] leading-snug" style:color="var(--ink-secondary)">{missedText(missedParts)}</p>
          <button
            type="button"
            onclick={includeMissed}
            class="pressable min-h-[44px] px-3.5 rounded-full text-[13px] font-semibold"
            style:background="var(--accent-soft)"
            style:color="var(--accent)"
          >
            {includePartsText(missedParts)}
          </button>
        </div>
      {/if}
      {#if partInFocus}
        <div class="flex items-center gap-4 pt-1">
          <div class="shrink-0" aria-hidden="true"><MuscleMapSvg primaryMuscles={parts} compact /></div>
          <p class="text-[13.5px] leading-snug min-w-0" aria-live="polite">
            <strong class="block text-[14.5px] font-semibold">{PART_TEXT[partInFocus].name}</strong>
            <span style:color="var(--ink-secondary)">{PART_TEXT[partInFocus].purpose}</span>
          </p>
        </div>
      {/if}
    </div>

    <div class="ios-group p-4 space-y-3.5">
      <h2
        id="generator-equipment"
        tabindex="-1"
        class="text-[16px] font-semibold tracking-[-0.015em] outline-none"
      >
        Com o que você vai treinar?
      </h2>
      <div class="flex flex-wrap gap-2" role="group" aria-label="Equipamento">
        {#each EQUIPMENT as item (item)}
          {@render choice(EQUIPMENT_TEXT[item], equipment.includes(item), () => toggleEquipment(item))}
        {/each}
      </div>
      {#if problem === 'equipment'}
        {@render errorText(
          'generator-equipment-error',
          'Marque com o que você vai treinar. Se não tiver nada, escolha Peso do corpo.'
        )}
      {/if}
      {#if usefulAccessories.length > 0}
        <div class="space-y-2 pt-1">
          <p id="generator-accessories" class="text-[13.5px] font-semibold">Também tenho</p>
          <div class="flex flex-wrap gap-2" role="group" aria-labelledby="generator-accessories">
            {#each usefulAccessories as item (item)}
              {@render choice(
                ACCESSORY_TEXT[item],
                accessories.includes(item),
                () => (accessories = toggle(accessories, item))
              )}
            {/each}
          </div>
          {#if usefulAccessories.includes('gym')}
            <p class="text-[12.5px] leading-snug" style:color="var(--ink-secondary)">
              Estrutura de academia: bancos, barras fixas e suporte para a barra com peso.
            </p>
          {/if}
        </div>
      {/if}
    </div>

    <div class="ios-group overflow-hidden">
      <button
        type="button"
        onclick={() => (settingsOpen = !settingsOpen)}
        aria-expanded={settingsOpen}
        aria-controls="generator-settings"
        class="w-full flex items-center justify-between gap-3 p-4 min-h-[60px] text-left"
      >
        <span class="min-w-0">
          <span class="block text-[16px] font-semibold tracking-[-0.015em]">Ajustes</span>
          <span class="tnum block text-[13px] mt-0.5" style:color="var(--ink-secondary)">
            {level ? LEVEL_TEXT[level].name : 'Conte a sua experiência'} · {GOAL_TEXT[goal].name} · {minutes}&nbsp;minutos
          </span>
        </span>
        <span
          class="shrink-0 transition-transform duration-200"
          class:rotate-180={settingsOpen}
          style:color="var(--ink-secondary)"
        >
          <Icon name="caret-down-bold" size={13} />
        </span>
      </button>
      {#if settingsOpen}
        <div id="generator-settings" class="px-4 pb-4 space-y-4">
          <TrainingProfileFields
            {level}
            {goal}
            {minutes}
            levelError={problem === 'level'
              ? 'Conte a sua experiência. Ela define quais exercícios são seguros para você.'
              : null}
            onLevel={(value) => {
              level = value;
              if (problem === 'level') problem = null;
            }}
            onGoal={(value) => (goal = value)}
            onMinutes={(value) => (minutes = value)}
          />
        </div>
      {/if}
    </div>

    {#if loadState !== 'ready' && loadState !== 'loading'}
      <div class="ios-group p-4 space-y-2.5" role="status">
        <p class="text-[14px] leading-snug">
          {#if loadState === 'offline'}
            Para gerar o primeiro treino, conecte-se à internet. Depois disso, funciona sem conexão.
          {:else if loadState === 'account'}
            Entre na sua conta para baixar os exercícios. Depois disso, funciona sem conexão.
          {:else}
            Não foi possível carregar os exercícios agora. Suas escolhas continuam aqui.
          {/if}
        </p>
        {#if loadState !== 'account'}
          <button
            type="button"
            onclick={() => loadCatalog()}
            class="pressable min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold"
            style:background="var(--accent-soft)"
            style:color="var(--accent)"
          >
            Tentar de novo
          </button>
        {/if}
      </div>
    {/if}

    <div class="cta-bar fixed inset-x-0 bottom-0 z-20 flex justify-center px-4">
      <button
        type="button"
        onclick={handleGenerate}
        disabled={!catalog}
        class="pressable w-full max-w-[448px] min-h-[52px] rounded-[14px] text-[15.5px] font-semibold disabled:opacity-55"
        style:background="var(--accent-fill)"
        style:color="var(--on-accent)"
      >
        {loadState === 'loading' && !catalog ? 'Preparando os exercícios…' : 'Gerar treino'}
      </button>
    </div>
  </section>
{/if}

<style>
  .cta-bar {
    padding-top: 28px;
    padding-bottom: max(16px, var(--sab));
    background: linear-gradient(to top, var(--bg-canvas) 62%, transparent);
    pointer-events: none;
  }

  .cta-bar button {
    pointer-events: auto;
  }
</style>
