<script lang="ts">
  import ExerciseMediaPlayer from '../components/ExerciseMediaPlayer.svelte';
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import MuscleMapSvg from '../components/MuscleMapSvg.svelte';
  import { EQUIPMENT_LABELS, MUSCLE_LABELS } from '../db/workoutSeedFallback';
  import { workout } from '../state/workoutState.svelte';
  import type { WorkoutExercise } from '../types';
  import { fmtDec } from '../utils/format';

  interface Props {
    actionLabel?: string | null;
    onAction?: (ex: WorkoutExercise) => void;
  }

  let { actionLabel = null, onAction }: Props = $props();

  const ex = $derived(workout.detailExercise);
  const detail = $derived(workout.detailPayload);

  let noteDraft = $state('');
  let editingForId = $state<string | null>(null);
  const editingNote = $derived(ex !== null && editingForId === ex.id);

  function toggleNoteEditor() {
    if (!ex) return;
    if (editingNote) {
      editingForId = null;
    } else {
      noteDraft = ex.pinnedNote ?? '';
      editingForId = ex.id;
    }
  }

  async function saveNote() {
    if (!ex) return;
    await workout.savePinnedNote(ex.id, noteDraft);
    editingForId = null;
  }
</script>

<GlassModalSheet
  open={ex !== null}
  title={ex?.namePt ?? 'Exercício'}
  subtitle={ex
    ? `${MUSCLE_LABELS[ex.muscleGroup] ?? ex.muscleGroup} · ${EQUIPMENT_LABELS[ex.equipment] ?? ex.equipment}`
    : undefined}
  onClose={() => workout.closeExerciseDetail()}
