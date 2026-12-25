<script lang="ts">
  import type { Snippet } from 'svelte';
  import Icon from './Icon.svelte';

  interface Props {
    open: boolean;
    title: string;
    subtitle?: string;
    receded?: boolean;
    onClose: () => void;
    headerTrailing?: Snippet;
    children: Snippet;
    footer?: Snippet;
  }

  let { open, title, subtitle, receded = false, onClose, headerTrailing, children, footer }: Props = $props();

  function onKeyDown(e: KeyboardEvent) {
    if (open && !receded && e.key === 'Escape') {
      e.preventDefault();
      onClose();
    }
  }
</script>

<svelte:window onkeydown={onKeyDown} />

{#if open}
  <div
    class="modal-viewport fixed inset-0 z-50 flex items-center justify-center"
    role="dialog"
    aria-modal="true"
    aria-label={title}
  >
    <!-- Frosted Blur Backdrop Scrim (click to dismiss; keyboard uses ESC / close button) -->
    <div
      aria-hidden="true"
      onclick={onClose}
      class="modal-backdrop fixed inset-0"
    ></div>

    <!-- Approved Variant 1: Centered Floating Apple Liquid Glass Regular Pop-up (`dialog-stack` depth support) -->
    <div
      class="glass-strong modal-popup relative z-10 w-full max-w-[396px] max-h-[84dvh] flex flex-col rounded-[26px] overflow-hidden"
      class:is-receded={receded}
      inert={receded}
    >
      <!-- Header -->
      <div class="flex items-start justify-between gap-3 px-5 pt-4 pb-3.5 border-b">
        <div class="min-w-0">
          <h2 class="text-[20px] font-bold tracking-[-0.02em] leading-tight wrap-break-word">
            {title}
          </h2>
          {#if subtitle}
            <p class="text-[13px] mt-0.5 wrap-break-word" style:color="var(--ink-secondary)">
              {subtitle}
            </p>
          {/if}
        </div>
        <div class="flex items-center gap-2 shrink-0">
          {#if headerTrailing}
            {@render headerTrailing()}
          {/if}
          <button
            type="button"
            onclick={onClose}
            aria-label="Fechar"
            class="pressable flex items-center justify-center w-9 h-9 min-w-[44px] min-h-[44px] -mr-1.5 -mt-1 rounded-full"
            style:background="var(--bg-well)"
            style:color="var(--ink-secondary)"
          >
            <Icon name="x-bold" size={14} />
          </button>
        </div>
      </div>

      <!-- Scrollable body (better-ui: contain scroll inside overlay) -->
      <div class="flex-1 overflow-y-auto overscroll-contain px-5 py-4">
        {@render children()}
      </div>

      <!-- Footer -->
      {#if footer}
        <div class="px-5 pt-3 pb-4 border-t">
          {@render footer()}
        </div>
      {/if}
    </div>
  </div>
{/if}

<style>
  .modal-viewport {
    padding-top: max(18px, var(--sat));
    padding-right: max(16px, var(--sar));
    padding-bottom: max(18px, var(--sab));
    padding-left: max(16px, var(--sal));
  }

  .modal-backdrop {
    background: var(--bg-scrim);
    -webkit-backdrop-filter: blur(12px) saturate(140%);
    backdrop-filter: blur(12px) saturate(140%);
    animation: backdropFade 180ms cubic-bezier(0.23, 1, 0.32, 1) both;
  }

  .modal-popup {
    transform-origin: center;
    box-shadow:
      inset 0 1px 0 0 var(--glass-border),
      0 24px 56px -12px oklch(0.12 0.02 260 / 0.36),
      0 6px 18px -4px oklch(0.12 0.02 260 / 0.16);
    animation: popupIn 220ms cubic-bezier(0.23, 1, 0.32, 1) both;
    transition:
      transform 260ms var(--ease-apple),
      opacity 220ms var(--ease-apple);
  }

  /* Watermelon `dialog-stack` layered depth when a child modal opens above */
  .modal-popup.is-receded {
    transform: scale(0.955) translateY(-10px);
    opacity: 0.72;
    pointer-events: none;
  }

  @keyframes backdropFade {
    from {
      opacity: 0;
    }
    to {
      opacity: 1;
    }
  }

  /* Emil Kowalski rule: never animate from scale(0); centered modal enters from scale(0.94) */
  @keyframes popupIn {
    from {
      opacity: 0;
      transform: scale(0.94) translateY(8px);
    }
    to {
      opacity: 1;
      transform: scale(1) translateY(0);
    }
  }

  @media (prefers-reduced-transparency: reduce) {
    .modal-backdrop {
      -webkit-backdrop-filter: none;
      backdrop-filter: none;
      background: oklch(0.1 0.015 260 / 0.62);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .modal-popup {
      animation: backdropFade 160ms ease both;
    }
  }
</style>
