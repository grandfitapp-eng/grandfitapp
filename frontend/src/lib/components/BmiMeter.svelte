<script lang="ts">
  import { fmtDec } from '../utils/format';
  import { bmiBands, bmiOf, healthyWeights } from '../utils/plan';

  interface Props {
    heightCm: number;
    weightKg: number;
    age: number;
  }

  let { heightCm, weightKg, age }: Props = $props();

  const FROM = 15;
  const TO = 40;
  const bmi = $derived(bmiOf(heightCm, weightKg));
  const bands = $derived(bmiBands(age));
  const band = $derived(bands?.find((b) => bmi < b.below));
  const healthy = $derived(healthyWeights(heightCm, age));
  const at = $derived(Math.min(100, Math.max(0, ((bmi - FROM) / (TO - FROM)) * 100)));
  const widths = $derived(
    (bands ?? []).map((b, i, all) => Math.min(b.below, TO) - (i === 0 ? FROM : all[i - 1].below))
  );
</script>

<!-- Índice de massa corporal: o nome da faixa vai sempre escrito, nunca só pela cor. -->
<div class="rounded-[16px] p-3.5" style:background="var(--bg-well)">
  <div class="flex items-baseline justify-between gap-3 flex-wrap">
    <span class="text-[13.5px] font-semibold">Seu IMC</span>
    <span class="flex items-baseline gap-2">
      <span class="tnum text-[22px] font-bold leading-none">{fmtDec(bmi, 1)}</span>
      {#if band}<span class="text-[13.5px] font-semibold">{band.label}</span>{/if}
    </span>
  </div>
  {#if bands && healthy}
    <div class="relative mt-3 mb-1" aria-hidden="true">
      <div class="flex gap-[3px]">
        {#each bands as b, i (b.label)}
          <span class="h-2 rounded-full" style:flex-grow={widths[i]} style:background={b.tone}></span>
        {/each}
      </div>
      <span
        class="absolute top-1/2 w-4 h-4 rounded-full border-[3px] -translate-x-1/2 -translate-y-1/2"
        style:left="clamp(8px, {at}%, calc(100% - 8px))"
        style:background="var(--ink-primary)"
        style:border-color="var(--bg-surface)"
      ></span>
    </div>
    <p class="tnum text-[13px] leading-snug mt-2.5" style:color="var(--ink-secondary)">
      Para a sua altura, o peso adequado vai de {fmtDec(healthy.min, 1)} a {fmtDec(healthy.max, 1)} kg. O IMC não separa músculo de gordura.
    </p>
  {:else}
    <p class="text-[13px] leading-snug mt-2" style:color="var(--ink-secondary)">
      Antes dos 18 anos, o IMC depende da idade. Quem avalia é um profissional de saúde.
    </p>
  {/if}
</div>
