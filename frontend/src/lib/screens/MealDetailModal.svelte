<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import MealIcon from '../components/MealIcon.svelte';
  import { app } from '../state/appState.svelte';
  import { fmtInt, servingText } from '../utils/format';

  const meal = $derived(app.activeMealSlot);
  const subtitle = $derived(
    meal
      ? `${fmtInt(meal.totalKcal)} kcal · P ${Math.round(meal.totalProteinG)} g · C ${Math.round(meal.totalCarbsG)} g · G ${Math.round(meal.totalFatG)} g`
      : ''
  );
</script>

<!--
  02 · Modal da Refeição (LOCKED CONTRACT — AGENTS.md & grandfit.pen)
  - Apple Liquid Glass Pop-up with meal macros & organized food items
  - Portion editing via sliders-horizontal-duotone button
  - STRICTLY 1 PRIMARY CTA IN FOOTER: "+ Adicionar alimento"
  - PROHIBITED: placing an "Escanear" button inside this modal!
-->
<GlassModalSheet
  open={meal !== null}
  title={meal?.name ?? 'Refeição'}
  {subtitle}
  receded={app.editingEntry !== null || app.renamingMeal}
  onClose={() => (app.activeMealModalId = null)}
>
  {#if meal}
    {#if meal.entries.length === 0}
      <div class="py-8 text-center space-y-3">
        <div
          class="mx-auto flex items-center justify-center w-14 h-14 rounded-[18px] border"
          style:background="var(--bg-well)"
          style:border-color="color-mix(in oklch, var(--line-hairline) 75%, transparent)"
        >
          <MealIcon slug={meal.slug} size={38} />
        </div>
        <p class="text-[15px] font-semibold">Nenhum alimento registrado ainda</p>
        <p class="text-[13.5px]" style:color="var(--ink-secondary)">
          Adicione alimentos ou copie a refeição de ontem em um toque.
        </p>
        <div class="flex flex-wrap justify-center gap-2 pt-1">
          <button
            type="button"
            onclick={() => app.copyMealFromYesterday(meal.id)}
            class="pressable inline-flex items-center gap-1.5 min-h-[44px] px-3 rounded-full text-[13.5px] font-semibold"
            style:background="var(--bg-well)"
            style:color="var(--ink-primary)"
          >
            <Icon name="copy-duotone" size={16} />
            <span>Copiar de ontem</span>
          </button>
          <button
            type="button"
            onclick={() => (app.renamingMeal = true)}
            class="pressable inline-flex items-center gap-1.5 min-h-[44px] px-3 rounded-full text-[13.5px] font-semibold"
            style:background="var(--bg-well)"
            style:color="var(--ink-primary)"
          >
            <Icon name="note-pencil-duotone" size={16} />
            <span>Renomear</span>
          </button>
        </div>
      </div>
    {:else}
      <!-- Macro summary bar -->
      <div class="grid grid-cols-3 gap-2 mb-4">
        <div class="rounded-[14px] px-3 py-2 text-center" style:background="var(--bg-well)">
          <span class="block text-[11px] font-medium" style:color="var(--ink-secondary)">Proteína</span>
          <span class="tnum text-[15px] font-bold" style:color="var(--macro-protein)">
            {Math.round(meal.totalProteinG)} g
          </span>
        </div>
        <div class="rounded-[14px] px-3 py-2 text-center" style:background="var(--bg-well)">
          <span class="block text-[11px] font-medium" style:color="var(--ink-secondary)">Carbo</span>
          <span class="tnum text-[15px] font-bold" style:color="var(--macro-carb)">
            {Math.round(meal.totalCarbsG)} g
          </span>
        </div>
        <div class="rounded-[14px] px-3 py-2 text-center" style:background="var(--bg-well)">
          <span class="block text-[11px] font-medium" style:color="var(--ink-secondary)">Gordura</span>
          <span class="tnum text-[15px] font-bold" style:color="var(--macro-fat)">
            {Math.round(meal.totalFatG)} g
          </span>
        </div>
      </div>

      <!-- Organized Food Items List (Watermelon `split-to-edit` crisp action rows) -->
      <ul class="divide-y rounded-[18px] overflow-hidden border" style:background="var(--bg-surface)">
        {#each meal.entries as entry, idx (entry.id)}
          <li
            class="motion-item-in split-edit-row flex flex-wrap items-center gap-x-2.5 gap-y-1 px-3.5 py-3 transition-colors"
            style:--stagger-i={idx}
          >
            <div class="basis-full min-w-0">
              <p class="text-[15px] font-semibold leading-snug wrap-break-word">{entry.foodName}</p>
              <p class="tnum text-[12.5px] mt-0.5 wrap-break-word" style:color="var(--ink-secondary)">
                {servingText(entry.servingLabel)} · P {Math.round(entry.proteinG)} · C {Math.round(entry.carbsG)} · G {Math.round(entry.fatG)}
              </p>
            </div>

            <div class="split-edit-actions flex flex-1 items-center gap-1 rounded-full">
              <span class="tnum mr-auto text-[14.5px] font-semibold">
                {fmtInt(entry.kcal)}
                <span class="text-[11px] font-normal" style:color="var(--ink-tertiary)">kcal</span>
              </span>

              <!-- Edit Portion Button (F05) -->
              <button
                type="button"
                onclick={() => (app.editingEntry = entry)}
                aria-label="Editar porção de {entry.foodName}"
                class="pressable flex items-center justify-center w-10 h-10 min-w-[44px] min-h-[44px] rounded-full"
                style:background="var(--bg-well)"
                style:color="var(--ink-secondary)"
              >
                <Icon name="sliders-horizontal-duotone" size={17} />
              </button>

              <!-- Duplicate Item (F06) -->
              <button
                type="button"
                onclick={() => app.duplicateEntry(entry)}
                aria-label="Duplicar {entry.foodName}"
                class="pressable flex items-center justify-center w-10 h-10 min-w-[44px] min-h-[44px] rounded-full"
                style:color="var(--ink-secondary)"
              >
                <Icon name="copy-duotone" size={17} />
              </button>

              <!-- Delete Item with 5s Undo Toast (F06) -->
              <button
                type="button"
                onclick={() => app.deleteEntryWithUndo(entry)}
                aria-label="Remover {entry.foodName}"
                class="pressable flex items-center justify-center w-10 h-10 min-w-[44px] min-h-[44px] rounded-full"
                style:color="var(--signal-over)"
              >
                <Icon name="trash-duotone" size={17} />
              </button>
            </div>
          </li>
        {/each}
      </ul>

      <div class="flex justify-end gap-1 mt-3">
        <button
          type="button"
          onclick={() => (app.renamingMeal = true)}
          class="pressable inline-flex items-center gap-1.5 min-h-[36px] px-3 rounded-full text-[13px] font-semibold"
          style:color="var(--ink-secondary)"
        >
          <Icon name="note-pencil-duotone" size={15} />
          <span>Renomear</span>
        </button>
        <button
          type="button"
          onclick={() => app.copyMealFromYesterday(meal.id)}
          class="pressable inline-flex items-center gap-1.5 min-h-[36px] px-3 rounded-full text-[13px] font-semibold"
          style:color="var(--ink-secondary)"
        >
          <Icon name="copy-duotone" size={15} />
          <span>Copiar de ontem</span>
        </button>
      </div>
    {/if}
  {/if}

  {#snippet footer()}
    {#if meal}
      <!-- STRICTLY 1 PRIMARY CTA — NO "Escanear" button here! -->
      <button
        type="button"
        onclick={() => app.openSearchForMeal(meal.id)}
        class="pressable w-full h-[50px] rounded-[14px] text-[15.5px] font-semibold flex items-center justify-center gap-2"
        style:background="var(--accent-fill)"
        style:color="var(--on-accent)"
      >
        <Icon name="plus-bold" size={16} />
        <span>Adicionar alimento</span>
      </button>
    {/if}
  {/snippet}
</GlassModalSheet>

<style>
  .split-edit-row:focus-within {
    background: color-mix(in oklch, var(--accent-soft) 35%, transparent);
  }
</style>