>
  {#if ex}
    <div class="space-y-4">
      <!-- Animated WebP Demonstration -->
      <ExerciseMediaPlayer exercise={ex} size="hero" interactive={true} />

      <!-- Quick meta actions: Favorite + Pinned Note -->
      <div class="flex items-center gap-2">
        <button
          type="button"
          onclick={() => workout.toggleFavorite(ex)}
          class="pressable flex-1 inline-flex items-center justify-center gap-1.5 min-h-[44px] rounded-[13px] text-[13.5px] font-semibold"
          style:background={ex.isFavorite ? 'var(--meal-amber-soft)' : 'var(--bg-well)'}
          style:color={ex.isFavorite ? 'var(--meal-amber)' : 'var(--ink-secondary)'}
        >
          <Icon name={ex.isFavorite ? 'star-fill' : 'star'} size={17} />
          <span>{ex.isFavorite ? 'Favorito' : 'Favoritar'}</span>
        </button>

        <button
          type="button"
          onclick={toggleNoteEditor}
          class="pressable flex-1 inline-flex items-center justify-center gap-1.5 min-h-[44px] rounded-[13px] text-[13.5px] font-semibold"
          style:background={ex.pinnedNote ? 'var(--accent-soft)' : 'var(--bg-well)'}
          style:color={ex.pinnedNote ? 'var(--accent)' : 'var(--ink-secondary)'}
        >
          <Icon name="note-pencil" size={17} />
          <span>{ex.pinnedNote ? 'Editar nota' : 'Nota técnica'}</span>
        </button>
      </div>

      {#if editingNote}
        <div class="rounded-[16px] p-3 space-y-2.5" style:background="var(--bg-well)">
          <label for="pinned-note-input" class="block text-[12.5px] font-semibold" style:color="var(--ink-secondary)">
            Nota fixada (altura do banco, pegada, polia)
          </label>
          <input
            id="pinned-note-input"
            type="text"
            maxlength="240"
            bind:value={noteDraft}
            placeholder="Ex.: Banco no furo 4 · polia altura 10"
            class="w-full min-h-[44px] px-3 rounded-[12px] text-[15px] border"
            style:background="var(--bg-surface)"
          />
          <div class="flex justify-end gap-2">
            <button
              type="button"
              onclick={() => (editingForId = null)}
              class="pressable min-h-[38px] px-3.5 rounded-full text-[13px] font-semibold"
              style:color="var(--ink-secondary)"
            >
              Cancelar
            </button>
            <button
              type="button"
              onclick={saveNote}
              class="pressable min-h-[38px] px-4 rounded-full text-[13px] font-semibold"
              style:background="var(--accent-fill)"
              style:color="var(--on-accent)"
            >
              Salvar nota
            </button>
          </div>
        </div>
      {:else if ex.pinnedNote}
        <div
          class="flex items-start gap-2 rounded-[14px] px-3.5 py-2.5 text-[13px]"
          style:background="var(--accent-soft)"
          style:color="var(--accent)"
        >
          <Icon name="note-pencil" size={16} />
          <span>{ex.pinnedNote}</span>
        </div>
      {/if}

      <!-- Muscle Map SVG (verde das demonstrações) -->
      <div class="rounded-[18px] p-3.5 flex items-center justify-between gap-4" style:background="var(--bg-surface)">
        <div class="space-y-1.5 min-w-0">
          <h3 class="text-[14.5px] font-semibold">Músculos recrutados</h3>
          <div class="flex items-center gap-2 text-[12.5px]">
            <span class="w-2.5 h-2.5 rounded-full shrink-0" style:background="var(--muscle-primary)"></span>
            <span style:color="var(--ink-secondary)">
              Principal: <strong style:color="var(--ink-primary)">{MUSCLE_LABELS[ex.muscleGroup] ?? ex.muscleGroup}</strong>
            </span>
          </div>
          {#if ex.secondaryMuscles.length > 0}
            <div class="flex items-center gap-2 text-[12.5px]">
              <span class="w-2.5 h-2.5 rounded-full shrink-0" style:background="var(--muscle-support)"></span>
              <span style:color="var(--ink-secondary)">
                Apoio: {ex.secondaryMuscles.map((m) => MUSCLE_LABELS[m] ?? m).join(', ')}
              </span>
            </div>
          {/if}
        </div>
        <MuscleMapSvg
          muscleGroup={ex.muscleGroup}
          primaryMuscles={ex.primaryMuscles}
          secondaryMuscles={ex.secondaryMuscles}
          compact={true}
        />
      </div>

      <!-- Step-by-step PT-BR Execution Guide -->
      {#if ex.instructionsPt.length > 0}
        <div class="space-y-2">
          <h3 class="text-[14.5px] font-semibold">Como executar</h3>
          <ol class="space-y-2">
            {#each ex.instructionsPt as step, idx (idx)}
              <li class="flex items-start gap-2.5 text-[13.5px] leading-snug" style:color="var(--ink-secondary)">
                <span
                  class="tnum flex items-center justify-center w-5 h-5 rounded-full text-[11px] font-bold shrink-0 mt-0.5"
                  style:background="var(--accent-soft)"
                  style:color="var(--accent)"
                >
                  {idx + 1}
                </span>
                <span>{step}</span>
              </li>
            {/each}
          </ol>
        </div>
      {/if}

      <!-- Common Mistakes -->
      {#if ex.commonMistakesPt.length > 0}
        <div class="rounded-[16px] p-3.5 space-y-1.5" style:background="var(--bg-well)">
          <h3 class="text-[13.5px] font-semibold">Erros comuns a evitar</h3>
          <ul class="space-y-1">
            {#each ex.commonMistakesPt as err, i (i)}
              <li class="text-[13px] leading-snug" style:color="var(--ink-secondary)">
                • {err}
              </li>
            {/each}
          </ul>
        </div>
      {/if}

      <!-- Personal PRs & Recent History -->
      {#if (detail?.history.length ?? 0) > 0}
        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <h3 class="text-[14.5px] font-semibold">Seu histórico recente</h3>
            {#if ex.best1rmKg}
              <span class="tnum text-[12px] font-semibold" style:color="var(--accent)">
                Melhor 1RM: {fmtDec(ex.best1rmKg, 1)} kg
              </span>
            {/if}
          </div>
          <div class="rounded-[16px] overflow-hidden divide-y" style:background="var(--bg-surface)">
            {#each detail?.history.slice(0, 4) ?? [] as h (h.date + h.sessionTitle)}
              <div class="flex items-center justify-between px-3.5 py-2.5 text-[13px]">
                <div class="min-w-0">
                  <span class="block font-medium wrap-break-word">{h.sessionTitle}</span>
                  <span class="tnum text-[11.5px]" style:color="var(--ink-secondary)">{h.date}</span>
                </div>
                <div class="text-right tnum shrink-0">
                  <span class="block font-semibold">
                    {h.maxWeightKg ? `${fmtDec(h.maxWeightKg, 1)} kg` : `${h.bestReps ?? 0} reps`}
                  </span>
                  {#if h.est1rmKg}
                    <span class="text-[11px]" style:color="var(--ink-secondary)">
                      1RM {fmtDec(h.est1rmKg, 1)} kg
                    </span>
                  {/if}
                </div>
              </div>
            {/each}
          </div>
        </div>
      {/if}

      <!-- Substitutes (W15) -->
      {#if (detail?.substitutes.length ?? 0) > 0}
        <div class="space-y-2">
          <h3 class="text-[14px] font-semibold">Substitutos equivalentes</h3>
          <div class="flex flex-wrap gap-1.5">
            {#each detail?.substitutes.slice(0, 4) ?? [] as sub (sub.id)}
              <button
                type="button"
                onclick={() => workout.openExerciseDetail(sub)}
                class="pressable min-h-[36px] px-3 rounded-full text-[12.5px] font-medium border"
                style:background="var(--bg-surface)"
                style:color="var(--ink-primary)"
              >
                {sub.namePt}
              </button>
            {/each}
          </div>
        </div>
      {/if}

      <!-- Crédito exigido pela licença dos músculos das demonstrações -->
      <p class="text-[11.5px] leading-snug" style:color="var(--ink-tertiary)">
        Músculos desenhados a partir do BodyParts3D, © The Database Center for Life Science, licença CC BY 4.0.
      </p>

      <!-- Single Primary CTA when picking/substituting -->
      {#if actionLabel && onAction}
        <div class="pt-1">
          <button
            type="button"
            onclick={() => {
              const selected = ex;
              workout.closeExerciseDetail();
              onAction(selected);
            }}
            class="pressable w-full min-h-[50px] rounded-[14px] text-[15.5px] font-semibold flex items-center justify-center gap-2"
            style:background="var(--accent-fill)"
            style:color="var(--on-accent)"
          >
            <Icon name="plus-bold" size={14} />
            <span>{actionLabel}</span>
          </button>
        </div>
      {/if}
    </div>
  {/if}
</GlassModalSheet>
