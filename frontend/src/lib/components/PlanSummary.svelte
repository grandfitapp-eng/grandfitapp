<script lang="ts">
  import type { ProfileData } from '../types';
  import { calculateMifflinStJeor, fmtDec, fmtInt } from '../utils/format';
  import { timeToTarget, weeklyChangeKg } from '../utils/plan';

  interface Props {
    sex: ProfileData['sex'];
    age: number;
    heightCm: number;
    weightKg: number;
    activityLevel: ProfileData['activityLevel'];
    goal: ProfileData['goalType'];
    target?: number | null;
  }

  let { sex, age, heightCm, weightKg, activityLevel, goal, target = null }: Props = $props();

  const plan = $derived(calculateMifflinStJeor({ sex, age, heightCm, weightKg, activityLevel, goalType: goal }));
  const perWeek = $derived(weeklyChangeKg(plan.tdee, plan.dailyKcalTarget));
  const time = $derived(target && goal !== 'maintain' ? timeToTarget(Math.abs(target - weightKg), perWeek) : null);
  const nutrients = $derived([
    { label: 'Proteína', value: `${plan.proteinGTarget} g`, color: 'var(--macro-protein)' },
    { label: 'Carbo', value: `${plan.carbsGTarget} g`, color: 'var(--macro-carb)' },
    { label: 'Gordura', value: `${plan.fatGTarget} g`, color: 'var(--macro-fat)' },
    { label: 'Água', value: `${fmtInt(plan.waterMlTarget)} ml`, color: 'var(--signal-water)' }
  ]);
</script>

<div class="ios-group p-4">
  <h3 class="text-[14.5px] font-semibold">Sua meta diária</h3>
  <p class="flex items-baseline gap-1.5 mt-1">
    <span class="tnum text-[36px] font-bold tracking-[-0.03em] leading-none">{fmtInt(plan.dailyKcalTarget)}</span>
    <span class="text-[13.5px] font-medium" style:color="var(--ink-secondary)">kcal por dia</span>
  </p>
  <p class="tnum text-[13.5px] leading-snug mt-2" style:color="var(--ink-secondary)">
    {#if goal === 'maintain'}
      É o que você gasta por dia, com a sua rotina e os treinos.
    {:else}
      Você gasta cerca de {fmtInt(plan.tdee)} kcal por dia. Nesse ritmo, {goal === 'lose' ? 'perde' : 'ganha'} por volta de
      {fmtDec(perWeek, 1)} kg por semana{#if time && target}{' '}e chega a {fmtDec(target, 1)} kg em {time}{/if}.
    {/if}
  </p>
  <dl class="grid grid-cols-4 gap-1 mt-3.5 pt-3 border-t text-center">
    {#each nutrients as n (n.label)}
      <div>
        <dt class="text-[11.5px]" style:color="var(--ink-secondary)">{n.label}</dt>
        <dd class="tnum text-[14.5px] font-bold whitespace-nowrap" style:color={n.color}>{n.value}</dd>
      </div>
    {/each}
  </dl>
</div>
