<script lang="ts">
  import { ICON_COLORS, ICON_DRAWINGS, ICON_SIGNS, type DrawingName, type IconName, type IconPart } from '../icons/paths';

  interface Props {
    name: IconName;
    size?: number;
    class?: string;
    label?: string;
    /** Uma cor só, a do texto: sobre botão colorido ou para mostrar algo ainda não alcançado. */
    mono?: boolean;
  }

  let { name, size = 20, class: className = '', label, mono = false }: Props = $props();

  const parts = $derived.by((): readonly IconPart[] | null => {
    if (!(name in ICON_DRAWINGS)) return null;
    const all: readonly IconPart[] = ICON_DRAWINGS[name as DrawingName];
    // Em uma cor só, os tons claros viram meia-tinta e os brilhos brancos saem.
    return mono
      ? all.filter((p) => p.c !== 'w').map((p) => ({ d: p.d, w: p.w, o: p.c && 'lvyk'.includes(p.c) ? 0.35 : p.o }))
      : all;
  });
</script>

<svg
  xmlns="http://www.w3.org/2000/svg"
  width={size}
  height={size}
  viewBox={parts ? '0 0 32 32' : '0 0 256 256'}
  fill="currentColor"
  class="shrink-0 {className}"
  aria-hidden={label ? undefined : 'true'}
  aria-label={label}
  role={label ? 'img' : undefined}
>
  {#if parts}
    {#each parts as p, i (i)}
      {@const color = p.c ? ICON_COLORS[p.c] : 'currentColor'}
      <path
        d={p.d}
        opacity={p.o}
        fill={p.w ? 'none' : color}
        stroke={p.w ? color : undefined}
        stroke-width={p.w}
        stroke-linecap="round"
        stroke-linejoin="round"
      />
    {/each}
  {:else}
    <path d={ICON_SIGNS[name as keyof typeof ICON_SIGNS]} />
  {/if}
</svg>
