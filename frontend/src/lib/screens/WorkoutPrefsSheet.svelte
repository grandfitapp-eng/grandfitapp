<script lang="ts">
  import { onMount } from 'svelte';
  import GlassModalSheet from '../components/GlassModalSheet.svelte';
  import Icon from '../components/Icon.svelte';
  import TrainingProfileFields from '../components/TrainingProfileFields.svelte';
  import { EQUIPMENT_OPTIONS } from '../db/workoutSeedFallback';
  import { app } from '../state/appState.svelte';
  import { workout } from '../state/workoutState.svelte';
  import type { Accessory, Minutes } from '../workout-generator/rules';
  import { ACCESSORY_ORDER, ACCESSORY_TEXT, GOAL_TEXT, LEVEL_TEXT } from '../workout-generator/texts';

  onMount(() => {
    void workout.init();
  });

  const restPresets = [60, 90, 120, 150];
  const equipChoices = EQUIPMENT_OPTIONS.filter((e) => e.id !== 'all');

  let profileOpen = $state(false);
  const level = $derived(workout.prefs.trainingLevel ?? null);
  const goal = $derived(workout.prefs.trainingGoal ?? 'health');
  const minutes = $derived((workout.prefs.trainingMinutes as Minutes | null | undefined) ?? 45);
  const accessories = $derived(workout.prefs.availableAccessories ?? []);
  /** A estrutura de academia já inclui os demais apoios. */
  const accessoryChoices = $derived<readonly Accessory[]>(accessories.includes('gym') ? ['gym'] : ACCESSORY_ORDER);

  const toggled = (list: readonly string[], id: string) =>
    list.includes(id) ? list.filter((x) => x !== id) : [...list, id];
</script>

<GlassModalSheet
  open={app.showWorkoutPrefsSheet}
  title="Equipamentos e treino"
  subtitle="Personalize descanso, equipamentos e integração com a Dieta"
  onClose={() => (app.showWorkoutPrefsSheet = false)}
