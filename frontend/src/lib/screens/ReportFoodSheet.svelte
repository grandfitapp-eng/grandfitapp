<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import { app } from '../state/appState.svelte';

  let reason = $state('');
  const food = $derived(app.reportFoodTarget);

  async function submit() {
    if (!food || !reason.trim()) return;
    await app.reportFood(food, reason.trim());
    reason = '';
  }
</script>

<!-- F12: Reportar tabela nutricional divergente -->
<GlassModalSheet
  open={food !== null}
  title="Reportar erro nutricional"
  subtitle={food?.name ?? ''}
  onClose={() => (app.reportFoodTarget = null)}
>
  <div class="space-y-3">
    <label for="rep-reason" class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
      O que está diferente do rótulo?
    </label>
    <textarea
      id="rep-reason"
      rows="3"
      bind:value={reason}
      placeholder="Ex.: Na embalagem atual são 12 g de proteína por 100 g."
      class="w-full p-3.5 rounded-[14px] border text-[16px]"
      style:background="var(--bg-surface)"
    ></textarea>
  </div>

  {#snippet footer()}
    <button
      type="button"
      disabled={!reason.trim()}
      onclick={submit}
      class="pressable w-full h-[50px] rounded-[14px] text-[15.5px] font-semibold disabled:opacity-50"
      style:background="var(--accent-fill)"
      style:color="var(--on-accent)"
    >
      Enviar reporte
    </button>
  {/snippet}
</GlassModalSheet>
