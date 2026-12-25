<script lang="ts">
  import type { MealSlug } from '../types';

  interface Props {
    slug: MealSlug | string;
    size?: number;
    class?: string;
  }

  let { slug, size = 30, class: className = '' }: Props = $props();
</script>

<!--
  GrandFit — Approved #07 Comida Real (Flat-Craft) Meal Icons (ICONS.md & AGENTS.md)
  Pure flat geometric SVG shapes (viewBox 0 0 32 32), zero gradient/mask/clip IDs,
  calibrated for crisp optical contrast in both Light & Dark OKLCH surfaces.
-->
<svg
  viewBox="0 0 32 32"
  width={size}
  height={size}
  fill="none"
  aria-hidden="true"
  class="shrink-0 select-none {className}"
>
  {#if slug === 'breakfast'}
    <!-- Café da manhã: xícara de cerâmica quente com café e vapor -->
    <ellipse cx="14" cy="25.8" rx="9" ry="1.6" fill="#A38E75" opacity="0.55" />
    <path
      d="M19 15h2.2a2.5 2.5 0 0 1 0 5H19"
      stroke="#D7C7AE"
      stroke-width="2.2"
      stroke-linecap="round"
    />
    <rect
      x="6"
      y="13"
      width="13"
      height="11.2"
      rx="3.6"
      fill="#EAE0CF"
      stroke="#C9B79B"
      stroke-width="0.9"
    />
    <rect x="7.6" y="14.5" width="9.8" height="3.1" rx="1.5" fill="#7C441B" />
    <path
      d="M10.5 10c0-1.4 1-1.6 1-3M14.5 10c0-1.4 1-1.6 1-3"
      stroke="#E29A3F"
      stroke-width="1.65"
      stroke-linecap="round"
    />
  {:else if slug === 'lunch'}
    <!-- Almoço: tigela cobalto de refeição quente (arroz, grelhado, verde e tomate) -->
    <path d="M5.5 16h21c0 6-4.5 9.6-10.5 9.6S5.5 22 5.5 16Z" fill="#2F6DF2" />
    <ellipse cx="16" cy="16" rx="10.2" ry="3.2" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="0.8" />
    <circle cx="12.8" cy="15.1" r="2.6" fill="#E89B4A" />
    <circle cx="18.3" cy="14.9" r="2.4" fill="#2DBE83" />
    <circle cx="15.8" cy="16.4" r="2" fill="#E05A47" />
    <path
      d="M10.2 21.8c1.6 1.2 3.6 1.7 5.8 1.7"
      stroke="#93B7FF"
      stroke-width="1.2"
      stroke-linecap="round"
      opacity="0.55"
    />
  {:else if slug === 'snacks'}
    <!-- Lanches: maçã fresca com folha verde e brilho suave -->
    <path
      d="M16 11.5c-4-1.3-7.5 1.7-7.5 6.3 0 4.3 3 7.7 5.7 7.7.9 0 1.3-.4 1.8-.4s.9.4 1.8.4c2.7 0 5.7-3.4 5.7-7.7 0-4.6-3.5-7.6-7.5-6.3Z"
      fill="#E6534E"
    />
    <path d="M16 11.2c.4-2.8 2.2-4.7 5-5-.3 2.8-2 4.7-5 5Z" fill="#2DB97E" />
    <path d="M15.8 11.2L15 8" stroke="#8A5A32" stroke-width="1.8" stroke-linecap="round" />
    <path
      d="M11.6 15.6a3 3 0 0 1 2-2.2"
      stroke="#FFFFFF"
      stroke-width="1.5"
      stroke-linecap="round"
      opacity="0.55"
    />
  {:else if slug === 'dinner'}
    <!-- Jantar: tigela índigo de caldo/sopa quente com vapor -->
    <path d="M6 16.5h20c0 5.5-4.3 9-10 9s-10-3.5-10-9Z" fill="#5856B8" />
    <ellipse cx="16" cy="16.5" rx="9.8" ry="2.8" fill="#F2B050" />
    <path
      d="M12.4 16.5h7.2"
      stroke="#FFF4D8"
      stroke-width="1.5"
      stroke-linecap="round"
      opacity="0.72"
    />
    <path
      d="M13 11.5c0-1.4 1-1.7 1-3M18 11.5c0-1.4 1-1.7 1-3"
      stroke="#9D9AF2"
      stroke-width="1.65"
      stroke-linecap="round"
    />
  {:else}
    <!-- Refeição personalizada: bowl quente com folhas frescas e grãos -->
    <path d="M6 16.2h20c0 5.6-4.3 9.2-10 9.2S6 21.8 6 16.2Z" fill="#D9822B" />
    <ellipse cx="16" cy="16.2" rx="9.8" ry="2.9" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="0.8" />
    <circle cx="13.4" cy="15.5" r="2.3" fill="#2DBE83" />
    <circle cx="18.2" cy="15.5" r="2.1" fill="#EAB308" />
    <circle cx="15.9" cy="16.6" r="1.7" fill="#E6534E" />
  {/if}
</svg>
