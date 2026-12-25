<script lang="ts">
  import type { MealSlot } from '../types';
  import Icon from './Icon.svelte';
  import MealIcon from './MealIcon.svelte';

  interface Props {
    meals: MealSlot[];
    selectedId: string;
    onSelect: (mealId: string) => void;
    tone?: 'light' | 'dark-hud';
  }

  let { meals, selectedId, onSelect, tone = 'light' }: Props = $props();
  let open = $state(false);

  const selected = $derived(meals.find((m) => m.id === selectedId) ?? meals[0]);

  function choose(id: string) {
    onSelect(id);
    open = false;
  }
</script>

<div class="relative inline-block min-w-0">
  <button
    type="button"
    onclick={() => (open = !open)}
    aria-haspopup="listbox"
    aria-expanded={open}
    aria-label="Refeição destino: {selected?.name ?? 'Almoço'}"
    class="pressable inline-flex items-center gap-1.5 min-h-[44px] py-1.5 px-3.5 rounded-[22px] text-[13.5px] font-semibold"
    style:background={tone === 'dark-hud' ? 'rgba(20, 24, 34, 0.72)' : 'var(--accent-soft)'}
    style:color={tone === 'dark-hud' ? '#F5F7FA' : 'var(--accent)'}
    style:border={tone === 'dark-hud' ? '1px solid rgba(255,255,255,0.18)' : '1px solid transparent'}
  >
    <span class="shrink-0"><MealIcon slug={selected?.slug ?? 'lunch'} size={20} /></span>
    <span class="text-left leading-tight wrap-break-word">{selected?.name ?? 'Almoço'}</span>
    <span
      class="inline-flex shrink-0 transition-transform duration-200"
      style:transform={open ? 'rotate(180deg)' : 'rotate(0deg)'}
    >
      <Icon name="caret-down-bold" size={12} />
    </span>
  </button>

  {#if open}
    <button
      type="button"
      aria-label="Fechar seletor de refeição"
      onclick={() => (open = false)}
      class="fixed inset-0 z-40 border-0 p-0 bg-transparent cursor-default"
    ></button>
    <!-- Watermelon `quick-option-picker` anchored Liquid Glass menu -->
    <div
      role="listbox"
      aria-label="Selecionar refeição"
      class="glass-strong popover-enter absolute right-0 mt-2 z-50 min-w-[208px] rounded-[18px] p-1.5"
    >
      {#each meals as meal, idx (meal.id)}
        {@const active = meal.id === selected?.id}
        <button
          type="button"
          role="option"
          aria-selected={active}
          onclick={() => choose(meal.id)}
          class="motion-item-in pressable flex items-center justify-between gap-2.5 w-full min-h-[44px] py-1.5 px-3 rounded-[12px] text-[14px] font-medium text-left transition-colors"
          style:--stagger-i={idx}
          style:background={active ? 'var(--accent-soft)' : 'transparent'}
          style:color={active ? 'var(--accent)' : 'var(--ink-primary)'}
        >
          <span class="flex items-center gap-2.5 min-w-0">
            <MealIcon slug={meal.slug} size={22} />
            <span class="wrap-break-word">{meal.name}</span>
          </span>
          {#if active}
            <span class="save-pop inline-flex">
              <Icon name="check-bold" size={14} />
            </span>
          {/if}
        </button>
      {/each}
    </div>
  {/if}
</div>
