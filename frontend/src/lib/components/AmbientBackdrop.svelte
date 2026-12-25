<script lang="ts">
  // Pure CSS GPU-composited backdrop (zero runtime JS state or timers)
</script>

<!--
  AmbientBackdrop — Approved Variant 06 ("Halos Orbitais · Refração Liquid Glass")
  - Pure GPU-composited motion (transform + opacity only; zero filter:blur, zero JS rAF).
  - Designed to refract gently through Apple Liquid Glass chrome (FloatingTabBar & centered modals).
  - Automatically pauses under prefers-reduced-motion and softens under prefers-reduced-transparency.
-->
<div class="ambient-backdrop" aria-hidden="true">
  <div class="ambient-anchor">
    <div class="ambient-pulse">
      <div class="ambient-orbit">
        <div class="ambient-halo halo-cobalt"></div>
        <div class="ambient-halo halo-indigo"></div>
        <div class="ambient-halo halo-sky"></div>
      </div>
    </div>
  </div>
</div>

<style>
  .ambient-backdrop {
    position: fixed;
    inset: 0;
    z-index: 0;
    overflow: hidden;
    pointer-events: none;
    user-select: none;
    contain: strict;
  }

  .ambient-anchor {
    position: absolute;
    inset: 0;
    display: grid;
    place-items: center;
  }

  .ambient-pulse {
    width: min(max(138vw, 84dvh), 760px);
    aspect-ratio: 1;
    animation: ambientOrbitPulse 7.4s cubic-bezier(0.37, 0, 0.63, 1) infinite;
    will-change: transform, opacity;
  }

  .ambient-orbit {
    position: relative;
    width: 100%;
    height: 100%;
    animation: ambientOrbitSpin 16s linear infinite;
    will-change: transform;
  }

  .ambient-halo {
    position: absolute;
    border-radius: 9999px;
  }

  .halo-cobalt {
    width: 58%;
    height: 58%;
    top: 0;
    left: 20%;
    background: radial-gradient(
      circle,
      var(--ambient-halo-1) 0%,
      color-mix(in oklch, var(--ambient-halo-1) 36%, transparent) 44%,
      transparent 72%
    );
  }

  .halo-indigo {
    width: 54%;
    height: 54%;
    bottom: 2%;
    left: 2%;
    background: radial-gradient(
      circle,
      var(--ambient-halo-2) 0%,
      color-mix(in oklch, var(--ambient-halo-2) 34%, transparent) 44%,
      transparent 72%
    );
  }

  .halo-sky {
    width: 52%;
    height: 52%;
    bottom: 10%;
    right: 0;
    background: radial-gradient(
      circle,
      var(--ambient-halo-3) 0%,
      color-mix(in oklch, var(--ambient-halo-3) 34%, transparent) 44%,
      transparent 72%
    );
  }

  @keyframes ambientOrbitSpin {
    from {
      transform: rotate(0deg);
    }
    to {
      transform: rotate(360deg);
    }
  }

  @keyframes ambientOrbitPulse {
    0%,
    100% {
      transform: scale(0.93);
      opacity: 0.74;
    }
    50% {
      transform: scale(1.08);
      opacity: 1;
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .ambient-pulse,
    .ambient-orbit {
      animation: none;
      transform: none;
    }

    .ambient-pulse {
      opacity: 0.72;
    }
  }

  @media (prefers-reduced-transparency: reduce) {
    .ambient-backdrop {
      opacity: 0.45;
    }
  }
</style>
