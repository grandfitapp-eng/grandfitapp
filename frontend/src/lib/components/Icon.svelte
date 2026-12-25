<script lang="ts">
  import { ICON_PATHS, type IconName } from '../icons/paths';

  interface Props {
    name: IconName;
    size?: number;
    class?: string;
    label?: string;
  }

  let { name, size = 20, class: className = '', label }: Props = $props();
  let paths = $derived(ICON_PATHS[name]);
</script>

<svg
  xmlns="http://www.w3.org/2000/svg"
  width={size}
  height={size}
  viewBox="0 0 256 256"
  fill="currentColor"
  class="shrink-0 {className}"
  aria-hidden={label ? undefined : 'true'}
  aria-label={label}
  role={label ? 'img' : undefined}
>
  {#each paths as p, i (i)}
    <path d={p.d} opacity={p.op} />
  {/each}
</svg>
