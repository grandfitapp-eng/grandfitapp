<script lang="ts">
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import MorphButton, { type MorphButtonState } from '../components/MorphButton.svelte';
  import SplitAccordion from '../components/SplitAccordion.svelte';
  import { app } from '../state/appState.svelte';
  import { todayIso } from '../utils/format';

  let weightKg = $state<number>(78.4);
  let sliderBaseKg = $state<number>(78.4);
  let logDate = $state<string>(todayIso());
  let showMeasures = $state(false);
  let waistCm = $state<string>('');
  let hipCm = $state<string>('');
  let armCm = $state<string>('');
  let bodyFatPct = $state<string>('');
  let submitState = $state<MorphButtonState>('idle');

  const sliderMin = $derived(Math.max(25, Math.round((sliderBaseKg - 5) * 10) / 10));
  const sliderMax = $derived(Math.min(350, Math.round((sliderBaseKg + 5) * 10) / 10));

  $effect(() => {
    if (app.showWeightSheet) {
      weightKg = app.profile.currentWeightKg;
      sliderBaseKg = app.profile.currentWeightKg;
      logDate = todayIso();
      waistCm = '';
      hipCm = '';
      armCm = '';
      bodyFatPct = '';
      submitState = 'idle';
    }
  });

  function parseOpt(v: string): number | null {
    const n = Number(v.replace(',', '.'));
    return v.trim() && Number.isFinite(n) && n > 0 ? n : null;
  }

  async function save() {
    if (!(weightKg >= 25 && weightKg <= 350) || submitState !== 'idle') return;
    submitState = 'loading';
    try {
      await app.logWeight({
        logDate,
        weightKg: Number(weightKg),
        waistCm: parseOpt(waistCm),
        hipCm: parseOpt(hipCm),
        armCm: parseOpt(armCm),
        bodyFatPct: parseOpt(bodyFatPct)
      });
      submitState = 'success';
    } catch {
      submitState = 'idle';
    }
  }
</script>

<!-- F27 & F28: Registrar peso + medidas corporais opcionais -->
<GlassModalSheet
  open={app.showWeightSheet}
  title="Registrar peso"
  subtitle="Atualiza sua curva de evolução e IMC"
  onClose={() => (app.showWeightSheet = false)}
>
  <div class="space-y-4">
    <div class="grid grid-cols-2 gap-3">
      <div>
        <label for="wt-kg" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
          Peso (kg)
        </label>
        <input
          id="wt-kg"
          type="number"
          inputmode="decimal"
          step="0.1"
          min="25"
          max="350"
          bind:value={weightKg}
          class="tnum w-full h-[50px] px-4 rounded-[14px] border text-[20px] font-bold"
          style:background="var(--bg-surface)"
        />
      </div>
      <div>
        <label for="wt-date" class="block text-[13px] font-semibold mb-1.5" style:color="var(--ink-secondary)">
          Data
        </label>
        <input
          id="wt-date"
          type="date"
          bind:value={logDate}
          class="tnum w-full h-[50px] px-3 rounded-[14px] border text-[15px]"
          style:background="var(--bg-surface)"
        />
      </div>
    </div>

    <!-- Watermelon `scrub-slider` tactile fine-adjustment bar (synchronized with weight input) -->
    <div class="rounded-[16px] px-3.5 py-2.5 space-y-1" style:background="var(--bg-well)">
      <div class="flex items-center justify-between text-[12px] tnum" style:color="var(--ink-secondary)">
        <span>{sliderMin.toFixed(1).replace('.', ',')} kg</span>
        <span class="font-semibold" style:color="var(--ink-primary)">Ajuste fino</span>
        <span>{sliderMax.toFixed(1).replace('.', ',')} kg</span>
      </div>
      <input
        type="range"
        min={sliderMin}
        max={sliderMax}
        step="0.1"
        aria-label="Ajuste fino de peso em quilos"
        value={Math.min(sliderMax, Math.max(sliderMin, Number(weightKg) || sliderBaseKg))}
        oninput={(e) => (weightKg = Math.round(Number(e.currentTarget.value) * 10) / 10)}
        class="scrub-range"
      />
    </div>

    <!-- F28: Optional body measurements progressive disclosure (SplitAccordion) -->
    <div class="pt-1 border-t">
      <SplitAccordion
        id="weight-body-measures"
        bind:open={showMeasures}
        collapsedLabel="Adicionar"
        expandedLabel="Ocultar"
      >
        {#snippet summary()}
          <span class="text-[13.5px] font-semibold" style:color="var(--ink-primary)">
            Medidas corporais <span class="font-normal" style:color="var(--ink-secondary)">(opcional)</span>
          </span>
        {/snippet}

        <div class="grid grid-cols-2 gap-3">
          <div>
            <label for="wt-waist" class="block text-[12.5px] font-medium mb-1" style:color="var(--ink-secondary)">
              Cintura (cm)
            </label>
            <input
              id="wt-waist"
              type="number"
              inputmode="decimal"
              step="0.5"
              bind:value={waistCm}
              placeholder="82,0"
              class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px]"
              style:background="var(--bg-surface)"
            />
          </div>
          <div>
            <label for="wt-hip" class="block text-[12.5px] font-medium mb-1" style:color="var(--ink-secondary)">
              Quadril (cm)
            </label>
            <input
              id="wt-hip"
              type="number"
              inputmode="decimal"
              step="0.5"
              bind:value={hipCm}
              placeholder="96,0"
              class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px]"
              style:background="var(--bg-surface)"
            />
          </div>
          <div>
            <label for="wt-arm" class="block text-[12.5px] font-medium mb-1" style:color="var(--ink-secondary)">
              Braço (cm)
            </label>
            <input
              id="wt-arm"
              type="number"
              inputmode="decimal"
              step="0.5"
              bind:value={armCm}
              placeholder="34,0"
              class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px]"
              style:background="var(--bg-surface)"
            />
          </div>
          <div>
            <label for="wt-bf" class="block text-[12.5px] font-medium mb-1" style:color="var(--ink-secondary)">
              Gordura (%)
            </label>
            <input
              id="wt-bf"
              type="number"
              inputmode="decimal"
              step="0.1"
              bind:value={bodyFatPct}
              placeholder="16,5"
              class="tnum w-full h-[46px] px-3 rounded-[14px] border text-[16px]"
              style:background="var(--bg-surface)"
            />
          </div>
        </div>
      </SplitAccordion>
    </div>
  </div>

  {#snippet footer()}
    <MorphButton
      state={submitState}
      onclick={save}
      label="Salvar registro"
      loadingLabel="Salvando..."
      successLabel="Registrado"
    />
  {/snippet}
</GlassModalSheet>
