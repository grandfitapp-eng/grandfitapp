<script lang="ts">
  import ExerciseMediaPlayer from '../components/ExerciseMediaPlayer.svelte';
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import {
    EQUIPMENT_LABELS,
    EQUIPMENT_OPTIONS,
    MUSCLE_LABELS,
    MUSCLE_OPTIONS
  } from '../db/workoutSeedFallback';
  import SelectField from '../components/SelectField.svelte';
  import { workout } from '../state/workoutState.svelte';
  import type { WorkoutExercise } from '../types';
  import ExerciseDetailModal from './ExerciseDetailModal.svelte';

  const mode = $derived(workout.libraryMode);
  const isPicking = $derived(mode.kind !== 'browse');

  const headerTitle = $derived.by(() => {
    if (mode.kind === 'substituteActive') return 'Substituir exercício';
    if (mode.kind === 'pickForActive') return 'Adicionar ao treino';
    if (mode.kind === 'pickForRoutine') return 'Escolher exercício';
    return 'Exercícios';
  });

  const actionLabel = $derived.by(() => {
    if (mode.kind === 'substituteActive') return 'Substituir por este';
    if (mode.kind === 'pickForActive') return 'Adicionar ao treino';
    if (mode.kind === 'pickForRoutine') return 'Adicionar à ficha';
    return null;
  });

  function handleBack() {
    if (mode.kind === 'pickForActive' || mode.kind === 'substituteActive') {
      workout.openActiveWorkoutScreen();
    } else if (mode.kind === 'pickForRoutine') {
      workout.subScreen = 'editor';
    } else {
      workout.goHub();
    }
  }

  function handleSelect(ex: WorkoutExercise) {
    if (mode.kind === 'pickForRoutine') {
      mode.onPick(ex);
    } else if (mode.kind === 'pickForActive') {
      mode.onPick(ex);
    } else if (mode.kind === 'substituteActive') {
      workout.substituteActiveExercise(mode.targetIndex, ex);
    } else {
      void workout.openExerciseDetail(ex);
    }
  }

  // Create custom exercise modal state (W07)
  let customName = $state('');
  let customMuscle = $state('chest');
  let customEquipment = $state('dumbbell');
  let customTracking = $state('weight_reps');
  let customTip = $state('');

  async function submitCustomExercise(e: SubmitEvent) {
    e.preventDefault();
    if (!customName.trim()) return;
    const created = await workout.createCustomExercise({
      namePt: customName,
      muscleGroup: customMuscle,
      equipment: customEquipment,
      trackingMode: customTracking,
      instructionsPt: customTip.trim() ? [customTip.trim()] : []
    });
    customName = '';
    customTip = '';
    if (isPicking) handleSelect(created);
  }
</script>

