<script lang="ts">
  import type { UndoToastState } from '../types';
  import Icon from './Icon.svelte';

  interface Props {
    toast: UndoToastState | null;
    /** Com uma janela aberta a barra de abas está escondida: o aviso desce e não cobre o botão dela. */
    low?: boolean;
    onDismiss: () => void;
  }

  let { toast, low = false, onDismiss }: Props = $props();
</script>

<!-- Watermelon UI `time-undo-action` ported natively to Svelte 5 + GPU scaleX countdown -->
{#if toast}
  {#key toast.id}
    <div
      role="status"
      aria-live="polite"
      class="fixed inset-x-0 z-[60] flex justify-center px-4 pointer-events-none"
      style:bottom="calc({low ? '12px' : '84px'} + var(--sab))"
    >
      <div
        class="glass-strong pointer-events-auto relative overflow-hidden flex items-center justify-between gap-3 w-full max-w-[398px] min-h-[48px] px-4 py-2.5 rounded-full animate-toast-in"
      >
        <span class="text-[14px] font-medium wrap-break-word">{toast.message}</span>
        <div class="flex items-center gap-2 shrink-0">
          {#if toast.undoLabel && toast.onUndo}
            <button
              type="button"
              onclick={() => toast.onUndo?.()}
              class="pressable inline-flex items-center gap-1.5 min-h-[36px] px-3.5 rounded-full text-[13.5px] font-semibold"
              style:background="var(--accent-fill)"
              style:color="var(--on-accent)"
            >
              <Icon name="clock-counter-clockwise-duotone" size={14} />
              <span>{toast.undoLabel}</span>
            </button>
          {:else}
            <button
              type="button"
              onclick={onDismiss}
              class="pressable min-h-[36px] px-2.5 rounded-full text-[13px] font-semibold"
              style:color="var(--ink-secondary)"
            >
              Fechar
            </button>
          {/if}
        </div>

        <!-- Synchronized GPU countdown bar (transform: scaleX only) -->
        <div
          aria-hidden="true"
          class="pointer-events-none absolute inset-x-5 bottom-0 h-[2.5px] rounded-full overflow-hidden"
          style:background="color-mix(in oklch, var(--accent) 18%, transparent)"
        >
          <div
            class="toast-countdown-bar h-full w-full rounded-full"
            style:animation-duration="{toast.durationMs}ms"
          ></div>
        </div>
      </div>
    </div>
  {/key}
{/if}

<style>
  .animate-toast-in {
    animation: toastIn 240ms var(--ease-apple) both;
  }

  .toast-countdown-bar {
    background: var(--accent);
    transform-origin: left center;
    animation-name: toastCountdown;
    animation-timing-function: linear;
    animation-fill-mode: forwards;
    will-change: transform;
  }

  @keyframes toastIn {
    from {
      opacity: 0;
      transform: translateY(10px) scale(0.97);
    }
    to {
      opacity: 1;
      transform: translateY(0) scale(1);
    }
  }

  @keyframes toastCountdown {
    from {
      transform: scaleX(1);
    }
    to {
      transform: scaleX(0);
    }
  }
</style>
