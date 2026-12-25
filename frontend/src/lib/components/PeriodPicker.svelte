<script lang="ts">
  import { app } from '../state/appState.svelte';
  import SegmentedControl from './SegmentedControl.svelte';

  const options = [
    { value: '7d', label: '7 dias' },
    { value: '30d', label: '30 dias' },
    { value: '90d', label: '90 dias' }
  ] as const;
</script>

<!-- O mesmo período vale para a evolução da Dieta, do Treino e do Corpo. -->
<SegmentedControl
  quiet
  {options}
  value={app.analyticsRange}
  onChange={(range) => app.loadAnalytics(range)}
  ariaLabel="Período de análise"
/>
