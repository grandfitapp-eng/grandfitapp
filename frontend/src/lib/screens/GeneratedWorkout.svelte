<script lang="ts">
  import ExerciseMediaPlayer from '../components/ExerciseMediaPlayer.svelte';
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import MuscleMapSvg from '../components/MuscleMapSvg.svelte';
  import { workout } from '../state/workoutState.svelte';
  import type { WorkoutExercise, WorkoutRoutineExercise } from '../types';
  import type { CatalogItem } from '../workout-generator/catalog';
  import {
    alternatives,
    shownMinutes,
    type Choices,
    type Context,
    type Notice,
    type Plan
  } from '../workout-generator/generate';
  import { ACCESSORY_INCLUDES, type Accessory, type Equipment, type Part } from '../workout-generator/rules';
  import {
    ACCESSORY_TEXT,
    EQUIPMENT_TEXT,
    PART_TEXT,
    SAFETY,
    doseText,
    noticeText,
    planPurpose,
    planTitle,
    restText
  } from '../workout-generator/texts';
  import ExerciseDetailModal from './ExerciseDetailModal.svelte';

  interface Props {
    plan: Plan;
    choices: Choices;
    context: Context;
    catalog: CatalogItem[];
    /** No primeiro treino gerado, os cuidados já aparecem abertos e antes da lista. */
    firstTime: boolean;
    exerciseFor: (slug: string) => WorkoutExercise | null;
    onBack: () => void;
    onAnother: () => void;
    onSwap: (slug: string, replacement: CatalogItem) => void;
    onInclude: (equipment: Equipment) => void;
  }

  let { plan, choices, context, catalog, firstTime, exerciseFor, onBack, onAnother, onSwap, onInclude }: Props =
    $props();

  let safetyToggled = $state<boolean | null>(null);
  let swapping = $state<string | null>(null);
  let naming = $state(false);
  let routineName = $state('');
  let saving = $state(false);

  const safetyOpen = $derived(safetyToggled ?? firstTime);
  const rows = $derived(
    plan.items.flatMap((item) => {
      const exercise = exerciseFor(item.slug);
      return exercise ? [{ item, exercise }] : [];
    })
  );
  const trained = $derived([...new Set(plan.items.map((i) => i.part))]);
  const chosenOrder = $derived(choices.parts.filter((p) => trained.includes(p)));
  const title = $derived(planTitle(choices.parts, chosenOrder, plan.fullBody));
  const minutes = $derived(shownMinutes(plan.seconds, choices.minutes));
  const count = $derived(`${plan.items.length} ${plan.items.length === 1 ? 'exercício' : 'exercícios'}`);
  const missing = $derived(
    plan.notices.find((n): n is Extract<Notice, { kind: 'missing' }> => n.kind === 'missing')
  );
  const swapOptions = $derived(swapping ? alternatives(catalog, choices, plan, swapping, context) : []);

  function textFor(notice: Notice): string {
    return noticeText(notice, {
      equipment: choices.equipment,
      level: choices.level,
      minutes,
      asked: choices.minutes,
      parts: choices.parts as Part[]
    });
  }

  /** O que muda em relação ao exercício atual, em poucas palavras. */
  function difference(option: CatalogItem): string {
    const uses = [EQUIPMENT_TEXT[option.equipment as Equipment]];
    const supports = option.requirements as Accessory[];
    const shown = supports.filter((a) => !supports.some((b) => b !== a && ACCESSORY_INCLUDES[b]?.includes(a)));
    uses.push(...shown.map((a) => ACCESSORY_TEXT[a].toLowerCase()));
    if (option.isUnilateral) uses.push('um lado de cada vez');
    return uses.join(' · ');
  }

  function choose(option: CatalogItem) {
    const from = swapping;
    if (!from) return;
    swapping = null;
    onSwap(from, option);
    // O botão que abriu o modal agora é do exercício novo: o foco volta para a mesma linha.
    requestAnimationFrame(() => document.getElementById(`swap-${option.slug}`)?.focus());
  }

  function closeSwap() {
    const from = swapping;
    swapping = null;
    if (from) requestAnimationFrame(() => document.getElementById(`swap-${from}`)?.focus());
  }

  function start() {
    void workout.startRoutine(
      {
        id: 'generated',
        name: title,
        description: null,
        weekdays: [],
        position: 0,
        updatedAt: '',
        exercises: rows.map(
          ({ item, exercise }, position): WorkoutRoutineExercise => ({
            id: item.slug,
            exerciseId: exercise.id,
            position,
            targetSets: item.sets,
            targetRepsMin: item.repsMin,
            targetRepsMax: item.repsMax,
            restSeconds: item.rest,
            supersetGroup: null,
            pinnedNote: null,
            exercise
          })
        )
      },
      null
    );
  }

  async function save(event: SubmitEvent) {
    event.preventDefault();
    if (!routineName.trim() || saving) return;
    saving = true;
    try {
      await workout.saveRoutine({
        name: routineName,
        description: null,
        weekdays: [],
        exercises: rows.map(({ item, exercise }) => ({
          exercise,
          targetSets: item.sets,
          targetRepsMin: item.repsMin,
          targetRepsMax: item.repsMax,
          restSeconds: item.rest,
          supersetGroup: null,
          pinnedNote: null
        }))
      });
    } finally {
      saving = false;
    }
  }
