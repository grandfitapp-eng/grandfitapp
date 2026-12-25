<script lang="ts">
  import { ICON_DRAWINGS, type DrawingName } from '../icons/paths';
  import type { MealSlug } from '../types';
  import Icon from './Icon.svelte';

  interface Props {
    slug: MealSlug | string;
    size?: number;
    class?: string;
  }

  let { slug, size = 30, class: className = '' }: Props = $props();

  const name = $derived((`meal-${slug}` in ICON_DRAWINGS ? `meal-${slug}` : 'meal-custom') as DrawingName);
</script>

<!-- Refeições no estilo "Comida Real" (ICONS.md) -->
<Icon {name} {size} class="select-none {className}" />
