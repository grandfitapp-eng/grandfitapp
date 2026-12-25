<script lang="ts">
  import type { Goal, Level, Minutes } from '../workout-generator/rules';
  import { GOAL_TEXT, LEVEL_TEXT } from '../workout-generator/texts';
  import Icon from './Icon.svelte';
  import SegmentedControl from './SegmentedControl.svelte';

  const LEVELS: Level[] = ['beginner', 'intermediate', 'advanced'];
  const GOALS: Goal[] = ['health', 'muscle', 'strength'];
  const MINUTES = ['20', '30', '45', '60'] as const;

  interface Props {
    /** Nulo até a pessoa contar: a experiência nunca vem marcada. */
    level: Level | null;
    goal: Goal;
    minutes: Minutes;
    levelError?: string | null;
    onLevel: (level: Level) => void;
    onGoal: (goal: Goal) => void;
    onMinutes: (minutes: Minutes) => void;
  }

  let { level, goal, minutes, levelError = null, onLevel, onGoal, onMinutes }: Props = $props();
</script>

<div class="space-y-2">
  <h3 id="generator-level" tabindex="-1" class="text-[13.5px] font-semibold outline-none">
    Sua experiência com treino
  </h3>
  <div
    class="rounded-[14px] overflow-hidden divide-y"
    style:background="var(--bg-well)"
    role="group"
    aria-labelledby="generator-level"
  >
    {#each LEVELS as item (item)}
      <button
        type="button"
        aria-pressed={level === item}
        onclick={() => onLevel(item)}
        class="w-full flex items-center justify-between gap-3 px-3.5 py-2.5 min-h-[56px] text-left"
      >
        <span class="min-w-0">
          <span
            class="block text-[14.5px] font-semibold"
            style:color={level === item ? 'var(--accent)' : 'var(--ink-primary)'}
          >
            {LEVEL_TEXT[item].name}
          </span>
          <span class="block text-[12.5px]" style:color="var(--ink-secondary)">{LEVEL_TEXT[item].detail}</span>
        </span>
        <span class="shrink-0 w-4" style:color="var(--accent)">
          {#if level === item}<Icon name="check-bold" size={15} />{/if}
        </span>
      </button>
    {/each}
  </div>
  {#if levelError}
    <p id="generator-level-error" role="alert" class="text-[13px] font-medium" style:color="var(--signal-over)">
      {levelError}
    </p>
  {/if}
</div>

<div class="space-y-2">
  <h3 id="generator-goal" class="text-[13.5px] font-semibold">Seu objetivo</h3>
  <div class="flex flex-wrap gap-2" role="group" aria-labelledby="generator-goal">
    {#each GOALS as item (item)}
      {@const active = goal === item}
      <button
        type="button"
        onclick={() => onGoal(item)}
        aria-pressed={active}
        class="pressable min-h-[44px] px-3.5 rounded-full text-[13.5px] font-semibold border inline-flex items-center gap-1.5"
        style:background={active ? 'var(--accent-soft)' : 'var(--bg-surface)'}
        style:color={active ? 'var(--accent)' : 'var(--ink-secondary)'}
        style:border-color={active ? 'var(--accent)' : undefined}
      >
        {#if active}<Icon name="check-bold" size={11} />{/if}
        <span>{GOAL_TEXT[item].name}</span>
      </button>
    {/each}
  </div>
</div>

<div class="space-y-2">
  <h3 class="text-[13.5px] font-semibold">Quantos minutos você tem</h3>
  <SegmentedControl
    options={MINUTES.map((m) => ({ value: m, label: m }))}
    value={String(minutes) as (typeof MINUTES)[number]}
    onChange={(m) => onMinutes(Number(m) as Minutes)}
    ariaLabel="Quantos minutos você tem"
  />
</div>
