<script lang="ts">
  import type { MealSlot } from '../types';
  import { fmtInt } from '../utils/format';
  import Icon from './Icon.svelte';
  import MealIcon from './MealIcon.svelte';

  interface Props {
    meal: MealSlot;
    isLast?: boolean;
    onOpenModal: (mealId: string) => void;
    onQuickAdd: (mealId: string) => void;
  }

  let { meal, isLast = false, onOpenModal, onQuickAdd }: Props = $props();

  const hasEntries = $derived(meal.entries.length > 0);

  // Short summary ONLY when populated (nomes inteiros; a linha cresce se precisar)
  const summaryText = $derived.by(() => {
    if (!hasEntries) return '';
    const names = meal.entries.slice(0, 3).map((e) => e.foodName);
    const suffix = meal.entries.length > 3 ? ` e mais ${meal.entries.length - 3}` : '';
    return `${names.join(', ')}${suffix}`;
  });
</script>

<div
  class={[
    'flex items-center gap-3 px-4',
    hasEntries ? 'py-3.5' : 'py-2.5',
    !isLast && 'border-b'
  ]}
>
  <!-- Main clickable meal row -> opens 02 · Modal da Refeição -->
  <button
    type="button"
    onclick={() => onOpenModal(meal.id)}
    class="pressable flex-1 min-w-0 flex items-center gap-3 text-left min-h-[44px]"
    aria-label={hasEntries
      ? `Abrir ${meal.name}, ${fmtInt(meal.totalKcal)} calorias`
      : `Abrir ${meal.name}, sem registros`}
  >
    <!-- Approved #07 Comida Real (Flat-Craft) Meal Tile (ICONS.md & AGENTS.md) -->
    <span
      class="flex items-center justify-center w-10 h-10 rounded-[13px] shrink-0 border"
      style:background="var(--bg-well)"
      style:border-color="color-mix(in oklch, var(--line-hairline) 75%, transparent)"
    >
      <MealIcon slug={meal.slug} size={30} />
    </span>

    <span class="flex-1 min-w-0">
      <span class="block text-[15.5px] font-semibold leading-snug wrap-break-word">
        {meal.name}
      </span>
      {#if hasEntries}
        <span
          class="block text-[13px] leading-snug wrap-break-word mt-0.5"
          style:color="var(--ink-secondary)"
        >
          {summaryText}
        </span>
      {/if}
    </span>

    {#if hasEntries}
      <span class="text-right shrink-0 pr-1">
        <span
          class="tnum block text-[15.5px] font-semibold"
          style:color={meal.totalKcal > 0 ? 'var(--ink-primary)' : 'var(--ink-secondary)'}
        >
          {fmtInt(meal.totalKcal)}
        </span>
        <span class="block text-[11px]" style:color="var(--ink-tertiary)">kcal</span>
      </span>
    {/if}
  </button>

  <!-- Quick-add circular button (+) -> directly opens 03 · Buscar for this meal -->
  <button
    type="button"
    onclick={() => onQuickAdd(meal.id)}
    aria-label="Adicionar alimento em {meal.name}"
    class="pressable flex items-center justify-center w-11 h-11 min-w-[44px] min-h-[44px] rounded-full shrink-0"
    style:background="var(--accent-soft)"
    style:color="var(--accent)"
  >
    <Icon name="plus-bold" size={16} />
  </button>
</div>
