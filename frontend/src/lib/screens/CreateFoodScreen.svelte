<script lang="ts">
  import Icon from '../components/Icon.svelte';
  import MealSelectorPill from '../components/MealSelectorPill.svelte';
  import MorphButton from '../components/MorphButton.svelte';
  import SegmentedControl from '../components/SegmentedControl.svelte';
  import { app } from '../state/appState.svelte';
  import type { FoodItem } from '../types';
  import { fmtDec, fmtInt, normalizeText } from '../utils/format';

  let mode = $state<'food' | 'recipe'>('food');

  // Food fields
  let name = $state('');
  let brand = $state('');
  let barcode = $state('');
  let baseUnit = $state<'g' | 'ml'>('g');
  let servingLabel = $state('1 porção');
  let servingGrams = $state<number>(100);
  let kcal = $state<number>(0);
  let protein = $state<number>(0);
  let carbs = $state<number>(0);
  let fat = $state<number>(0);
  let shareCommunity = $state(false);

  // Recipe / Combo fields (F18, F19)
  let recipeKind = $state<'recipe' | 'combo'>('recipe');
  let recipeName = $state('');
  let servingsYield = $state<number>(2);
  let ingSearch = $state('');
  let ingredients = $state<Array<{ food: FoodItem; gramsTotal: number }>>([]);

  let errorMsg = $state('');
  let submitting = $state(false);

  $effect(() => {
    if (app.showCreateScreen) {
      mode = app.createInitialTab;
      barcode = app.createInitialBarcode;
      errorMsg = '';
    }
  });

  const matchingFoods = $derived.by(() => {
    const q = normalizeText(ingSearch);
    if (!q) return app.foodsCache.slice(0, 6);
    return app.foodsCache.filter((f) => normalizeText(f.name).includes(q)).slice(0, 6);
  });

  const recipeTotals = $derived.by(() => {
    let k = 0;
    let p = 0;
    let c = 0;
    let f = 0;
    for (const it of ingredients) {
      const r = it.gramsTotal / 100;
      k += it.food.kcalPer100 * r;
      p += it.food.proteinPer100 * r;
      c += it.food.carbsPer100 * r;
      f += it.food.fatPer100 * r;
    }
    const div = recipeKind === 'combo' ? 1 : Math.max(0.5, servingsYield);
    return {
      kcal: k / div,
      p: p / div,
      c: c / div,
      f: f / div
    };
  });

  function addIngredient(food: FoodItem) {
    const defG = food.servings[0]?.amountInBase ?? 100;
    ingredients = [...ingredients, { food, gramsTotal: defG }];
    ingSearch = '';
  }

  function removeIngredient(idx: number) {
    ingredients = ingredients.filter((_, i) => i !== idx);
  }

  function close() {
    app.showCreateScreen = false;
    app.createInitialBarcode = '';
  }

  async function submit() {
    errorMsg = '';
    submitting = true;
    try {
      if (mode === 'food') {
        if (!name.trim()) {
          errorMsg = 'Informe o nome do alimento.';
          return;
        }
        if (!(servingGrams > 0)) {
          errorMsg = 'Informe o peso da porção maior que zero.';
          return;
        }
        if (servingGrams > 5000) {
          errorMsg = `O peso da porção vai até 5.000 ${baseUnit}.`;
          return;
        }
        if (barcode.trim() && !/^\d{8,14}$/.test(barcode.trim())) {
          errorMsg = 'O código de barras tem de 8 a 14 números.';
          return;
        }
        await app.createCustomFoodAndAdd({
          name,
          brand,
          barcode,
          baseUnit,
          servingLabel,
          servingGrams: Number(servingGrams),
          kcalPerServing: Math.max(0, Number(kcal) || 0),
          proteinPerServing: Math.max(0, Number(protein) || 0),
          carbsPerServing: Math.max(0, Number(carbs) || 0),
          fatPerServing: Math.max(0, Number(fat) || 0),
          shareWithCommunity: shareCommunity,
          addToMealSlotId: app.targetMealSlot.id
        });
        name = '';
        brand = '';
        barcode = '';
        kcal = 0;
        protein = 0;
        carbs = 0;
        fat = 0;
      } else {
        if (!recipeName.trim()) {
          errorMsg = 'Informe o nome da receita ou combo.';
          return;
        }
        if (ingredients.length === 0) {
          errorMsg = 'Adicione pelo menos um ingrediente.';
          return;
        }
        if (ingredients.length > 40) {
          errorMsg = 'Uma receita pode ter até 40 ingredientes.';
          return;
        }
        if (ingredients.some((i) => !(i.gramsTotal > 0 && i.gramsTotal <= 10000))) {
          errorMsg = 'Informe o peso de cada ingrediente, até 10.000 g.';
          return;
        }
        await app.createRecipeAndOptionallyLog({
          kind: recipeKind,
          name: recipeName,
          servingsYield: recipeKind === 'combo' ? 1 : Math.max(0.5, Number(servingsYield) || 1),
          items: ingredients,
          logToMealSlotId: app.targetMealSlot.id
        });
        recipeName = '';
        ingredients = [];
      }
    } finally {
      submitting = false;
    }
  }
