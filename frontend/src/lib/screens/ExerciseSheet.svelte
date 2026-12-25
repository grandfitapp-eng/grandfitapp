<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import MorphButton, { type MorphButtonState } from '../components/MorphButton.svelte';
  import SegmentedControl from '../components/SegmentedControl.svelte';
  import { app } from '../state/appState.svelte';
  import { addDaysIso, fmtInt, ptDateHeader, todayIso } from '../utils/format';

  let mode = $state<'met' | 'manual'>('met');
  // A lista do servidor pode chegar com a janela aberta e escreve `caminhada_rapida`; a do aparelho, `caminhada-rapida`.
  const plain = (slug: string) => slug.replaceAll('_', '-');
  let pickedSlug = $state('caminhada-rapida');
  let durationMin = $state<number>(45);
  let manualName = $state('Treino / Smartwatch');
  let manualKcal = $state<number>(300);
  const day = $derived(ptDateHeader(app.selectedDate));
  const isToday = $derived(app.selectedDate >= todayIso());
  let submitState = $state<MorphButtonState>('idle');

  $effect(() => {
    if (app.showExerciseSheet) {
      submitState = 'idle';
    }
  });

  const selectedCatalog = $derived(
    app.exerciseCatalog.find((e) => plain(e.slug).startsWith(pickedSlug)) ?? app.exerciseCatalog[0]
  );
  const estimatedKcal = $derived(
    selectedCatalog
      ? Math.max(
          1,
          Math.round(selectedCatalog.metValue * app.profile.currentWeightKg * (Math.max(1, durationMin) / 60))
        )
      : 0
  );

  async function save() {
    if (submitState !== 'idle') return;
    submitState = 'loading';
    try {
      if (mode === 'met' && selectedCatalog) {
        await app.logExercise({
          activityName: selectedCatalog.name,
          metValue: selectedCatalog.metValue,
          durationMin: Math.max(1, Number(durationMin) || 30)
        });
        submitState = 'success';
      } else if (manualName.trim() && manualKcal > 0) {
        await app.logExercise({
          activityName: manualName.trim(),
          kcalBurned: Math.round(manualKcal)
        });
        submitState = 'success';
      } else {
        submitState = 'idle';
      }
    } catch {
      submitState = 'idle';
    }
  }
</script>

<!-- F21 & F22: Exercício por MET ou lançamento manual -->
<GlassModalSheet
  open={app.showExerciseSheet}
  title="Outra atividade"
  subtitle="{fmtInt(app.diary.exerciseKcal)} kcal gastas {isToday ? 'hoje' : 'neste dia'}"
  onClose={() => (app.showExerciseSheet = false)}