<section aria-label="Biblioteca de exercícios" class="space-y-3.5 pb-6">
  <!-- Contextual Header -->
  <header class="flex items-center justify-between gap-2 pt-1">
    <button
      type="button"
      onclick={handleBack}
      class="pressable inline-flex items-center gap-1.5 min-h-[44px] pr-3 text-[15px] font-semibold"
      style:color="var(--accent)"
    >
      <Icon name="arrow-left-bold" size={16} />
      <span>Voltar</span>
    </button>

    <h1 class="text-[18px] font-bold tracking-[-0.02em] wrap-break-word">{headerTitle}</h1>

    <button
      type="button"
      onclick={() => (workout.showCreateExerciseModal = true)}
      class="pressable inline-flex items-center gap-1 min-h-[44px] px-3 rounded-full text-[13px] font-semibold"
      style:background="var(--accent-soft)"
      style:color="var(--accent)"
    >
      <Icon name="plus-bold" size={12} />
      <span>Criar</span>
    </button>
  </header>

  <!-- Liquid Glass Search Bar -->
  <div class="glass-surface search-command-bar flex items-center gap-2.5 h-[48px] rounded-[16px] px-3.5">
    <span style:color="var(--ink-tertiary)">
      <Icon name="magnifying-glass-duotone" size={18} />
    </span>
    <input
      type="search"
      value={workout.searchQuery}
      oninput={(e) => workout.setSearchQuery(e.currentTarget.value)}
      placeholder="Buscar supino, agachamento, prancha..."
      aria-label="Buscar exercícios"
      class="flex-1 bg-transparent text-[15.5px] focus:outline-none min-w-0"
    />
    {#if workout.searchQuery}
      <button
        type="button"
        aria-label="Limpar busca"
        onclick={() => workout.setSearchQuery('')}
        class="pressable flex items-center justify-center w-8 h-8 rounded-full"
        style:color="var(--ink-tertiary)"
      >
        <Icon name="x-bold" size={13} />
      </button>
    {/if}
  </div>

  <!-- Equipment Filter Strip (includes quick Sem equip., Halteres, Máquinas, Polia, Barra + Favoritos + Meus equip.) -->
  <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar pb-0.5" role="group" aria-label="Filtrar por equipamento">
    <button
      type="button"
      onclick={() => workout.toggleFavoritesOnly()}
      aria-pressed={workout.favoritesOnly}
      class="pressable shrink-0 inline-flex items-center gap-1 min-h-[36px] px-3 rounded-full text-[12.5px] font-semibold border"
      style:background={workout.favoritesOnly ? 'var(--meal-amber-soft)' : 'var(--bg-surface)'}
      style:color={workout.favoritesOnly ? 'var(--meal-amber)' : 'var(--ink-secondary)'}
    >
      <Icon name={workout.favoritesOnly ? 'star-fill' : 'star-duotone'} size={13} />
      <span>Favoritos</span>
    </button>

    {#if workout.prefs.availableEquipment.length > 0}
      <button
        type="button"
        onclick={() => workout.toggleUseMyEquipment()}
        aria-pressed={workout.useMyEquipment}
        class="pressable shrink-0 min-h-[36px] px-3 rounded-full text-[12.5px] font-semibold border"
        style:background={workout.useMyEquipment ? 'var(--accent-fill)' : 'var(--bg-surface)'}
        style:color={workout.useMyEquipment ? 'var(--on-accent)' : 'var(--ink-secondary)'}
      >
        Meus equip.
      </button>
    {/if}

    {#each EQUIPMENT_OPTIONS as eq (eq.id)}
      {@const active = !workout.useMyEquipment && workout.equipmentFilter === eq.id}
      <button
        type="button"
        onclick={() => workout.setEquipmentFilter(eq.id)}
        aria-pressed={active}
        class="pressable shrink-0 min-h-[36px] px-3 rounded-full text-[12.5px] font-semibold border"
        style:background={active ? 'var(--accent-fill)' : 'var(--bg-surface)'}
        style:color={active ? 'var(--on-accent)' : 'var(--ink-secondary)'}
      >
        {eq.label}
      </button>
    {/each}
  </div>

  <!-- Muscle Group Strip -->
  <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar pb-0.5" role="group" aria-label="Filtrar por grupo muscular">
    {#each MUSCLE_OPTIONS as m (m.id)}
      {@const active = workout.muscleFilter === m.id}
      <button
        type="button"
        onclick={() => workout.setMuscleFilter(m.id)}
        aria-pressed={active}
        class="pressable shrink-0 min-h-[34px] px-3 rounded-full text-[12px] font-semibold"
        style:background={active ? 'var(--accent-soft)' : 'var(--bg-well)'}
        style:color={active ? 'var(--accent)' : 'var(--ink-secondary)'}
      >
        {m.label}
      </button>
    {/each}
  </div>

  <!-- Results Counter -->
  <div class="flex items-center justify-between px-1 text-[12.5px]" style:color="var(--ink-secondary)">
    <span class="tnum">
      {workout.catalogLoading
        ? 'Buscando no catálogo...'
        : `${workout.catalogTotal} ${workout.catalogTotal === 1 ? 'exercício' : 'exercícios'}`}
    </span>
    {#if workout.searchQuery || workout.muscleFilter !== 'all' || workout.equipmentFilter !== 'all' || workout.favoritesOnly || workout.useMyEquipment}
      <button
        type="button"
        onclick={() => workout.resetCatalogFilters()}
        class="font-semibold"
        style:color="var(--accent)"
      >
        Limpar filtros
      </button>
    {/if}
  </div>

  <!-- Exercise List -->
  {#if workout.catalogResults.length === 0}
    <div class="ios-group p-6 text-center space-y-3">
      <p class="text-[15px] font-semibold">
        {workout.searchQuery
          ? `Nenhum exercício encontrado para "${workout.searchQuery}"`
          : 'Nenhum exercício encontrado com esses filtros'}
      </p>
      <p class="text-[13px]" style:color="var(--ink-secondary)">
        Limpe os filtros ativos ou cadastre um movimento personalizado para usar nas suas fichas.
      </p>
      <div class="flex items-center justify-center gap-2 pt-1">
        <button
          type="button"
          onclick={() => workout.resetCatalogFilters()}
          class="pressable min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold"
          style:background="var(--bg-well)"
          style:color="var(--ink-primary)"
        >
          Ver catálogo completo
        </button>
        <button
          type="button"
          onclick={() => (workout.showCreateExerciseModal = true)}
          class="pressable min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold"
          style:background="var(--accent-fill)"
          style:color="var(--on-accent)"
        >
          Criar exercício
        </button>
      </div>
    </div>
  {:else}
    <div class="ios-group overflow-hidden divide-y">
      {#each workout.catalogResults as ex (ex.id)}
        <div class="flex items-center gap-3 px-3.5 py-2.5 min-h-[70px]">
          <button
            type="button"
            onclick={() => workout.openExerciseDetail(ex)}
            class="flex items-center gap-3 flex-1 min-w-0 text-left"
          >
            <ExerciseMediaPlayer exercise={ex} size="thumb" />
            <div class="min-w-0 flex-1">
              <div class="flex items-center gap-1.5">
                <span class="text-[14.5px] font-semibold leading-snug wrap-break-word">{ex.namePt}</span>
                {#if ex.isFavorite}
                  <span style:color="var(--meal-amber)" class="shrink-0">
                    <Icon name="star-fill" size={12} />
                  </span>
                {/if}
              </div>
              <span class="block text-[12px] wrap-break-word mt-0.5" style:color="var(--ink-secondary)">
                {MUSCLE_LABELS[ex.muscleGroup] ?? ex.muscleGroup} · {EQUIPMENT_LABELS[ex.equipment] ?? ex.equipment}
              </span>
            </div>
          </button>

          {#if isPicking}
            <button
              type="button"
              onclick={() => handleSelect(ex)}
              aria-label={`Selecionar ${ex.namePt}`}
              class="pressable flex items-center justify-center w-11 h-11 rounded-full shrink-0"
              style:background="var(--accent-soft)"
              style:color="var(--accent)"
            >
              <Icon name={mode.kind === 'substituteActive' ? 'arrows-left-right-duotone' : 'plus-bold'} size={16} />
            </button>
          {:else}
            <button
              type="button"
              onclick={() => workout.openExerciseDetail(ex)}
              aria-label={`Ver execução de ${ex.namePt}`}
              class="pressable flex items-center justify-center w-10 h-10 rounded-full shrink-0"
              style:color="var(--ink-tertiary)"
            >
              <Icon name="caret-right-bold" size={14} />
            </button>
          {/if}
        </div>
      {/each}
    </div>
  {/if}
</section>

<!-- 11b · Exercise Detail Pop-up -->
<ExerciseDetailModal {actionLabel} onAction={isPicking ? handleSelect : undefined} />

<!-- Create Custom Exercise Pop-up (W07) -->
<GlassModalSheet
  open={workout.showCreateExerciseModal}
  title="Novo exercício"
  subtitle="Disponível em todas as suas fichas e treinos"
  onClose={() => (workout.showCreateExerciseModal = false)}
>
  <form onsubmit={submitCustomExercise} class="space-y-3.5">
    <div class="space-y-1">
      <label for="custom-ex-name" class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
        Nome do exercício
      </label>
      <input
        id="custom-ex-name"
        type="text"
        required
        maxlength="120"
        bind:value={customName}
        placeholder="Ex.: Agachamento sumo com halter"
        class="w-full min-h-[46px] px-3.5 rounded-[13px] text-[15.5px] border"
        style:background="var(--bg-surface)"
      />
    </div>

    <div class="grid grid-cols-2 gap-2.5">
      <div class="space-y-1">
        <label for="custom-ex-muscle" class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
          Grupo muscular
        </label>
        <SelectField
          id="custom-ex-muscle"
          options={MUSCLE_OPTIONS.filter((m) => m.id !== 'all').map((m) => ({ value: m.id, label: m.label }))}
          value={customMuscle}
          onChange={(v) => (customMuscle = v)}
        />
      </div>

      <div class="space-y-1">
        <label for="custom-ex-equip" class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
          Equipamento
        </label>
        <SelectField
          id="custom-ex-equip"
          options={EQUIPMENT_OPTIONS.filter((eq) => eq.id !== 'all').map((eq) => ({ value: eq.id, label: eq.label }))}
          value={customEquipment}
          onChange={(v) => (customEquipment = v)}
        />
      </div>
    </div>

    <div class="space-y-1">
      <label for="custom-ex-mode" class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
        Tipo de registro
      </label>
      <SelectField
        id="custom-ex-mode"
        options={[
          { value: 'weight_reps', label: 'Carga (kg) e repetições' },
          { value: 'bodyweight_reps', label: 'Peso corporal e repetições' },
          { value: 'duration', label: 'Tempo / isometria (segundos)' },
          { value: 'distance_duration', label: 'Distância e tempo' }
        ]}
        value={customTracking}
        onChange={(v) => (customTracking = v)}
      />
    </div>

    <div class="space-y-1">
      <label for="custom-ex-tip" class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
        Dica de execução (opcional)
      </label>
      <input
        id="custom-ex-tip"
        type="text"
        maxlength="200"
        bind:value={customTip}
        placeholder="Ex.: Descer controlado em 3 segundos"
        class="w-full min-h-[46px] px-3.5 rounded-[13px] text-[15px] border"
        style:background="var(--bg-surface)"
      />
    </div>

    <button
      type="submit"
      class="pressable w-full min-h-[50px] rounded-[14px] text-[15.5px] font-semibold"
      style:background="var(--accent-fill)"
      style:color="var(--on-accent)"
    >
      Salvar exercício
    </button>
  </form>
</GlassModalSheet>
