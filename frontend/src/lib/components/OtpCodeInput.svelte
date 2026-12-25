<script lang="ts">
  import Icon from './Icon.svelte';

  interface Props {
    id?: string;
    value: string;
    onChange: (next: string) => void;
    disabled?: boolean;
    label?: string;
  }

  let {
    id = 'otp-code',
    value,
    onChange,
    disabled = false,
    label = 'Código de 6 dígitos'
  }: Props = $props();

  let focused = $state(false);
  let pastedPulse = $state(false);
  const digits = $derived(Array.from({ length: 6 }, (_, i) => value[i] ?? ''));
  const activeIndex = $derived(Math.min(value.length, 5));
  const canClipboardPaste =
    typeof navigator !== 'undefined' && typeof navigator.clipboard?.readText === 'function';

  function handleInput(e: Event) {
    const target = e.currentTarget as HTMLInputElement;
    const cleaned = target.value.replace(/\D/g, '').slice(0, 6);
    if (cleaned.length - value.length >= 2) {
      pastedPulse = true;
      setTimeout(() => (pastedPulse = false), 360);
    }
    target.value = cleaned;
    onChange(cleaned);
  }

  async function pasteFromClipboard() {
    if (disabled || !canClipboardPaste) return;
    try {
      const text = await navigator.clipboard.readText();
      const cleaned = text.replace(/\D/g, '').slice(0, 6);
      if (cleaned.length > 0) {
        pastedPulse = true;
        onChange(cleaned);
        setTimeout(() => (pastedPulse = false), 360);
      }
    } catch {
      // clipboard permission denied — user can still paste natively into the input
    }
  }
</script>

<!-- Watermelon UI `quick-paste` ported natively to Svelte 5 + CSS GPU -->
<div class="space-y-1.5">
  <div class="flex items-center justify-between gap-2">
    <label for={id} class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
      {label}
    </label>
    {#if canClipboardPaste && value.length === 0 && !disabled}
      <button
        type="button"
        onclick={pasteFromClipboard}
        class="pressable inline-flex items-center gap-1 min-h-[32px] px-2.5 rounded-full text-[12px] font-semibold"
        style:background="var(--accent-soft)"
        style:color="var(--accent)"
      >
        <Icon name="copy-duotone" size={13} />
        <span>Colar código</span>
      </button>
    {/if}
  </div>

  <div class="relative">
    <!-- Native single input guarantees flawless iOS/Android SMS/Mail AutoFill & paste -->
    <input
      {id}
      type="text"
      inputmode="numeric"
      pattern="[0-9]*"
      autocomplete="one-time-code"
      maxlength="6"
      {disabled}
      value={value}
      oninput={handleInput}
      onfocus={() => (focused = true)}
      onblur={() => (focused = false)}
      aria-label={label}
      class="absolute inset-0 w-full h-full opacity-0 cursor-text z-10"
    />

    <div class="grid grid-cols-6 gap-2" aria-hidden="true">
      {#each digits as digit, idx (idx)}
        {@const isActive = focused && idx === activeIndex}
        <div
          class="otp-box tnum flex items-center justify-center h-[54px] rounded-[14px] text-[22px] font-bold"
          class:is-active={isActive}
          style:background={digit || isActive ? 'var(--bg-surface)' : 'var(--bg-well)'}
          style:border={isActive
            ? '2px solid var(--accent)'
            : digit
              ? '1.5px solid var(--accent)'
              : '1px solid var(--line-hairline)'}
          style:color="var(--ink-primary)"
        >
          {#if digit}
            {#key digit}
              <span
                class="otp-digit inline-block"
                style:animation-delay={pastedPulse ? `${idx * 26}ms` : '0ms'}
              >
                {digit}
              </span>
            {/key}
          {/if}
        </div>
      {/each}
    </div>
  </div>
</div>

<style>
  .otp-box {
    transition:
      background-color 180ms var(--ease-apple),
      border-color 180ms var(--ease-apple),
      box-shadow 180ms var(--ease-apple);
  }

  .otp-box.is-active {
    box-shadow: 0 0 0 3px color-mix(in oklch, var(--accent) 18%, transparent);
  }

  .otp-digit {
    animation: otpPop 210ms var(--ease-spring) both;
    will-change: transform, opacity;
  }

  @keyframes otpPop {
    0% {
      opacity: 0;
      transform: scale(0.72) translateY(3px);
    }
    100% {
      opacity: 1;
      transform: scale(1) translateY(0);
    }
  }
</style>
