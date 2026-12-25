<script lang="ts" generics="T extends string">
  interface Option<V extends string> {
    value: V;
    label: string;
  }

  interface Props {
    options: readonly Option<T>[];
    value: T;
    onChange: (val: T) => void;
    ariaLabel: string;
    /** Filtro de dentro da tela: fica diferente da chave principal quando os dois aparecem juntos. */
    quiet?: boolean;
  }

  let { options, value, onChange, ariaLabel, quiet = false }: Props = $props();

  const activeIndex = $derived(options.findIndex((opt) => opt.value === value));
</script>

<!-- Watermelon UI `fluid-tabs` ported natively to Svelte 5 + GPU transform (zero layout thrash) -->
<div
  role="radiogroup"
  aria-label={ariaLabel}
  class="relative grid p-1 rounded-[14px] w-full"
  class:border={quiet}
  class:quiet
  style:grid-template-columns="repeat({options.length}, minmax(0, 1fr))"
  style:background={quiet ? 'var(--bg-surface)' : 'var(--bg-well)'}
>
  {#if activeIndex >= 0 && options.length > 0}
    <div aria-hidden="true" class="pointer-events-none absolute inset-1">
      <div
        class="fluid-pill h-full rounded-[10px]"
        style:width="calc(100% / {options.length})"
        style:transform="translate3d(calc({activeIndex} * 100%), 0, 0)"
      ></div>
    </div>
  {/if}

  {#each options as opt (opt.value)}
    {@const active = opt.value === value}
    <button
      type="button"
      role="radio"
      aria-checked={active}
      onclick={() => onChange(opt.value)}
      class="pressable relative z-10 min-h-[38px] py-1.5 px-2.5 rounded-[10px] text-[13.5px] font-semibold transition-colors duration-200"
      style:color={active ? (quiet ? 'var(--accent)' : 'var(--ink-primary)') : 'var(--ink-secondary)'}
    >
      {opt.label}
    </button>
  {/each}
</div>

<style>
  .fluid-pill {
    background: var(--bg-surface);
    box-shadow:
      0 1px 3px rgba(15, 23, 42, 0.12),
      inset 0 1px 0 oklch(1 0 0 / 0.35);
    transition: transform 280ms var(--ease-apple);
    will-change: transform;
  }

  .quiet .fluid-pill {
    background: var(--accent-soft);
    box-shadow: none;
  }
</style>