>
  <div class="space-y-4">
    <!-- Default Rest Timer -->
    <div class="space-y-2">
      <span class="block text-[13.5px] font-semibold">Descanso padrão entre séries</span>
      <div class="grid grid-cols-4 gap-2 tnum">
        {#each restPresets as sec (sec)}
          {@const active = workout.prefs.defaultRestSec === sec}
          <button
            type="button"
            onclick={() => workout.updatePrefs({ defaultRestSec: sec })}
            aria-pressed={active}
            class="pressable min-h-[44px] rounded-[12px] text-[14px] font-semibold"
            style:background={active ? 'var(--accent-fill)' : 'var(--bg-well)'}
            style:color={active ? 'var(--on-accent)' : 'var(--ink-primary)'}
          >
            {sec}s
          </button>
        {/each}
      </div>
    </div>

    <!-- Available Equipment (W31) -->
    <div class="space-y-2">
      <div>
        <span class="block text-[13.5px] font-semibold">Equipamentos disponíveis</span>
        <span class="block text-[12px]" style:color="var(--ink-secondary)">
          Usados no filtro "Meus equip." da biblioteca e ao gerar treino
        </span>
      </div>
      <div class="flex flex-wrap gap-2">
        {#each equipChoices as eq (eq.id)}
          {@const active = workout.prefs.availableEquipment.includes(eq.id)}
          <button
            type="button"
            onclick={() =>
              workout.updatePrefs({ availableEquipment: toggled(workout.prefs.availableEquipment, eq.id) })}
            aria-pressed={active}
            class="pressable min-h-[38px] px-3.5 rounded-full text-[13px] font-semibold border"
            style:background={active ? 'var(--accent-soft)' : 'var(--bg-surface)'}
            style:color={active ? 'var(--accent)' : 'var(--ink-secondary)'}
          >
            {eq.label}
          </button>
        {/each}
      </div>
      <p id="prefs-accessories" class="text-[13px] font-semibold pt-1">Também tenho</p>
      <div class="flex flex-wrap gap-2" role="group" aria-labelledby="prefs-accessories">
        {#each accessoryChoices as item (item)}
          {@const active = accessories.includes(item)}
          <button
            type="button"
            onclick={() => workout.updatePrefs({ availableAccessories: toggled(accessories, item) })}
            aria-pressed={active}
            class="pressable min-h-[38px] px-3.5 rounded-full text-[13px] font-semibold border"
            style:background={active ? 'var(--accent-soft)' : 'var(--bg-surface)'}
            style:color={active ? 'var(--accent)' : 'var(--ink-secondary)'}
          >
            {ACCESSORY_TEXT[item]}
          </button>
        {/each}
      </div>
    </div>

    <!-- Respostas usadas em Gerar treino (W36) -->
    <div class="rounded-[18px] overflow-hidden" style:background="var(--bg-surface)">
      <button
        type="button"
        onclick={() => (profileOpen = !profileOpen)}
        aria-expanded={profileOpen}
        aria-controls="prefs-profile"
        class="w-full flex items-center justify-between gap-3 px-4 py-3 min-h-[60px] text-left"
      >
        <span class="min-w-0">
          <span class="block text-[14.5px] font-medium">Para gerar treinos</span>
          <span class="tnum block text-[12px]" style:color="var(--ink-secondary)">
            {level ? LEVEL_TEXT[level].name : 'Conte a sua experiência'} · {GOAL_TEXT[goal].name} · {minutes}&nbsp;minutos
          </span>
        </span>
        <span
          class="shrink-0 transition-transform duration-200"
          class:rotate-180={profileOpen}
          style:color="var(--ink-secondary)"
        >
          <Icon name="caret-down-bold" size={13} />
        </span>
      </button>
      {#if profileOpen}
        <div id="prefs-profile" class="px-4 pb-4 space-y-4">
          <TrainingProfileFields
            {level}
            {goal}
            {minutes}
            onLevel={(trainingLevel) => workout.updatePrefs({ trainingLevel })}
            onGoal={(trainingGoal) => workout.updatePrefs({ trainingGoal })}
            onMinutes={(trainingMinutes) => workout.updatePrefs({ trainingMinutes })}
          />
        </div>
      {/if}
    </div>

    <!-- Toggles -->
    <div class="rounded-[18px] overflow-hidden divide-y" style:background="var(--bg-surface)">
      <div class="flex items-center justify-between gap-3 px-4 py-3">
        <div class="min-w-0">
          <span class="block text-[14.5px] font-medium">Lançar calorias na Dieta</span>
          <span class="block text-[12px]" style:color="var(--ink-secondary)">
            Registra automaticamente o gasto ao concluir o treino
          </span>
        </div>
        <button
          type="button"
          role="switch"
          aria-checked={workout.prefs.syncToDiary}
          aria-label="Lançar calorias do treino na Dieta"
          onclick={() => workout.updatePrefs({ syncToDiary: !workout.prefs.syncToDiary })}
          class="relative inline-flex items-center w-[50px] h-[30px] rounded-full shrink-0 p-0.5 transition-colors"
          style:background={workout.prefs.syncToDiary ? 'var(--toggle-on)' : 'var(--bg-well)'}
        >
          <span
            class="block w-[26px] h-[26px] rounded-full shadow-sm transition-transform"
            style:background="#FFFFFF"
            style:transform={workout.prefs.syncToDiary ? 'translateX(20px)' : 'translateX(0)'}
          ></span>
        </button>
      </div>

      <div class="flex items-center justify-between gap-3 px-4 py-3">
        <div class="min-w-0">
          <span class="block text-[14.5px] font-medium">Alerta sonoro no descanso</span>
          <span class="block text-[12px]" style:color="var(--ink-secondary)">
            Sinal discreto + vibração ao zerar o timer
          </span>
        </div>
        <button
          type="button"
          role="switch"
          aria-checked={workout.prefs.soundEnabled}
          aria-label="Alerta sonoro do timer de descanso"
          onclick={() => workout.updatePrefs({ soundEnabled: !workout.prefs.soundEnabled })}
          class="relative inline-flex items-center w-[50px] h-[30px] rounded-full shrink-0 p-0.5 transition-colors"
          style:background={workout.prefs.soundEnabled ? 'var(--toggle-on)' : 'var(--bg-well)'}
        >
          <span
            class="block w-[26px] h-[26px] rounded-full shadow-sm transition-transform"
            style:background="#FFFFFF"
            style:transform={workout.prefs.soundEnabled ? 'translateX(20px)' : 'translateX(0)'}
          ></span>
        </button>
      </div>

      <div class="flex items-center justify-between gap-3 px-4 py-3">
        <div class="min-w-0">
          <span class="block text-[14.5px] font-medium">Exibir coluna RPE (esforço)</span>
          <span class="block text-[12px]" style:color="var(--ink-secondary)">
            Escala opcional de 6 a 10 para controle avançado
          </span>
        </div>
        <button
          type="button"
          role="switch"
          aria-checked={workout.prefs.showRpe}
          aria-label="Exibir coluna de esforço RPE"
          onclick={() => workout.updatePrefs({ showRpe: !workout.prefs.showRpe })}
          class="relative inline-flex items-center w-[50px] h-[30px] rounded-full shrink-0 p-0.5 transition-colors"
          style:background={workout.prefs.showRpe ? 'var(--toggle-on)' : 'var(--bg-well)'}
        >
          <span
            class="block w-[26px] h-[26px] rounded-full shadow-sm transition-transform"
            style:background="#FFFFFF"
            style:transform={workout.prefs.showRpe ? 'translateX(20px)' : 'translateX(0)'}
          ></span>
        </button>
      </div>
    </div>
  </div>
</GlassModalSheet>
