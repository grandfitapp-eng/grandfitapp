<script lang="ts">
  import Icon from '../components/Icon.svelte';
  import MealSelectorPill from '../components/MealSelectorPill.svelte';
  import { app } from '../state/appState.svelte';
  import type { FoodItem } from '../types';
  import { fmtDec, fmtInt, servingText } from '../utils/format';

  let videoEl = $state<HTMLVideoElement | null>(null);
  let stream: MediaStream | null = null;
  let timer: ReturnType<typeof setInterval> | null = null;

  let cameraState = $state<'starting' | 'active' | 'denied' | 'unavailable'>('starting');
  let torchOn = $state(false);
  let torchSupported = $state(false);
  let manualOpen = $state(false);
  let manualCode = $state('');
  let searching = $state(false);
  let detectedFood = $state<FoodItem | null>(null);
  let notFoundCode = $state<string | null>(null);
  let servingIdx = $state(0);

  // 2-read debounce to eliminate false positives
  let lastRaw = '';
  let consecutiveHits = 0;

  function stopCamera() {
    if (timer) {
      clearInterval(timer);
      timer = null;
    }
    if (stream) {
      for (const t of stream.getTracks()) {
        try {
          t.stop();
        } catch {
          // ignore
        }
      }
      stream = null;
    }
    torchOn = false;
  }

  async function startCamera() {
    stopCamera();
    cameraState = 'starting';
    if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
      cameraState = 'unavailable';
      manualOpen = true;
      return;
    }
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: { ideal: 'environment' },
          width: { ideal: 1280 },
          height: { ideal: 720 }
        },
        audio: false
      });
      if (videoEl) {
        videoEl.srcObject = stream;
        await videoEl.play();
      }
      const track = stream.getVideoTracks()[0];
      const caps = track?.getCapabilities?.() as { torch?: boolean } | undefined;
      torchSupported = Boolean(caps?.torch);
      cameraState = 'active';

      // Lazy load barcode engine only when camera opens
      const { createBarcodeEngine } = await import('../scanner/barcodeEngine');
      const engine = await createBarcodeEngine();

      let busy = false;
      timer = setInterval(async () => {
        if (busy || !videoEl || detectedFood || notFoundCode || searching) return;
        busy = true;
        try {
          const code = await engine.decodeFromVideo(videoEl);
          if (code) {
            if (code === lastRaw) {
              consecutiveHits += 1;
            } else {
              lastRaw = code;
              consecutiveHits = 1;
            }
            if (consecutiveHits >= 2) {
              consecutiveHits = 0;
              lastRaw = '';
              await handleCodeDetected(code);
            }
          }
        } catch {
          // frame decode error -> try next frame
        } finally {
          busy = false;
        }
      }, 100); // 10fps throttled
    } catch {
      cameraState = 'denied';
      manualOpen = true;
    }
  }

  async function toggleTorch() {
    if (!stream || !torchSupported) {
      app.showToast('Lanterna indisponível neste aparelho', { durationMs: 2200 });
      return;
    }
    const track = stream.getVideoTracks()[0];
    if (!track) return;
    const next = !torchOn;
    try {
      await track.applyConstraints({
        advanced: [{ torch: next } as MediaTrackConstraintSet]
      });
      torchOn = next;
    } catch {
      app.showToast('Não foi possível alternar a lanterna', { durationMs: 2200 });
    }
  }

  async function handleCodeDetected(code: string) {
    const clean = code.replace(/\D/g, '');
    if (clean.length < 8) return;
    if (typeof navigator !== 'undefined' && navigator.vibrate) {
      navigator.vibrate(40);
    }
    searching = true;
    notFoundCode = null;
    detectedFood = null;
    try {
      const found = await app.lookupBarcode(clean);
      if (found) {
        detectedFood = found;
        servingIdx = Math.max(0, found.servings.findIndex((s) => s.isDefault));
        manualOpen = false;
      } else {
        notFoundCode = clean;
      }
    } finally {
      searching = false;
    }
  }

  function cycleServing() {
    if (!detectedFood || detectedFood.servings.length <= 1) return;
    servingIdx = (servingIdx + 1) % detectedFood.servings.length;
  }

  async function addDetectedFood() {
    if (!detectedFood) return;
    const srv = detectedFood.servings[servingIdx] ?? detectedFood.servings[0];
    await app.addFoodToMeal(detectedFood, {
      mealSlotId: app.targetMealSlot.id,
      gramsTotal: srv?.amountInBase ?? 100,
      servingLabel: srv ? servingText(srv.label) : `100 ${detectedFood.baseUnit}`,
      quantity: 1
    });
    closeScanner();
    app.showSearchScreen = false;
    app.activeTab = 'diet';
  }

  function closeScanner() {
    stopCamera();
    detectedFood = null;
    notFoundCode = null;
    manualOpen = false;
    manualCode = '';
    app.showScanner = false;
  }

  function onVisibilityChange() {
    if (document.visibilityState === 'hidden' && app.showScanner) {
      stopCamera();
    }
  }

  $effect(() => {
    if (app.showScanner) {
      void startCamera();
    } else {
      stopCamera();
    }
    return () => stopCamera();
  });

  const activeServing = $derived(
    detectedFood ? detectedFood.servings[servingIdx] ?? detectedFood.servings[0] : null
  );
  const activeGrams = $derived(activeServing?.amountInBase ?? 100);
  const activeKcal = $derived(
    detectedFood ? Math.round((detectedFood.kcalPer100 * activeGrams) / 100) : 0
  );
  const activeProt = $derived(
    detectedFood ? (detectedFood.proteinPer100 * activeGrams) / 100 : 0
  );
  const activeCarbs = $derived(
    detectedFood ? (detectedFood.carbsPer100 * activeGrams) / 100 : 0
  );
  const activeFat = $derived(
    detectedFood ? (detectedFood.fatPer100 * activeGrams) / 100 : 0
  );
