<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import { workout } from '../state/workoutState.svelte';
  import { fmtInt } from '../utils/format';

  const res = $derived(workout.summaryResult);
  const mins = $derived(res ? Math.max(1, Math.round(res.session.durationSec / 60)) : 0);

  let sharing = $state(false);
  let savingRoutine = $state(false);

  async function handleShare() {
    sharing = true;
    try {
      await workout.shareSummaryToJournal();
    } finally {
      sharing = false;
    }
  }

  async function handleSaveRoutine() {
    savingRoutine = true;
    try {
      await workout.saveSummaryAsRoutine();
    } finally {
      savingRoutine = false;
    }
  }
</script>

<GlassModalSheet
  open={res !== null}
  title="Treino concluído"
  subtitle={res?.session.title}
  onClose={() => (workout.summaryResult = null)}
>
  {#if res}
    <div class="space-y-4">
      <!-- KPI Grid -->
      <div class="grid grid-cols-3 gap-2.5 tnum text-center">
        <div class="rounded-[16px] p-3" style:background="var(--bg-surface)">
          <span class="block text-[11.5px]" style:color="var(--ink-secondary)">Duração</span>
          <span class="block text-[20px] font-bold mt-0.5">{mins} min</span>
        </div>
        <div class="rounded-[16px] p-3" style:background="var(--bg-surface)">
          <span class="block text-[11.5px]" style:color="var(--ink-secondary)">Volume</span>
          <span class="block text-[20px] font-bold mt-0.5" style:color="var(--accent)">
            {fmtInt(res.session.totalVolumeKg)} kg
          </span>
        </div>
        <div class="rounded-[16px] p-3" style:background="var(--bg-surface)">
          <span class="block text-[11.5px]" style:color="var(--ink-secondary)">Séries</span>
          <span class="block text-[20px] font-bold mt-0.5">{res.session.totalSets}</span>
        </div>
      </div>

      <!-- Automatic Diary Sync Pill (W17) -->
      {#if res.kcalBurned > 0 && workout.prefs.syncToDiary}
        <div
          class="flex items-center gap-2.5 rounded-[15px] px-3.5 py-2.5 text-[13px]"
          style:background="var(--signal-exercise-soft)"
          style:color="var(--signal-exercise)"
        >
          <Icon name="check-circle-duotone" size={18} />
          <span class="tnum font-semibold">
            +{fmtInt(res.kcalBurned)} kcal registradas no card Exercício do Diário
          </span>
        </div>
      {/if}

      <!-- Detected PRs (W16) -->
      {#if res.prs.length > 0}
        <div class="rounded-[18px] p-3.5 space-y-2" style:background="var(--meal-amber-soft)">
          <div class="flex items-center gap-1.5 text-[14px] font-bold" style:color="var(--meal-amber)">
            <Icon name="trophy-duotone" size={18} />
            <span>
              {res.prs.length === 1 ? 'Novo recorde pessoal' : `${res.prs.length} novos recordes pessoais`}
            </span>
          </div>
          <ul class="space-y-1.5">
            {#each res.prs as pr, idx (pr.exerciseId + idx)}
              <li class="flex items-center justify-between gap-2 text-[13px]">
                <span class="font-semibold wrap-break-word">{pr.exerciseNamePt}</span>
                <span class="tnum font-bold shrink-0" style:color="var(--meal-amber)">{pr.valueLabel}</span>
              </li>
            {/each}
          </ul>
        </div>
      {/if}

      <!-- Optional actions: Save free workout as routine (W18) + Share to Journal (W29) -->
      <div class="space-y-2">
        {#if workout.summaryCanSaveAsRoutine}
          <button
            type="button"
            disabled={savingRoutine}
            onclick={handleSaveRoutine}
            class="pressable w-full min-h-[44px] rounded-[13px] text-[14px] font-semibold border flex items-center justify-center gap-1.5"
            style:background="var(--bg-surface)"
            style:color="var(--ink-primary)"
          >
            <Icon name="plus-bold" size={12} />
            <span>{savingRoutine ? 'Salvando...' : 'Salvar como ficha reutilizável'}</span>
          </button>
        {/if}

        <button
          type="button"
          disabled={sharing}
          onclick={handleShare}
          class="pressable w-full min-h-[44px] rounded-[13px] text-[14px] font-semibold flex items-center justify-center gap-1.5"
          style:background="var(--bg-well)"
          style:color="var(--accent)"
        >
          <Icon name="users-three-duotone" size={17} />
          <span>{sharing ? 'Publicando...' : 'Compartilhar no Meu Jornal'}</span>
        </button>

        <!-- Single Primary CTA -->
        <button
          type="button"
          onclick={() => (workout.summaryResult = null)}
          class="pressable w-full min-h-[50px] rounded-[14px] text-[15.5px] font-semibold"
          style:background="var(--accent)"
          style:color="var(--on-accent)"
        >
          Concluir
        </button>
      </div>
    </div>
  {/if}
</GlassModalSheet>
