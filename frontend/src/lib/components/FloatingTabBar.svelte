<script lang="ts">
  import type { IconName } from '../icons/paths';
  import type { TabId } from '../types';
  import Icon from './Icon.svelte';

  interface Props {
    activeTab: TabId;
    hasAccount: boolean;
    onSelect: (tab: TabId) => void;
  }

  let { activeTab, hasAccount, onSelect }: Props = $props();

  // Cada área é completa (aprovado pelo usuário em 2026-12-25): Dieta só tem comida, Treino só tem exercício,
  // e Corpo guarda o resultado dos dois.
  // Sem conta, só as abas que funcionam: nenhuma leva a uma tela bloqueada.
  // Zero fixed Search tab or floating scanner/FAB in Tab Bar.
  const all: Array<{
    id: TabId;
    label: string;
    icon: IconName;
    activeIcon: IconName;
  }> = [
    {
      id: 'diet',
      label: 'Dieta',
      icon: 'fork-knife-duotone',
      activeIcon: 'fork-knife-fill'
    },
    {
      id: 'workout',
      label: 'Treino',
      icon: 'barbell-duotone',
      activeIcon: 'barbell-fill'
    },
    {
      id: 'body',
      label: 'Corpo',
      icon: 'person-arms-spread-duotone',
      activeIcon: 'person-arms-spread-fill'
    },
    {
      id: 'community',
      label: 'Comunidade',
      icon: 'users-three-duotone',
      activeIcon: 'users-three-fill'
    },
    {
      id: 'profile',
      label: 'Perfil',
      icon: 'user-duotone',
      activeIcon: 'user-fill'
    }
  ];

  const tabs = $derived(hasAccount ? all : all.filter((t) => t.id === 'workout' || t.id === 'profile'));
  const activeIndex = $derived(Math.max(0, tabs.findIndex((t) => t.id === activeTab)));
</script>

<nav
  aria-label="Navegação principal"
  class="fixed inset-x-0 bottom-0 z-30 flex justify-center pointer-events-none px-2"
  style:padding-bottom="max(12px, var(--sab))"
>
  <div
    class="glass-surface pointer-events-auto relative grid items-center w-full h-[58px] rounded-full px-1.5"
    style:grid-template-columns="repeat({tabs.length}, minmax(0, 1fr))"
    style:max-width="{hasAccount ? 400 : 220}px"
  >
    <!-- Watermelon UI `fluid-tabs` sliding active capsule (GPU transform only) -->
    <div aria-hidden="true" class="pointer-events-none absolute inset-1.5">
      <div
        class="tab-fluid-pill h-full rounded-full"
        style:width="{100 / tabs.length}%"
        style:transform="translate3d(calc({activeIndex} * 100%), 0, 0)"
      ></div>
    </div>

    {#each tabs as tab (tab.id)}
      {@const active = activeTab === tab.id}
      <button
        type="button"
        aria-current={active ? 'page' : undefined}
        onclick={() => onSelect(tab.id)}
        class="pressable relative z-10 flex flex-col items-center justify-center gap-0.5 h-[46px] min-w-[44px] rounded-full transition-colors duration-200"
        style:color={active ? 'var(--accent)' : 'var(--ink-secondary)'}
      >
        <span class="tab-icon-wrap inline-flex" class:is-active={active}>
          <Icon name={active ? tab.activeIcon : tab.icon} size={21} />
        </span>
        <span class="text-[clamp(9px,2.8vw,11px)] font-semibold leading-none tracking-[-0.01em]">{tab.label}</span>
      </button>
    {/each}
  </div>
</nav>

<style>
  .tab-fluid-pill {
    background: var(--accent-soft);
    transition: transform 300ms var(--ease-apple);
    will-change: transform;
  }

  .tab-icon-wrap {
    transition: transform 240ms var(--ease-spring);
  }

  .tab-icon-wrap.is-active {
    transform: scale(1.06);
  }
</style>
