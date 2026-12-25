import { readFileSync } from 'node:fs';
import type { GeneratorExercise } from '../src/lib/workout-generator/generate.ts';

interface Item extends GeneratorExercise {
  namePt: string;
}

const read = (name: string) =>
  JSON.parse(readFileSync(new URL(`../../backend/data/${name}`, import.meta.url), 'utf8'));

/** O mesmo catálogo que o servidor entrega em /workouts/generator/catalog. */
export function loadCatalog(): Item[] {
  const info = new Map(read('workout_generator_br.json').map((g: { slug: string }) => [g.slug, g]));
  return read('workout_exercises_br.json').flatMap((e: Record<string, unknown>, index: number) => {
    const g = info.get(e.slug as string) as Record<string, unknown> | undefined;
    if (!g) return [];
    return [
      {
        id: e.id,
        slug: e.slug,
        namePt: e.name_pt,
        muscleGroup: e.muscle_group,
        equipment: e.equipment,
        trackingMode: e.tracking_mode,
        level: e.level,
        mechanic: g.mechanic,
        movementPattern: g.movement_pattern,
        variationFamily: g.variation_family,
        requirements: g.requirements,
        isUnilateral: g.is_unilateral,
        generatorStatus: g.generator_status,
        popularityScore: index < 80 ? 200 - index : 20
      }
    ];
  });
}
