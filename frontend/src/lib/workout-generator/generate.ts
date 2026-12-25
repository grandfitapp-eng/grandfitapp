/**
 * Monta um treino a partir das escolhas da pessoa. Função pura: não lê relógio, rede nem banco.
 * A mesma entrada com o mesmo sorteio dá sempre o mesmo treino.
 */
import {
  ACCESSORY_INCLUDES,
  BODYWEIGHT_REPS,
  DOSES,
  DRAW_RANGE,
  DRAW_SIZE,
  EQUIPMENT,
  FEATURED_POPULARITY,
  FULL_BODY_FROM,
  FULL_BODY_RECIPE,
  HOLD,
  MAX_EXERCISES,
  PAIRS_WELL,
  PART_LIMIT,
  PART_PRIORITY,
  RECIPES,
  RULES_VERSION,
  SCORE,
  TIME
} from './rules.ts';
import type { Accessory, Dose, Equipment, Goal, Level, Minutes, Part } from './rules.ts';

/** O que o gerador precisa saber de cada exercício do catálogo. */
export interface GeneratorExercise {
  id: string;
  slug: string;
  muscleGroup: string;
  equipment: string;
  trackingMode: string;
  level: string;
  mechanic: string;
  movementPattern: string;
  variationFamily: string;
  requirements: readonly string[];
  isUnilateral: boolean;
  generatorStatus: string;
  popularityScore: number;
}

export interface Choices {
  parts: readonly Part[];
  equipment: readonly Equipment[];
  accessories: readonly Accessory[];
  level: Level;
  goal: Goal;
  minutes: Minutes;
}

export interface Context {
  /** id do exercício -> dias desde a última vez, só dos últimos 28 dias. */
  lastDone?: Readonly<Record<string, number>>;
  /** Parte do corpo -> dias desde o último treino dela. */
  lastTrained?: Readonly<Partial<Record<Part, number>>>;
  favorites?: readonly string[];
  /** slugs do treino mostrado logo antes, para "Gerar outro". */
  justShown?: readonly string[];
  isMinor?: boolean;
}

export interface PlannedExercise extends Dose {
  id: string;
  slug: string;
  part: Part;
  sets: number;
  /** repsMin e repsMax são segundos quando o exercício é por tempo. */
  byTime: boolean;
  isUnilateral: boolean;
}

export type Notice =
  /** Faltou exercício para a parte com o equipamento e a experiência informados. */
  | { kind: 'missing'; parts: Part[]; include: Equipment | null }
  /** Havia exercício, mas o tempo acabou. */
  | { kind: 'noTime'; parts: Part[] }
  /** O limite por parte chegou antes do tempo pedido. */
  | { kind: 'shorter'; add: Part[] }
  | { kind: 'strengthNeedsLoad' }
  | { kind: 'trainedRecently'; parts: Part[]; days: number };

export interface Plan {
  rulesVersion: number;
  seed: number;
  fullBody: boolean;
  items: PlannedExercise[];
  seconds: number;
  notices: Notice[];
}

const LEVEL_RANK: Record<string, number> = { beginner: 0, intermediate: 1, advanced: 2 };
const LOWER_AND_TRUNK: readonly string[] = ['quads', 'hamstrings', 'glutes', 'back', 'chest'];
const FINISHERS: readonly string[] = ['core', 'calves', 'forearms'];

function owned(accessories: readonly Accessory[]): Set<string> {
  return new Set(accessories.flatMap((a) => [a, ...(ACCESSORY_INCLUDES[a] ?? [])]));
}

/** Exercícios que a pessoa pode fazer com o que marcou. */
export function available<T extends GeneratorExercise>(catalog: readonly T[], choices: Choices): T[] {
  const supports = owned(choices.accessories);
  const equipment: readonly string[] = choices.equipment;
  const rank = LEVEL_RANK[choices.level];
  return catalog.filter(
    (ex) =>
      equipment.includes(ex.equipment) &&
      LEVEL_RANK[ex.level] <= rank &&
      (ex.generatorStatus === 'eligible' || (ex.generatorStatus === 'experienced_only' && rank > 0)) &&
      ex.requirements.every((r) => supports.has(r))
  );
}

