import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  alternatives,
  available,
  generate,
  secondsFor,
  shownMinutes,
  swap,
  type Choices,
  type Plan
} from '../src/lib/workout-generator/generate.ts';
import {
  ACCESSORIES,
  EQUIPMENT,
  FULL_BODY_PARTS,
  PART_LIMIT,
  PARTS,
  RECIPES,
  type Accessory,
  type Equipment,
  type Goal,
  type Level,
  type Minutes,
  type Part
} from '../src/lib/workout-generator/rules.ts';
import { loadCatalog } from './catalog.ts';

const catalog = loadCatalog();
const bySlug = new Map(catalog.map((e) => [e.slug, e]));
const LEVELS: Level[] = ['beginner', 'intermediate', 'advanced'];
const GOALS: Goal[] = ['health', 'muscle', 'strength'];
const MINUTES: Minutes[] = [20, 30, 45, 60];

const partSets: Part[][] = [
  ...PARTS.map((p) => [p]),
  ...PARTS.flatMap((a, i) => PARTS.slice(i + 1).map((b) => [a, b])),
  [...FULL_BODY_PARTS],
  ['chest', 'back', 'shoulders', 'biceps', 'triceps'],
  ['quads', 'hamstrings', 'glutes', 'calves'],
  [...PARTS]
];
const equipmentSets: Equipment[][] = [
  ...EQUIPMENT.map((e) => [e]),
  ...EQUIPMENT.flatMap((a, i) => EQUIPMENT.slice(i + 1).map((b) => [a, b])),
  [...EQUIPMENT]
];
const accessorySets: Accessory[][] = [[], ['bench'], [...ACCESSORIES]];

/** Regras obrigatórias do plano, seção 10.1. Devolve a primeira quebrada. */
function broken(plan: Plan, choices: Choices): string | null {
  const picked = plan.items.map((i) => bySlug.get(i.slug)!);
  const supports = new Set<string>(choices.accessories);
  if (supports.has('gym')) ACCESSORIES.forEach((a) => supports.add(a));
  if (supports.has('incline_bench')) supports.add('bench');
  const rank = LEVELS.indexOf(choices.level);
  for (const ex of picked) {
    if (!choices.equipment.includes(ex.equipment as Equipment)) return `equipamento não marcado: ${ex.slug}`;
    if (ex.requirements.some((r) => !supports.has(r))) return `apoio não informado: ${ex.slug}`;
    if (!['eligible', 'experienced_only'].includes(ex.generatorStatus)) return `não liberado: ${ex.slug}`;
    if (rank === 0 && ex.generatorStatus !== 'eligible') return `difícil para iniciante: ${ex.slug}`;
    if (LEVELS.indexOf(ex.level as Level) > rank) return `nível acima: ${ex.slug}`;
    if (!choices.parts.includes(ex.muscleGroup as Part)) return `parte não pedida: ${ex.slug}`;
  }
  if (new Set(picked.map((e) => e.variationFamily)).size !== picked.length) return 'família repetida';
  if (picked.length > 8) return 'mais de 8 exercícios';
  for (const part of choices.parts) {
    const own = plan.items.filter((i) => i.part === part);
    if (own.length > PART_LIMIT[choices.level]) return `limite de ${part}`;
    if (own.reduce((n, i) => n + i.sets, 0) > PART_LIMIT[choices.level] * 3) return `séries de ${part}`;
    const kinds = own.map((i) => bySlug.get(i.slug)!.mechanic);
    if (kinds.lastIndexOf('compound') > kinds.indexOf('isolation') && kinds.includes('isolation'))
      return `isolado antes do grande em ${part}`;
    const explained = plan.notices.some(
      (n) => (n.kind === 'missing' || n.kind === 'noTime') && n.parts.includes(part)
    );
    if (own.length === 0 && !explained) return `${part} sumiu sem aviso`;
    if (own.length > 0 && explained) return `${part} avisado e presente`;
  }
  if (plan.seconds > choices.minutes * 60 * 1.1) return `tempo ${plan.seconds}`;
  const sum = plan.items.reduce((n, i) => n + secondsFor(bySlug.get(i.slug)!, i), 300);
  if (sum !== plan.seconds) return 'tempo não bate com a soma';
  if (plan.items.some((i) => i.repsMin > i.repsMax || i.rest < 60)) return 'séries inválidas';
  if (choices.level === 'beginner' && plan.items.some((i) => !i.byTime && i.repsMin < 8))
    return 'repetição baixa para iniciante';
  return null;
}

test('o catálogo usa só movimentos previstos nas receitas', () => {
  for (const ex of catalog) {
    const patterns = RECIPES[ex.muscleGroup as Part]?.flat() ?? [];
    assert.ok(patterns.includes(ex.movementPattern), `${ex.slug}: ${ex.movementPattern}`);
  }
});

