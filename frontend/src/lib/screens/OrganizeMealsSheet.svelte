<script lang="ts">
  import { tick } from 'svelte';
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import MealIcon from '../components/MealIcon.svelte';
  import { app } from '../state/appState.svelte';
  import { archiveMeal, orderMeals, restoreMeal } from '../state/mealActions';
  import { moved, reorderable } from '../utils/reorder';

  const active = $derived(app.diary.meals.filter((m) => !m.isArchived));
  const archived = $derived(app.diary.meals.filter((m) => m.isArchived));
  let announcement = $state('');

  const order = (from: number, to: number) => orderMeals(moved(active.map((m) => m.id), from, to));

  async function step(from: number, by: -1 | 1, button: HTMLElement) {
    const { name } = active[from];
    await order(from, from + by);
    await tick();
    // Na ponta da lista esta seta desliga: o foco passa para a outra, na mesma refeição.
    const row = button.closest('li');
    const usable = [button, ...(row?.querySelectorAll<HTMLElement>('[data-step]') ?? [])].find(
      (b) => !(b as HTMLButtonElement).disabled
    );
    usable?.focus();
    announcement = `${name}: posição ${from + by + 1} de ${active.length}`;
  }
</script>

<!-- F03: apagar, trazer de volta e mudar a ordem das refeições -->
<GlassModalSheet
  open={app.showOrganizeMeals}
  title="Organizar refeições"
  subtitle="Vale para todos os dias do diário"
  receded={app.showNewMealSlotSheet}
  onClose={() => (app.showOrganizeMeals = false)}
>
  <p class="text-[13.5px] leading-snug mb-3" style:color="var(--ink-secondary)">
    Segure uma refeição e arraste para mudar a ordem, ou use as setas.
  </p>

  <ul
    class="divide-y rounded-[18px] overflow-hidden border"
    style:background="var(--bg-surface)"
    aria-label="Refeições do diário"
    {@attach (list: HTMLElement) => reorderable(list, order)}
  >
    {#each active as meal, idx (meal.id)}
      <li class="flex items-center gap-2 pl-3 pr-1 py-1.5">
        <MealIcon slug={meal.slug} size={26} />
        <span class="flex-1 min-w-0 text-[15px] font-semibold leading-snug wrap-break-word">{meal.name}</span>
        <span class="flex items-center shrink-0">
          <button
            type="button"
            data-step
            disabled={idx === 0}
            onclick={(e) => step(idx, -1, e.currentTarget)}
            aria-label="Subir {meal.name}"
            class="pressable flex items-center justify-center w-9 h-11 rounded-full disabled:opacity-30"
            style:color="var(--ink-secondary)"
          >
            <Icon name="caret-up-bold" size={14} />
          </button>
          <button
            type="button"
            data-step
            disabled={idx === active.length - 1}
            onclick={(e) => step(idx, 1, e.currentTarget)}
            aria-label="Descer {meal.name}"
            class="pressable flex items-center justify-center w-9 h-11 rounded-full disabled:opacity-30"
            style:color="var(--ink-secondary)"
          >
            <Icon name="caret-down-bold" size={14} />
          </button>
          <button
            type="button"
            disabled={active.length === 1}
            onclick={() => archiveMeal(meal.id)}
            aria-label="Apagar {meal.name}"
            class="pressable flex items-center justify-center w-11 h-11 rounded-full disabled:opacity-30"
            style:color="var(--signal-over)"
          >
            <Icon name="trash-duotone" size={17} />
          </button>
        </span>
      </li>
    {/each}
  </ul>
  <p class="sr-only" aria-live="polite">{announcement}</p>

  <p class="text-[12.5px] leading-snug mt-2.5 px-1" style:color="var(--ink-secondary)">
    {active.length === 1
      ? 'O diário precisa de pelo menos uma refeição.'
      : 'Ao apagar uma refeição, os alimentos já registrados continuam nos dias deles.'}
  </p>

  {#if archived.length > 0}
    <h3 class="text-[14.5px] font-semibold mt-5 mb-1.5 px-1">Apagadas</h3>
    <ul class="divide-y rounded-[18px] overflow-hidden border" style:background="var(--bg-surface)" aria-label="Refeições apagadas">
      {#each archived as meal (meal.id)}
        <li class="flex flex-wrap items-center gap-x-2 pl-3 pr-1.5 py-1.5">
          <MealIcon slug={meal.slug} size={26} />
          <span class="flex-1 min-w-[90px] text-[15px] leading-snug wrap-break-word" style:color="var(--ink-secondary)">
            {meal.name}
          </span>
          <button
            type="button"
            onclick={() => restoreMeal(meal.id)}
            aria-label="Trazer {meal.name} de volta"
            class="pressable min-h-[44px] px-2.5 rounded-full text-[13.5px] font-semibold"
            style:color="var(--accent)"
          >
            Trazer de volta
          </button>
        </li>
      {/each}
    </ul>
  {/if}

  {#snippet footer()}
    <button
      type="button"
      onclick={() => (app.showNewMealSlotSheet = true)}
      class="pressable w-full h-[50px] rounded-[14px] text-[15.5px] font-semibold flex items-center justify-center gap-2"
      style:background="var(--accent)"
      style:color="var(--on-accent)"
    >
      <Icon name="plus-bold" size={16} />
      <span>Nova refeição</span>
    </button>
  {/snippet}
</GlassModalSheet>
