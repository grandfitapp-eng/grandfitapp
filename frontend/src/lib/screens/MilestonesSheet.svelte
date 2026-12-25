<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import { app } from '../state/appState.svelte';

  let category = $state<'all' | 'sequencia' | 'diario' | 'peso' | 'rotina'>('all');

  const filtered = $derived(
    category === 'all'
      ? app.milestones
      : app.milestones.filter((m) => m.category === category)
  );
  const achievedCount = $derived(app.milestones.filter((m) => m.achieved).length);
  const overallRatio = $derived(
    app.milestones.length > 0 ? Math.min(1, achievedCount / app.milestones.length) : 0
  );
</script>

<GlassModalSheet
  open={app.showMilestonesSheet}
  title="Marcos de consistência"
  subtitle="{achievedCount} de {app.milestones.length} conquistados"
  onClose={() => (app.showMilestonesSheet = false)}
>
  <div class="space-y-4">
    <!-- Watermelon `onboarding-checklist` overall progress strip -->
    <div class="ios-group p-3.5 space-y-2">
      <div class="flex items-center justify-between text-[12.5px] tnum">
        <span class="font-semibold">Evolução geral</span>
        <span class="font-bold" style:color="var(--accent)">{Math.round(overallRatio * 100)}%</span>
      </div>
      <div class="h-2 w-full rounded-full overflow-hidden" style:background="var(--bg-well)">
        <div
          class="motion-bar-x h-full w-full rounded-full"
          style:transform="scaleX({overallRatio})"
          style:background="var(--signal-exercise)"
        ></div>
      </div>
    </div>

    <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar">
      {#each [
        { id: 'all', label: 'Todos' },
        { id: 'sequencia', label: 'Sequência' },
        { id: 'diario', label: 'Diário' },
        { id: 'peso', label: 'Peso' },
        { id: 'rotina', label: 'Rotina' }
      ] as c (c.id)}
        <button
          type="button"
          onclick={() => (category = c.id as typeof category)}
          class="pressable min-h-[36px] px-3 rounded-full text-[13px] font-semibold shrink-0 transition-colors"
          style:background={category === c.id ? 'var(--ink-primary)' : 'var(--bg-surface)'}
          style:color={category === c.id ? 'var(--bg-surface)' : 'var(--ink-secondary)'}
          style:border={category === c.id ? '1px solid transparent' : '1px solid var(--line-hairline)'}
        >
          {c.label}
        </button>
      {/each}
    </div>

    {#key category}
      <div class="ios-group overflow-hidden divide-y">
        {#each filtered as m, idx (m.id)}
          {@const ratio = m.target > 0 ? Math.min(1, m.progress / m.target) : 0}
          <div class="motion-item-in flex items-start gap-3 px-4 py-3.5" style:--stagger-i={idx}>
            <span
              class="flex items-center justify-center w-10 h-10 rounded-[12px] shrink-0 mt-0.5"
              class:save-pop={m.achieved}
              style:background={m.achieved ? 'var(--signal-fire-soft)' : 'var(--bg-well)'}
              style:color={m.achieved ? 'var(--signal-fire)' : 'var(--ink-tertiary)'}
            >
              <Icon name={m.achieved ? 'trophy-duotone' : 'medal-duotone'} size={20} />
            </span>

            <div class="flex-1 min-w-0 space-y-1.5">
              <div class="flex items-center justify-between gap-2">
                <span class="text-[14.5px] font-semibold">{m.title}</span>
                <span
                  class="tnum text-[12px] font-semibold shrink-0"
                  style:color={m.achieved ? 'var(--signal-exercise)' : 'var(--ink-tertiary)'}
                >
                  {m.achieved ? 'Conquistado' : `${m.progress}/${m.target}`}
                </span>
              </div>
              <p class="text-[12.5px]" style:color="var(--ink-secondary)">{m.subtitle}</p>
              <div class="h-1.5 w-full rounded-full overflow-hidden" style:background="var(--bg-well)">
                <div
                  class="motion-bar-x h-full w-full rounded-full"
                  style:transform="scaleX({ratio})"
                  style:background={m.achieved ? 'var(--signal-exercise)' : 'var(--accent)'}
                ></div>
              </div>
            </div>
          </div>
        {/each}
      </div>
    {/key}
  </div>
</GlassModalSheet>
