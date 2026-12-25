<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import { app } from '../state/appState.svelte';
  import { fmtInt } from '../utils/format';

  const pct = $derived(
    app.diary.waterTargetMl > 0
      ? Math.min(100, Math.round((app.diary.waterMl / app.diary.waterTargetMl) * 100))
      : 0
  );
</script>

<!-- F20: Detalhes e atalhos de hidratação -->
<GlassModalSheet
  open={app.showWaterSheet}
  title="Hidratação"
  subtitle="Meta diária: {fmtInt(app.diary.waterTargetMl)} ml"
  onClose={() => (app.showWaterSheet = false)}
>
  <div class="space-y-5">
    <div class="rounded-[18px] p-4 space-y-2.5 text-center" style:background="var(--signal-water-soft)">
      <span class="tnum text-[34px] font-bold" style:color="var(--signal-water)">
        {fmtInt(app.diary.waterMl)} <span class="text-[15px] font-semibold">ml</span>
      </span>
      <div class="h-2 w-full rounded-full overflow-hidden bg-white/50 dark:bg-black/25">
        <div
          class="h-full rounded-full"
          style:width="{pct}%"
          style:background="var(--signal-water)"
          style="transition: width 260ms var(--ease-apple);"
        ></div>
      </div>
      <p class="tnum text-[13px] font-semibold" style:color="var(--signal-water)">
        {pct}% da meta diária
      </p>
    </div>

    <div class="grid grid-cols-3 gap-2.5">
      {#each [200, 250, 500] as amount (amount)}
        <button
          type="button"
          onclick={() => app.addWater(amount)}
          class="pressable min-h-[52px] rounded-[14px] text-[15px] font-semibold tnum"
          style:background="var(--bg-surface)"
          style:border="1px solid var(--line-hairline)"
        >
          +{amount} ml
        </button>
      {/each}
    </div>

    {#if app.diary.waterMl > 0}
      <button
        type="button"
        onclick={() => app.addWater(-250)}
        class="pressable w-full min-h-[44px] rounded-[14px] text-[14px] font-semibold"
        style:background="var(--bg-well)"
        style:color="var(--ink-secondary)"
      >
        Corrigir (-250 ml)
      </button>
    {/if}
  </div>
</GlassModalSheet>