</script>

<svelte:document onvisibilitychange={onVisibilityChange} />

<!--
  04 · Scanner de Código de Barras (LOCKED CONTRACT — AGENTS.md & grandfit.pen)
  - Clean top bar: X + [Almoço ⌄] (NO "EAN" technical jargon!)
  - Thumb-zone Liquid Glass utility pill: "Lanterna | Digitar código"
  - Detected product Glass sheet with inline clickable "Porção · ... ⌄" & 1 CTA "+ Adicionar ao almoço"
  - Auto-redirect / 1-tap handoff to 07 · Cadastrar pre-filled with barcode on 404
-->
{#if app.showScanner}
  <div
    class="fixed inset-0 z-50 bg-[#07090F] text-white flex flex-col justify-between overflow-hidden"
    role="dialog"
    aria-modal="true"
    aria-label="Leitor de código de barras"
  >
    <!-- Live Camera Feed -->
    <video
      bind:this={videoEl}
      playsinline
      muted
      class="absolute inset-0 w-full h-full object-cover"
      class:opacity-0={cameraState !== 'active'}
    ></video>

    <!-- Subtle optical scrim -->
    <div
      class="absolute inset-0 pointer-events-none"
      style="background: radial-gradient(circle at 50% 42%, transparent 22%, rgba(5, 7, 12, 0.72) 76%);"
    ></div>

    <!-- Top Bar: X + MealSelectorPill -->
    <header
      class="relative z-20 w-full max-w-[430px] mx-auto flex items-center justify-between px-4"
      style:padding-top="max(14px, var(--sat))"
    >
      <button
        type="button"
        onclick={closeScanner}
        aria-label="Fechar scanner"
        class="pressable flex items-center justify-center w-11 h-11 rounded-full"
        style="background: rgba(20, 24, 34, 0.72); border: 1px solid rgba(255,255,255,0.18);"
      >
        <Icon name="x-bold" size={16} />
      </button>

      <MealSelectorPill
        meals={app.meals}
        selectedId={app.targetMealSlot.id}
        onSelect={(id) => (app.targetMealSlotId = id)}
        tone="dark-hud"
      />
    </header>

    <!-- Center Aiming Reticle -->
    <div class="relative z-10 flex-1 flex flex-col items-center justify-center px-6">
      <div class="relative w-[264px] h-[160px] rounded-[22px] border border-white/25 overflow-hidden">
        <!-- Corner brackets -->
        <span class="absolute top-0 left-0 w-7 h-7 border-t-[3px] border-l-[3px] border-white rounded-tl-[18px]"></span>
        <span class="absolute top-0 right-0 w-7 h-7 border-t-[3px] border-r-[3px] border-white rounded-tr-[18px]"></span>
        <span class="absolute bottom-0 left-0 w-7 h-7 border-b-[3px] border-l-[3px] border-white rounded-bl-[18px]"></span>
        <span class="absolute bottom-0 right-0 w-7 h-7 border-b-[3px] border-r-[3px] border-white rounded-br-[18px]"></span>

        {#if cameraState === 'active' && !detectedFood}
          <div class="scan-beam absolute inset-x-4 top-1/2 h-[2px] rounded-full bg-[#41E466]"></div>
        {/if}
      </div>

      <!-- Watermelon `inline-toast` contextual HUD status pill -->
      {#key searching ? 'search' : cameraState}
        <p
          class="motion-reveal-y mt-4 px-3.5 py-1.5 rounded-full text-[13px] font-medium text-white/90 text-center max-w-[290px]"
          style="background: rgba(20, 24, 34, 0.72); border: 1px solid rgba(255,255,255,0.14);"
        >
          {#if searching}
            Buscando informações nutricionais...
          {:else if cameraState === 'denied' || cameraState === 'unavailable'}
            Câmera indisponível. Digite o código abaixo.
          {:else}
            Aponte para o código de barras da embalagem
          {/if}
        </p>
      {/key}
    </div>

    <!-- Bottom Thumb-Zone Controls & Detected Product Sheet -->
    <div
      class="relative z-20 w-full max-w-[430px] mx-auto px-4 space-y-3"
      style:padding-bottom="max(18px, var(--sab))"
    >
      <!-- Utility Pill in Thumb Zone: Lanterna | Digitar código -->
      {#if !detectedFood && !notFoundCode}
        <div class="flex justify-center">
          <div
            class="inline-flex items-center rounded-full p-1"
            style="background: rgba(20, 24, 34, 0.78); backdrop-filter: blur(18px); border: 1px solid rgba(255,255,255,0.16);"
          >
            <button
              type="button"
              onclick={toggleTorch}
              class="pressable inline-flex items-center gap-2 min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold"
              style:background={torchOn ? 'rgba(65, 228, 102, 0.25)' : 'transparent'}
              style:color={torchOn ? '#93F29A' : '#F5F7FA'}
            >
              <Icon name="flashlight-duotone" size={18} />
              <span>Lanterna</span>
            </button>
            <span class="w-px h-5 bg-white/15" aria-hidden="true"></span>
            <button
              type="button"
              onclick={() => (manualOpen = cameraState === 'active' ? !manualOpen : true)}
              class="pressable inline-flex items-center gap-2 min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold"
              style:background={manualOpen ? 'rgba(65, 228, 102, 0.25)' : 'transparent'}
              style:color={manualOpen ? '#93F29A' : '#F5F7FA'}
            >
              <Icon name="keyboard-duotone" size={18} />
              <span>Digitar código</span>
            </button>
          </div>
        </div>
      {/if}

      <!-- Manual Barcode Entry (Thumb-Zone Fallback) -->
      {#if manualOpen && !detectedFood && !notFoundCode}
        <form
          onsubmit={(e) => {
            e.preventDefault();
            void handleCodeDetected(manualCode);
          }}
          class="rounded-[22px] p-3.5 flex items-center gap-2"
          style="background: rgba(20, 24, 34, 0.88); backdrop-filter: blur(20px); border: 1px solid rgba(255,255,255,0.16);"
        >
          <label for="manual-barcode-input" class="sr-only">Código de barras</label>
          <input
            id="manual-barcode-input"
            type="text"
            inputmode="numeric"
            bind:value={manualCode}
            placeholder="Digite o código (ex.: 7891000100103)"
            class="tnum flex-1 min-w-0 h-[44px] px-3 rounded-[12px] bg-white/10 text-white placeholder:text-white/50 text-[16px] border border-white/15 focus:outline-none"
          />
          <button
            type="submit"
            disabled={searching || manualCode.replace(/\D/g, '').length < 8}
            class="pressable h-[44px] px-4 rounded-[12px] text-[14px] font-semibold disabled:opacity-50"
            style:background="var(--accent-fill)"
            style:color="var(--on-accent)"
          >
            Buscar
          </button>
        </form>
      {/if}

      <!-- Detected Product Apple Liquid Glass Sheet (Watermelon `floating-disclosure`) -->
      {#if detectedFood}
        <div
          class="glass-strong motion-float-up rounded-[26px] p-4 space-y-3.5"
          style:color="var(--ink-primary)"
        >
          <div class="flex items-start justify-between gap-3">
            <div class="min-w-0">
              <p class="text-[17px] font-bold leading-snug wrap-break-word">{detectedFood.name}</p>
              <p class="text-[13px] wrap-break-word" style:color="var(--ink-secondary)">
                {detectedFood.brand ?? 'Produto identificado'}
              </p>
            </div>
            <button
              type="button"
              onclick={() => {
                detectedFood = null;
                manualCode = '';
              }}
              aria-label="Ler outro produto"
              class="flex items-center justify-center w-9 h-9 rounded-full shrink-0"
              style:background="var(--bg-well)"
              style:color="var(--ink-secondary)"
            >
              <Icon name="x-bold" size={13} />
            </button>
          </div>

          <!-- Inline Portion Selector ("Porção · ... ⌄") + Kcal -->
          <div class="flex items-center justify-between gap-2">
            <button
              type="button"
              onclick={cycleServing}
              class="pressable inline-flex items-center gap-1.5 min-h-[40px] px-3.5 rounded-full text-[13px] font-semibold"
              style:background="var(--bg-well)"
              style:color="var(--ink-primary)"
            >
              <span>Porção · {activeServing ? servingText(activeServing.label) : `${activeGrams} ${detectedFood.baseUnit}`}</span>
              {#if detectedFood.servings.length > 1}
                <Icon name="caret-down-bold" size={11} />
              {/if}
            </button>

            {#key activeKcal}
              <span class="motion-pop-value tnum text-[19px] font-bold">
                {fmtInt(activeKcal)}
                <span class="text-[12px] font-medium" style:color="var(--ink-secondary)">kcal</span>
              </span>
            {/key}
          </div>

          <p class="tnum text-[12.5px]" style:color="var(--ink-secondary)">
            Proteína {fmtDec(activeProt, 1)} g · Carbo {fmtDec(activeCarbs, 1)} g · Gordura {fmtDec(activeFat, 1)} g
          </p>

          <!-- STRICTLY 1 PRIMARY CTA -->
          <button
            type="button"
            onclick={addDetectedFood}
            class="pressable w-full h-[50px] rounded-[14px] text-[15.5px] font-semibold flex items-center justify-center gap-2"
            style:background="var(--accent-fill)"
            style:color="var(--on-accent)"
          >
            <Icon name="plus-bold" size={15} />
            <span>Adicionar em {app.targetMealSlot.name}</span>
          </button>
        </div>
      {/if}

      <!-- 404 Not Found -> Direct handoff to 07 · Cadastrar pre-filled with barcode (F16) -->
      {#if notFoundCode}
        <div
          class="glass-strong motion-float-up rounded-[26px] p-4 space-y-3"
          style:color="var(--ink-primary)"
        >
          <div class="flex items-start justify-between gap-2">
            <div>
              <p class="text-[16px] font-bold">Produto ainda não cadastrado</p>
              <p class="tnum text-[13px] mt-0.5" style:color="var(--ink-secondary)">
                Código {notFoundCode} não está na base. Cadastre em segundos.
              </p>
            </div>
            <button
              type="button"
              onclick={() => (notFoundCode = null)}
              aria-label="Tentar outro código"
              class="flex items-center justify-center w-9 h-9 rounded-full"
              style:background="var(--bg-well)"
            >
              <Icon name="x-bold" size={13} />
            </button>
          </div>
          <button
            type="button"
            onclick={() => {
              const code = notFoundCode ?? '';
              closeScanner();
              app.openCreateFood({ barcode: code, tab: 'food' });
            }}
            class="pressable w-full h-[50px] rounded-[14px] text-[15.5px] font-semibold flex items-center justify-center gap-2"
            style:background="var(--accent-fill)"
            style:color="var(--on-accent)"
          >
            <Icon name="plus-bold" size={15} />
            <span>Cadastrar produto</span>
          </button>
        </div>
      {/if}
    </div>
  </div>
{/if}

<style>
  .scan-beam {
    animation: scanSweep 2.2s ease-in-out infinite alternate;
  }
  @keyframes scanSweep {
    from {
      transform: translateY(-48px);
      opacity: 0.7;
    }
    to {
      transform: translateY(48px);
      opacity: 1;
    }
  }
</style>
