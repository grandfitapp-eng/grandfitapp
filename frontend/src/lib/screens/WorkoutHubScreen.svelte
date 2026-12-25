<script lang="ts">
  import { onMount } from 'svelte';
  import Icon from '../components/Icon.svelte';
  import SegmentedControl from '../components/SegmentedControl.svelte';
  import { WEEKDAY_SHORT } from '../db/workoutSeedFallback';
  import { app } from '../state/appState.svelte';
  import { workout } from '../state/workoutState.svelte';
  import { addDaysIso, fmtInt, fmtSets, todayIso } from '../utils/format';

  let view = $state<'day' | 'trends'>('day');
  let lastHandledNonce = 0;

  onMount(() => {
    void workout.init().then(() => {
      if (app.reopenWorkoutNonce > lastHandledNonce && workout.activeDraft) {
        lastHandledNonce = app.reopenWorkoutNonce;
        workout.openActiveWorkoutScreen();
      }
    });
  });

  $effect(() => {
    const nonce = app.reopenWorkoutNonce;
    if (nonce > lastHandledNonce && workout.activeDraft) {
      lastHandledNonce = nonce;
      workout.openActiveWorkoutScreen();
    }
  });

  /** Dias com treino desde segunda, contra a frequência que a pessoa escolheu. */
  const weekGoal = $derived(app.hasAccount ? (app.profile.trainingDaysPerWeek ?? 0) : 0);
  const trainedDays = $derived.by(() => {
    const monday = addDaysIso(todayIso(), -((new Date().getDay() + 6) % 7));
    return new Set(workout.sessions.filter((s) => s.logDate >= monday).map((s) => s.logDate)).size;
  });

  const spentToday = $derived(app.selectedDate === todayIso() ? app.diary.exerciseKcal : 0);

  function formatDurationShort(sec: number): string {
    const mins = Math.max(1, Math.round(sec / 60));
    return `${mins} min`;
  }

  function formatWeekdays(days: number[]): string {
    if (!days || days.length === 0) return 'Sem dias fixos';
    return days.map((d) => WEEKDAY_SHORT[d] ?? '').filter(Boolean).join(' · ');
  }
</script>

