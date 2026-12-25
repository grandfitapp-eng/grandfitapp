<script lang="ts" generics="T extends string">
  import Icon from './Icon.svelte';

  interface Props {
    id?: string;
    /** Só quando não há um `<label for>` visível. */
    ariaLabel?: string;
    options: ReadonlyArray<{ value: T; label: string }>;
    value: T;
    onChange: (value: T) => void;
  }

  let { id, ariaLabel, options, value, onChange }: Props = $props();

  const shown = $derived(options.find((o) => o.value === value)?.label ?? '');
</script>

<!-- A lista do celular corta nomes compridos. Aqui o nome escolhido quebra a linha, e a lista abre por cima. -->
<div
  class="picker relative flex items-center gap-2 min-h-[46px] px-3 py-2 rounded-[13px] border"
  style:background="var(--bg-surface)"
>
  <span class="flex-1 min-w-0 text-[14.5px] leading-snug" aria-hidden="true">{shown}</span>
  <span class="shrink-0" style:color="var(--ink-secondary)" aria-hidden="true"><Icon name="caret-down-bold" size={12} /></span>
  <select
    {id}
    aria-label={ariaLabel}
    {value}
    onchange={(e) => onChange(e.currentTarget.value as T)}
    class="absolute inset-0 w-full h-full opacity-0 cursor-pointer text-[16px]"
  >
    {#each options as o (o.value)}<option value={o.value}>{o.label}</option>{/each}
  </select>
</div>

<style>
  .picker:has(:focus-visible) {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
  }
</style>