</script>

{#snippet safety()}
  <div class="ios-group overflow-hidden">
    <button
      type="button"
      onclick={() => (safetyToggled = !safetyOpen)}
      aria-expanded={safetyOpen}
      aria-controls="generated-safety"
      class="w-full flex items-center justify-between gap-3 px-4 min-h-[56px] text-left"
    >
      <span class="text-[15.5px] font-semibold tracking-[-0.015em]">Antes de começar</span>
      <span
        class="shrink-0 transition-transform duration-200"
        class:rotate-180={safetyOpen}
        style:color="var(--ink-secondary)"
      >
        <Icon name="caret-down-bold" size={13} />
      </span>
    </button>
    {#if safetyOpen}
      <ul id="generated-safety" class="px-4 pb-4 space-y-2 text-[13.5px] leading-snug">
        {#each SAFETY as line (line)}
          <li style:color="var(--ink-secondary)">{line}</li>
        {/each}
      </ul>
    {/if}
  </div>
{/snippet}

<section aria-label="Seu treino" class="space-y-4 {plan.items.length > 0 ? 'pb-40' : 'pb-10'}">
  <header class="flex items-center justify-between gap-2 pt-1">
    <button
      type="button"
      onclick={onBack}
      class="pressable inline-flex items-center gap-1.5 min-h-[44px] pr-2 text-[15px] font-semibold"
      style:color="var(--ink-secondary)"
    >
      <Icon name="arrow-left-bold" size={15} />
      <span>Escolhas</span>
    </button>
    {#if plan.items.length > 0}
      <button
        type="button"
        onclick={onAnother}
        class="pressable inline-flex items-center gap-1.5 min-h-[44px] px-3.5 rounded-full text-[13.5px] font-semibold"
        style:background="var(--accent-soft)"
        style:color="var(--accent)"
      >
        <Icon name="arrows-clockwise-duotone" size={16} />
        <span>Gerar outro</span>
      </button>
    {/if}
  </header>

  {#if plan.items.length === 0}
    <div class="ios-group p-4 space-y-3">
      <h1 id="generated-title" tabindex="-1" class="text-[19px] font-bold tracking-[-0.02em] outline-none">
        Nenhum exercício encontrado
      </h1>
      {#each plan.notices as notice (notice.kind)}
        <p class="text-[14px] leading-snug" style:color="var(--ink-secondary)">{textFor(notice)}</p>
      {/each}
      {#if missing?.include}
        <button
          type="button"
          onclick={() => missing.include && onInclude(missing.include)}
          class="pressable w-full min-h-[50px] rounded-[14px] text-[15px] font-semibold"
          style:background="var(--accent-fill)"
          style:color="var(--on-accent)"
        >
          Incluir {EQUIPMENT_TEXT[missing.include].toLowerCase()}
        </button>
      {/if}
      <button
        type="button"
        onclick={onBack}
        class="pressable w-full min-h-[46px] rounded-[14px] text-[14.5px] font-semibold"
        style:color="var(--accent)"
      >
        Mudar escolhas
      </button>
    </div>
  {:else}
    <div class="ios-group p-4 space-y-3">
      <div class="flex items-center justify-between gap-3">
        <div class="min-w-0">
          <h1
            id="generated-title"
            tabindex="-1"
            class="text-[21px] font-bold tracking-[-0.025em] leading-tight outline-none"
          >
            {title}
          </h1>
          <p class="tnum text-[13.5px] mt-1" style:color="var(--ink-secondary)">
            {count} · cerca de {minutes}&nbsp;minutos
          </p>
        </div>
        <div class="shrink-0" aria-hidden="true"><MuscleMapSvg primaryMuscles={trained} compact /></div>
      </div>
      <p class="text-[13.5px] leading-snug">{planPurpose(chosenOrder, plan.fullBody, choices.goal)}</p>
      {#each plan.notices as notice, i (i)}
        <div class="text-[13px] leading-snug space-y-1.5" style:color="var(--ink-secondary)">
          <p>{textFor(notice)}</p>
          {#if notice.kind === 'missing' && notice.include}
            <button
              type="button"
              onclick={() => notice.include && onInclude(notice.include)}
              class="pressable min-h-[44px] px-3.5 rounded-full text-[13px] font-semibold"
              style:background="var(--accent-soft)"
              style:color="var(--accent)"
            >
              Incluir {EQUIPMENT_TEXT[notice.include].toLowerCase()}
            </button>
          {/if}
        </div>
      {/each}
    </div>
    <p class="sr-only" role="status">Treino pronto: {count}, cerca de {minutes} minutos</p>

    {#if firstTime}{@render safety()}{/if}

    <div class="space-y-1.5">
      <h2 class="text-[16px] font-semibold tracking-[-0.015em] px-1">Exercícios</h2>
      <ol class="ios-group overflow-hidden divide-y">
        {#each rows as { item, exercise } (item.slug)}
          <li class="flex items-center gap-2 pr-3">
            <button
              type="button"
              onclick={() => workout.openExerciseDetail(exercise)}
              aria-label={`Ver como fazer ${exercise.namePt}`}
              class="pressable flex-1 min-w-0 flex items-center gap-3 pl-4 py-3 text-left"
            >
              <ExerciseMediaPlayer {exercise} size="thumb" />
              <span class="min-w-0">
                <span class="block text-[14.5px] font-semibold leading-snug">{exercise.namePt}</span>
                <span class="tnum block text-[12.5px] mt-0.5">{doseText(item)}</span>
                <span class="tnum block text-[12px] mt-0.5" style:color="var(--ink-secondary)">
                  Trabalha {PART_TEXT[item.part].works}
                </span>
                <span class="tnum block text-[12px]" style:color="var(--ink-secondary)">
                  {restText(item.rest)}
                </span>
              </span>
            </button>
            <button
              id={`swap-${item.slug}`}
              type="button"
              onclick={() => (swapping = item.slug)}
              aria-label={`Trocar ${exercise.namePt}`}
              class="pressable shrink-0 min-h-[44px] px-3 rounded-full text-[12.5px] font-semibold"
              style:background="var(--bg-well)"
              style:color="var(--ink-primary)"
            >
              Trocar
            </button>
          </li>
        {/each}
      </ol>
    </div>

    {#if !firstTime}{@render safety()}{/if}

    <div class="cta-bar fixed inset-x-0 bottom-0 z-20 flex justify-center px-4">
      <div class="w-full max-w-[448px] space-y-1">
        <button
          type="button"
          onclick={start}
          class="pressable w-full min-h-[52px] rounded-[14px] text-[15.5px] font-semibold flex items-center justify-center gap-2"
          style:background="var(--accent-fill)"
          style:color="var(--on-accent)"
        >
          <Icon name="play-fill" size={14} />
          <span>Começar agora</span>
        </button>
        <button
          type="button"
          onclick={() => {
            routineName = title;
            naming = true;
          }}
          class="pressable w-full min-h-[44px] text-[14.5px] font-semibold"
          style:color="var(--accent)"
        >
          Salvar como ficha
        </button>
      </div>
    </div>
  {/if}
</section>

<GlassModalSheet
  open={swapping !== null}
  title="Trocar exercício"
  subtitle={swapping ? exerciseFor(swapping)?.namePt : undefined}
  onClose={closeSwap}
>
  {#if swapOptions.length === 0}
    <p class="text-[14px] leading-snug" style:color="var(--ink-secondary)">
      Não há outra opção com o que você marcou. Volte em Escolhas e inclua mais um equipamento.
    </p>
  {:else}
    <div class="rounded-[18px] overflow-hidden divide-y" style:background="var(--bg-surface)">
      {#each swapOptions as option (option.slug)}
        {@const exercise = exerciseFor(option.slug)}
        {#if exercise}
          <button
            type="button"
            onclick={() => choose(option)}
            class="pressable w-full flex items-center gap-3 px-3.5 py-3 min-h-[72px] text-left"
          >
            <ExerciseMediaPlayer {exercise} size="thumb" />
            <span class="min-w-0">
              <span class="block text-[14.5px] font-semibold leading-snug">{option.namePt}</span>
              <span class="block text-[12.5px] mt-0.5" style:color="var(--ink-secondary)">
                {difference(option)}
              </span>
            </span>
          </button>
        {/if}
      {/each}
    </div>
  {/if}
</GlassModalSheet>

<GlassModalSheet open={naming} title="Salvar como ficha" onClose={() => (naming = false)}>
  <form onsubmit={save} class="space-y-3.5">
    <div class="space-y-1">
      <label for="generated-name" class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
        Nome da ficha
      </label>
      <input
        id="generated-name"
        type="text"
        required
        maxlength="100"
        bind:value={routineName}
        class="w-full min-h-[46px] px-3.5 rounded-[13px] text-[15.5px] font-medium border"
        style:background="var(--bg-well)"
      />
    </div>
    <button
      type="submit"
      disabled={saving}
      class="pressable w-full min-h-[50px] rounded-[14px] text-[15px] font-semibold"
      style:background="var(--accent-fill)"
      style:color="var(--on-accent)"
    >
      {saving ? 'Salvando…' : 'Salvar ficha'}
    </button>
  </form>
</GlassModalSheet>

{#if workout.detailExercise}
  <ExerciseDetailModal />
{/if}

<style>
  .cta-bar {
    padding-top: 28px;
    padding-bottom: max(8px, var(--sab));
    background: linear-gradient(to top, var(--bg-canvas) 72%, transparent);
    pointer-events: none;
  }

  .cta-bar > div {
    pointer-events: auto;
  }
</style>