</script>

<!--
  07 · Cadastrar (Alimento / Receita) — LOCKED CONTRACT (AGENTS.md & grandfit.pen)
  - Top bar: Cancelar | Cadastrar | [Almoço ⌄] (ZERO duplicate "Salvar" button in top bar!)
  - Inline barcode scan button inside "Código de barras (opcional)"
  - STRICTLY 1 PRIMARY CTA AT BOTTOM: "Salvar e adicionar"
-->
{#if app.showCreateScreen}
  <div
    class="fixed inset-0 z-40 overflow-y-auto overscroll-contain"
    style:background="var(--bg-canvas)"
    role="dialog"
    aria-modal="true"
    aria-label="Cadastrar alimento ou receita"
  >
    <div
      class="w-full max-w-[430px] min-h-dvh mx-auto flex flex-col px-4"
      style:padding-top="max(12px, var(--sat))"
      style:padding-bottom="max(20px, var(--sab))"
    >
      <!-- Top Bar: Cancelar | Cadastrar | [Almoço ⌄] -->
      <header class="flex items-center justify-between gap-2 pb-4">
        <button
          type="button"
          onclick={close}
          class="pressable min-h-[44px] px-2 text-[15px] font-medium"
          style:color="var(--ink-secondary)"
        >
          Cancelar
        </button>

        <h1 class="text-[17px] font-bold tracking-[-0.015em]">Cadastrar</h1>

        <MealSelectorPill
          meals={app.meals}
          selectedId={app.targetMealSlot.id}
          onSelect={(id) => (app.targetMealSlotId = id)}
        />
      </header>

      <!-- Mode Switch: Alimento | Receita / Combo -->
      <div class="mb-4">
        <SegmentedControl
          options={[
            { value: 'food', label: 'Alimento' },
            { value: 'recipe', label: 'Receita / Combo' }
          ] as const}
          value={mode}
          onChange={(v) => (mode = v)}
          ariaLabel="Tipo de cadastro"
        />
      </div>

      {#if errorMsg}
        <div
          role="alert"
          class="mb-4 rounded-[14px] px-4 py-3 text-[13.5px] font-medium"
          style:background="var(--signal-over-soft)"
          style:color="var(--signal-over)"
        >
          {errorMsg}
        </div>
      {/if}

      <!-- Form Body -->
      <div class="flex-1 space-y-4">
        {#if mode === 'food'}
          <div class="ios-group p-4 space-y-3.5">
            <div>
              <label for="cf-name" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
                Nome do alimento
              </label>
              <input
                id="cf-name"
                type="text"
                bind:value={name}
                maxlength="160"
                placeholder="Ex.: Iogurte natural integral"
                class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
                style:background="var(--bg-canvas)"
              />
            </div>

            <div>
              <label for="cf-brand" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
                Marca (opcional)
              </label>
              <input
                id="cf-brand"
                type="text"
                bind:value={brand}
                placeholder="Ex.: Nestlé, Verde Campo..."
                class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
                style:background="var(--bg-canvas)"
              />
            </div>

            <!-- Código de barras (opcional) with inline camera button -->
            <div>
              <label for="cf-barcode" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
                Código de barras (opcional)
              </label>
              <div
                class="flex items-center gap-2 h-[48px] pl-3.5 pr-1.5 rounded-[14px] border"
                style:background="var(--bg-canvas)"
              >
                <input
                  id="cf-barcode"
                  type="text"
                  inputmode="numeric"
                  bind:value={barcode}
                  placeholder="789..."
                  class="tnum flex-1 min-w-0 bg-transparent border-0 text-[16px] focus:outline-none"
                />
                <button
                  type="button"
                  onclick={() => {
                    app.showCreateScreen = false;
                    app.openScannerForMeal(app.targetMealSlot.id);
                  }}
                  aria-label="Ler código de barras com a câmera"
                  class="pressable flex items-center justify-center w-10 h-10 rounded-[11px] shrink-0"
                  style:background="var(--accent-soft)"
                  style:color="var(--accent)"
                >
                  <Icon name="barcode-duotone" size={19} />
                </button>
              </div>
            </div>
          </div>

          <!-- Serving & Nutritional 2x2 Grid -->
          <div class="ios-group p-4 space-y-3.5">
            <div class="grid grid-cols-2 gap-3">
              <div>
                <label for="cf-srv-label" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
                  Porção
                </label>
                <input
                  id="cf-srv-label"
                  type="text"
                  bind:value={servingLabel}
                  placeholder="1 pote"
                  class="w-full h-[46px] px-3 rounded-[14px] border text-[16px]"
                  style:background="var(--bg-canvas)"
                />
              </div>
              <div>
                <label for="cf-srv-grams" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
                  Peso ({baseUnit})
                </label>
                <div class="flex gap-1.5">
                  <input
                    id="cf-srv-grams"
                    type="number"
                    inputmode="decimal"
                    min="1"
                    bind:value={servingGrams}
                    class="tnum flex-1 min-w-0 h-[46px] px-3 rounded-[14px] border text-[16px]"
                    style:background="var(--bg-canvas)"
                  />
                  <button
                    type="button"
                    onclick={() => (baseUnit = baseUnit === 'g' ? 'ml' : 'g')}
                    class="pressable w-11 h-[46px] rounded-[12px] text-[13.5px] font-semibold shrink-0"
                    style:background="var(--bg-well)"
                  >
                    {baseUnit}
                  </button>
                </div>
              </div>
            </div>

            <div class="grid grid-cols-2 gap-3 pt-1">
              <div>
                <label for="cf-kcal" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
                  Calorias (kcal)
                </label>
                <input
                  id="cf-kcal"
                  type="number"
                  inputmode="decimal"
                  min="0"
                  bind:value={kcal}
                  class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px] font-semibold"
                  style:background="var(--bg-canvas)"
                />
              </div>
              <div>
                <label for="cf-prot" class="block text-[13px] font-semibold mb-1.5" style:color="var(--macro-protein)">
                  Proteína (g)
                </label>
                <input
                  id="cf-prot"
                  type="number"
                  inputmode="decimal"
                  min="0"
                  step="0.1"
                  bind:value={protein}
                  class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px] font-semibold"
                  style:background="var(--bg-canvas)"
                />
              </div>
              <div>
                <label for="cf-carbs" class="block text-[13px] font-semibold mb-1.5" style:color="var(--macro-carb)">
                  Carboidratos (g)
                </label>
                <input
                  id="cf-carbs"
                  type="number"
                  inputmode="decimal"
                  min="0"
                  step="0.1"
                  bind:value={carbs}
                  class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px] font-semibold"
                  style:background="var(--bg-canvas)"
                />
              </div>
              <div>
                <label for="cf-fat" class="block text-[13px] font-semibold mb-1.5" style:color="var(--macro-fat)">
                  Gorduras (g)
                </label>
                <input
                  id="cf-fat"
                  type="number"
                  inputmode="decimal"
                  min="0"
                  step="0.1"
                  bind:value={fat}
                  class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px] font-semibold"
                  style:background="var(--bg-canvas)"
                />
              </div>
            </div>
          </div>

          <!-- Community Share Toggle -->
          <div class="ios-group px-4 py-3.5 flex items-center justify-between gap-3">
            <div>
              <span class="block text-[14.5px] font-semibold">Compartilhar com a comunidade</span>
              <span class="block text-[12px]" style:color="var(--ink-secondary)">
                Ajuda outros usuários a encontrarem este rótulo
              </span>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={shareCommunity}
              aria-label="Compartilhar alimento com a comunidade"
              onclick={() => (shareCommunity = !shareCommunity)}
              class="relative inline-flex items-center w-[50px] h-[30px] rounded-full shrink-0 p-0.5 transition-colors"
              style:background={shareCommunity ? 'var(--toggle-on)' : 'var(--bg-well)'}
            >
              <span
                class="block w-[26px] h-[26px] rounded-full shadow-sm transition-transform"
                style:background="#FFFFFF"
                style:transform={shareCommunity ? 'translateX(20px)' : 'translateX(0)'}
              ></span>
            </button>
          </div>
        {:else}
          <!-- F18 & F19: Receita composta ou Combo 1 toque -->
          <div class="ios-group p-4 space-y-3.5">
            <SegmentedControl
              options={[
                { value: 'recipe', label: 'Receita (porções)' },
                { value: 'combo', label: 'Combo (1 toque)' }
              ] as const}
              value={recipeKind}
              onChange={(v) => (recipeKind = v)}
              ariaLabel="Tipo de preparo"
            />

            <div>
              <label for="rec-name" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
                Nome {recipeKind === 'combo' ? 'do combo' : 'da receita'}
              </label>
              <input
                id="rec-name"
                type="text"
                bind:value={recipeName}
                maxlength="120"
                placeholder={recipeKind === 'combo' ? 'Ex.: Café reforçado padrão' : 'Ex.: Panqueca de aveia e banana'}
                class="w-full h-[48px] px-3.5 rounded-[14px] border text-[16px]"
                style:background="var(--bg-canvas)"
              />
            </div>

            {#if recipeKind === 'recipe'}
              <div class="motion-reveal-y">
                <label for="rec-yield" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
                  Rendimento (porções)
                </label>
                <input
                  id="rec-yield"
                  type="number"
                  inputmode="decimal"
                  min="1"
                  max="50"
                  bind:value={servingsYield}
                  class="tnum w-full h-[46px] px-3.5 rounded-[14px] border text-[16px]"
                  style:background="var(--bg-canvas)"
                />
              </div>
            {/if}
          </div>

          <!-- Ingredient Picker -->
          <div class="ios-group p-4 space-y-3">
            <label for="ing-search" class="block text-[13px] font-semibold" style:color="var(--ink-secondary)">
              Adicionar ingredientes
            </label>
            <input
              id="ing-search"
              type="search"
              bind:value={ingSearch}
              placeholder="Buscar ingrediente (ex.: aveia, banana)..."
              class="w-full h-[46px] px-3.5 rounded-[14px] border text-[16px]"
              style:background="var(--bg-canvas)"
            />

            <div class="flex flex-wrap gap-1.5">
              {#each matchingFoods as mf (mf.id)}
                <button
                  type="button"
                  onclick={() => addIngredient(mf)}
                  class="pressable inline-flex items-center gap-1 min-h-[36px] px-3 rounded-full text-[12.5px] font-semibold"
                  style:background="var(--bg-well)"
                >
                  <Icon name="plus-bold" size={11} />
                  <span>{mf.name}</span>
                </button>
              {/each}
            </div>

            {#if ingredients.length > 0}
              <ul class="divide-y border-t pt-1">
                {#each ingredients as item, idx (`${item.food.id}-${idx}`)}
                  <li class="motion-item-in flex items-center justify-between gap-2 py-2.5" style:--stagger-i={idx}>
                    <span class="text-[14px] font-medium wrap-break-word flex-1">{item.food.name}</span>
                    <div class="flex items-center gap-1.5 shrink-0">
                      <input
                        type="number"
                        inputmode="decimal"
                        min="1"
                        aria-label="Gramas de {item.food.name}"
                        bind:value={item.gramsTotal}
                        class="tnum w-[72px] h-[38px] px-2 rounded-[10px] border text-right text-[14px] font-semibold"
                        style:background="var(--bg-canvas)"
                      />
                      <span class="text-[12px]" style:color="var(--ink-tertiary)">{item.food.baseUnit}</span>
                      <button
                        type="button"
                        onclick={() => removeIngredient(idx)}
                        aria-label="Remover {item.food.name}"
                        class="flex items-center justify-center w-9 h-9 rounded-full"
                        style:color="var(--signal-over)"
                      >
                        <Icon name="trash-duotone" size={16} />
                      </button>
                    </div>
                  </li>
                {/each}
              </ul>

              <div
                class="rounded-[14px] px-3.5 py-2.5 flex items-center justify-between text-[13px]"
                style:background="var(--accent-soft)"
                style:color="var(--accent)"
              >
                <span class="font-semibold">
                  {recipeKind === 'combo' ? 'Total do combo' : 'Por porção'}
                </span>
                {#key recipeTotals.kcal}
                  <span class="motion-pop-value tnum font-bold">
                    {fmtInt(recipeTotals.kcal)} kcal · P {fmtDec(recipeTotals.p, 0)}g · C {fmtDec(recipeTotals.c, 0)}g · G {fmtDec(recipeTotals.f, 0)}g
                  </span>
                {/key}
              </div>
            {/if}
          </div>
        {/if}
      </div>

      <!-- STRICTLY 1 PRIMARY CTA AT BOTTOM -->
      <div class="pt-5">
        <MorphButton
          state={submitting ? 'loading' : 'idle'}
          onclick={submit}
          label="Salvar e adicionar"
          loadingLabel="Salvando..."
          successLabel="Salvo"
        />
      </div>
    </div>
  </div>
{/if}
