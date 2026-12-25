<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import { workout } from '../state/workoutState.svelte';
  import type { WorkoutSessionRecord, WorkoutSetRecord } from '../types';
  import { fmtInt, parseLocalDate } from '../utils/format';

  interface Props {
    session: WorkoutSessionRecord;
  }

  let { session }: Props = $props();

  const SET_TYPE_LABELS: Record<string, string> = {
    warmup: 'Aquecimento',
    drop: 'Drop',
    failure: 'Falha'
  };

  const dateLabel = $derived(
    parseLocalDate(session.logDate).toLocaleDateString('pt-BR', {
      weekday: 'long',
      day: 'numeric',
      month: 'long',
      year: 'numeric'
    })
  );

  const kpis = $derived([
    { label: 'Duração', value: `${Math.max(1, Math.round(session.durationSec / 60))} min` },
    { label: 'Volume', value: `${fmtInt(session.totalVolumeKg)} kg` },
    { label: 'Séries válidas', value: String(session.totalSets) }
  ]);

  function formatNumber(value: number): string {
    return value.toLocaleString('pt-BR', { maximumFractionDigits: 2 });
  }

  function formatTime(sec: number): string {
    if (sec < 60) return `${sec} s`;
    const rest = sec % 60;
    return rest ? `${Math.floor(sec / 60)} min ${rest} s` : `${sec / 60} min`;
  }

  function formatSet(set: WorkoutSetRecord): string {
    const parts = [
      set.weightKg ? `${formatNumber(set.weightKg)} kg` : '',
      set.reps ? `${set.reps} reps` : '',
      set.distanceM ? `${formatNumber(set.distanceM / 1000)} km` : '',
      set.durationSec ? formatTime(set.durationSec) : ''
    ].filter(Boolean);
    return parts.join(' · ') || 'Sem registro';
  }

  function close() {
    workout.openedSession = null;
  }

  function repeat() {
    // Guarda antes de fechar: `session` vem de `openedSession`, que o fechamento limpa.
    const repeated = session;
    close();
    void workout.repeatSession(repeated);
  }
</script>

<GlassModalSheet open title={session.title} subtitle={dateLabel} onClose={close}>
  <div class="space-y-5">
    <dl class="grid grid-cols-3 gap-2.5 tnum text-center">
      {#each kpis as kpi (kpi.label)}
        <div class="rounded-[16px] p-3" style:background="var(--bg-surface)">
          <dt class="text-[11.5px]" style:color="var(--ink-secondary)">{kpi.label}</dt>
          <dd class="text-[18px] font-bold mt-0.5">{kpi.value}</dd>
        </div>
      {/each}
    </dl>

    {#each session.exercises as ex (ex.id)}
      <section class="space-y-1.5" aria-label={ex.exerciseNamePt}>
        <h3 class="text-[15px] font-semibold px-1">{ex.exerciseNamePt}</h3>
        <ol class="ios-group overflow-hidden divide-y">
          {#each ex.sets as set, idx (set.id)}
            <li class="flex items-center justify-between gap-3 px-3.5 py-2.5 text-[13.5px]">
              <span style:color="var(--ink-secondary)">
                Série {idx + 1}{SET_TYPE_LABELS[set.setType] ? ` · ${SET_TYPE_LABELS[set.setType]}` : ''}
              </span>
              <span class="tnum font-semibold inline-flex items-center gap-1.5 text-right">
                {#if set.isPr}
                  <span class="inline-flex items-center gap-1 text-[12px]" style:color="var(--meal-amber)">
                    <Icon name="trophy-duotone" size={13} />
                    <span>Recorde</span>
                  </span>
                {/if}
                {formatSet(set)}
              </span>
            </li>
          {/each}
        </ol>
        {#if ex.notes}
          <p class="text-[12.5px] px-1" style:color="var(--ink-secondary)">{ex.notes}</p>
        {/if}
      </section>
    {/each}

    {#if session.notes}
      <p class="text-[13px] px-1" style:color="var(--ink-secondary)">{session.notes}</p>
    {/if}
  </div>

  {#snippet footer()}
    <button
      type="button"
      onclick={repeat}
      class="pressable w-full min-h-[50px] rounded-[14px] text-[15.5px] font-semibold"
      style:background="var(--accent-fill)"
      style:color="var(--on-accent)"
    >
      Repetir treino
    </button>
  {/snippet}
</GlassModalSheet>