for (const level of LEVELS) {
  test(`toda combinação de ${level} respeita as regras`, () => {
    let total = 0;
    const failures: string[] = [];
    for (const parts of partSets)
      for (const equipment of equipmentSets)
        for (const goal of GOALS)
          for (const minutes of MINUTES) {
            const accessories = accessorySets[total % accessorySets.length];
            const choices: Choices = { parts, equipment, accessories, level, goal, minutes };
            const problem = broken(generate(catalog, choices, {}, total), choices);
            total += 1;
            if (problem) failures.push(`${problem} ${JSON.stringify(choices)}`);
          }
    assert.equal(total, 31_080);
    assert.deepEqual(failures.slice(0, 5), [], `${failures.length} treinos fora das regras`);
  });
}

const gym: Choices = {
  parts: ['chest', 'triceps'],
  equipment: ['dumbbell', 'machine', 'cable'],
  accessories: ['gym'],
  level: 'beginner',
  goal: 'muscle',
  minutes: 45
};

test('mesma entrada e mesmo sorteio dão o mesmo treino', () => {
  for (let seed = 0; seed < 50; seed++) {
    assert.deepEqual(generate(catalog, gym, {}, seed), generate([...catalog].reverse(), gym, {}, seed));
  }
});

test('gerar outro muda ao menos metade quando há opções', () => {
  for (const parts of partSets) {
    for (let seed = 0; seed < 10; seed++) {
      const choices: Choices = { ...gym, parts, equipment: [...EQUIPMENT], level: 'intermediate' };
      const first = generate(catalog, choices, {}, seed);
      const shown = first.items.map((i) => i.slug);
      const next = generate(catalog, choices, { justShown: shown }, seed + 1);
      const kept = next.items.filter((i) => shown.includes(i.slug)).length;
      assert.ok(kept <= next.items.length / 2, `${parts}: manteve ${kept} de ${next.items.length}`);
    }
  }
});

test('faltou equipamento: avisa a parte e sugere o que resolve', () => {
  const plan = generate(catalog, { ...gym, parts: ['glutes'], equipment: ['kettlebell'], accessories: [] });
  assert.equal(plan.items.length, 0);
  assert.deepEqual(plan.notices, [{ kind: 'missing', parts: ['glutes'], include: 'bodyweight' }]);
});

test('uma parte só não enche o tempo com repetição: explica e sugere outra', () => {
  const plan = generate(catalog, { ...gym, parts: ['chest'] });
  assert.equal(plan.items.length, 3);
  assert.deepEqual(
    plan.notices.find((n) => n.kind === 'shorter'),
    { kind: 'shorter', add: ['triceps', 'shoulders'] }
  );
});

test('menor de 18 anos não recebe séries de 4 a 6 repetições', () => {
  const choices: Choices = { ...gym, goal: 'strength', level: 'advanced' };
  assert.ok(generate(catalog, choices).items.some((i) => i.repsMin === 4));
  assert.ok(generate(catalog, choices, { isMinor: true }).items.every((i) => i.repsMin >= 8));
});

test('treino recente avisa sem bloquear, e o exercício feito ontem perde a vez', () => {
  const base = generate(catalog, gym);
  const lastDone = Object.fromEntries(base.items.map((i) => [i.id, 1]));
  const plan = generate(catalog, gym, { lastDone, lastTrained: { chest: 1 } });
  assert.ok(plan.notices.some((n) => n.kind === 'trainedRecently' && n.parts.join() === 'chest' && n.days === 1));
  assert.ok(plan.items.filter((i) => lastDone[i.id]).length <= plan.items.length / 2);
});

test('corpo inteiro cobre as sete partes antes de repetir alguma', () => {
  for (let seed = 0; seed < 30; seed++) {
    const choices: Choices = { ...gym, parts: FULL_BODY_PARTS, minutes: 60 };
    const plan = generate(catalog, choices, {}, seed);
    assert.equal(new Set(plan.items.map((i) => i.part)).size, 7);
  }
});

test('força pesada só com as duas pernas ou os dois braços', () => {
  for (let seed = 0; seed < 60; seed++) {
    const choices: Choices = { ...gym, parts: ['back', 'quads', 'glutes'], goal: 'strength', level: 'advanced' };
    for (const item of generate(catalog, { ...choices, equipment: EQUIPMENT }, {}, seed).items) {
      if (item.repsMax === 6) assert.equal(item.isUnilateral, false, item.slug);
    }
  }
});

test('o tempo mostrado é o pedido quando o treino cabe nele', () => {
  assert.equal(shownMinutes(32.5 * 60, 30), 30);
  assert.equal(shownMinutes(24 * 60, 45), 25);
});

test('trocar oferece só o que cabe nas escolhas e refaz a conta do tempo', () => {
  for (let seed = 0; seed < 30; seed++) {
    const plan = generate(catalog, gym, {}, seed);
    for (const item of plan.items) {
      const options = alternatives(catalog, gym, plan, item.slug);
      assert.ok(options.length > 0 && options.length <= 5, `${item.slug}: ${options.length} opções`);
      const allowed = new Set(available(catalog, gym).map((e) => e.slug));
      for (const option of options) {
        assert.ok(allowed.has(option.slug));
        const next = swap(catalog, gym, plan, item.slug, option);
        assert.equal(new Set(next.items.map((i) => i.slug)).size, plan.items.length);
        const sum = next.items.reduce((n, i) => n + secondsFor(bySlug.get(i.slug)!, i), 300);
        assert.equal(next.seconds, sum);
      }
    }
  }
});
