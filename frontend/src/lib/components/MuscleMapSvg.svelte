<script lang="ts">
  interface Props {
    primaryMuscles?: string[];
    secondaryMuscles?: string[];
    muscleGroup?: string;
    compact?: boolean;
  }

  let {
    primaryMuscles = [],
    secondaryMuscles = [],
    muscleGroup = 'chest',
    compact = false
  }: Props = $props();

  const primarySet = $derived(
    new Set(primaryMuscles.length > 0 ? primaryMuscles : [muscleGroup])
  );
  const secondarySet = $derived(new Set(secondaryMuscles));

  function fillFor(group: string): string {
    if (primarySet.has(group)) return 'var(--muscle-primary)';
    if (secondarySet.has(group)) return 'var(--muscle-support)';
    return 'var(--bg-well)';
  }

  function opacityFor(group: string): number {
    if (primarySet.has(group)) return 0.95;
    if (secondarySet.has(group)) return 0.72;
    return 0.85;
  }
</script>

<div
  class="inline-flex items-center justify-center gap-3"
  role="img"
  aria-label="Mapa muscular de ativação"
>
  <!-- Front Silhouette -->
  <svg
    viewBox="0 0 88 152"
    class={compact ? 'w-[54px] h-[94px]' : 'w-[80px] h-[138px]'}
    aria-hidden="true"
  >
    <!-- Head & Neck -->
    <circle cx="44" cy="14" r="9.5" fill="var(--bg-well)" stroke="var(--line-hairline)" stroke-width="1" />
    <rect x="40" y="24" width="8" height="6" rx="2" fill="var(--bg-well)" />
    <!-- Shoulders -->
    <ellipse cx="26" cy="36" rx="7" ry="6.5" fill={fillFor('shoulders')} opacity={opacityFor('shoulders')} />
    <ellipse cx="62" cy="36" rx="7" ry="6.5" fill={fillFor('shoulders')} opacity={opacityFor('shoulders')} />
    <!-- Chest -->
    <path d="M31 32 H57 L55 50 Q44 54 33 50 Z" fill={fillFor('chest')} opacity={opacityFor('chest')} />
    <!-- Biceps -->
    <rect x="17" y="42" width="9" height="22" rx="4.5" fill={fillFor('biceps')} opacity={opacityFor('biceps')} />
    <rect x="62" y="42" width="9" height="22" rx="4.5" fill={fillFor('biceps')} opacity={opacityFor('biceps')} />
    <!-- Forearms -->
    <rect x="15" y="66" width="7.5" height="22" rx="3.7" fill={fillFor('forearms')} opacity={opacityFor('forearms')} />
    <rect x="65.5" y="66" width="7.5" height="22" rx="3.7" fill={fillFor('forearms')} opacity={opacityFor('forearms')} />
    <!-- Core / Abs -->
    <rect x="34" y="52" width="20" height="28" rx="6" fill={fillFor('core')} opacity={opacityFor('core')} />
    <!-- Quads -->
    <rect x="30" y="83" width="12.5" height="33" rx="6" fill={fillFor('quads')} opacity={opacityFor('quads')} />
    <rect x="45.5" y="83" width="12.5" height="33" rx="6" fill={fillFor('quads')} opacity={opacityFor('quads')} />
    <!-- Lower legs / Calves front -->
    <rect x="31.5" y="118" width="9.5" height="27" rx="4.5" fill={fillFor('calves')} opacity={opacityFor('calves')} />
    <rect x="47" y="118" width="9.5" height="27" rx="4.5" fill={fillFor('calves')} opacity={opacityFor('calves')} />
  </svg>

  <!-- Back Silhouette -->
  <svg
    viewBox="0 0 88 152"
    class={compact ? 'w-[54px] h-[94px]' : 'w-[80px] h-[138px]'}
    aria-hidden="true"
  >
    <!-- Head & Neck -->
    <circle cx="44" cy="14" r="9.5" fill="var(--bg-well)" stroke="var(--line-hairline)" stroke-width="1" />
    <rect x="40" y="24" width="8" height="6" rx="2" fill="var(--bg-well)" />
    <!-- Rear Delts / Shoulders -->
    <ellipse cx="26" cy="36" rx="7" ry="6.5" fill={fillFor('shoulders')} opacity={opacityFor('shoulders')} />
    <ellipse cx="62" cy="36" rx="7" ry="6.5" fill={fillFor('shoulders')} opacity={opacityFor('shoulders')} />
    <!-- Back / Lats & Traps -->
    <path d="M30 30 L58 30 L55 70 L33 70 Z" rx="6" fill={fillFor('back')} opacity={opacityFor('back')} />
    <!-- Triceps -->
    <rect x="17" y="42" width="9" height="22" rx="4.5" fill={fillFor('triceps')} opacity={opacityFor('triceps')} />
    <rect x="62" y="42" width="9" height="22" rx="4.5" fill={fillFor('triceps')} opacity={opacityFor('triceps')} />
    <!-- Forearms -->
    <rect x="15" y="66" width="7.5" height="22" rx="3.7" fill={fillFor('forearms')} opacity={opacityFor('forearms')} />
    <rect x="65.5" y="66" width="7.5" height="22" rx="3.7" fill={fillFor('forearms')} opacity={opacityFor('forearms')} />
    <!-- Glutes -->
    <rect x="30" y="72" width="13.5" height="17" rx="7" fill={fillFor('glutes')} opacity={opacityFor('glutes')} />
    <rect x="44.5" y="72" width="13.5" height="17" rx="7" fill={fillFor('glutes')} opacity={opacityFor('glutes')} />
    <!-- Hamstrings -->
    <rect x="30.5" y="91" width="12" height="26" rx="5.5" fill={fillFor('hamstrings')} opacity={opacityFor('hamstrings')} />
    <rect x="45.5" y="91" width="12" height="26" rx="5.5" fill={fillFor('hamstrings')} opacity={opacityFor('hamstrings')} />
    <!-- Calves -->
    <rect x="31.5" y="119" width="9.5" height="26" rx="4.5" fill={fillFor('calves')} opacity={opacityFor('calves')} />
    <rect x="47" y="119" width="9.5" height="26" rx="4.5" fill={fillFor('calves')} opacity={opacityFor('calves')} />
  </svg>
</div>
