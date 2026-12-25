<script lang="ts">
  import AccountInvite from '../components/AccountInvite.svelte';
  import Icon from '../components/Icon.svelte';
  import type { IconName } from '../icons/paths';
  import { app } from '../state/appState.svelte';

  let { tab }: { tab: 'diary' | 'progress' } = $props();
</script>

{#snippet row(icon: IconName, title: string, detail: string, onclick: () => void)}
  <button type="button" {onclick} class="w-full flex items-center gap-3 px-4 py-3 min-h-[64px] text-left">
    <span
      class="flex items-center justify-center w-9 h-9 rounded-[12px] shrink-0"
      style:background="var(--accent-soft)"
      style:color="var(--accent)"
    >
      <Icon name={icon} size={19} />
    </span>
    <span class="flex-1 min-w-0">
      <span class="block text-[15px] font-semibold leading-snug">{title}</span>
      <span class="block text-[13px] leading-snug mt-0.5" style:color="var(--ink-secondary)">{detail}</span>
    </span>
    <span class="shrink-0" style:color="var(--ink-tertiary)"><Icon name="caret-right-bold" size={13} /></span>
  </button>
{/snippet}

<!-- Diário e Progresso guardam a história da pessoa: só com conta (T-2701). -->
<section aria-label={tab === 'diary' ? 'Diário' : 'Progresso'} class="space-y-4">
  <header class="pt-1">
    <h1 class="text-[28px] font-bold tracking-[-0.03em] leading-tight">{tab === 'diary' ? 'Diário' : 'Progresso'}</h1>
  </header>

  {#if tab === 'diary'}
    <AccountInvite
      icon="fork-knife-duotone"
      title="Crie sua conta para usar o diário"
      text="Refeições, água e calorias ficam salvas e aparecem sempre que você abrir o app."
    />
  {:else}
    <AccountInvite
      icon="chart-line-up-duotone"
      title="Crie sua conta para ver seu progresso"
      text="Peso, calorias e força viram gráficos conforme você registra."
    />
  {/if}

  <div class="space-y-1.5">
    <h2 class="text-[13.5px] font-semibold px-2" style:color="var(--ink-secondary)">Sem conta, você já pode</h2>
    <div class="ios-group overflow-hidden divide-y">
      {@render row('calculator-duotone', 'Simular IMC e calorias', 'O resultado aparece na hora', () => (app.showSimulationSheet = true))}
      {@render row('barbell-duotone', 'Treinar', 'Exercícios, fichas prontas e treino gerado', () => app.openTab('workout'))}
    </div>
  </div>
</section>
