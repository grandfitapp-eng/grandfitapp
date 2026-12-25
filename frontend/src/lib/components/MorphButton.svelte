<script lang="ts">
  import Icon from './Icon.svelte';

  export type MorphButtonState = 'idle' | 'loading' | 'success';

  interface Props {
    state?: MorphButtonState;
    type?: 'button' | 'submit';
    form?: string;
    disabled?: boolean;
    label: string;
    loadingLabel?: string;
    successLabel?: string;
    onclick?: () => void;
  }

  let {
    state = 'idle',
    type = 'button',
    form,
    disabled = false,
    label,
    loadingLabel = 'Salvando...',
    successLabel = 'Salvo',
    onclick
  }: Props = $props();

  const isBusy = $derived(state === 'loading');
  const isSuccess = $derived(state === 'success');
</script>

<!--
  Watermelon UI `morphing-button` ported natively to Svelte 5 + CSS.
  Minimum 50px height & full width prevent layout shift; transitions use GPU transform/opacity.
-->
<button
  {type}
  {form}
  {onclick}
  disabled={disabled || isBusy}
  aria-busy={isBusy}
  class="morph-btn pressable relative w-full min-h-[50px] py-2 rounded-[14px] text-[15.5px] font-semibold overflow-hidden disabled:opacity-60 flex items-center justify-center"
  style:background={isSuccess ? 'var(--signal-exercise)' : 'var(--accent)'}
  style:color="var(--on-accent)"
>
  {#key state}
    <span class="morph-content inline-flex items-center justify-center gap-2 px-4">
      {#if isBusy}
        <span class="morph-spinner" aria-hidden="true"></span>
        <span>{loadingLabel}</span>
      {:else if isSuccess}
        <span class="morph-check inline-flex" aria-hidden="true">
          <Icon name="check-bold" size={16} />
        </span>
        <span>{successLabel}</span>
      {:else}
        <span>{label}</span>
      {/if}
    </span>
  {/key}
</button>

<style>
  .morph-btn {
    transition:
      transform var(--dur-press) var(--ease-apple),
      opacity var(--dur-press) var(--ease-apple),
      background-color 220ms var(--ease-apple);
  }

  .morph-content {
    animation: morphSwap 200ms var(--ease-apple) both;
    will-change: transform, opacity;
  }

  .morph-spinner {
    width: 16px;
    height: 16px;
    border-radius: 9999px;
    border: 2px solid currentColor;
    border-top-color: transparent;
    animation: morphSpin 680ms linear infinite;
    will-change: transform;
  }

  .morph-check {
    animation: morphCheckPop 260ms var(--ease-spring) both;
    will-change: transform;
  }

  @keyframes morphSwap {
    from {
      opacity: 0;
      transform: translateY(4px) scale(0.97);
    }
    to {
      opacity: 1;
      transform: translateY(0) scale(1);
    }
  }

  @keyframes morphSpin {
    to {
      transform: rotate(360deg);
    }
  }

  @keyframes morphCheckPop {
    0% {
      transform: scale(0.6);
    }
    65% {
      transform: scale(1.16);
    }
    100% {
      transform: scale(1);
    }
  }
</style>
