<script lang="ts">
  import type { IconName } from '../icons/paths';
  import { app } from '../state/appState.svelte';
  import Icon from './Icon.svelte';

  interface Props {
    icon: IconName;
    title: string;
    text: string;
  }

  let { icon, title, text }: Props = $props();

  /** Quem já entrou neste aparelho volta para a conta em um toque. */
  const returning = app.usedAccountHere();
</script>

<!-- Convite das abas que só funcionam com conta. -->
<div class="ios-group px-5 py-8 text-center">
  <span
    class="inline-flex items-center justify-center w-16 h-16 rounded-[20px]"
    style:background="var(--accent-soft)"
    style:color="var(--accent)"
  >
    <Icon name={icon} size={32} />
  </span>
  <h2 class="mt-4 text-[19px] font-bold tracking-[-0.02em] leading-snug text-balance">{returning ? 'Entre na sua conta para continuar' : title}</h2>
  <p class="mt-1.5 text-[14.5px] leading-relaxed text-pretty" style:color="var(--ink-secondary)">{text}</p>
  {#if app.pendingSyncCount > 0}
    <p class="mt-1.5 text-[14.5px] leading-relaxed text-pretty">
      O que você já registrou neste aparelho vai para a sua conta quando você entrar.
    </p>
  {/if}
  <button
    type="button"
    onclick={() => app.openAuthSheet(returning ? 'login' : 'register')}
    class="pressable mt-5 w-full min-h-[50px] rounded-[14px] text-[15.5px] font-semibold"
    style:background="var(--accent)"
    style:color="var(--on-accent)"
  >
    {returning ? 'Entrar' : 'Criar conta'}
  </button>
  <button
    type="button"
    onclick={() => app.openAuthSheet(returning ? 'register' : 'login')}
    class="pressable mt-1.5 w-full min-h-[44px] text-[14.5px] font-semibold"
    style:color="var(--accent)"
  >
    {returning ? 'Criar outra conta' : 'Já tenho conta'}
  </button>
</div>
