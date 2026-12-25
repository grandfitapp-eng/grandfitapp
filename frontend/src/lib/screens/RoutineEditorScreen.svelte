<script lang="ts">
  import ExerciseMediaPlayer from '../components/ExerciseMediaPlayer.svelte';
  import Icon from '../components/Icon.svelte';
  import { MUSCLE_LABELS, WEEKDAY_SHORT } from '../db/workoutSeedFallback';
  import { workout } from '../state/workoutState.svelte';
  import type { WorkoutExercise } from '../types';

  interface DraftRoutineItem {
    key: string;
    exercise: WorkoutExercise;
    targetSets: number;
    targetRepsMin: number | null;
    targetRepsMax: number | null;
    restSeconds: number;
    supersetGroup: number | null;
    pinnedNote: string;
  }

  const existing = $derived(workout.editingRoutine);

  let name = $state(workout.editingRoutine?.name ?? '');
  let description = $state(workout.editingRoutine?.description ?? '');
  let weekdays = $state<number[]>(workout.editingRoutine?.weekdays ? [...workout.editingRoutine.weekdays] : []);
  let items = $state<DraftRoutineItem[]>(
    workout.editingRoutine?.exercises.map((e, i) => ({
      key: `${e.id}-${i}`,
      exercise: e.exercise,
      targetSets: e.targetSets,
      targetRepsMin: e.targetRepsMin,
      targetRepsMax: e.targetRepsMax,
      restSeconds: e.restSeconds,
      supersetGroup: e.supersetGroup,
      pinnedNote: e.pinnedNote ?? ''
    })) ?? []
  );

  let saving = $state(false);
  let formError = $state('');

  function toggleWeekday(day: number) {
    if (weekdays.includes(day)) {
      weekdays = weekdays.filter((d) => d !== day);
    } else {
      weekdays = [...weekdays, day].sort((a, b) => a - b);
    }
  }

  function openAddExercise() {
    workout.openLibrary({
      kind: 'pickForRoutine',
      onPick: (ex) => {
        items = [
          ...items,
          {
            key: `${ex.id}-${Date.now()}`,
            exercise: ex,
            targetSets: 3,
            targetRepsMin: ex.trackingMode === 'duration' ? 30 : 8,
            targetRepsMax: ex.trackingMode === 'duration' ? 60 : 12,
            restSeconds: workout.prefs.defaultRestSec,
            supersetGroup: null,
            pinnedNote: ex.pinnedNote ?? ''
          }
        ];
        workout.subScreen = 'editor';
      }
    });
  }

  function moveItem(index: number, dir: -1 | 1) {
    const nextIdx = index + dir;
    if (nextIdx < 0 || nextIdx >= items.length) return;
    const copy = [...items];
    const [moved] = copy.splice(index, 1);
    copy.splice(nextIdx, 0, moved);
    items = copy;
  }

  function removeItem(index: number) {
    items = items.filter((_, i) => i !== index);
  }

  function toggleSuperset(index: number) {
    const cur = items[index];
    const next = items[index + 1];
    if (!cur || !next) return;
    const copy = [...items];
    if (cur.supersetGroup !== null && cur.supersetGroup === next.supersetGroup) {
      copy[index] = { ...cur, supersetGroup: null };
      copy[index + 1] = { ...next, supersetGroup: null };
    } else {
      const grp = cur.supersetGroup ?? index + 1;
      copy[index] = { ...cur, supersetGroup: grp };
      copy[index + 1] = { ...next, supersetGroup: grp };
    }
    items = copy;
  }

  async function handleSave(e: SubmitEvent) {
    e.preventDefault();
    formError = '';
    if (!name.trim()) {
      formError = 'Informe um nome para a ficha.';
      return;
    }
    if (items.length === 0) {
      formError = 'Adicione pelo menos um exercício antes de salvar.';
      return;
    }
    saving = true;
    try {
      await workout.saveRoutine({
        id: existing?.id,
        name: name.trim(),
        description: description.trim() || null,
        weekdays,
        exercises: items.map((it) => ({
          exercise: it.exercise,
          targetSets: Math.max(1, Math.min(20, Number(it.targetSets) || 3)),
          targetRepsMin: it.targetRepsMin,
          targetRepsMax:
            it.targetRepsMin && it.targetRepsMax
              ? Math.max(it.targetRepsMin, it.targetRepsMax)
              : it.targetRepsMax,
          restSeconds: Math.max(0, Math.min(600, Number(it.restSeconds) || 90)),
          supersetGroup: it.supersetGroup,
          pinnedNote: it.pinnedNote.trim() || null
        }))
      });
    } finally {
      saving = false;
    }
  }
