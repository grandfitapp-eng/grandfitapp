<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import { app } from '../state/appState.svelte';

  let confirmDelete = $state(false);
</script>

<!-- F35: Privacidade e LGPD (Exportação JSON/CSV + Exclusão definitiva) -->
<GlassModalSheet
  open={app.showLgpdSheet}
  title="Privacidade e dados"
  subtitle="Seus dados pertencem a você, como garante a LGPD"
  onClose={() => {
    confirmDelete = false;
    app.showLgpdSheet = false;
  }}
>
  <div class="space-y-4">
    <div class="ios-group p-4 space-y-3">
      <h3 class="text-[15px] font-semibold">Exportar seus dados</h3>
      <p class="text-[13px]" style:color="var(--ink-secondary)">
        Baixe todo o histórico de refeições, treinos, pesos e medidas em formato aberto.
      </p>
      <div class="grid grid-cols-2 gap-2.5">
        <button
          type="button"
          onclick={() => app.exportData('json')}
          class="pressable min-h-[46px] rounded-[13px] text-[14px] font-semibold flex items-center justify-center gap-1.5"
          style:background="var(--accent-soft)"
          style:color="var(--accent)"
        >
          <Icon name="download-simple-duotone" size={17} />
          <span>Baixar JSON</span>
        </button>
        <button
          type="button"
          onclick={() => app.exportData('csv')}
          class="pressable min-h-[46px] rounded-[13px] text-[14px] font-semibold flex items-center justify-center gap-1.5"
          style:background="var(--bg-well)"
        >
          <Icon name="download-simple-duotone" size={17} />
          <span>Baixar CSV</span>
        </button>
      </div>
    </div>

    <div class="ios-group p-4 space-y-3">
      <h3 class="text-[15px] font-semibold" style:color="var(--signal-over)">
        Excluir conta e dados
      </h3>
      <p class="text-[13px]" style:color="var(--ink-secondary)">
        Remove permanentemente seu histórico neste aparelho e na nuvem. Esta ação não pode ser desfeita.
      </p>
      {#if !confirmDelete}
        <button
          type="button"
          onclick={() => (confirmDelete = true)}
          class="pressable w-full min-h-[46px] rounded-[13px] text-[14px] font-semibold"
          style:background="var(--signal-over-soft)"
          style:color="var(--signal-over)"
        >
          Quero excluir meus dados
        </button>
      {:else}
        <div class="grid grid-cols-2 gap-2">
          <button
            type="button"
            onclick={() => (confirmDelete = false)}
            class="pressable min-h-[46px] rounded-[13px] text-[14px] font-semibold"
            style:background="var(--bg-well)"
          >
            Cancelar
          </button>
          <button
            type="button"
            onclick={() => app.deleteAccountAndLocalData()}
            class="pressable min-h-[46px] rounded-[13px] text-[14px] font-semibold text-white"
            style:background="var(--signal-over)"
          >
            Confirmar exclusão
          </button>
        </div>
      {/if}
    </div>
  </div>
</GlassModalSheet>