export function doseFor(ex: GeneratorExercise, choices: Choices, isMinor = false): Dose & { sets: number } {
  const sets = choices.minutes === 20 ? 2 : 3;
  if (ex.trackingMode === 'duration') {
    return { ...HOLD[choices.level === 'beginner' ? 'beginner' : 'experienced'], sets };
  }
  const gentle = choices.goal === 'strength' && (choices.level === 'beginner' || isMinor);
  // Um lado por vez pede equilíbrio: com carga de 4 a 6 repetições seria arriscado.
  const heavy = ex.mechanic === 'compound' && !(choices.goal === 'strength' && ex.isUnilateral);
  const dose = DOSES[gentle ? 'strength_gentle' : choices.goal][heavy ? 0 : 1];
  return { ...dose, ...(ex.trackingMode === 'bodyweight_reps' ? BODYWEIGHT_REPS : {}), sets };
}

export function secondsFor(ex: GeneratorExercise, dose: Dose & { sets: number }): number {
  const work = dose.repsMax * (ex.trackingMode === 'duration' ? 1 : TIME.perRep) * (ex.isUnilateral ? 2 : 1);
  const change = ex.mechanic === 'compound' ? TIME.changeCompound : TIME.changeIsolation;
  return dose.sets * work + (dose.sets - 1) * dose.rest + change;
}

function score(ex: GeneratorExercise, choices: Choices, context: Context, previous: string | null): number {
  const days = context.lastDone?.[ex.id];
  // Para quem é avançado, intermediário vale o mesmo: há poucos exercícios só de avançado.
  const wanted = Math.min(LEVEL_RANK[choices.level], 1);
  let total = LEVEL_RANK[ex.level] >= wanted ? SCORE.level : 0;
  if (ex.popularityScore > FEATURED_POPULARITY) total += SCORE.featured;
  if (context.favorites?.includes(ex.id)) total += SCORE.favorite;
  if (days !== undefined) total += days <= 2 ? SCORE.doneTwoDaysAgo : SCORE.knownLoad;
  if (previous && ex.equipment !== previous) total += SCORE.otherEquipment;
  if (context.justShown?.includes(ex.slug)) total += SCORE.justShown;
  return total;
}

function ranked<T extends GeneratorExercise>(
  list: readonly T[],
  choices: Choices,
  context: Context,
  previous: string | null
): { ex: T; points: number }[] {
  return list
    .map((ex) => ({ ex, points: score(ex, choices, context, previous) }))
    .sort((a, b) => b.points - a.points || (a.ex.slug < b.ex.slug ? -1 : 1));
}

/** Número inteiro bem espalhado a partir do sorteio e da vaga (mulberry32). */
function draw(seed: number, slot: number): number {
  let t = (Math.imul(seed + 1, 0x9e3779b1) + Math.imul(slot + 1, 0x6d2b79f5)) | 0;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return (t ^ (t >>> 14)) >>> 0;
}

function tier(ex: GeneratorExercise): number {
  if (FINISHERS.includes(ex.muscleGroup)) return 3;
  if (ex.mechanic !== 'compound') return 2;
  return LOWER_AND_TRUNK.includes(ex.muscleGroup) ? 0 : 1;
}

/** Movimentos grandes antes dos isolados e, na mesma faixa, uma parte de cada vez. */
function inTrainingOrder<T extends GeneratorExercise>(picked: readonly T[]): T[] {
  const turn = new Map<string, number>();
  const keyed = picked.map((ex) => {
    const lane = `${tier(ex)}-${ex.muscleGroup}`;
    const round = turn.get(lane) ?? 0;
    turn.set(lane, round + 1);
    return { ex, key: tier(ex) * 10_000 + round * 100 + PART_PRIORITY.indexOf(ex.muscleGroup as Part) };
  });
  return keyed.sort((a, b) => a.key - b.key).map((k) => k.ex);
}

