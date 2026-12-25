// Mostra treinos por escrito, para a revisão interna: node unit/show.ts
import { generate, shownMinutes, type Choices } from '../src/lib/workout-generator/generate.ts';
import { EQUIPMENT, FULL_BODY_PARTS, type Part } from '../src/lib/workout-generator/rules.ts';
import { loadCatalog } from './catalog.ts';

const catalog = loadCatalog();
const names = new Map(catalog.map((e) => [e.slug, `${e.namePt} [${e.equipment}]`]));
const base = { level: 'beginner', goal: 'muscle', minutes: 45, accessories: [] } as const;
const cases: [string, Choices][] = [
  ['Peito e tríceps, halteres com banco', { ...base, parts: ['chest', 'triceps'], equipment: ['dumbbell'], accessories: ['incline_bench'] }],
  ['Corpo inteiro, academia', { ...base, parts: FULL_BODY_PARTS, equipment: ['machine', 'cable', 'dumbbell'], accessories: ['gym'] }],
  ['Corpo inteiro em casa sem nada, 30 min', { ...base, parts: FULL_BODY_PARTS, equipment: ['bodyweight'], minutes: 30, goal: 'health' }],
  ['Costas e bíceps, academia, intermediário, força, 60', { ...base, parts: ['back', 'biceps'], equipment: ['barbell', 'cable', 'machine', 'dumbbell'], accessories: ['gym'], level: 'intermediate', goal: 'strength', minutes: 60 }],
  ['Pernas e glúteos, avançado, tudo, 60', { ...base, parts: ['quads', 'hamstrings', 'glutes', 'calves'], equipment: ['barbell', 'machine', 'dumbbell'], accessories: ['gym'], level: 'advanced', minutes: 60 }],
  ['Pernas só halteres, 30', { ...base, parts: ['quads', 'hamstrings', 'glutes', 'calves'], equipment: ['dumbbell'], minutes: 30 }],
  ['Ombros e braços com elástico', { ...base, parts: ['shoulders', 'biceps', 'triceps'], equipment: ['band'] }],
  ['Abdômen peso do corpo, 20', { ...base, parts: ['core'], equipment: ['bodyweight'], minutes: 20 }],
  ['Todas as partes, tudo, 60', { ...base, parts: ['chest', 'back', 'shoulders', 'biceps', 'triceps', 'forearms', 'core', 'quads', 'hamstrings', 'glutes', 'calves'] as Part[], equipment: EQUIPMENT, accessories: ['gym'], minutes: 60 }]
];
const seed = Number(process.argv[2] ?? 0);
for (const [title, choices] of cases) {
  const plan = generate(catalog, choices, {}, seed);
  console.log(`\n${title}: cerca de ${shownMinutes(plan.seconds, choices.minutes)} min (${(plan.seconds / 60).toFixed(1)})`);
  for (const i of plan.items)
    console.log(`  ${i.sets} séries de ${i.repsMin} a ${i.repsMax}${i.byTime ? ' s' : ''}, ${i.rest} s  ${names.get(i.slug)}`);
  for (const n of plan.notices) console.log('  !', JSON.stringify(n));
}
