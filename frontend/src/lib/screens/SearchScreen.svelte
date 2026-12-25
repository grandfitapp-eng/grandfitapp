<script lang="ts">
  import Icon from '../components/Icon.svelte';
  import MealSelectorPill from '../components/MealSelectorPill.svelte';
  import { app, type SearchScope } from '../state/appState.svelte';
  import type { FoodItem, Recipe } from '../types';
  import { fmtInt, servingText } from '../utils/format';

  const scopes: Array<{ id: SearchScope; label: string }> = [
    { id: 'all', label: 'Todos' },
    { id: 'recent', label: 'Recentes' },
    { id: 'frequent', label: 'Mais usados' },
    { id: 'favorites', label: 'Favoritos' },
    { id: 'recipes', label: 'Receitas' }
  ];

  // Multi-select batch state (Bloco B)
  let selectedIds = $state<string[]>([]);

  // Watermelon UI `inline-action` momentary confirmation state (prevents accidental double-taps)
  let confirmedIds = $state<Record<string, boolean>>({});
  const confirmTimers = new Map<string, ReturnType<typeof setTimeout>>();

  $effect(() => {
    return () => {
      for (const timer of confirmTimers.values()) clearTimeout(timer);
      confirmTimers.clear();
    };
  });

  function triggerInlineConfirm(key: string) {
    const prev = confirmTimers.get(key);
    if (prev) clearTimeout(prev);
    confirmedIds = { ...confirmedIds, [key]: true };
    const timer = setTimeout(() => {
      const next = { ...confirmedIds };
      delete next[key];
      confirmedIds = next;
      confirmTimers.delete(key);
    }, 650);
    confirmTimers.set(key, timer);
  }

  async function quickAddFood(food: FoodItem) {
    if (confirmedIds[food.id]) return;
    triggerInlineConfirm(food.id);
    await app.addFoodToMeal(food);
  }

  async function quickAddRecipe(rec: Recipe) {
    const key = `rec:${rec.id}`;
    if (confirmedIds[key]) return;
    triggerInlineConfirm(key);
    await app.logRecipeToMeal(rec, app.targetMealSlot.id, 1);
  }

  function isSelected(id: string): boolean {
    return selectedIds.includes(id);
  }

  function toggleSelect(id: string) {
    if (selectedIds.includes(id)) {
      selectedIds = selectedIds.filter((x) => x !== id);
    } else {
      selectedIds = [...selectedIds, id];
    }
  }

  function defaultFoodKcal(food: FoodItem): number {
    const defServing = food.servings.find((s) => s.isDefault) ?? food.servings[0];
    const grams = defServing?.amountInBase ?? 100;
    return Math.round((food.kcalPer100 * grams) / 100);
  }

  const selectedFoods = $derived.by(() => {
    const byId = new Map<string, FoodItem>();
    for (const f of app.foodsCache) byId.set(f.id, f);
    for (const f of app.searchResults) byId.set(f.id, f);
    return selectedIds.map((id) => byId.get(id)).filter((f): f is FoodItem => Boolean(f));
  });

  const selectedTotalKcal = $derived(
    selectedFoods.reduce((acc, f) => acc + defaultFoodKcal(f), 0)
  );

  async function submitBatch() {
    if (selectedFoods.length === 0) return;
    const batch = [...selectedFoods];
    selectedIds = [];
    await app.addFoodsBatchToMeal(batch, app.targetMealSlot.id);
  }

  function applyHistoryTerm(term: string) {
    app.setSearchScope('all');
    app.setSearchQuery(term);
  }
</script>

<!--
  03 · Buscar & Adicionar (LOCKED v2 — AGENTS.md)
  - Contextual view with Back button (←) + title "Buscar" + interactive MealSelectorPill ("Almoço ⌄")
  - ONE unified Apple Liquid Glass Search Bar with "Escanear" integrated on trailing edge
  - 5 clean non-clipping filters: Todos | Recentes | Mais usados | Favoritos | Receitas
  - Clickable recent search history pills
  - Multi-select checkboxes with floating batch CTA ("Adicionar N itens em Almoço") + instant "+"
  - Progressive disclosure footer: "Não encontrou? + Criar alimento"
