<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import { app } from '../state/appState.svelte';
  import { createMeal, renameActiveMeal } from '../state/mealActions';

  const renaming = app.renamingMeal;
  let slotName = $state(renaming ? (app.activeMealSlot?.name ?? '') : '');

  function close() {
    app.showNewMealSlotSheet = false;
    app.renamingMeal = false;
  }

  async function submit(e: Event) {
    e.preventDefault();
    if (!slotName.trim()) return;
    if (renaming) await renameActiveMeal(slotName);
    else await createMeal(slotName);
  }
</script>

<!-- F03: Criar refeição personalizada (ex.: Pré-treino, Ceia) ou renomear a que está aberta -->
<GlassModalSheet
  open={app.showNewMealSlotSheet || app.renamingMeal}
  title={renaming ? 'Renomear refeição' : 'Nova refeição'}
  subtitle={renaming ? 'Os alimentos registrados continuam nela' : 'Adicione horários extras à sua rotina'}
  onClose={close}
>
  <form id="new-slot-form" onsubmit={submit} class="space-y-3">
    <label for="slot-name" class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
      Nome da refeição
    </label>
    <input
      id="slot-name"
      type="text"
      maxlength="40"
      required
      bind:value={slotName}
      placeholder="Ex.: Pré-treino, Ceia..."
      class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
      style:background="var(--bg-surface)"
    />
    {#if !renaming}
      <div class="flex flex-wrap gap-2 pt-1">
        {#each ['Pré-treino', 'Pós-treino', 'Ceia', 'Café da tarde'] as preset (preset)}
          <button
            type="button"
            onclick={() => (slotName = preset)}
            class="pressable min-h-[36px] px-3 rounded-full text-[13px] font-semibold"
            style:background="var(--bg-well)"
          >
            {preset}
          </button>
        {/each}
      </div>
    {/if}
  </form>

  {#snippet footer()}
    <button
      type="submit"
      form="new-slot-form"
      disabled={!slotName.trim()}
      class="pressable w-full h-[50px] rounded-[14px] text-[15.5px] font-semibold disabled:opacity-50"
      style:background="var(--accent-fill)"
      style:color="var(--on-accent)"
    >
      {renaming ? 'Salvar nome' : 'Criar refeição'}
    </button>
  {/snippet}
</GlassModalSheet>
