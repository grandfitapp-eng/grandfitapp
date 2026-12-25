<script lang="ts" generics="T extends string | number">
  import Icon from './Icon.svelte';

  interface Option<V extends string | number> {
    value: V;
    title: string;
    detail?: string;
    disabled?: boolean;
  }

  interface Props {
    name: string;
    /** Id do título da pergunta. */
    labelledby: string;
    options: readonly Option<T>[];
    value: T | '' | null;
    onChange: (value: T) => void;
    /** Opções curtas lado a lado, como os dias da semana. */
    compact?: boolean;
  }

  let { name, labelledby, options, value, onChange, compact = false }: Props = $props();
</script>

<div role="radiogroup" aria-labelledby={labelledby} class={compact ? 'grid grid-cols-4 gap-2' : 'space-y-2'}>
  {#each options as opt (opt.value)}
    {@const active = opt.value === value}
    <label
      class={[
        'choice pressable relative flex items-center gap-3 rounded-[16px] border',
        compact ? 'justify-center min-h-[52px] px-1 text-center' : 'min-h-[64px] px-4 py-3',
        opt.disabled && 'opacity-50'
      ]}
      style:background={active ? 'var(--accent-soft)' : 'var(--bg-surface)'}
      style:border-color={active ? 'var(--accent)' : undefined}
    >
      <input
        type="radio"
        class="sr-only"
        {name}
        checked={active}
        disabled={opt.disabled}
        onchange={() => onChange(opt.value)}
      />
      <span class={compact ? '' : 'flex-1 min-w-0'}>
        <span
          class={['tnum block font-semibold leading-snug', compact ? 'text-[15px]' : 'text-[15.5px]']}
          style:color={active ? 'var(--accent)' : 'var(--ink-primary)'}
        >
          {opt.title}
        </span>
        {#if opt.detail}
          <span class="block text-[13px] leading-snug mt-0.5" style:color="var(--ink-secondary)">{opt.detail}</span>
        {/if}
      </span>
      {#if active && !compact}
        <span class="shrink-0" style:color="var(--accent)"><Icon name="check-bold" size={16} /></span>
      {/if}
    </label>
  {/each}
</div>

<style>
  .choice:has(:focus-visible) {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
  }
</style>
