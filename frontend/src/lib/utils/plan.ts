import type { DailyRoutine, ProfileData } from '../types';

/** Contas e regras da primeira configuração, da simulação e de `Meus dados`. */

export const MIN_AGE = 14;
export const MAX_AGE = 100;

export const ROUTINES: Array<{ value: DailyRoutine; title: string; detail: string }> = [
  { value: 'seated', title: 'Quase sempre sentado', detail: 'Escritório, estudo, direção' },
  { value: 'standing', title: 'Boa parte em pé', detail: 'Loja, sala de aula, casa' },
  { value: 'moving', title: 'Em movimento', detail: 'Entregas, limpeza, garçom' },
  { value: 'heavy', title: 'Trabalho pesado', detail: 'Obra, mudança, roça' }
];

export const GOALS = [
  { value: 'lose', title: 'Perder peso', detail: 'Um pouco menos de calorias do que você gasta' },
  { value: 'maintain', title: 'Manter o peso', detail: 'As calorias que você gasta por dia' },
  { value: 'gain', title: 'Ganhar massa', detail: 'Um pouco mais de calorias, com proteína suficiente' }
] as const;

/** Junta a rotina do dia e os treinos no nível de atividade usado no cálculo. */
export function activityFrom(routine: DailyRoutine, trainingDays: number): ProfileData['activityLevel'] {
  const base = { seated: 0, standing: 1, moving: 2, heavy: 3 }[routine];
  const training = trainingDays >= 5 ? 2 : trainingDays >= 2 ? 1 : 0;
  const levels = ['sedentary', 'light', 'moderate', 'active', 'very_active'] as const;
  return levels[Math.min(base + training, 4)];
}

export function bmiOf(heightCm: number, weightKg: number): number {
  return Math.round((weightKg / (heightCm / 100) ** 2) * 10) / 10;
}

export interface BmiBand {
  label: string;
  /** Onde a faixa termina. A última não termina. */
  below: number;
  tone: string;
}

/** Faixas da OMS para adultos e do Ministério da Saúde a partir dos 60 anos. Antes dos 18, não há faixa fixa. */
export function bmiBands(age: number): BmiBand[] | null {
  if (age < 18) return null;
  if (age >= 60) {
    return [
      { label: 'Abaixo do peso', below: 22.1, tone: 'var(--signal-water)' },
      { label: 'Peso adequado', below: 27, tone: 'var(--signal-exercise)' },
      { label: 'Acima do peso', below: Infinity, tone: 'var(--meal-amber)' }
    ];
  }
  return [
    { label: 'Abaixo do peso', below: 18.5, tone: 'var(--signal-water)' },
    { label: 'Peso adequado', below: 25, tone: 'var(--signal-exercise)' },
    { label: 'Sobrepeso', below: 30, tone: 'var(--meal-amber)' },
    { label: 'Obesidade', below: Infinity, tone: 'var(--signal-over)' }
  ];
}

/** Faixa de peso adequada para a altura, em kg. */
export function healthyWeights(heightCm: number, age: number): { min: number; max: number } | null {
  const bands = bmiBands(age);
  if (!bands) return null;
  const square = (heightCm / 100) ** 2;
  return {
    min: Math.ceil(bands[0].below * square * 10) / 10,
    max: Math.floor((bands[1].below - 0.1) * square * 10) / 10
  };
}

/** Por que perder peso não está disponível para esta pessoa. */
export function loseBlocked(age: number, heightCm: number, weightKg: number): string | null {
  if (age < 18) return 'Antes dos 18 anos, perder peso precisa de acompanhamento de um profissional de saúde.';
  const healthy = healthyWeights(heightCm, age);
  if (healthy && weightKg <= healthy.min) return 'Seu peso já está no limite ou abaixo da faixa adequada para a sua altura.';
  return null;
}

export function targetProblem(p: {
  goal: ProfileData['goalType'];
  age: number;
  heightCm: number;
  weightKg: number;
  target: number;
}): string | null {
  if (p.goal === 'maintain') return null;
  if (!(p.target >= 30 && p.target <= 300)) return 'Informe um peso entre 30 e 300 kg.';
  if (p.goal === 'gain') return p.target > p.weightKg ? null : 'Para ganhar massa, escolha um peso maior que o atual.';
  if (p.target >= p.weightKg) return 'Para perder peso, escolha um peso menor que o atual.';
  const healthy = healthyWeights(p.heightCm, p.age);
  if (healthy && p.target < healthy.min) {
    return `Para a sua altura, escolha a partir de ${healthy.min.toLocaleString('pt-BR')} kg.`;
  }
  return null;
}

/** Quilos por semana na diferença entre o gasto e a meta (cerca de 7.700 kcal por quilo). */
export const weeklyChangeKg = (tdee: number, dailyKcal: number) => (Math.abs(tdee - dailyKcal) * 7) / 7700;

export function timeToTarget(changeKg: number, perWeek: number): string | null {
  if (perWeek < 0.05 || changeKg <= 0) return null;
  const weeks = Math.max(1, Math.round(changeKg / perWeek));
  if (weeks < 9) return weeks === 1 ? 'cerca de 1 semana' : `cerca de ${weeks} semanas`;
  const months = Math.round(weeks / 4.345);
  return `cerca de ${months} meses`;
}

/** Lê `78,4` ou `78.4`. */
export function numberFrom(text: string): number {
  const clean = text.trim().replace(',', '.');
  return /^\d+(\.\d+)?$/.test(clean) ? Number(clean) : NaN;
}

/** Coloca as barras enquanto a pessoa digita: `15041997` vira `15/04/1997`. */
export function maskDate(text: string): string {
  const digits = text.replace(/\D/g, '').slice(0, 8);
  return [digits.slice(0, 2), digits.slice(2, 4), digits.slice(4)].filter(Boolean).join('/');
}

/** `15/04/1997` para `1997-04-15`. Nulo quando a data não existe. */
export function isoFromBr(text: string): string | null {
  const parts = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(text);
  if (!parts) return null;
  const [day, month, year] = [Number(parts[1]), Number(parts[2]), Number(parts[3])];
  const date = new Date(year, month - 1, day);
  if (date.getFullYear() !== year || date.getMonth() !== month - 1 || date.getDate() !== day) return null;
  return `${parts[3]}-${parts[2]}-${parts[1]}`;
}

export const brFromIso = (iso: string) => iso.split('-').reverse().join('/');