export function generate(
  catalog: readonly GeneratorExercise[],
  choices: Choices,
  context: Context = {},
  seed = 0
): Plan {
  const usable = available(catalog, choices);
  const budget = choices.minutes * 60 * TIME.tolerance;
  const parts = PART_PRIORITY.filter((p) => choices.parts.includes(p));
  const fullBody = parts.length >= FULL_BODY_FROM;
  const limit = PART_LIMIT[choices.level];

  const picked: GeneratorExercise[] = [];
  const families = new Set<string>();
  const perPart = new Map<string, number>();
  let seconds: number = TIME.warmup;
  let outOfTime = false;

  /** Preenche uma vaga. Devolve falso quando não há exercício ou o tempo não deixa. */
  const fill = (part: Part, patterns: readonly string[]): boolean => {
    const options = usable.filter(
      (ex) =>
        ex.muscleGroup === part && patterns.includes(ex.movementPattern) && !families.has(ex.variationFamily)
    );
    if (options.length === 0) return false;
    const fitting = options.filter(
      (ex) => seconds + secondsFor(ex, doseFor(ex, choices, context.isMinor)) <= budget
    );
    if (fitting.length === 0 || picked.length >= MAX_EXERCISES) {
      outOfTime = true;
      return false;
    }
    const list = ranked(fitting, choices, context, picked.at(-1)?.equipment ?? null);
    const pool = list.filter((c) => c.points >= list[0].points - DRAW_RANGE).slice(0, DRAW_SIZE);
    const { ex } = pool[draw(seed, picked.length) % pool.length];
    picked.push(ex);
    families.add(ex.variationFamily);
    perPart.set(part, (perPart.get(part) ?? 0) + 1);
    seconds += secondsFor(ex, doseFor(ex, choices, context.isMinor));
    return true;
  };

  if (fullBody) {
    for (const slot of FULL_BODY_RECIPE) {
      if (parts.includes(slot.part)) fill(slot.part, slot.patterns);
    }
  }
  // Uma vaga por parte em cada rodada, até o tempo ou o limite de cada parte acabar.
  const nextSlot = new Map<Part, number>();
  for (let round = 0; round < limit; round++) {
    for (const part of parts) {
      const done = perPart.get(part) ?? 0;
      if (done > round || done >= limit) continue;
      const recipe = RECIPES[part];
      let slot = nextSlot.get(part) ?? 0;
      let filled = false;
      while (!filled && slot < recipe.length) filled = fill(part, recipe[slot++]);
      nextSlot.set(part, slot);
      // A receita acabou: repete os movimentos da parte com outra família.
      if (!filled) fill(part, recipe.flat());
    }
  }

  const items = inTrainingOrder(picked).map((ex): PlannedExercise => ({
    id: ex.id,
    slug: ex.slug,
    part: ex.muscleGroup as Part,
    byTime: ex.trackingMode === 'duration',
    isUnilateral: ex.isUnilateral,
    ...doseFor(ex, choices, context.isMinor)
  }));

  const notices: Notice[] = [];
  const absent = parts.filter((p) => !perPart.has(p));
  const missing = absent.filter((p) => !usable.some((ex) => ex.muscleGroup === p));
  const noTime = absent.filter((p) => !missing.includes(p));
  if (missing.length > 0) {
    notices.push({ kind: 'missing', parts: missing, include: bestAddition(catalog, choices, missing) });
  }
  if (noTime.length > 0) notices.push({ kind: 'noTime', parts: noTime });
  if (items.length > 0 && !outOfTime && seconds < choices.minutes * 60 * 0.85) {
    const add = [...new Set(parts.flatMap((p) => PAIRS_WELL[p]))].filter((p) => !parts.includes(p));
    notices.push({ kind: 'shorter', add: add.slice(0, 2) });
  }
  if (choices.goal === 'strength' && picked.some((ex) => ex.trackingMode === 'bodyweight_reps')) {
    notices.push({ kind: 'strengthNeedsLoad' });
  }
  for (const days of [0, 1]) {
    const recent = parts.filter((p) => perPart.has(p) && context.lastTrained?.[p] === days);
    if (recent.length > 0) notices.push({ kind: 'trainedRecently', parts: recent, days });
  }

  return { rulesVersion: RULES_VERSION, seed, fullBody, items, seconds, notices };
}

