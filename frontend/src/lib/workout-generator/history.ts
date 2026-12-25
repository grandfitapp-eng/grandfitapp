/** O que o gerador aproveita dos treinos já feitos. Funções puras: o dia de hoje entra como dado. */
import type { LastSessionSetSnap, WorkoutSessionRecord } from '../types';
import { BALANCE_PARTS, PARTS, type Part } from './rules.ts';

const DAY_MS = 86_400_000;
const REMEMBER_DAYS = 28;
const WEEK_DAYS = 7;

export interface TrainingHistory {
  /** id do exercício -> dias desde a última vez. */
  lastDone: Record<string, number>;
  /** Parte do corpo -> dias desde o último treino dela. */
  lastTrained: Partial<Record<Part, number>>;
  /** id do exercício -> séries da última vez, para repetir a carga. */
  lastSets: Record<string, LastSessionSetSnap[]>;
}

/** Lê os últimos 28 dias. Treino com data no futuro é ignorado. */
export function readHistory(sessions: readonly WorkoutSessionRecord[], today: string): TrainingHistory {
  const history: TrainingHistory = { lastDone: {}, lastTrained: {}, lastSets: {} };
  const now = Date.parse(today);
  const newestFirst = [...sessions].sort(
    (a, b) => b.logDate.localeCompare(a.logDate) || b.startedAt.localeCompare(a.startedAt)
  );
  for (const session of newestFirst) {
    const days = Math.round((now - Date.parse(session.logDate)) / DAY_MS);
    if (!(days >= 0 && days <= REMEMBER_DAYS)) continue;
    for (const done of session.exercises) {
      history.lastDone[done.exerciseId] ??= days;
      if (done.sets.length > 0) history.lastSets[done.exerciseId] ??= done.sets;
      const part = done.muscleGroup as Part;
      if (PARTS.includes(part)) history.lastTrained[part] ??= days;
    }
  }
  return history;
}

/**
 * Até duas partes grandes sem nenhum exercício nos últimos 7 dias.
 * Quem não treinou na semana não recebe sugestão: tudo estaria "faltando".
 */
export function partsMissedThisWeek(history: TrainingHistory): Part[] {
  const trained = (part: Part) => (history.lastTrained[part] ?? WEEK_DAYS) < WEEK_DAYS;
  if (!PARTS.some(trained)) return [];
  return BALANCE_PARTS.filter((part) => !trained(part)).slice(0, 2);
}