</script>

<section aria-label={existing ? 'Editar ficha' : 'Nova ficha'} class="space-y-4 pb-8">
  <header class="flex items-center justify-between gap-2 pt-1">
    <button
      type="button"
      onclick={() => workout.goHub()}
      class="pressable inline-flex items-center gap-1 min-h-[44px] pr-2 text-[15px] font-semibold"
      style:color="var(--ink-secondary)"
    >
      Cancelar
    </button>
    <h1 class="text-[18px] font-bold tracking-[-0.02em] wrap-break-word">
      {existing ? 'Editar ficha' : 'Nova ficha'}
    </h1>
    {#if existing}
      <button
        type="button"
        onclick={() => workout.deleteRoutine(existing.id)}
        aria-label="Excluir ficha"
        class="pressable flex items-center justify-center w-11 h-11 rounded-full"
        style:color="var(--signal-over)"
      >
        <Icon name="trash-duotone" size={19} />
      </button>
    {:else}
      <span class="w-11" aria-hidden="true"></span>
    {/if}
  </header>

  <form onsubmit={handleSave} class="space-y-4">
    <!-- Name, Description & Weekdays Card -->
    <div class="ios-group p-4 space-y-3.5">
      <div class="space-y-1">
        <label for="routine-name" class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
          Nome da ficha
        </label>
        <input
          id="routine-name"
          type="text"
          required
          maxlength="100"
          bind:value={name}
          placeholder="Ex.: Treino A · Peito e Tríceps"
          class="w-full min-h-[46px] px-3.5 rounded-[13px] text-[15.5px] font-medium border"
          style:background="var(--bg-well)"
        />
      </div>

      <div class="space-y-1">
        <label for="routine-desc" class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
          Observação (opcional)
        </label>
        <input
          id="routine-desc"
          type="text"
          maxlength="240"
          bind:value={description}
          placeholder="Ex.: Foco em progressão de carga"
          class="w-full min-h-[44px] px-3.5 rounded-[13px] text-[14.5px] border"
          style:background="var(--bg-well)"
        />
      </div>

      <div class="space-y-1.5">
        <span class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
          Dias da semana (sugere como treino do dia)
        </span>
        <div class="grid grid-cols-7 gap-1.5" role="group" aria-label="Dias da semana">
          {#each WEEKDAY_SHORT as label, dayIdx (dayIdx)}
            {@const active = weekdays.includes(dayIdx)}
            <button
              type="button"
              onclick={() => toggleWeekday(dayIdx)}
              aria-pressed={active}
              class="pressable min-h-[40px] rounded-[11px] text-[12px] font-semibold transition-colors"
              style:background={active ? 'var(--accent-fill)' : 'var(--bg-well)'}
              style:color={active ? 'var(--on-accent)' : 'var(--ink-secondary)'}
            >
              {label}
            </button>
          {/each}
        </div>
      </div>
    </div>

    <!-- Exercises List -->
    <div class="space-y-2">
      <div class="flex items-center justify-between px-1">
        <h2 class="text-[15.5px] font-semibold">
          Exercícios ({items.length})
        </h2>
        <button
          type="button"
          onclick={openAddExercise}
          class="pressable inline-flex items-center gap-1 min-h-[38px] px-3 rounded-full text-[13px] font-semibold"
          style:background="var(--accent-soft)"
          style:color="var(--accent)"
        >
          <Icon name="plus-bold" size={12} />
          <span>Adicionar exercício</span>
        </button>
      </div>

      {#if items.length === 0}
        <div class="ios-group p-5 text-center space-y-2.5">
          <p class="text-[14.5px] font-semibold">Nenhum exercício nesta ficha ainda</p>
          <p class="text-[13px]" style:color="var(--ink-secondary)">
            Escolha movimentos da biblioteca com demonstração animada para montar sua rotina.
          </p>
          <button
            type="button"
            onclick={openAddExercise}
            class="pressable inline-flex items-center gap-1.5 min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold"
            style:background="var(--accent-soft)"
            style:color="var(--accent)"
          >
            <Icon name="plus-bold" size={13} />
            <span>Escolher exercícios</span>
          </button>
        </div>
      {:else}
        <div class="space-y-2.5">
          {#each items as item, idx (item.key)}
            {@const linkedNext =
              item.supersetGroup !== null && items[idx + 1]?.supersetGroup === item.supersetGroup}
            {@const linkedPrev =
              item.supersetGroup !== null && items[idx - 1]?.supersetGroup === item.supersetGroup}
            <div
              class="ios-group p-3.5 space-y-3 relative"
              style:border-left={linkedNext || linkedPrev ? '3px solid var(--accent)' : undefined}
            >
              <div class="flex items-center gap-3">
                <ExerciseMediaPlayer exercise={item.exercise} size="thumb" />
                <div class="min-w-0 flex-1">
                  <p class="text-[14.5px] font-semibold leading-snug wrap-break-word">
                    {item.exercise.namePt}
                  </p>
                  <p class="text-[12px]" style:color="var(--ink-secondary)">
                    {MUSCLE_LABELS[item.exercise.muscleGroup] ?? item.exercise.muscleGroup}
                    {#if linkedNext || linkedPrev}
                      · <strong style:color="var(--accent)">Supersérie</strong>
                    {/if}
                  </p>
                </div>

                <div class="flex items-center gap-0.5 shrink-0">
                  <button
                    type="button"
                    disabled={idx === 0}
                    onclick={() => moveItem(idx, -1)}
                    aria-label="Mover para cima"
                    class="pressable w-9 h-9 rounded-full flex items-center justify-center disabled:opacity-30"
                    style:color="var(--ink-secondary)"
                  >
                    <Icon name="caret-up-bold" size={14} />
                  </button>
                  <button
                    type="button"
                    disabled={idx === items.length - 1}
                    onclick={() => moveItem(idx, 1)}
                    aria-label="Mover para baixo"
                    class="pressable w-9 h-9 rounded-full flex items-center justify-center disabled:opacity-30"
                    style:color="var(--ink-secondary)"
                  >
                    <Icon name="caret-down-bold" size={14} />
                  </button>
                  <button
                    type="button"
                    onclick={() => removeItem(idx)}
                    aria-label={`Remover ${item.exercise.namePt}`}
                    class="pressable w-9 h-9 rounded-full flex items-center justify-center"
                    style:color="var(--signal-over)"
                  >
                    <Icon name="trash-duotone" size={16} />
                  </button>
                </div>
              </div>

              <!-- Sets / Reps / Rest inputs -->
              <div class="grid grid-cols-3 gap-2 tnum">
                <label class="space-y-1">
                  <span class="block text-[11px] font-medium" style:color="var(--ink-secondary)">Séries</span>
                  <input
                    type="number"
                    min="1"
                    max="20"
                    bind:value={item.targetSets}
                    class="w-full min-h-[40px] px-2.5 rounded-[11px] text-[14.5px] font-semibold text-center border"
                    style:background="var(--bg-well)"
                  />
                </label>
                <label class="space-y-1">
                  <span class="block text-[11px] font-medium" style:color="var(--ink-secondary)">
                    {item.exercise.trackingMode === 'duration' ? 'Tempo (s)' : 'Reps alvo'}
                  </span>
                  <input
                    type="number"
                    min="1"
                    max="200"
                    bind:value={item.targetRepsMin}
                    class="w-full min-h-[40px] px-2.5 rounded-[11px] text-[14.5px] font-semibold text-center border"
                    style:background="var(--bg-well)"
                  />
                </label>
                <label class="space-y-1">
                  <span class="block text-[11px] font-medium" style:color="var(--ink-secondary)">Descanso (s)</span>
                  <input
                    type="number"
                    min="0"
                    max="600"
                    step="15"
                    bind:value={item.restSeconds}
                    class="w-full min-h-[40px] px-2.5 rounded-[11px] text-[14.5px] font-semibold text-center border"
                    style:background="var(--bg-well)"
                  />
                </label>
              </div>

              <!-- Optional pinned note + Superset toggle -->
              <div class="flex items-center gap-2">
                <input
                  type="text"
                  maxlength="240"
                  bind:value={item.pinnedNote}
                  placeholder="Nota técnica (ex.: banco furo 4)"
                  class="flex-1 min-h-[38px] px-3 rounded-[10px] text-[13px] border"
                  style:background="var(--bg-well)"
                />
                {#if idx < items.length - 1}
                  <button
                    type="button"
                    onclick={() => toggleSuperset(idx)}
                    aria-pressed={linkedNext}
                    class="pressable inline-flex items-center gap-1 min-h-[38px] px-2.5 rounded-[10px] text-[12px] font-semibold shrink-0"
                    style:background={linkedNext ? 'var(--accent-soft)' : 'var(--bg-well)'}
                    style:color={linkedNext ? 'var(--accent)' : 'var(--ink-secondary)'}
                  >
                    <Icon name="link-simple-duotone" size={14} />
                    <span>Bi-set</span>
                  </button>
                {/if}
              </div>
            </div>
          {/each}
        </div>
      {/if}
    </div>

    <!-- Offline pre-cache & duplicate when editing existing routine (W30 / W10) -->
    {#if existing}
      <div class="grid grid-cols-2 gap-2.5">
        <button
          type="button"
          disabled={workout.cachingRoutineId === existing.id}
          onclick={() => workout.precacheRoutineMedia(existing)}
          class="pressable min-h-[44px] px-3 rounded-[13px] text-[13px] font-semibold inline-flex items-center justify-center gap-1.5 border"
          style:background="var(--bg-surface)"
          style:color="var(--ink-primary)"
        >
          <Icon name="download-simple-duotone" size={16} />
          <span>{workout.cachingRoutineId === existing.id ? 'Salvando...' : 'Baixar offline'}</span>
        </button>

        <button
          type="button"
          onclick={() => workout.duplicateRoutine(existing)}
          class="pressable min-h-[44px] px-3 rounded-[13px] text-[13px] font-semibold inline-flex items-center justify-center gap-1.5 border"
          style:background="var(--bg-surface)"
          style:color="var(--ink-primary)"
        >
          <Icon name="copy-duotone" size={16} />
          <span>Duplicar ficha</span>
        </button>
      </div>
    {/if}

    {#if formError}
      <p class="text-[13px] font-medium px-1" style:color="var(--signal-over)" role="alert">
        {formError}
      </p>
    {/if}

    <!-- Single Primary CTA -->
    <button
      type="submit"
      disabled={saving}
      class="pressable w-full min-h-[50px] rounded-[14px] text-[15.5px] font-semibold"
      style:background="var(--accent-fill)"
      style:color="var(--on-accent)"
    >
      {saving ? 'Salvando...' : 'Salvar ficha'}
    </button>
  </form>
</section>