{#if workout.subScreen === 'library'}
  {#await import('./ExerciseLibraryScreen.svelte') then mod}
    {@const Library = mod.default}
    <Library />
  {/await}
{:else if workout.subScreen === 'editor'}
  {#await import('./RoutineEditorScreen.svelte') then mod}
    {@const Editor = mod.default}
    <Editor />
  {/await}
{:else if workout.subScreen === 'history'}
  {#await import('./WorkoutHistoryScreen.svelte') then mod}
    {@const History = mod.default}
    <History />
  {/await}
{:else if workout.subScreen === 'generator'}
  {#await import('./WorkoutGeneratorScreen.svelte') then mod}
    {@const Generator = mod.default}
    <Generator />
  {/await}
{:else if workout.subScreen === 'active' && workout.activeDraft}
  {#await import('./ActiveWorkoutScreen.svelte') then mod}
    {@const Active = mod.default}
    <Active />
  {/await}
{:else}
  <!-- 10 · Aba Treino (Hub Fitness — Apple Liquid Glass · Verde Vivo & Limão) -->
  <section aria-label="Treino e fichas" class="space-y-4">
    <header class="flex items-center justify-between gap-2 pt-1">
      <h1 class="text-[28px] font-bold tracking-[-0.03em] leading-tight">Treino</h1>
      <div class="flex items-center gap-2">
        <button
          type="button"
          onclick={() => workout.openLibrary({ kind: 'browse' })}
          class="pressable inline-flex items-center gap-1.5 min-h-[44px] px-3.5 rounded-full text-[13.5px] font-semibold border"
          style:background="var(--bg-surface)"
          style:color="var(--ink-primary)"
        >
          <Icon name="list-bullets-duotone" size={17} />
          <span>Exercícios</span>
        </button>
        <button
          type="button"
          onclick={() => (app.showWorkoutPrefsSheet = true)}
          aria-label="Equipamentos e treino"
          class="pressable flex items-center justify-center w-[44px] h-[44px] rounded-full border"
          style:background="var(--bg-surface)"
          style:color="var(--ink-primary)"
        >
          <Icon name="sliders-horizontal-duotone" size={19} />
        </button>
      </div>
    </header>

    {#if weekGoal > 0}
      <p class="tnum text-[13.5px] font-medium !mt-0.5" style:color="var(--ink-secondary)">
        {trainedDays} de {weekGoal} {weekGoal === 1 ? 'dia' : 'dias'} de treino nesta semana
      </p>
    {/if}

    <SegmentedControl
      options={[
        { value: 'day', label: 'Hoje' },
        { value: 'trends', label: 'Evolução' }
      ] as const}
      value={view}
      onChange={(v) => (view = v)}
      ariaLabel="O que ver no Treino"
    />

    {#if view === 'trends'}
      {#await import('./StrengthProgressView.svelte') then mod}
        {@const Trends = mod.default}
        <Trends />
      {/await}
    {:else}
      <!-- Hero Card: Treino em andamento OR Treino de hoje (1 único CTA primário preenchido) -->
      {#if workout.activeDraft}
        <article class="ios-group p-4 space-y-3" style:border-color="var(--accent)">
          <div class="flex items-center justify-between gap-2">
            <div class="flex items-center gap-2 min-w-0">
              <span
                class="flex items-center justify-center w-9 h-9 rounded-[12px] shrink-0"
                style:background="var(--accent-soft)"
                style:color="var(--accent)"
              >
                <Icon name="lightning-duotone" size={19} />
              </span>
              <div class="min-w-0">
                <span class="block text-[12px] font-semibold" style:color="var(--accent)">
                  Treino em andamento
                </span>
                <h2 class="text-[17px] font-bold wrap-break-word">{workout.activeDraft.title}</h2>
              </div>
            </div>
            <span class="tnum text-[14px] font-bold shrink-0" style:color="var(--accent)">
              {Math.floor(workout.elapsedSec / 60)}:{String(workout.elapsedSec % 60).padStart(2, '0')}
            </span>
          </div>

          <button
            type="button"
            onclick={() => workout.openActiveWorkoutScreen()}
            class="pressable w-full min-h-[50px] rounded-[14px] text-[15.5px] font-semibold flex items-center justify-center gap-2"
            style:background="var(--accent-fill)"
            style:color="var(--on-accent)"
          >
            <Icon name="play-fill" size={14} />
            <span>Retomar treino</span>
          </button>
        </article>
      {:else if workout.todayRoutine}
        {@const today = workout.todayRoutine}
        <article class="ios-group p-4 space-y-3.5">
          <div class="flex items-start justify-between gap-3">
            <div class="min-w-0">
              <span class="block text-[12.5px] font-semibold" style:color="var(--accent)">
                Treino de hoje
              </span>
              <h2 class="text-[19px] font-bold tracking-[-0.02em] leading-snug mt-0.5 wrap-break-word">
                {today.name}
              </h2>
              <p class="tnum text-[13px] mt-0.5" style:color="var(--ink-secondary)">
                {today.exercises.length} {today.exercises.length === 1 ? 'exercício' : 'exercícios'} · {formatWeekdays(today.weekdays)}
              </p>
            </div>
            <button
              type="button"
              onclick={() => workout.openRoutineEditor(today)}
              aria-label={`Editar ${today.name}`}
              class="pressable min-h-[38px] px-3 rounded-full text-[12.5px] font-semibold shrink-0"
              style:background="var(--bg-well)"
              style:color="var(--ink-secondary)"
            >
              Editar
            </button>
          </div>

          <div class="flex items-center gap-2.5">
            <button
              type="button"
              onclick={() => workout.startRoutine(today)}
              class="pressable flex-1 min-h-[50px] rounded-[14px] text-[15.5px] font-semibold flex items-center justify-center gap-2"
              style:background="var(--accent-fill)"
              style:color="var(--on-accent)"
            >
              <Icon name="play-fill" size={14} />
              <span>Iniciar treino</span>
            </button>
            <button
              type="button"
              onclick={() => workout.startFreeWorkout()}
              class="pressable min-h-[50px] px-4 rounded-[14px] text-[14px] font-semibold border shrink-0"
              style:background="var(--bg-surface)"
              style:color="var(--ink-primary)"
            >
              Livre
            </button>
          </div>
        </article>
      {:else}
        <!-- Actionable First-Time Empty State (empty-state skill) -->
        <article class="ios-group p-4 space-y-3.5">
          <div class="space-y-1">
            <h2 class="text-[18px] font-bold tracking-[-0.02em]">Comece sua rotina de treino</h2>
            <p class="text-[13.5px] leading-snug" style:color="var(--ink-secondary)">
              Importe uma ficha pronta abaixo (casa ou academia), monte a sua ou inicie um treino livre agora.
            </p>
          </div>
          <div class="flex items-center gap-2.5">
            <button
              type="button"
              onclick={() => workout.startFreeWorkout()}
              class="pressable flex-1 min-h-[50px] px-2 rounded-[14px] text-[14.5px] font-semibold flex items-center justify-center gap-1.5"
              style:background="var(--accent-fill)"
              style:color="var(--on-accent)"
            >
              <Icon name="play-fill" size={14} />
              <span>Iniciar treino livre</span>
            </button>
            <button
              type="button"
              onclick={() => workout.openRoutineEditor(null)}
              class="pressable min-h-[50px] px-3 rounded-[14px] text-[14px] font-semibold border shrink-0"
              style:background="var(--bg-surface)"
              style:color="var(--ink-primary)"
            >
              Montar ficha
            </button>
          </div>
        </article>
      {/if}

      <!-- Minhas Fichas -->
      {#if workout.routines.length > 0}
        <div class="space-y-1.5">
          <div class="flex items-center justify-between px-1">
            <h2 class="text-[16px] font-semibold tracking-[-0.015em]">Minhas fichas</h2>
            <button
              type="button"
              onclick={() => workout.openRoutineEditor(null)}
              class="pressable inline-flex items-center gap-1 min-h-[44px] pl-3 text-[13.5px] font-semibold"
              style:color="var(--accent)"
            >
              <Icon name="plus-bold" size={11} />
              <span>Nova ficha</span>
            </button>
          </div>

          <div class="ios-group overflow-hidden divide-y">
            {#each workout.routines as r (r.id)}
              <div class="flex items-center gap-3 px-4 py-3 min-h-[64px]">
                <button
                  type="button"
                  onclick={() => workout.openRoutineEditor(r)}
                  class="flex-1 min-w-0 text-left"
                >
                  <span class="block text-[15px] font-semibold wrap-break-word">{r.name}</span>
                  <span class="tnum block text-[12.5px] wrap-break-word mt-0.5" style:color="var(--ink-secondary)">
                    {r.exercises.length} exercícios · {formatWeekdays(r.weekdays)}
                  </span>
                </button>

                <button
                  type="button"
                  onclick={() => workout.startRoutine(r)}
                  aria-label={`Iniciar ${r.name}`}
                  class="pressable inline-flex items-center gap-1 min-h-[40px] px-3.5 rounded-full text-[13px] font-semibold shrink-0"
                  style:background="var(--accent-soft)"
                  style:color="var(--accent)"
                >
                  <Icon name="play-fill" size={11} />
                  <span>Iniciar</span>
                </button>
              </div>
            {/each}
          </div>
        </div>
      {/if}

      <!-- Caminhada, corrida e o que não é ficha. Soma no dia da Dieta, que só existe com conta. -->
      {#if app.hasAccount}
        <button
          type="button"
          onclick={() => app.openActivitySheet()}
          class="ios-group pressable w-full flex items-center gap-3 px-4 min-h-[64px] py-2.5 text-left"
        >
          <span
            class="flex items-center justify-center w-10 h-10 rounded-[13px] shrink-0"
            style:background="var(--signal-exercise-soft)"
            style:color="var(--signal-exercise)"
          >
            <Icon name="person-simple-run-duotone" size={20} />
          </span>
          <span class="flex-1 min-w-0">
            <span class="block text-[15px] font-semibold leading-snug">Outra atividade</span>
            <span class="tnum block text-[12.5px] mt-0.5" style:color="var(--ink-secondary)">
              {spentToday > 0 ? `${fmtInt(spentToday)} kcal gastas hoje` : 'Caminhada, corrida, bike'}
            </span>
          </span>
          <span class="shrink-0" style:color="var(--signal-exercise)"><Icon name="plus-bold" size={15} /></span>
        </button>
      {/if}

      <!-- Modelos prontos BR (W08 — 6 curated home & gym packs) -->
      <div class="space-y-1.5">
        <div class="flex items-center justify-between px-1">
          <h2 class="text-[16px] font-semibold tracking-[-0.015em]">Fichas prontas</h2>
          <span class="text-[12px]" style:color="var(--ink-secondary)">Casa e academia</span>
        </div>

        <div class="ios-group overflow-hidden divide-y">
          <div class="flex items-center gap-3 px-4 py-3 min-h-[66px]">
            <div class="flex-1 min-w-0">
              <span class="block text-[14.5px] font-semibold leading-snug">Gerar treino</span>
              <span class="block text-[12px] mt-0.5" style:color="var(--ink-secondary)">
                Escolha os músculos e o app monta para você
              </span>
            </div>
            <button
              type="button"
              onclick={() => workout.openGenerator()}
              aria-label="Gerar treino"
              class="pressable inline-flex items-center gap-1 min-h-[40px] px-3 rounded-full text-[12.5px] font-semibold shrink-0"
              style:background="var(--bg-well)"
              style:color="var(--accent)"
            >
              <Icon name="lightning-duotone" size={13} />
              <span>Gerar</span>
            </button>
          </div>
          {#each workout.templates as tpl (tpl.slug)}
            <div class="flex items-center gap-3 px-4 py-3 min-h-[66px]">
              <div class="flex-1 min-w-0">
                <span class="block text-[14.5px] font-semibold leading-snug">{tpl.name}</span>
                <span class="tnum block text-[12px] wrap-break-word mt-0.5" style:color="var(--ink-secondary)">
                  {tpl.environment} · {tpl.routineCount} {tpl.routineCount === 1 ? 'ficha' : 'fichas'} · {tpl.subtitle}
                </span>
              </div>

              <button
                type="button"
                onclick={() => workout.cloneTemplate(tpl.slug)}
                aria-label={`Adicionar modelo ${tpl.name}`}
                class="pressable inline-flex items-center gap-1 min-h-[40px] px-3 rounded-full text-[12.5px] font-semibold shrink-0"
                style:background="var(--bg-well)"
                style:color="var(--accent)"
              >
                <Icon name="plus-bold" size={11} />
                <span>Usar</span>
              </button>
            </div>
          {/each}
        </div>
      </div>

      <!-- Histórico recente (W20 + Repetir treino) -->
      {#if workout.sessions.length > 0}
        <div class="space-y-1.5">
          <div class="flex items-center justify-between gap-2 pl-1">
            <h2 class="text-[16px] font-semibold tracking-[-0.015em]">Treinos recentes</h2>
            <button
              type="button"
              onclick={() => workout.openHistory()}
              class="pressable inline-flex items-center gap-1 min-h-[44px] pl-3 text-[13.5px] font-semibold"
              style:color="var(--accent)"
            >
              <span>Ver histórico</span>
              <Icon name="caret-right-bold" size={11} />
            </button>
          </div>
          <div class="ios-group overflow-hidden divide-y">
            {#each workout.sessions.slice(0, 6) as s (s.id)}
              <div class="flex items-center gap-3 pr-4 min-h-[64px]">
                <button
                  type="button"
                  onclick={() => (workout.openedSession = s)}
                  aria-label={`Ver séries de ${s.title}, ${s.logDate.split('-').reverse().join('/')}`}
                  class="pressable flex-1 min-w-0 min-h-[64px] pl-4 py-3 text-left"
                >
                  <span class="flex items-center gap-1.5">
                    <span class="text-[14.5px] font-semibold wrap-break-word">{s.title}</span>
                    {#if s.prCount > 0}
                      <span
                        class="tnum shrink-0 inline-flex items-center gap-0.5 px-2 py-0.5 rounded-full text-[11px] font-bold"
                        style:background="var(--meal-amber-soft)"
                        style:color="var(--meal-amber)"
                      >
                        <Icon name="trophy-duotone" size={11} />
                        <span>{s.prCount} PR</span>
                      </span>
                    {/if}
                  </span>
                  <span class="tnum block text-[12px] wrap-break-word mt-0.5" style:color="var(--ink-secondary)">
                    {s.logDate.split('-').reverse().join('/')} · {formatDurationShort(s.durationSec)} · {fmtSets(s.totalSets)} · {fmtInt(s.totalVolumeKg)} kg
                  </span>
                </button>

                <button
                  type="button"
                  onclick={() => workout.repeatSession(s)}
                  aria-label={`Repetir ${s.title}`}
                  class="pressable inline-flex items-center gap-1 min-h-[40px] px-3 rounded-full text-[12.5px] font-semibold shrink-0"
                  style:background="var(--bg-well)"
                  style:color="var(--ink-primary)"
                >
                  <Icon name="arrows-clockwise-duotone" size={14} />
                  <span>Repetir</span>
                </button>
              </div>
            {/each}
          </div>
        </div>
      {/if}
    {/if}
  </section>
{/if}

{#if workout.openedSession}
  {#await import('./WorkoutSessionModal.svelte') then mod}
    {@const SessionModal = mod.default}
    <SessionModal session={workout.openedSession} />
  {/await}
{/if}

<!-- 14 · Post-Workout Summary Modal -->
{#if workout.summaryResult}
  {#await import('./WorkoutSummaryModal.svelte') then mod}
    {@const SummaryModal = mod.default}
    <SummaryModal />
  {/await}
{/if}
