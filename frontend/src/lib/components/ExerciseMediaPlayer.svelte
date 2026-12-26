<script lang="ts">
  import type { WorkoutExercise } from '../types';
  import { isMotionUrl, motionThumbUrl } from '../utils/exerciseMedia';
  import Icon from './Icon.svelte';
  import MuscleMapSvg from './MuscleMapSvg.svelte';

  interface Props {
    exercise: Pick<
      WorkoutExercise,
      'namePt' | 'muscleGroup' | 'primaryMuscles' | 'secondaryMuscles' | 'mediaUrl' | 'posterUrl'
    >;
    size?: 'thumb' | 'hero';
    interactive?: boolean;
  }

  let { exercise, size = 'thumb', interactive = false }: Props = $props();

  const prefersReduced =
    typeof window !== 'undefined' &&
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  let paused = $state(prefersReduced);
  let failedSrc = $state<string | null>(null);

  const candidateSrc = $derived(
    paused && exercise.posterUrl
      ? exercise.posterUrl
      : ((size === 'thumb' ? motionThumbUrl(exercise.mediaUrl) : exercise.mediaUrl) ?? exercise.posterUrl ?? null)
  );
  /** As demonstrações próprias têm fundo transparente e já vêm enquadradas: aparecem inteiras. */
  const isMotion = $derived(isMotionUrl(candidateSrc));
  const activeSrc = $derived(candidateSrc && candidateSrc !== failedSrc ? candidateSrc : null);
</script>

<div
  class="relative overflow-hidden flex items-center justify-center shrink-0 outline-1 -outline-offset-1 outline-black/10 dark:outline-white/10 {size === 'hero'
    ? 'w-full aspect-[3/2] rounded-[18px]'
    : 'w-[68px] h-[52px] rounded-[12px]'}"
  style:background={isMotion && activeSrc ? 'var(--bg-stage)' : 'var(--bg-well)'}
>
  {#if activeSrc}
    <img
      src={activeSrc}
      alt="Demonstração de {exercise.namePt}"
      loading="lazy"
      decoding="async"
      onerror={() => (failedSrc = activeSrc)}
      class="w-full h-full {isMotion ? 'object-contain' : 'object-cover'}"
    />
    {#if interactive && exercise.mediaUrl && exercise.posterUrl}
      <button
        type="button"
        onclick={(e) => {
          e.stopPropagation();
          paused = !paused;
        }}
        aria-label={paused ? 'Reproduzir demonstração animada' : 'Pausar demonstração animada'}
        class="glass-surface pressable absolute right-2.5 bottom-2.5 inline-flex items-center gap-1.5 min-h-[36px] px-3 rounded-full text-[12px] font-semibold"
        style:color="var(--ink-primary)"
      >
        <Icon name={paused ? 'play-fill' : 'pause-fill'} size={13} />
        <span>{paused ? 'Animar' : 'Pausar'}</span>
      </button>
    {/if}
  {:else}
    <div class="p-2 flex items-center justify-center w-full h-full">
      <MuscleMapSvg
        muscleGroup={exercise.muscleGroup}
        primaryMuscles={exercise.primaryMuscles}
        secondaryMuscles={exercise.secondaryMuscles}
        compact={size === 'thumb'}
      />
    </div>
  {/if}
</div>