/** Equipamento que mais resolve o que faltou. Em empate, vale a ordem da tela: peso do corpo primeiro. */
function bestAddition(
  catalog: readonly GeneratorExercise[],
  choices: Choices,
  missing: readonly Part[]
): Equipment | null {
  let best: { equipment: Equipment; covered: number } | null = null;
  for (const equipment of EQUIPMENT) {
    if (choices.equipment.includes(equipment)) continue;
    const extra = available(catalog, { ...choices, equipment: [equipment] });
    const covered = missing.filter((p) => extra.some((ex) => ex.muscleGroup === p)).length;
    if (covered > (best?.covered ?? 0)) best = { equipment, covered };
  }
  return best?.equipment ?? null;
}

/** Até 5 opções para trocar um exercício: o mesmo movimento primeiro, depois outros da mesma parte. */
export function alternatives<T extends GeneratorExercise>(
  catalog: readonly T[],
  choices: Choices,
  plan: Plan,
  slug: string,
  context: Context = {}
): T[] {
  const current = catalog.find((ex) => ex.slug === slug);
  if (!current) return [];
  const others = new Set(plan.items.filter((i) => i.slug !== slug).map((i) => i.slug));
  const taken = new Set(catalog.filter((ex) => others.has(ex.slug)).map((ex) => ex.variationFamily));
  const options = available(catalog, choices).filter(
    (ex) =>
      ex.slug !== slug &&
      ex.muscleGroup === current.muscleGroup &&
      !taken.has(ex.variationFamily)
  );
  // Mesmo movimento, depois mesmo tipo (grande ou isolado), depois o resto da mesma parte.
  const distance = (ex: T) =>
    ex.movementPattern === current.movementPattern ? 0 : ex.mechanic === current.mechanic ? 1 : 2;
  return [0, 1, 2]
    .map((step) => options.filter((ex) => distance(ex) === step))
    .flatMap((list) => ranked(list, choices, context, null))
    .slice(0, 5)
    .map((c) => c.ex);
}

/** Troca um exercício e refaz séries, descanso e tempo. A ordem do treino não muda. */
export function swap(
  catalog: readonly GeneratorExercise[],
  choices: Choices,
  plan: Plan,
  slug: string,
  replacement: GeneratorExercise,
  isMinor = false
): Plan {
  const items = plan.items.map((item) =>
    item.slug === slug
      ? {
          id: replacement.id,
          slug: replacement.slug,
          part: item.part,
          byTime: replacement.trackingMode === 'duration',
          isUnilateral: replacement.isUnilateral,
          ...doseFor(replacement, choices, isMinor)
        }
      : item
  );
  const bySlug = new Map(catalog.map((ex) => [ex.slug, ex]));
  const seconds = items.reduce((total, item) => {
    const ex = bySlug.get(item.slug);
    return ex ? total + secondsFor(ex, item) : total;
  }, TIME.warmup as number);
  return { ...plan, items, seconds };
}

/** Tempo mostrado na tela, de 5 em 5 minutos. Dentro da tolerância, vale o que a pessoa pediu. */
export function shownMinutes(seconds: number, asked: Minutes): number {
  if (Math.abs(seconds - asked * 60) <= asked * 60 * (TIME.tolerance - 1)) return asked;
  return Math.max(5, Math.round(seconds / 300) * 5);
}