>
  <div class="space-y-4">
    <div class="flex items-center justify-between gap-2">
      <button
        type="button"
        onclick={() => app.selectDate(addDaysIso(app.selectedDate, -1))}
        aria-label="Dia anterior"
        class="pressable flex items-center justify-center w-[44px] h-[44px] rounded-full shrink-0"
        style:background="var(--bg-well)"
        style:color="var(--ink-primary)"
      >
        <Icon name="arrow-left-bold" size={14} />
      </button>
      <p class="tnum text-[14.5px] font-semibold text-center" aria-live="polite">
        {day.title} <span class="font-medium" style:color="var(--ink-secondary)">· {day.subtitle}</span>
      </p>
      <button
        type="button"
        onclick={() => app.selectDate(addDaysIso(app.selectedDate, 1))}
        disabled={isToday}
        aria-label="Próximo dia"
        class="pressable flex items-center justify-center w-[44px] h-[44px] rounded-full shrink-0 disabled:opacity-40"
        style:background="var(--bg-well)"
        style:color="var(--ink-primary)"
      >
        <Icon name="caret-right-bold" size={14} />
      </button>
    </div>

    {#if app.diary.exercises.length > 0}
      <ul class="divide-y rounded-[16px] border overflow-hidden" style:background="var(--bg-surface)">
        {#each app.diary.exercises as ex, idx (ex.id)}
          <li
            class="motion-item-in flex items-center justify-between gap-2 px-3.5 py-2.5"
            style:--stagger-i={idx}
          >
            <div class="min-w-0">
              <p class="text-[14.5px] font-semibold wrap-break-word">{ex.activityName}</p>
              <p class="tnum text-[12px]" style:color="var(--ink-secondary)">
                {ex.durationMin ? `${ex.durationMin} min · ` : ''}{fmtInt(ex.kcalBurned)} kcal
              </p>
            </div>
            <button
              type="button"
              onclick={() => app.deleteExercise(ex.id)}
              aria-label="Remover {ex.activityName}"
              class="flex items-center justify-center w-10 h-10 rounded-full"
              style:color="var(--signal-over)"
            >
              <Icon name="trash" size={16} />
            </button>
          </li>
        {/each}
      </ul>
    {/if}

    <SegmentedControl
      options={[
        { value: 'met', label: 'Por atividade' },
        { value: 'manual', label: 'Calorias manuais' }
      ] as const}
      value={mode}
      onChange={(v) => (mode = v)}
      ariaLabel="Modo de registro de exercício"
    />

    {#if mode === 'met'}
      <div class="space-y-3">
        <div>
          <label for="ex-select" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
            Atividade
          </label>
          <select
            id="ex-select"
            value={selectedCatalog?.slug}
            onchange={(e) => (pickedSlug = plain(e.currentTarget.value))}
            class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
            style:background="var(--bg-surface)"
          >
            {#each app.exerciseCatalog as cat (cat.slug)}
              <option value={cat.slug}>{cat.name}</option>
            {/each}
          </select>
        </div>

        <div>
          <label for="ex-min" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
            Duração (minutos)
          </label>
          <div class="flex items-center gap-2">
            <input
              id="ex-min"
              type="number"
              inputmode="numeric"
              min="1"
              max="600"
              bind:value={durationMin}
              class="tnum flex-1 h-[48px] px-4 rounded-[14px] border text-[16px] font-semibold"
              style:background="var(--bg-surface)"
            />
            {#each [20, 30, 45, 60] as mins (mins)}
              <button
                type="button"
                onclick={() => (durationMin = mins)}
                class="pressable min-h-[44px] px-3 rounded-[12px] text-[13px] font-semibold tnum"
                style:background={durationMin === mins ? 'var(--signal-exercise-soft)' : 'var(--bg-well)'}
                style:color={durationMin === mins ? 'var(--signal-exercise)' : 'var(--ink-secondary)'}
              >
                {mins}m
              </button>
            {/each}
          </div>
        </div>

        <!-- Watermelon `run-widget` live MET telemetry card -->
        <div
          class="rounded-[14px] px-4 py-3 flex items-center justify-between gap-2"
          style:background="var(--signal-exercise-soft)"
          style:color="var(--signal-exercise)"
        >
          <span class="inline-flex items-center gap-2 text-[13.5px] font-semibold">
            <Icon name="person-simple-run" size={17} />
            <span>Gasto estimado</span>
          </span>
          {#key estimatedKcal}
            <span class="motion-pop-value tnum text-[18px] font-bold">{fmtInt(estimatedKcal)} kcal</span>
          {/key}
        </div>
      </div>
    {:else}
      <div class="space-y-3">
        <div>
          <label for="ex-man-name" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
            Nome do treino
          </label>
          <input
            id="ex-man-name"
            type="text"
            bind:value={manualName}
            class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
            style:background="var(--bg-surface)"
          />
        </div>
        <div>
          <label for="ex-man-kcal" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
            Calorias gastas (kcal)
          </label>
          <input
            id="ex-man-kcal"
            type="number"
            inputmode="numeric"
            min="1"
            max="5000"
            bind:value={manualKcal}
            class="tnum w-full h-[48px] px-4 rounded-[14px] border text-[18px] font-bold"
            style:background="var(--bg-surface)"
          />
        </div>
      </div>
    {/if}
  </div>

  {#snippet footer()}
    <MorphButton
      state={submitState}
      onclick={save}
      label="Registrar atividade"
      loadingLabel="Registrando..."
      successLabel="Registrado"
    />
  {/snippet}
</GlassModalSheet>
