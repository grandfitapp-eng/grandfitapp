<script lang="ts">
  import type { IconName } from '../icons/paths';
  import { app } from '../state/appState.svelte';
  import Icon from './Icon.svelte';

  /** Quem já entrou neste aparelho conhece o app: só precisa voltar para a conta. */
  const returning = app.usedAccountHere();

  const unlocks: ReadonlyArray<{ icon: IconName; name: string; detail: string }> = [
    { icon: 'calendar-blank-duotone', name: 'Diário', detail: 'Refeições, água e calorias' },
    { icon: 'chart-line-up-duotone', name: 'Progresso', detail: 'Gráficos de peso e força' },
    { icon: 'users-three-duotone', name: 'Comunidade', detail: 'Fotos, jornal e outras pessoas' }
  ];
</script>

<!-- O único convite do app para criar conta. Fica só no Perfil (unit/repeticao.test.ts). -->
<div class="ios-group px-4 pt-4 pb-1.5">
  <h2 class="text-[19px] font-bold tracking-[-0.02em] leading-snug text-balance">
    {returning ? 'Entre na sua conta' : 'Com uma conta, você ganha'}
  </h2>
  {#if !returning}
    <ul class="mt-3 space-y-3">
      {#each unlocks as item (item.name)}
        <li class="flex items-center gap-3">
          <span
            class="flex items-center justify-center w-9 h-9 rounded-[12px] shrink-0"
            style:background="var(--accent-soft)"
            style:color="var(--accent)"
          >
            <Icon name={item.icon} size={19} />
          </span>
          <span class="min-w-0">
            <span class="block text-[15px] font-semibold leading-snug">{item.name}</span>
            <span class="block text-[13px] leading-snug mt-0.5" style:color="var(--ink-secondary)">{item.detail}</span>
          </span>
        </li>
      {/each}
    </ul>
  {/if}
  {#if app.pendingSyncCount > 0}
    <p class="mt-3 text-[14.5px] leading-relaxed text-pretty">
      O que você já registrou neste aparelho vai para a sua conta quando você entrar.
    </p>
  {/if}
  <button
    type="button"
    onclick={() => app.openAuthSheet(returning ? 'login' : 'register')}
    class="pressable mt-4 w-full min-h-[50px] rounded-[14px] text-[15.5px] font-semibold"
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
