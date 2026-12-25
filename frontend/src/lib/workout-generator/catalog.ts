/** Catálogo do gerador: fica no aparelho e se atualiza sozinho quando há internet. */
import { api } from '../api/client';
import { localDb } from '../db/idb';
import type { LastSessionSetSnap, WorkoutExercise } from '../types';
import type { GeneratorExercise } from './generate';

export type CatalogItem = Omit<
  WorkoutExercise,
  'isCustom' | 'isFavorite' | 'bestWeightKg' | 'best1rmKg' | 'lastSessionSets' | 'pinnedNote'
> &
  GeneratorExercise;

export interface GeneratorCatalog {
  version: string;
  items: CatalogItem[];
}

export function loadStoredCatalog(): Promise<GeneratorCatalog | null> {
  return localDb.getGeneratorData<GeneratorCatalog>('generator-catalog');
}

/** O servidor responde 304 quando nada mudou, e o navegador devolve a cópia que já tem. */
export async function fetchCatalog(stored: GeneratorCatalog | null): Promise<GeneratorCatalog> {
  const fresh = await api.request<GeneratorCatalog>('/api/v1/workouts/generator/catalog');
  if (fresh.version !== stored?.version) await localDb.saveGeneratorData('generator-catalog', fresh);
  return fresh;
}

/** Junta o que a pessoa já fez com o exercício: última carga, recordes, favorito e nota. */
export function toWorkoutExercise(
  item: CatalogItem,
  known: WorkoutExercise | undefined,
  lastSets: LastSessionSetSnap[] = []
): WorkoutExercise {
  return {
    id: item.id,
    isCustom: false,
    slug: item.slug,
    namePt: item.namePt,
    muscleGroup: item.muscleGroup,
    primaryMuscles: item.primaryMuscles,
    secondaryMuscles: item.secondaryMuscles,
    equipment: item.equipment,
    trackingMode: item.trackingMode,
    level: item.level,
    metValue: item.metValue,
    instructionsPt: item.instructionsPt,
    commonMistakesPt: item.commonMistakesPt,
    mediaKind: item.mediaKind,
    mediaUrl: item.mediaUrl,
    posterUrl: item.posterUrl,
    isFavorite: known?.isFavorite ?? false,
    bestWeightKg: known?.bestWeightKg ?? null,
    best1rmKg: known?.best1rmKg ?? null,
    // O aparelho só guarda parte da biblioteca: sem ela, a última carga vem dos treinos feitos.
    lastSessionSets: known?.lastSessionSets.length ? known.lastSessionSets : lastSets,
    pinnedNote: known?.pinnedNote ?? null
  };
}
