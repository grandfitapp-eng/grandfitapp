<script lang="ts">
  import ExerciseMediaPlayer from '../components/ExerciseMediaPlayer.svelte';
  import Icon from '../components/Icon.svelte';
  import { computeProgressionHint, workout } from '../state/workoutState.svelte';
  import type { ActiveWorkoutExerciseDraft, WorkoutSetType } from '../types';
  import ExerciseDetailModal from './ExerciseDetailModal.svelte';
  import PlateCalculatorSheet from './PlateCalculatorSheet.svelte';

  const draft = $derived(workout.activeDraft);

  const formattedClock = $derived.by(() => {
    const s = workout.elapsedSec;
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const rem = s % 60;
    if (h > 0) return `${h}:${String(m).padStart(2, '0')}:${String(rem).padStart(2, '0')}`;
    return `${String(m).padStart(2, '0')}:${String(rem).padStart(2, '0')}`;
  });

  const formattedRest = $derived.by(() => {
    const s = workout.restRemainingSec;
    const m = Math.floor(s / 60);
    const rem = s % 60;
    return `${String(m).padStart(2, '0')}:${String(rem).padStart(2, '0')}`;
  });

  const restProgress = $derived(
    workout.restTotalSec > 0 ? Math.min(1, workout.restRemainingSec / workout.restTotalSec) : 0
  );

  const completedSetsCount = $derived(
    draft ? draft.exercises.reduce((acc, ex) => acc + ex.sets.filter((s) => s.completed).length, 0) : 0
  );

  let confirmDiscard = $state(false);
  let editingNoteIdx = $state<number | null>(null);

  function setBadgeLabel(type: WorkoutSetType, setNumber: number): string {
    switch (type) {
      case 'warmup':
        return 'A';
      case 'drop':
        return 'D';
      case 'failure':
        return 'F';
      default:
        return String(setNumber);
    }
  }

  function setBadgeColor(type: WorkoutSetType): { bg: string; fg: string } {
    switch (type) {
      case 'warmup':
        return { bg: 'var(--meal-amber-soft)', fg: 'var(--meal-amber)' };
      case 'drop':
        return { bg: 'var(--signal-water-soft)', fg: 'var(--signal-water)' };
      case 'failure':
        return { bg: 'var(--signal-fire-soft)', fg: 'var(--signal-over)' };
      default:
        return { bg: 'var(--bg-well)', fg: 'var(--ink-primary)' };
    }
  }

  function formatAnterior(ex: ActiveWorkoutExerciseDraft, setIdx: number): string {
    const snap = ex.exercise.lastSessionSets[setIdx];
    if (!snap) return '—';
    if (ex.exercise.trackingMode === 'duration') {
      return snap.durationSec ? `${snap.durationSec}s` : '—';
    }
    if (ex.exercise.trackingMode === 'distance_duration') {
      const km = snap.distanceM ? `${(snap.distanceM / 1000).toFixed(1).replace('.', ',')} km` : '';
      const sec = snap.durationSec ? `${Math.round(snap.durationSec / 60)} min` : '';
      return [km, sec].filter(Boolean).join(' · ') || '—';
    }
    if (snap.weightKg && snap.reps) return `${snap.weightKg}×${snap.reps}`;
    if (snap.reps) return `${snap.reps} reps`;
    return '—';
  }

  function openAddExercise() {
    workout.openLibrary({
      kind: 'pickForActive',
      onPick: (ex) => workout.addExerciseToActive(ex)
    });
  }

  function openPlatesFor(ex: ActiveWorkoutExerciseDraft) {
    const firstW = ex.sets.find((s) => (s.weightKg ?? 0) > 0)?.weightKg ?? 60;
    workout.plateTargetKg = firstW;
    workout.showPlateCalculator = true;
  }

  function parseOptNum(val: string): number | null {
    const normalized = val.replace(',', '.').trim();
    if (!normalized) return null;
    const n = Number(normalized);
    return Number.isFinite(n) ? n : null;
  }
</script>

