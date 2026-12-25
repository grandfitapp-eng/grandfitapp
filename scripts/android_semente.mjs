// Leva para o app Android os mesmos alimentos, atividades, modelos e exercícios que o app do navegador
// já traz consigo. Uso: node scripts/android_semente.mjs [--check]
// Também grava treinos montados pelo gerador do navegador, para o teste do Android comparar com os dele.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { OFFLINE_EXERCISE_CATALOG, OFFLINE_STARTER_FOODS } from '../frontend/src/lib/db/localSeed.ts';
import { LOCAL_WORKOUT_TEMPLATES, OFFLINE_WORKOUT_EXERCISES } from '../frontend/src/lib/db/workoutSeedFallback.ts';
import { alternatives, generate } from '../frontend/src/lib/workout-generator/generate.ts';
import { ACCESSORIES, EQUIPMENT, FULL_BODY_PARTS, PARTS } from '../frontend/src/lib/workout-generator/rules.ts';
import { loadCatalog } from '../frontend/unit/catalog.ts';

const catalog = loadCatalog();
const pick = (list, n) => list[n % list.length];
const partSets = [...PARTS.map((p) => [p]), ['chest', 'back'], ['quads', 'glutes'], ['chest', 'triceps', 'core'], FULL_BODY_PARTS, PARTS];
const equipmentSets = [EQUIPMENT, ['bodyweight'], ['dumbbell', 'band'], ['barbell', 'machine', 'cable'], ['kettlebell', 'other']];
const cases = Array.from({ length: 240 }, (_, n) => {
  const choices = {
    parts: pick(partSets, n),
    equipment: pick(equipmentSets, n * 7 + Math.floor(n / 5)),
    accessories: pick([[], ['bench'], ACCESSORIES, ['gym'], ['incline_bench', 'pullup_bar']], n * 3 + Math.floor(n / 7)),
    level: pick(['beginner', 'intermediate', 'advanced'], n + Math.floor(n / 3)),
    goal: pick(['health', 'muscle', 'strength'], n + Math.floor(n / 11)),
    minutes: pick([20, 30, 45, 60], n + Math.floor(n / 13))
  };
  const seed = n * 7919;
  const first = generate(catalog, choices, {}, seed);
  const context = {
    lastDone: Object.fromEntries(first.items.slice(0, 2).map((i, k) => [i.id, k * 5 + 1])),
    lastTrained: { [choices.parts[0]]: n % 3 },
    favorites: first.items.slice(-1).map((i) => i.id),
    justShown: n % 2 ? first.items.map((i) => i.slug) : [],
    isMinor: n % 4 === 0
  };
  const plan = generate(catalog, choices, context, seed);
  const swaps = plan.items[0] ? alternatives(catalog, choices, plan, plan.items[0].slug, context).map((e) => e.slug) : [];
  return { choices, context, seed, plan, swaps };
});

const files = {
  'main/assets/alimentos.json': OFFLINE_STARTER_FOODS,
  'main/assets/atividades.json': OFFLINE_EXERCISE_CATALOG,
  'main/assets/modelos.json': LOCAL_WORKOUT_TEMPLATES,
  'main/assets/exercicios.json': OFFLINE_WORKOUT_EXERCISES,
  'test/resources/catalogo.json': catalog,
  'test/resources/treinos_gerados.json': cases
};
const dir = new URL('../android/app/src/', import.meta.url);
for (const folder of ['main/assets', 'test/resources']) mkdirSync(new URL(folder, dir), { recursive: true });
for (const [name, data] of Object.entries(files)) {
  const path = new URL(name, dir);
  const text = `${JSON.stringify(data)}\n`;
  if (process.argv.includes('--check')) {
    if (readFileSync(path, 'utf8') !== text) {
      console.error(`${name} está diferente do app do navegador: rode node scripts/android_semente.mjs`);
      process.exitCode = 1;
    }
  } else writeFileSync(path, text);
}
