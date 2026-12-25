<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import MorphButton, { type MorphButtonState } from '../components/MorphButton.svelte';
  import { app } from '../state/appState.svelte';
  import { fmtDec, fmtInt, servingText } from '../utils/format';

  const food = $derived(app.portionFoodTarget);
  const entry = $derived(app.editingEntry);
  const open = $derived(food !== null || entry !== null);

  let selectedServingIdx = $state(0);
  let qty = $state(1);
  let qtyDir = $state<'up' | 'down'>('up');
  let qtyBumpKey = $state(0);
  let customGrams = $state(100);
  let useCustomGrams = $state(false);
  let submitState = $state<MorphButtonState>('idle');
  let closeTimer: ReturnType<typeof setTimeout> | null = null;

  $effect(() => {
    return () => {
      if (closeTimer) clearTimeout(closeTimer);
    };
  });

  $effect(() => {
    if (food) {
      const defIdx = Math.max(0, food.servings.findIndex((s) => s.isDefault));
      selectedServingIdx = defIdx;
      qty = 1;
      qtyBumpKey = 0;
      customGrams = food.servings[defIdx]?.amountInBase ?? 100;
      useCustomGrams = false;
      submitState = 'idle';
    } else if (entry) {
      qty = entry.quantity;
      qtyBumpKey = 0;
      customGrams = Math.round(entry.gramsTotal);
      useCustomGrams = true;
      submitState = 'idle';
    }
  });

  function stepQty(delta: number) {
    const next = Math.min(20, Math.max(0.5, Math.round((qty + delta) * 10) / 10));
    if (next === qty) return;
    qtyDir = delta > 0 ? 'up' : 'down';
    qty = next;
    qtyBumpKey += 1;
  }

  function setFractionQty(target: number) {
    if (target === qty) return;
    qtyDir = target > qty ? 'up' : 'down';
    qty = target;
    qtyBumpKey += 1;
  }

  const fractionPresets = [0.5, 1, 1.5, 2, 3] as const;

  const activeGrams = $derived.by(() => {
    if (food) {
      if (useCustomGrams) return Math.max(1, customGrams);
      const srv = food.servings[selectedServingIdx];
      return Math.max(1, Math.round((srv?.amountInBase ?? 100) * qty * 10) / 10);
    }
    return Math.max(1, customGrams);
  });

  const computedNutrition = $derived.by(() => {
    if (food) {
      const r = activeGrams / 100;
      return {
        kcal: food.kcalPer100 * r,
        p: food.proteinPer100 * r,
        c: food.carbsPer100 * r,
        f: food.fatPer100 * r,
        fib: food.fiberPer100 * r
      };
    }
    if (entry) {
      const s = activeGrams / Math.max(entry.gramsTotal, 0.01);
      return {
        kcal: entry.kcal * s,
        p: entry.proteinG * s,
        c: entry.carbsG * s,
        f: entry.fatG * s,
        fib: entry.fiberG * s
      };
    }
    return { kcal: 0, p: 0, c: 0, f: 0, fib: 0 };
  });

  function close() {
    if (closeTimer) {
      clearTimeout(closeTimer);
      closeTimer = null;
    }
    submitState = 'idle';
    app.portionFoodTarget = null;
    app.editingEntry = null;
  }

  async function confirm() {
    if (submitState !== 'idle') return;
    submitState = 'loading';
    try {
      if (food) {
        const srv = food.servings[selectedServingIdx];
        const label = useCustomGrams
          ? `${activeGrams} ${food.baseUnit}`
          : qty === 1 && srv
            ? servingText(srv.label)
            : `${fmtDec(qty, qty % 1 === 0 ? 0 : 1)}× ${srv ? servingText(srv.label) : food.baseUnit}`;
        await app.addFoodToMeal(food, {
          mealSlotId: app.targetMealSlot.id,
          gramsTotal: activeGrams,
          servingLabel: label,
          quantity: useCustomGrams ? 1 : qty
        });
      } else if (entry) {
        await app.updateEntryPortion(
          entry,
          `${Math.round(activeGrams)} g`,
          Math.max(0.1, Math.round((activeGrams / Math.max(entry.gramsTotal / Math.max(entry.quantity, 0.1), 1)) * 10) / 10),
          activeGrams
        );
      }
      submitState = 'success';
      closeTimer = setTimeout(() => {
        close();
      }, 210);
    } catch {
      submitState = 'idle';
    }
  }
</script>

