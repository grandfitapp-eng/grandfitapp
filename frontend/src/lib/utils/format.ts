export function uuidv7(): string {
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  const now = BigInt(Date.now());
  bytes[0] = Number((now >> 40n) & 0xffn);
  bytes[1] = Number((now >> 32n) & 0xffn);
  bytes[2] = Number((now >> 24n) & 0xffn);
  bytes[3] = Number((now >> 16n) & 0xffn);
  bytes[4] = Number((now >> 8n) & 0xffn);
  bytes[5] = Number(now & 0xffn);
  bytes[6] = (bytes[6] & 0x0f) | 0x70;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

export function todayIso(): string {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

export function addDaysIso(iso: string, delta: number): string {
  const [y, m, d] = iso.split('-').map(Number);
  const dt = new Date(y, m - 1, d + delta);
  return `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}-${String(dt.getDate()).padStart(2, '0')}`;
}

const WEEKDAYS_PT = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'];
const WEEKDAYS_LETTER = ['D', 'S', 'T', 'Q', 'Q', 'S', 'S'];
const MONTHS_PT = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];

export function parseLocalDate(iso: string): Date {
  const [y, m, d] = iso.split('-').map(Number);
  return new Date(y, m - 1, d);
}

export function ptWeekdayLetter(iso: string): string {
  return WEEKDAYS_LETTER[parseLocalDate(iso).getDay()] ?? 'D';
}

export function ptWeekdayShort(iso: string): string {
  return WEEKDAYS_PT[parseLocalDate(iso).getDay()] ?? 'Dom';
}

export function ptDateHeader(iso: string): { title: string; subtitle: string } {
  const today = todayIso();
  const yesterday = addDaysIso(today, -1);
  const tomorrow = addDaysIso(today, 1);
  const dt = parseLocalDate(iso);
  const full = `${WEEKDAYS_PT[dt.getDay()]}, ${dt.getDate()} ${MONTHS_PT[dt.getMonth()]}`;
  if (iso === today) return { title: 'Hoje', subtitle: full };
  if (iso === yesterday) return { title: 'Ontem', subtitle: full };
  if (iso === tomorrow) return { title: 'Amanhã', subtitle: full };
  return { title: `${dt.getDate()} ${MONTHS_PT[dt.getMonth()]}`, subtitle: WEEKDAYS_PT[dt.getDay()] };
}

export const MONTH_NAMES_PT = [
  'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
  'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'
];

/** Dias do mês (1 a 12) em ISO, com `null` nas casas vazias antes do dia 1. */
export function monthGrid(year: number, month: number): Array<string | null> {
  const blanks = new Date(year, month - 1, 1).getDay();
  const days = new Date(year, month, 0).getDate();
  const prefix = `${year}-${String(month).padStart(2, '0')}-`;
  return [
    ...Array.from({ length: blanks }, () => null),
    ...Array.from({ length: days }, (_, i) => prefix + String(i + 1).padStart(2, '0'))
  ];
}

export function fmtInt(n: number): string {
  return Math.round(n).toLocaleString('pt-BR');
}

export function fmtSets(n: number): string {
  return n === 1 ? '1 série' : `${fmtInt(n)} séries`;
}

export function fmtDec(n: number, digits = 1): string {
  return n.toLocaleString('pt-BR', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits
  });
}

export function normalizeText(s: string): string {
  return s
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim();
}

/** Anos completos hoje. */
export function ageFrom(birthDate: string): number {
  const [y, m, d] = birthDate.split('-').map(Number);
  const now = new Date();
  const hadBirthday = now.getMonth() + 1 > m || (now.getMonth() + 1 === m && now.getDate() >= d);
  return now.getFullYear() - y - (hadBirthday ? 0 : 1);
}

/** Mesma conta do servidor (`calculate_tmb_tdee`), conferida com `backend/tests/fixtures/plan_cases.json`. */
export function calculateMifflinStJeor(params: {
  sex: 'male' | 'female';
  age: number;
  heightCm: number;
  weightKg: number;
  activityLevel: 'sedentary' | 'light' | 'moderate' | 'active' | 'very_active';
  goalType: 'lose' | 'maintain' | 'gain';
}) {
  const { sex, heightCm, weightKg, goalType } = params;
  const clamp = (v: number, min: number, max: number) => Math.min(Math.max(v, min), max);
  const base = 10 * weightKg + 6.25 * heightCm - 5 * clamp(params.age, 14, 100);
  const tmb = Math.max(Math.round(sex === 'female' ? base - 161 : base + 5), 1000);
  const factor = { sedentary: 1.2, light: 1.375, moderate: 1.55, active: 1.725, very_active: 1.9 }[params.activityLevel];
  const tdee = Math.max(Math.round(tmb * factor), 1200);
  const dailyKcalTarget =
    goalType === 'lose'
      ? Math.max(tdee - 410, sex === 'female' ? 1200 : 1500)
      : goalType === 'gain'
        ? Math.min(tdee + 300, 6000)
        : tdee;

  const proteinGTarget = Math.round(clamp(weightKg * { lose: 1.9, gain: 1.8, maintain: 1.6 }[goalType], 60, 260));
  const fatGTarget = Math.round(clamp((dailyKcalTarget * 0.28) / 9, 35, 140));
  const carbsGTarget = Math.round(Math.max(dailyKcalTarget - proteinGTarget * 4 - fatGTarget * 9, 160) / 4);
  const waterMlTarget = clamp(Math.round((weightKg * 35) / 50) * 50, 1500, 5000);

  return { tmb, tdee, dailyKcalTarget, proteinGTarget, carbsGTarget, fatGTarget, waterMlTarget };
}

/** Medidas que chegam em inglês do Open Food Facts, como `1 portion (100 g)` ou `100gm`. */
const SERVING_WORDS: Array<[RegExp, string, string]> = [
  [/portions?|servings?/, 'porção', 'porções'],
  [/slices?/, 'fatia', 'fatias'],
  [/cups?/, 'xícara', 'xícaras'],
  [/bottles?/, 'garrafa', 'garrafas'],
  [/cans?/, 'lata', 'latas'],
  [/pieces?|units?/, 'unidade', 'unidades'],
  [/tablespoons?|tbsp/, 'colher de sopa', 'colheres de sopa'],
  [/teaspoons?|tsp/, 'colher de chá', 'colheres de chá']
];

export function servingText(label: string): string {
  let out = label
    .trim()
    .replace(/(\d)\s*(?:gm|grams?|gr|g)\b/gi, '$1 g')
    .replace(/(\d)\s*ml\b/gi, '$1 ml')
    .replace(/(\d+)\.(\d+)(?= (?:g|ml)\b)/g, (_, whole, cents) => (Number(cents) === 0 ? whole : `${whole},${cents}`));
  for (const [word, one, many] of SERVING_WORDS) {
    out = out.replace(new RegExp(`(\\d+(?:[.,]\\d+)?)?(\\s*)\\b(?:${word.source})\\b`, 'gi'), (_, n, space) => {
      const plural = n !== undefined && Number(n.replace(',', '.')) >= 2;
      return `${n ?? ''}${n ? ' ' : space}${plural ? many : one}`;
    });
  }
  return out;
}
