<script lang="ts">
  import type { Snippet } from 'svelte';
  import Icon from './Icon.svelte';

  interface Props {
    open?: boolean;
    id: string;
    collapsedLabel?: string;
    expandedLabel?: string;
    summary: Snippet;
    children: Snippet;
  }

  let {
    open = $bindable(false),
    id,
    collapsedLabel = 'Detalhes',
    expandedLabel = 'Ocultar',
    summary,
    children
  }: Props = $props();
</script>

<!--
  Watermelon UI `card-split-accordian` ported natively to Svelte 5 + CSS.
  Preserves Gestalt Common Region (*One card, one subject*) by splitting softly
  inside the parent card rather than creating an orphan card.
-->
<div class="split-accordion" class:is-open={open}>
  <button
    type="button"
    onclick={() => (open = !open)}
    aria-expanded={open}
    aria-controls={id}
    class="pressable w-full flex items-center justify-between gap-2 pt-2 min-h-[38px] text-left"
  >
    <span class="min-w-0 flex-1">
      {@render summary()}
    </span>
    <span
      class="inline-flex items-center gap-1 text-[11.5px] font-semibold shrink-0 transition-colors"
      style:color={open ? 'var(--accent)' : 'var(--ink-tertiary)'}
    >
      <span>{open ? expandedLabel : collapsedLabel}</span>
      <span class="split-chevron inline-flex" class:is-open={open}>
        <Icon name="caret-down-bold" size={11} />
      </span>
    </span>
  </button>

  <div {id} class="split-body" class:is-open={open} aria-hidden={!open}>
    <div class="split-body-inner">
      <div class="split-panel" class:is-open={open} inert={!open}>
        {@render children()}
      </div>
    </div>
  </div>
</div>

<style>
  .split-chevron {
    transition: transform 260ms var(--ease-apple);
    will-change: transform;
  }
  .split-chevron.is-open {
    transform: rotate(180deg);
  }

  .split-body {
    display: grid;
    grid-template-rows: 0fr;
    transition: grid-template-rows 260ms var(--ease-apple);
  }
  .split-body.is-open {
    grid-template-rows: 1fr;
  }

  .split-body-inner {
    overflow: hidden;
    min-height: 0;
  }

  .split-panel {
    margin-top: 8px;
    padding: 12px;
    border-radius: 14px;
    background: color-mix(in oklch, var(--bg-well) 68%, transparent);
    border: 1px solid color-mix(in oklch, var(--line-hairline) 75%, transparent);
    opacity: 0;
    transform: translateY(-4px) scale(0.99);
    transition:
      opacity 220ms var(--ease-apple),
      transform 260ms var(--ease-apple);
    will-change: opacity, transform;
  }

  .split-panel.is-open {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
</style>
