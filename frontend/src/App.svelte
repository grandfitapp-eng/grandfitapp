<script lang="ts">
  import { onMount } from 'svelte';
  import AmbientBackdrop from './lib/components/AmbientBackdrop.svelte';
  import FloatingTabBar from './lib/components/FloatingTabBar.svelte';
  import Icon from './lib/components/Icon.svelte';
  import UndoToast from './lib/components/UndoToast.svelte';
  import DiaryScreen from './lib/screens/DiaryScreen.svelte';
  import { app } from './lib/state/appState.svelte';

  onMount(() => {
    void app.init();
  });

  const hideTabBar = $derived(app.showSearchScreen || app.workoutFullscreen || app.setupOpen);
</script>

{#if !app.showScanner}
  <AmbientBackdrop />
{/if}

<a
  href="#main-content"
  class="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:px-4 focus:py-2 focus:rounded-full focus:font-semibold"
  style:background="var(--accent)"
  style:color="var(--on-accent)"
>
  Pular para o conteúdo
</a>

<div class="app-shell">
  <main id="main-content">
    {#if app.setupOpen}
      {#await import('./lib/screens/SetupScreen.svelte') then mod}
        {@const Setup = mod.default}
        <Setup />
      {/await}
    {:else if !app.hasAccount && (app.activeTab === 'diary' || app.activeTab === 'progress')}
      {#await import('./lib/screens/LockedTab.svelte') then mod}
        {@const Locked = mod.default}
        <Locked tab={app.activeTab === 'diary' ? 'diary' : 'progress'} />
      {/await}
    {:else if app.showSearchScreen}
      {#await import('./lib/screens/SearchScreen.svelte') then mod}
        {@const Search = mod.default}
        <Search />
      {/await}
    {:else if app.activeTab === 'diary'}
      <DiaryScreen />
    {:else if app.activeTab === 'workout'}
      {#await import('./lib/screens/WorkoutHubScreen.svelte') then mod}
        {@const WorkoutHub = mod.default}
        <WorkoutHub />
      {/await}
    {:else if app.activeTab === 'progress'}
      {#await import('./lib/screens/ProgressScreen.svelte') then mod}
        {@const Progress = mod.default}
        <Progress />
      {/await}
    {:else if app.activeTab === 'community'}
      {#await import('./lib/screens/CommunityScreen.svelte') then mod}
        {@const Community = mod.default}
        <Community />
      {/await}
    {:else}
      {#await import('./lib/screens/ProfileScreen.svelte') then mod}
        {@const Profile = mod.default}
        <Profile />
      {/await}
    {/if}
  </main>
</div>

<!-- Minimized Active Workout Floating Pill (W28) -->
{#if app.minimizedWorkoutBanner && !hideTabBar}
  <div
    class="fixed inset-x-0 z-25 flex justify-center pointer-events-none px-4"
    style:bottom="calc(max(12px, var(--sab)) + 68px)"
  >
    <button
      type="button"
      onclick={() => app.resumeMinimizedWorkout()}
      class="glass-surface pressable pointer-events-auto inline-flex items-center gap-2 min-h-[42px] max-w-[340px] px-4 rounded-full text-[13px] font-semibold"
      style:border-color="var(--accent)"
      style:color="var(--ink-primary)"
    >
      <span style:color="var(--accent)" class="shrink-0">
        <Icon name="lightning-duotone" size={16} />
      </span>
      <span class="wrap-break-word">{app.minimizedWorkoutBanner.title}</span>
      <span class="tnum shrink-0 font-bold" style:color="var(--accent)">Retomar</span>
    </button>
  </div>
{/if}

<!-- Barra de 5 abas: Diário, Treino, Progresso, Comunidade e Perfil -->
{#if !hideTabBar}
  <FloatingTabBar activeTab={app.activeTab} onSelect={(tab) => app.openTab(tab)} />
{/if}

<!-- Floating Undo / Status Toast -->
<UndoToast toast={app.toast} low={app.showOrganizeMeals} onDismiss={() => app.dismissToast()} />

<!-- 02 · Modal da Refeição (Apple Liquid Glass) -->
{#if app.activeMealSlot}
  {#await import('./lib/screens/MealDetailModal.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

<!-- On-demand Lazy Sheets (keep initial JS bundle well under 65 KB gzip!) -->
{#if app.portionFoodTarget !== null || app.editingEntry !== null}
  {#await import('./lib/screens/PortionSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showWeightSheet}
  {#await import('./lib/screens/WeightSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showExerciseSheet}
  {#await import('./lib/screens/ExerciseSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showWaterSheet}
  {#await import('./lib/screens/WaterSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showGoalsSheet}
  {#await import('./lib/screens/GoalsSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showRemindersSheet}
  {#await import('./lib/screens/RemindersSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showMilestonesSheet}
  {#await import('./lib/screens/MilestonesSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showOnboardingSheet}
  {#await import('./lib/screens/OnboardingSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showAuthSheet}
  {#await import('./lib/screens/AuthSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showAccountSecuritySheet}
  {#await import('./lib/screens/AccountSecuritySheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showLgpdSheet}
  {#await import('./lib/screens/LgpdSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.reportFoodTarget !== null}
  {#await import('./lib/screens/ReportFoodSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showSimulationSheet}
  {#await import('./lib/screens/SimulationSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showOrganizeMeals}
  {#await import('./lib/screens/OrganizeMealsSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showNewMealSlotSheet || app.renamingMeal}
  {#await import('./lib/screens/NewMealSlotSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

{#if app.showWorkoutPrefsSheet}
  {#await import('./lib/screens/WorkoutPrefsSheet.svelte') then mod}
    {@const Sheet = mod.default}
    <Sheet />
  {/await}
{/if}

<!-- 07 · Cadastrar (Alimento / Receita / Combo) -->
{#if app.showCreateScreen}
  {#await import('./lib/screens/CreateFoodScreen.svelte') then mod}
    {@const Screen = mod.default}
    <Screen />
  {/await}
{/if}

<!-- 04 · Scanner de Código de Barras (lazy-loaded ONLY on demand!) -->
{#if app.showScanner}
  {#await import('./lib/screens/ScannerScreen.svelte') then mod}
    {@const Scanner = mod.default}
    <Scanner />
  {/await}
{/if}