{#if draft}
  <section aria-label="Execução de treino ao vivo" class="space-y-4 pb-10">
    <!-- Sticky Liquid Glass Top Bar (Minimize + Title/Clock + 1 Primary CTA Finalizar) -->
    <header
      class="glass-surface sticky top-2 z-20 flex items-center justify-between gap-2 rounded-[20px] px-3 py-2"
    >
      <button
        type="button"
        onclick={() => workout.minimizeActiveWorkout()}
        aria-label="Minimizar treino"
        class="pressable flex items-center justify-center w-11 h-11 rounded-full shrink-0"
        style:background="var(--bg-well)"
        style:color="var(--ink-primary)"
      >
        <Icon name="caret-down-bold" size={16} />
      </button>

      <div class="min-w-0 flex-1 text-center">
        <h1 class="text-[15.5px] font-bold wrap-break-word leading-tight">{draft.title}</h1>
        <p class="tnum text-[12px] font-semibold" style:color="var(--accent)">
          {formattedClock} · {completedSetsCount} {completedSetsCount === 1 ? 'série' : 'séries'}
        </p>
      </div>

      <button
        type="button"
        disabled={workout.finishing}
        onclick={() => workout.finishActiveWorkout()}
        class="pressable min-h-[44px] px-4 rounded-full text-[14px] font-semibold shrink-0"
        style:background="var(--accent-fill)"
        style:color="var(--on-accent)"
      >
        {workout.finishing ? 'Salvando...' : 'Finalizar'}
      </button>
    </header>

    <!-- Floating Liquid Glass Rest Timer Banner (W13) -->
    {#if workout.restRunning}
      <div
        role="status"
        aria-live="polite"
        class="glass-surface rounded-[18px] p-3 space-y-2 motion-reveal-y"
        style:border-color="var(--accent)"
      >
        <div class="flex items-center justify-between gap-2">
          <div class="flex items-center gap-2">
            <span style:color="var(--accent)">
              <Icon name="timer-duotone" size={19} />
            </span>
            <span class="text-[13px] font-semibold" style:color="var(--ink-secondary)">Descanso</span>
            <span class="tnum text-[18px] font-bold" style:color="var(--accent)">{formattedRest}</span>
          </div>
          <div class="flex items-center gap-1.5 tnum">
            <button
              type="button"
              onclick={() => workout.adjustRestTimer(-15)}
              class="pressable min-h-[36px] px-2.5 rounded-full text-[12.5px] font-semibold"
              style:background="var(--bg-well)"
            >
              -15s
            </button>
            <button
              type="button"
              onclick={() => workout.adjustRestTimer(15)}
              class="pressable min-h-[36px] px-2.5 rounded-full text-[12.5px] font-semibold"
              style:background="var(--bg-well)"
            >
              +15s
            </button>
            <button
              type="button"
              onclick={() => workout.skipRestTimer()}
              class="pressable min-h-[36px] px-3 rounded-full text-[12.5px] font-semibold"
              style:background="var(--accent-soft)"
              style:color="var(--accent)"
            >
              Pular
            </button>
          </div>
        </div>
        <div class="h-1.5 w-full rounded-full overflow-hidden" style:background="var(--bg-well)">
          <div
            class="motion-bar-x h-full w-full rounded-full"
            style:transform="scaleX({restProgress})"
            style:background="var(--accent)"
          ></div>
        </div>
      </div>
    {/if}

    <!-- Empty Free Workout State -->
    {#if draft.exercises.length === 0}
      <div class="ios-group p-6 text-center space-y-3">
        <p class="text-[16px] font-semibold">Treino livre pronto para começar</p>
        <p class="text-[13.5px]" style:color="var(--ink-secondary)">
          Adicione seu primeiro exercício da biblioteca animada para registrar séries e cargas.
        </p>
        <button
          type="button"
          onclick={openAddExercise}
          class="pressable inline-flex items-center gap-1.5 min-h-[46px] px-5 rounded-full text-[14px] font-semibold"
          style:background="var(--accent-soft)"
          style:color="var(--accent)"
        >
          <Icon name="plus-bold" size={13} />
          <span>Adicionar exercício</span>
        </button>
      </div>
    {:else}
      <!-- Exercise Cards -->
      <div class="space-y-3">
        {#each draft.exercises as ex, exIdx (ex.id)}
          {@const linkedNext =
            ex.supersetGroup !== null && draft.exercises[exIdx + 1]?.supersetGroup === ex.supersetGroup}
          {@const linkedPrev =
            ex.supersetGroup !== null && draft.exercises[exIdx - 1]?.supersetGroup === ex.supersetGroup}
          {@const hint = computeProgressionHint(ex)}
          {@const isDuration = ex.exercise.trackingMode === 'duration'}
          {@const isDistance = ex.exercise.trackingMode === 'distance_duration'}
          {@const isBodyweight = ex.exercise.trackingMode === 'bodyweight_reps'}

          <article
            class="ios-group p-3.5 space-y-3"
            style:border-left={linkedNext || linkedPrev ? '3.5px solid var(--accent)' : undefined}
          >
            <!-- Exercise Header (Tap thumbnail/title to open live WebP animation without leaving workout!) -->
            <div class="flex items-center gap-2">
              <button
                type="button"
                onclick={() => workout.openExerciseDetail(ex.exercise)}
                class="flex items-center gap-3 flex-1 min-w-0 text-left"
              >
                <ExerciseMediaPlayer exercise={ex.exercise} size="thumb" />
                <div class="min-w-0 flex-1">
                  <h2 class="text-[15px] font-bold leading-snug wrap-break-word">{ex.exercise.namePt}</h2>
                  <p class="tnum text-[12px] mt-0.5" style:color="var(--ink-secondary)">
                    Descanso {ex.restSeconds}s
                    {#if ex.targetRepsMin && ex.targetRepsMax}
                      · Meta {ex.targetRepsMin}–{ex.targetRepsMax} {isDuration ? 's' : 'reps'}
                    {/if}
                    {#if linkedNext || linkedPrev}
                      · <strong style:color="var(--accent)">Supersérie</strong>
                    {/if}
                  </p>
                </div>
              </button>

              <button
                type="button"
                onclick={() => workout.removeExerciseFromActive(exIdx)}
                aria-label={`Remover ${ex.exercise.namePt}`}
                class="pressable shrink-0 inline-flex items-center justify-center w-10 h-10 rounded-full"
                style:color="var(--ink-tertiary)"
              >
                <Icon name="trash-duotone" size={16} />
              </button>
            </div>

            <!-- Contextual Exercise Tool Strip: Substituir | Anilhas | Nota | Bi-set -->
            <div class="flex items-center gap-1.5 flex-wrap">
              <button
                type="button"
                onclick={() =>
                  workout.openLibrary({
                    kind: 'substituteActive',
                    targetIndex: exIdx,
                    muscleGroup: ex.exercise.muscleGroup
                  })}
                class="pressable shrink-0 inline-flex items-center gap-1 min-h-[34px] px-2.5 rounded-full text-[12px] font-semibold"
                style:background="var(--bg-well)"
                style:color="var(--ink-secondary)"
              >
                <Icon name="arrows-left-right-duotone" size={14} />
                <span>Substituir</span>
              </button>

              {#if ex.exercise.equipment === 'barbell' || !isDuration}
                <button
                  type="button"
                  onclick={() => openPlatesFor(ex)}
                  class="pressable shrink-0 inline-flex items-center gap-1 min-h-[34px] px-2.5 rounded-full text-[12px] font-semibold"
                  style:background="var(--bg-well)"
                  style:color="var(--ink-secondary)"
                >
                  <Icon name="calculator-duotone" size={14} />
                  <span>Anilhas</span>
                </button>
              {/if}

              <button
                type="button"
                onclick={() => (editingNoteIdx = editingNoteIdx === exIdx ? null : exIdx)}
                class="pressable shrink-0 inline-flex items-center gap-1 min-h-[34px] px-2.5 rounded-full text-[12px] font-semibold"
                style:background={ex.notes ? 'var(--accent-soft)' : 'var(--bg-well)'}
                style:color={ex.notes ? 'var(--accent)' : 'var(--ink-secondary)'}
              >
                <Icon name="note-pencil-duotone" size={14} />
                <span>Nota</span>
              </button>

              {#if exIdx < draft.exercises.length - 1}
                <button
                  type="button"
                  onclick={() => workout.toggleSupersetWithNext(exIdx)}
                  class="pressable shrink-0 inline-flex items-center gap-1 min-h-[34px] px-2.5 rounded-full text-[12px] font-semibold"
                  style:background={linkedNext ? 'var(--accent-soft)' : 'var(--bg-well)'}
                  style:color={linkedNext ? 'var(--accent)' : 'var(--ink-secondary)'}
                >
                  <Icon name="link-simple-duotone" size={14} />
                  <span>Bi-set</span>
                </button>
              {/if}
            </div>

            <!-- Pinned Note (W25) -->
            {#if editingNoteIdx === exIdx}
              <input
                type="text"
                maxlength="240"
                value={ex.notes}
                oninput={(e) => workout.updateActiveExerciseNote(exIdx, e.currentTarget.value)}
                onblur={() => (editingNoteIdx = null)}
                placeholder="Ex.: Banco furo 4, pegada supinada"
                class="w-full min-h-[40px] px-3 rounded-[11px] text-[13.5px] border"
                style:background="var(--bg-well)"
              />
            {:else if ex.notes}
              <p
                class="rounded-[11px] px-3 py-1.5 text-[12.5px]"
                style:background="var(--bg-well)"
                style:color="var(--ink-secondary)"
              >
                {ex.notes}
              </p>
            {/if}

            <!-- Progressive Overload Hint (W27) -->
            {#if hint}
              <div
                class="flex items-center gap-1.5 rounded-[11px] px-3 py-1.5 text-[12px] font-semibold"
                style:background="var(--accent-soft)"
                style:color="var(--accent)"
              >
                <Icon name="sparkle-duotone" size={14} />
                <span>{hint}</span>
              </div>
            {/if}

            <!-- Ergonomic Set Table (targets >= 44px, tabular-nums, decimal keypad) -->
            <div class="space-y-1.5">
              <div
                class="grid items-center gap-1.5 px-1 text-[11px] font-semibold text-center"
                style:grid-template-columns={workout.prefs.showRpe && !isDuration && !isDistance
                  ? '36px 1fr 68px 56px 48px 44px'
                  : isDuration
                    ? '36px 1fr 92px 44px'
                    : isDistance
                      ? '36px 1fr 72px 68px 44px'
                      : '36px 1fr 76px 64px 44px'}
                style:color="var(--ink-tertiary)"
              >
                <span>Série</span>
                <span>Anterior</span>
                {#if isDuration}
                  <span>Segundos</span>
                {:else if isDistance}
                  <span>Metros</span>
                  <span>Seg</span>
                {:else}
                  <span>{isBodyweight ? '+kg' : 'kg'}</span>
                  <span>Reps</span>
                  {#if workout.prefs.showRpe}
                    <span>RPE</span>
                  {/if}
                {/if}
                <span>Feito</span>
              </div>

              {#each ex.sets as st, setIdx (st.id)}
                {@const badge = setBadgeColor(st.setType)}
                <div
                  class="grid items-center gap-1.5 py-1 px-1 rounded-[12px] transition-colors"
                  style:grid-template-columns={workout.prefs.showRpe && !isDuration && !isDistance
                    ? '36px 1fr 68px 56px 48px 44px'
                    : isDuration
                      ? '36px 1fr 92px 44px'
                      : isDistance
                        ? '36px 1fr 72px 68px 44px'
                        : '36px 1fr 76px 64px 44px'}
                  style:background={st.completed ? 'var(--signal-success-soft)' : 'transparent'}
                >
                  <!-- Set number / Type cycler (Normal / Aquecimento A / Drop D / Falha F) -->
                  <button
                    type="button"
                    onclick={() => workout.cycleSetType(exIdx, setIdx)}
                    aria-label={`Tipo da série ${st.setNumber}: ${st.setType}. Toque para alternar`}
                    class="pressable tnum w-9 h-10 rounded-[10px] text-[13px] font-bold flex items-center justify-center"
                    style:background={badge.bg}
                    style:color={badge.fg}
                  >
                    {setBadgeLabel(st.setType, st.setNumber)}
                  </button>

                  <!-- Anterior (W12) -->
                  <span class="tnum text-[12px] text-center wrap-break-word" style:color="var(--ink-secondary)">
                    {formatAnterior(ex, setIdx)}
                  </span>

                  {#if isDuration}
                    <input
                      type="number"
                      inputmode="numeric"
                      min="0"
                      max="3600"
                      aria-label={`Duração em segundos da série ${st.setNumber}`}
                      value={st.durationSec ?? ''}
                      oninput={(e) =>
                        workout.updateActiveSet(exIdx, setIdx, {
                          durationSec: parseOptNum(e.currentTarget.value)
                        })}
                      class="tnum w-full h-11 px-2 rounded-[11px] text-[15px] font-semibold text-center border"
                      style:background="var(--bg-surface)"
                    />
                  {:else if isDistance}
                    <input
                      type="number"
                      inputmode="decimal"
                      min="0"
                      aria-label={`Distância em metros da série ${st.setNumber}`}
                      value={st.distanceM ?? ''}
                      oninput={(e) =>
                        workout.updateActiveSet(exIdx, setIdx, {
                          distanceM: parseOptNum(e.currentTarget.value)
                        })}
                      class="tnum w-full h-11 px-1.5 rounded-[11px] text-[14.5px] font-semibold text-center border"
                      style:background="var(--bg-surface)"
                    />
                    <input
                      type="number"
                      inputmode="numeric"
                      min="0"
                      aria-label={`Tempo em segundos da série ${st.setNumber}`}
                      value={st.durationSec ?? ''}
                      oninput={(e) =>
                        workout.updateActiveSet(exIdx, setIdx, {
                          durationSec: parseOptNum(e.currentTarget.value)
                        })}
                      class="tnum w-full h-11 px-1.5 rounded-[11px] text-[14.5px] font-semibold text-center border"
                      style:background="var(--bg-surface)"
                    />
                  {:else}
                    <input
                      type="number"
                      inputmode="decimal"
                      step="0.5"
                      min="0"
                      max="1000"
                      placeholder={isBodyweight ? '0' : 'kg'}
                      aria-label={`Carga em kg da série ${st.setNumber} de ${ex.exercise.namePt}`}
                      value={st.weightKg ?? ''}
                      oninput={(e) =>
                        workout.updateActiveSet(exIdx, setIdx, {
                          weightKg: parseOptNum(e.currentTarget.value)
                        })}
                      class="tnum w-full h-11 px-1.5 rounded-[11px] text-[15px] font-semibold text-center border"
                      style:background="var(--bg-surface)"
                    />
                    <input
                      type="number"
                      inputmode="numeric"
                      min="0"
                      max="500"
                      placeholder="reps"
                      aria-label={`Repetições da série ${st.setNumber} de ${ex.exercise.namePt}`}
                      value={st.reps ?? ''}
                      oninput={(e) =>
                        workout.updateActiveSet(exIdx, setIdx, {
                          reps: parseOptNum(e.currentTarget.value)
                        })}
                      class="tnum w-full h-11 px-1.5 rounded-[11px] text-[15px] font-semibold text-center border"
                      style:background="var(--bg-surface)"
                    />
                    {#if workout.prefs.showRpe}
                      <input
                        type="number"
                        inputmode="decimal"
                        step="0.5"
                        min="5"
                        max="10"
                        placeholder="8"
                        aria-label={`RPE da série ${st.setNumber}`}
                        value={st.rpe ?? ''}
                        oninput={(e) =>
                          workout.updateActiveSet(exIdx, setIdx, {
                            rpe: parseOptNum(e.currentTarget.value)
                          })}
                        class="tnum w-full h-11 px-1 rounded-[11px] text-[13.5px] font-semibold text-center border"
                        style:background="var(--bg-surface)"
                      />
                    {/if}
                  {/if}

                  <!-- Complete Set Checkmark Button (44x44px ergonomic target!) -->
                  <button
                    type="button"
                    aria-pressed={st.completed}
                    aria-label={st.completed
                      ? `Desmarcar série ${st.setNumber}`
                      : `Concluir série ${st.setNumber} de ${ex.exercise.namePt}`}
                    onclick={() => workout.updateActiveSet(exIdx, setIdx, { completed: !st.completed })}
                    class="pressable flex items-center justify-center w-11 h-11 rounded-[12px] transition-colors"
                    style:background={st.completed ? 'var(--accent-fill)' : 'var(--bg-well)'}
                    style:color={st.completed ? 'var(--on-accent)' : 'var(--ink-secondary)'}
                  >
                    <Icon name="check-bold" size={16} />
                  </button>
                </div>
              {/each}
            </div>

            <!-- Add / Remove Set Row -->
            <div class="flex items-center justify-between gap-2 pt-1">
              <button
                type="button"
                onclick={() => workout.addSetToActive(exIdx)}
                class="pressable flex-1 min-h-[40px] rounded-[11px] text-[13px] font-semibold flex items-center justify-center gap-1"
                style:background="var(--bg-well)"
                style:color="var(--ink-primary)"
              >
                <Icon name="plus-bold" size={11} />
                <span>Adicionar série</span>
              </button>
              {#if ex.sets.length > 1}
                <button
                  type="button"
                  onclick={() => workout.removeSetFromActive(exIdx, ex.sets.length - 1)}
                  aria-label="Remover última série"
                  class="pressable min-h-[40px] px-3 rounded-[11px] text-[12.5px] font-semibold"
                  style:color="var(--ink-tertiary)"
                >
                  -1 série
                </button>
              {/if}
            </div>
          </article>
        {/each}
      </div>
    {/if}

    <!-- Bottom Secondary Actions -->
    <div class="space-y-2.5 pt-1">
      <button
        type="button"
        onclick={openAddExercise}
        class="pressable w-full min-h-[46px] rounded-[14px] text-[14.5px] font-semibold flex items-center justify-center gap-1.5 border"
        style:background="var(--bg-surface)"
        style:color="var(--accent)"
      >
        <Icon name="plus-bold" size={13} />
        <span>Adicionar exercício</span>
      </button>

      {#if confirmDiscard}
        <div class="ios-group p-3.5 flex items-center justify-between gap-2">
          <span class="text-[13.5px] font-medium">Descartar este treino?</span>
          <div class="flex items-center gap-2">
            <button
              type="button"
              onclick={() => (confirmDiscard = false)}
              class="pressable min-h-[38px] px-3 rounded-full text-[13px] font-semibold"
              style:background="var(--bg-well)"
            >
              Manter
            </button>
            <button
              type="button"
              onclick={() => {
                confirmDiscard = false;
                void workout.discardActiveWorkout();
              }}
              class="pressable min-h-[38px] px-3.5 rounded-full text-[13px] font-semibold"
              style:background="var(--signal-over)"
              style:color="var(--bg-surface)"
            >
              Descartar
            </button>
          </div>
        </div>
      {:else}
        <button
          type="button"
          onclick={() => (confirmDiscard = true)}
          class="pressable w-full min-h-[44px] rounded-[13px] text-[13.5px] font-semibold"
          style:color="var(--signal-over)"
        >
          Descartar treino
        </button>
      {/if}
    </div>
  </section>

  <!-- Live Exercise Animation Preview Pop-up (zero navigation away from workout!) -->
  <ExerciseDetailModal />

  <!-- Plate Calculator Pop-up (W23) -->
  <PlateCalculatorSheet />
{/if}