-->
<section aria-label="Buscar alimentos" class="space-y-3.5 pb-24">
  <!-- Header -->
  <header class="flex items-center justify-between gap-2 pt-1">
    <div class="flex items-center gap-2 shrink-0">
      <button
        type="button"
        onclick={() => app.closeSearch()}
        aria-label="Voltar"
        class="pressable flex items-center justify-center w-[44px] h-[44px] rounded-full border shrink-0"
        style:background="var(--bg-surface)"
        style:color="var(--ink-primary)"
        style:border-color="var(--line-hairline)"
      >
        <Icon name="arrow-left-bold" size={17} />
      </button>
      <h1 class="text-[26px] font-bold tracking-[-0.03em] leading-tight">Buscar</h1>
    </div>

    <MealSelectorPill
      meals={app.meals}
      selectedId={app.targetMealSlot.id}
      onSelect={(id) => {
        app.targetMealSlotId = id;
        if (app.searchScope === 'recent') void app.runSearch(app.searchQuery, 'recent');
      }}
    />
  </header>

  <!-- Unified Liquid Glass Search Bar (`command-search` focus elevation + trailing "Escanear") -->
  <div class="glass-surface search-command-bar flex items-center gap-2 rounded-full pl-4 pr-1.5 h-[54px]">
    <span style:color="var(--ink-secondary)">
      <Icon name="magnifying-glass-duotone" size={20} />
    </span>

    <label for="food-search-input" class="sr-only">Buscar alimento ou marca</label>
    <input
      id="food-search-input"
      type="search"
      value={app.searchQuery}
      oninput={(e) => app.setSearchQuery(e.currentTarget.value)}
      placeholder="Buscar alimento ou marca..."
      autocomplete="off"
      class="flex-1 min-w-0 bg-transparent border-0 text-[16px] placeholder:opacity-60 focus:outline-none [&::-webkit-search-cancel-button]:hidden"
    />

    {#if app.searchQuery}
      <button
        type="button"
        onclick={() => app.setSearchQuery('')}
        aria-label="Limpar busca"
        class="flex items-center justify-center w-8 h-8 rounded-full shrink-0"
        style:color="var(--ink-tertiary)"
      >
        <Icon name="x-bold" size={13} />
      </button>
    {/if}

    <button
      type="button"
      onclick={() => app.openScannerForMeal(app.targetMealSlot.id)}
      aria-label="Escanear código de barras"
      class="pressable inline-flex items-center gap-1.5 h-[42px] min-h-[44px] px-3.5 rounded-full text-[13.5px] font-semibold shrink-0"
      style:background="var(--accent-soft)"
      style:color="var(--accent)"
    >
      <Icon name="barcode-duotone" size={18} />
      <span>Escanear</span>
    </button>
  </div>

  <!-- 5 Clean Filter Pills (Watermelon `filter-disclosure` tactile active state) -->
  <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar pb-0.5" role="tablist" aria-label="Filtros de alimentos">
    {#each scopes as sc (sc.id)}
      {@const active = app.searchScope === sc.id}
      <button
        type="button"
        role="tab"
        aria-selected={active}
        onclick={() => app.setSearchScope(sc.id)}
        class="pressable min-h-[38px] px-3 rounded-full text-[13px] font-semibold shrink-0 transition-all duration-200"
        style:background={active ? 'var(--ink-primary)' : 'var(--bg-surface)'}
        style:color={active ? 'var(--bg-surface)' : 'var(--ink-secondary)'}
        style:border={active ? '1px solid transparent' : '1px solid var(--line-hairline)'}
        style:transform={active ? 'scale(1.02)' : 'scale(1)'}
      >
        {sc.label}
      </button>
    {/each}
  </div>

  <!-- Recent Search Terms (clickable quick fill with crisp reveal) -->
  {#if !app.searchQuery && app.recentSearchTerms.length > 0 && app.searchScope !== 'recipes'}
    <div class="motion-reveal-y flex items-center gap-1.5 flex-wrap">
      {#each app.recentSearchTerms as term (term)}
        <button
          type="button"
          onclick={() => applyHistoryTerm(term)}
          class="pressable inline-flex items-center gap-1.5 min-h-[34px] px-3 rounded-full text-[12.5px] font-medium"
          style:background="var(--bg-well)"
          style:color="var(--ink-secondary)"
        >
          <Icon name="clock-counter-clockwise-duotone" size={14} />
          <span>{term}</span>
        </button>
      {/each}
    </div>
  {/if}

  <!-- Recipes & Combos tab or section -->
  {#if app.searchScope === 'recipes'}
    <div class="ios-group overflow-hidden">
      {#if app.recipes.length === 0}
        <div class="px-5 py-8 text-center space-y-2">
          <p class="text-[15px] font-semibold">Nenhuma receita ou combo salvo</p>
          <p class="text-[13.5px]" style:color="var(--ink-secondary)">
            Monte suas refeições recorrentes para lançar em 1 toque.
          </p>
          <button
            type="button"
            onclick={() => app.openCreateFood({ tab: 'recipe' })}
            class="pressable inline-flex items-center gap-1.5 mt-2 min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold"
            style:background="var(--accent-fill)"
            style:color="var(--on-accent)"
          >
            <Icon name="plus-bold" size={13} />
            <span>Criar receita ou combo</span>
          </button>
        </div>
      {:else}
        <div class="divide-y">
          {#each app.recipes as rec (rec.id)}
            {@const recConfirmed = Boolean(confirmedIds[`rec:${rec.id}`])}
            <div class="flex items-center justify-between gap-3 px-4 py-3">
              <div class="min-w-0 flex-1">
                <div class="flex items-center gap-1.5">
                  <span class="text-[15px] font-semibold wrap-break-word">{rec.name}</span>
                  <span
                    class="text-[11px] font-semibold px-2 py-0.5 rounded-full shrink-0"
                    style:background="var(--accent-soft)"
                    style:color="var(--accent)"
                  >
                    {rec.kind === 'combo' ? 'Combo' : 'Receita'}
                  </span>
                </div>
                <p class="tnum text-[12.5px] mt-0.5" style:color="var(--ink-secondary)">
                  {fmtInt(rec.kcalPerServing)} kcal · P {Math.round(rec.proteinPerServing)} g · {rec.items.length} itens
                </p>
              </div>
              <div class="flex items-center gap-1 shrink-0">
                <button
                  type="button"
                  onclick={() => app.deleteRecipe(rec.id)}
                  aria-label="Excluir {rec.name}"
                  class="pressable flex items-center justify-center w-10 h-10 min-w-[44px] min-h-[44px] rounded-full"
                  style:color="var(--ink-tertiary)"
                >
                  <Icon name="trash-duotone" size={16} />
                </button>
                <button
                  type="button"
                  onclick={() => quickAddRecipe(rec)}
                  aria-label="Adicionar {rec.name} em {app.targetMealSlot.name}"
                  class="pressable flex items-center justify-center w-11 h-11 min-w-[44px] min-h-[44px] rounded-full transition-colors"
                  style:background={recConfirmed ? 'var(--signal-success-soft)' : 'var(--accent-soft)'}
                  style:color={recConfirmed ? 'var(--signal-success)' : 'var(--accent)'}
                >
                  {#key recConfirmed}
                    <span class="inline-action-icon inline-flex">
                      <Icon name={recConfirmed ? 'check-bold' : 'plus-bold'} size={15} />
                    </span>
                  {/key}
                </button>
              </div>
            </div>
          {/each}
        </div>
      {/if}
    </div>
  {:else}
    <!-- Contextual Section Header -->
    {#if app.searchResults.length > 0}
      {#key `${app.searchScope}-${app.searchQuery ? 'q' : 'all'}`}
        <div class="motion-reveal-y flex items-center justify-between px-1">
          <h2 class="text-[13.5px] font-semibold" style:color="var(--ink-secondary)">
            {#if app.searchQuery}
              Resultados para "{app.searchQuery}"
            {:else if app.searchScope === 'recent'}
              Recentes · {app.targetMealSlot.name}
            {:else if app.searchScope === 'frequent'}
              Mais usados por você
            {:else if app.searchScope === 'favorites'}
              Seus favoritos
            {:else}
              Catálogo TACO & alimentos
            {/if}
          </h2>
          <span class="text-[12px]" style:color="var(--ink-tertiary)">
            {selectedIds.length === 0
              ? 'Marque vários'
              : selectedIds.length === 1
                ? '1 selecionado'
                : `${selectedIds.length} selecionados`}
          </span>
        </div>
      {/key}
    {/if}

    <!-- Clean Results List with Multi-Select Checkboxes -->
    <div class="ios-group overflow-hidden">
      {#if app.searchResults.length === 0}
        <div class="px-5 py-8 text-center space-y-2.5">
          <p class="text-[15px] font-semibold">
            {#if app.searchLoading}
              Buscando alimentos...
            {:else if app.searchQuery.trim()}
              Nenhum resultado para "{app.searchQuery.trim()}"
            {:else if app.searchScope === 'favorites'}
              Nenhum alimento favorito ainda
            {:else if app.searchScope === 'recent'}
              Nenhum registro recente nesta refeição
            {:else if app.searchScope === 'frequent'}
              Seus alimentos mais usados vão aparecer aqui
            {:else}
              Nenhum alimento encontrado
            {/if}
          </p>
          <p class="text-[13.5px]" style:color="var(--ink-secondary)">
            {#if app.searchQuery.trim()}
              Tente outro termo, leia o código de barras ou cadastre o item abaixo.
            {:else if app.searchScope !== 'all'}
              Explore todo o catálogo brasileiro para adicionar seu próximo item.
            {:else}
              Leia o código de barras ou cadastre o alimento abaixo.
            {/if}
          </p>
          {#if !app.searchLoading && (app.searchQuery.trim() || app.searchScope !== 'all')}
            <button
              type="button"
              onclick={() => {
                app.setSearchQuery('');
                app.setSearchScope('all');
              }}
              class="pressable inline-flex items-center justify-center min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold"
              style:background="var(--accent-soft)"
              style:color="var(--accent)"
            >
              {app.searchQuery.trim() ? 'Limpar busca' : 'Ver catálogo completo'}
            </button>
          {/if}
        </div>
      {:else}
        <ul class="divide-y">
          {#each app.searchResults as food (food.id)}
            {@const defServing = food.servings.find((s) => s.isDefault) ?? food.servings[0]}
            {@const kcal = defaultFoodKcal(food)}
            {@const servingLabel = defServing ? servingText(defServing.label) : `100 ${food.baseUnit}`}
            {@const checked = isSelected(food.id)}
            {@const isAdded = Boolean(confirmedIds[food.id])}
            <li class="flex items-center gap-1 pl-1.5 pr-3 py-2.5">
              <!-- Multi-select Checkbox -->
              <button
                type="button"
                role="checkbox"
                aria-checked={checked}
                aria-label="Selecionar {food.name} para adicionar em lote"
                onclick={() => toggleSelect(food.id)}
                class="pressable flex items-center justify-center w-10 h-10 min-w-[44px] min-h-[44px] rounded-full shrink-0"
                style:color={checked ? 'var(--accent)' : 'var(--ink-tertiary)'}
              >
                <Icon name={checked ? 'check-square-duotone' : 'square-duotone'} size={21} />
              </button>

              <!-- Tap food to customize portion or report -->
              <button
                type="button"
                onclick={() => (app.portionFoodTarget = food)}
                class="pressable flex-1 min-w-0 text-left min-h-[44px] py-0.5"
              >
                <span class="flex items-center gap-1.5">
                  <span class="text-[15px] font-semibold leading-snug wrap-break-word">{food.name}</span>
                  {#if food.isVerified}
                    <span
                      class="shrink-0"
                      style:color="var(--accent)"
                      title="Tabela verificada (TACO/TBCA)"
                    >
                      <Icon name="shield-check-duotone" size={15} />
                    </span>
                  {/if}
                </span>
                <span class="tnum block text-[12.5px] wrap-break-word mt-0.5" style:color="var(--ink-secondary)">
                  {food.brand ? `${food.brand} · ` : ''}{servingLabel} · {fmtInt(kcal)} kcal
                </span>
              </button>

              <!-- Favorite toggle (F11 · Watermelon `save-toggle`) -->
              <button
                type="button"
                onclick={() => app.toggleFavorite(food)}
                aria-label={food.isFavorite
                  ? `Remover ${food.name} dos favoritos`
                  : `Favoritar ${food.name}`}
                aria-pressed={food.isFavorite}
                class="pressable flex items-center justify-center w-10 h-10 min-w-[44px] min-h-[44px] rounded-full shrink-0 transition-colors"
                style:color={food.isFavorite ? 'var(--meal-breakfast)' : 'var(--ink-tertiary)'}
              >
                {#key food.isFavorite}
                  <span class="save-pop inline-flex">
                    <Icon name={food.isFavorite ? 'star-fill' : 'star-duotone'} size={18} />
                  </span>
                {/key}
              </button>

              <!-- Instant Quick-Add (+) with Watermelon UI `inline-action` check confirmation -->
              <button
                type="button"
                onclick={() => quickAddFood(food)}
                aria-label="Adicionar {food.name} em {app.targetMealSlot.name}"
                class="pressable flex items-center justify-center w-11 h-11 min-w-[44px] min-h-[44px] rounded-full shrink-0 transition-colors"
                style:background={isAdded ? 'var(--signal-success-soft)' : 'var(--accent-soft)'}
                style:color={isAdded ? 'var(--signal-success)' : 'var(--accent)'}
              >
                {#key isAdded}
                  <span class="inline-action-icon inline-flex">
                    <Icon name={isAdded ? 'check-bold' : 'plus-bold'} size={16} />
                  </span>
                {/key}
              </button>
            </li>
          {/each}
        </ul>
      {/if}
    </div>
  {/if}

  <!-- Progressive Disclosure Footer: "Não encontrou? + Criar alimento" -->
  <div class="ios-group px-4 py-3.5 flex items-center justify-between gap-3">
    <div class="min-w-0">
      <p class="text-[14.5px] font-semibold">Não encontrou?</p>
      <p class="text-[12.5px]" style:color="var(--ink-secondary)">
        Cadastre um alimento ou monte uma receita.
      </p>
    </div>
    <button
      type="button"
      onclick={() => app.openCreateFood()}
      class="pressable inline-flex items-center gap-1.5 min-h-[44px] px-4 rounded-full text-[13.5px] font-semibold shrink-0"
      style:background="var(--accent-fill)"
      style:color="var(--on-accent)"
    >
      <Icon name="plus-bold" size={13} />
      <span>Criar alimento</span>
    </button>
  </div>
</section>

<!-- Floating Multi-Select Batch Action Bar (Watermelon `floating-disclosure`) -->
{#if selectedFoods.length > 0}
  <div
    class="fixed inset-x-0 bottom-0 z-40 flex justify-center px-4 pointer-events-none"
    style:padding-bottom="max(14px, var(--sab))"
  >
    <div class="motion-float-up pointer-events-auto w-full max-w-[398px] flex items-center gap-2">
      <button
        type="button"
        onclick={() => (selectedIds = [])}
        aria-label="Limpar seleção múltipla"
        class="glass-surface pressable flex items-center justify-center w-[52px] h-[52px] rounded-full shrink-0"
        style:color="var(--ink-primary)"
      >
        <Icon name="x-bold" size={15} />
      </button>
      <button
        type="button"
        onclick={submitBatch}
        class="pressable flex-1 h-[52px] px-5 rounded-full text-[14.5px] font-bold flex items-center justify-center gap-2 tnum shadow-lg"
        style:background="var(--accent-fill)"
        style:color="var(--on-accent)"
      >
        <Icon name="plus-bold" size={14} />
        {#key selectedFoods.length}
          <span class="motion-pop-value inline-block">
            Adicionar {selectedFoods.length} {selectedFoods.length === 1 ? 'item' : 'itens'} em {app.targetMealSlot.name} · {fmtInt(selectedTotalKcal)} kcal
          </span>
        {/key}
      </button>
    </div>
  </div>
{/if}