<GlassModalSheet
  {open}
  title={food?.name ?? entry?.foodName ?? 'Porção'}
  subtitle={food
    ? `${food.brand ? `${food.brand} · ` : ''}${food.isVerified ? 'Tabela verificada' : 'Comunidade / pessoal'}`
    : 'Ajustar quantidade'}
  onClose={close}
>
  <!-- Live calculated nutrition strip -->
  <div class="rounded-[18px] p-4 mb-4 space-y-3" style:background="var(--bg-well)">
    <div class="flex items-baseline justify-between">
      <span class="text-[13px] font-medium" style:color="var(--ink-secondary)">Total da porção</span>
      <span class="tnum text-[26px] font-bold tracking-[-0.03em]">
        {fmtInt(computedNutrition.kcal)}
        <span class="text-[13px] font-medium" style:color="var(--ink-secondary)">kcal</span>
      </span>
    </div>
    <div class="grid grid-cols-3 gap-2 text-center pt-2 border-t">
      <div>
        <span class="block text-[11px]" style:color="var(--ink-secondary)">Proteína</span>
        <span class="tnum text-[14.5px] font-bold" style:color="var(--macro-protein)">
          {fmtDec(computedNutrition.p, 1)} g
        </span>
      </div>
      <div>
        <span class="block text-[11px]" style:color="var(--ink-secondary)">Carbo</span>
        <span class="tnum text-[14.5px] font-bold" style:color="var(--macro-carb)">
          {fmtDec(computedNutrition.c, 1)} g
        </span>
      </div>
      <div>
        <span class="block text-[11px]" style:color="var(--ink-secondary)">Gordura</span>
        <span class="tnum text-[14.5px] font-bold" style:color="var(--macro-fat)">
          {fmtDec(computedNutrition.f, 1)} g
        </span>
      </div>
    </div>
  </div>

  <!-- Brazilian Household Measures Selector (F05) -->
  {#if food && food.servings.length > 0}
    <div class="space-y-2 mb-4">
      <p class="text-[13px] font-semibold" style:color="var(--ink-secondary)">Medidas caseiras</p>
      <div class="flex flex-wrap gap-2">
        {#each food.servings as srv, idx (srv.id)}
          {@const active = !useCustomGrams && selectedServingIdx === idx}
          <button
            type="button"
            onclick={() => {
              selectedServingIdx = idx;
              useCustomGrams = false;
              customGrams = Math.round(srv.amountInBase * qty);
            }}
            class="pressable min-h-[40px] px-3.5 rounded-full text-[13px] font-semibold"
            style:background={active ? 'var(--accent-fill)' : 'var(--bg-surface)'}
            style:color={active ? 'var(--on-accent)' : 'var(--ink-primary)'}
            style:border={active ? '1px solid transparent' : '1px solid var(--line-hairline)'}
          >
            {servingText(srv.label)}
          </button>
        {/each}
        <button
          type="button"
          onclick={() => (useCustomGrams = true)}
          class="pressable min-h-[40px] px-3.5 rounded-full text-[13px] font-semibold"
          style:background={useCustomGrams ? 'var(--accent-fill)' : 'var(--bg-surface)'}
          style:color={useCustomGrams ? 'var(--on-accent)' : 'var(--ink-primary)'}
          style:border={useCustomGrams ? '1px solid transparent' : '1px solid var(--line-hairline)'}
        >
          Em {food.baseUnit}
        </button>
      </div>
    </div>
  {/if}

  <!-- Quantity Stepper (Watermelon UI `pop-stepper` ported natively) or Direct Grams -->
  {#if food && !useCustomGrams}
    <div class="space-y-2 mb-4">
      <p class="text-[13px] font-semibold" style:color="var(--ink-secondary)">Quantidade</p>
      <div class="flex items-center justify-between gap-3 rounded-[16px] p-2 border" style:background="var(--bg-surface)">
        <button
          type="button"
          onclick={() => stepQty(-0.5)}
          disabled={qty <= 0.5}
          aria-label="Diminuir quantidade"
          class="stepper-btn flex items-center justify-center w-11 h-11 rounded-[12px] disabled:opacity-40"
          style:background="var(--bg-well)"
        >
          <Icon name="minus-bold" size={16} />
        </button>
        <div class="text-center min-w-[84px]">
          {#key qtyBumpKey}
            <span
              class="tnum inline-block text-[24px] font-bold leading-tight"
              class:pop-up={qtyBumpKey > 0 && qtyDir === 'up'}
              class:pop-down={qtyBumpKey > 0 && qtyDir === 'down'}
            >
              {fmtDec(qty, qty % 1 === 0 ? 0 : 1)}
            </span>
          {/key}
          <span class="block text-[12px] tnum" style:color="var(--ink-secondary)">
            {Math.round(activeGrams)} {food.baseUnit}
          </span>
        </div>
        <button
          type="button"
          onclick={() => stepQty(0.5)}
          disabled={qty >= 20}
          aria-label="Aumentar quantidade"
          class="stepper-btn flex items-center justify-center w-11 h-11 rounded-[12px] disabled:opacity-40"
          style:background="var(--bg-well)"
        >
          <Icon name="plus-bold" size={16} />
        </button>
      </div>

      <!-- Watermelon `fractional-picker` quick fractional snap bar inside the same Quantity region -->
      <div class="grid grid-cols-5 gap-1.5" role="group" aria-label="Atalhos de fração de porção">
        {#each fractionPresets as preset (preset)}
          {@const active = qty === preset}
          <button
            type="button"
            onclick={() => setFractionQty(preset)}
            aria-pressed={active}
            class="pressable tnum min-h-[36px] rounded-[11px] text-[13px] font-semibold transition-all duration-200"
            style:background={active ? 'var(--accent-soft)' : 'var(--bg-well)'}
            style:color={active ? 'var(--accent)' : 'var(--ink-secondary)'}
            style:transform={active ? 'scale(1.03)' : 'scale(1)'}
          >
            {fmtDec(preset, preset % 1 === 0 ? 0 : 1)}
          </button>
        {/each}
      </div>
    </div>
  {:else}
    <div class="space-y-2 mb-4">
      <label for="grams-input" class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
        Quantidade em {food?.baseUnit ?? 'g'}
      </label>
      <div class="flex items-center gap-2">
        <input
          id="grams-input"
          type="number"
          inputmode="decimal"
          min="1"
          max="5000"
          step="5"
          bind:value={customGrams}
          class="tnum flex-1 h-[48px] px-4 rounded-[14px] border text-[16px] font-semibold"
          style:background="var(--bg-surface)"
        />
        {#each [50, 100, 150, 200] as preset (preset)}
          <button
            type="button"
            onclick={() => (customGrams = preset)}
            class="pressable min-h-[44px] px-3 rounded-[12px] text-[13px] font-semibold tnum"
            style:background={customGrams === preset ? 'var(--accent-soft)' : 'var(--bg-well)'}
            style:color={customGrams === preset ? 'var(--accent)' : 'var(--ink-secondary)'}
          >
            {preset}
          </button>
        {/each}
      </div>
    </div>
  {/if}

  <!-- F12: Report Nutritional Discrepancy -->
  {#if food}
    <div class="flex justify-end">
      <button
        type="button"
        onclick={() => {
          const target = food;
          close();
          app.reportFoodTarget = target;
        }}
        class="pressable inline-flex items-center gap-1.5 min-h-[36px] px-2.5 text-[12.5px] font-medium"
        style:color="var(--ink-secondary)"
      >
        <Icon name="flag-duotone" size={14} />
        <span>Reportar erro nutricional</span>
      </button>
    </div>
  {/if}

  {#snippet footer()}
    <MorphButton
      state={submitState}
      onclick={confirm}
      label={food ? `Adicionar em ${app.targetMealSlot.name}` : 'Salvar porção'}
      loadingLabel="Salvando..."
      successLabel={food ? 'Adicionado' : 'Salvo'}
    />
  {/snippet}
</GlassModalSheet>

<style>
  .stepper-btn {
    transition: transform 140ms var(--ease-apple), opacity 140ms var(--ease-apple);
  }
  .stepper-btn:active:not(:disabled) {
    transform: scale(0.91);
  }

  .pop-up {
    animation: popStepUp 250ms var(--ease-spring) both;
    will-change: transform;
  }

  .pop-down {
    animation: popStepDown 230ms var(--ease-apple) both;
    will-change: transform;
  }

  @keyframes popStepUp {
    0% {
      transform: scale(1) translateY(0);
    }
    40% {
      transform: scale(1.16) translateY(-2px);
      color: var(--accent);
    }
    100% {
      transform: scale(1) translateY(0);
    }
  }

  @keyframes popStepDown {
    0% {
      transform: scale(1) translateY(0);
    }
    40% {
      transform: scale(0.9) translateY(2px);
    }
    100% {
      transform: scale(1) translateY(0);
    }
  }
</style>
