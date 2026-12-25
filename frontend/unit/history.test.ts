import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { WorkoutSessionRecord } from '../src/lib/types.ts';
import { generate } from '../src/lib/workout-generator/generate.ts';
import { partsMissedThisWeek, readHistory } from '../src/lib/workout-generator/history.ts';
import { BALANCE_PARTS, PARTS } from '../src/lib/workout-generator/rules.ts';
import { missedText, noticeText } from '../src/lib/workout-generator/texts.ts';
import { loadCatalog } from './catalog.ts';

const TODAY = '2026-12-24';

function session(logDate: string, done: Record<string, string>, weightKg = 20): WorkoutSessionRecord {
  return {
    logDate,
    startedAt: `${logDate}T10:00:00Z`,
    exercises: Object.entries(done).map(([exerciseId, muscleGroup]) => ({
      exerciseId,
      muscleGroup,
      sets: [{ setNumber: 1, setType: 'normal', weightKg, reps: 10, durationSec: null, distanceM: null }]
    }))
  } as unknown as WorkoutSessionRecord;
}

test('lê só os últimos 28 dias e fica com o treino mais recente de cada exercício', () => {
  const history = readHistory(
    [
      session('2026-12-10', { a: 'chest' }, 30),
      session('2026-12-23', { a: 'chest', b: 'mobility' }, 32.5),
      session('2026-11-26', { c: 'back' }),
      session('2026-11-25', { d: 'quads' }),
      session('2026-12-25', { e: 'glutes' })
    ],
    TODAY
  );
  assert.deepEqual(history.lastDone, { a: 1, b: 1, c: 28 });
  assert.deepEqual(history.lastTrained, { chest: 1, back: 28 });
  assert.equal(history.lastSets.a[0].weightKg, 32.5);
});

test('semana sem treino, ou só com alongamento, não gera sugestão', () => {
  assert.deepEqual(partsMissedThisWeek(readHistory([], TODAY)), []);
  assert.deepEqual(partsMissedThisWeek(readHistory([session('2026-12-17', { a: 'chest' })], TODAY)), []);
  assert.deepEqual(partsMissedThisWeek(readHistory([session(TODAY, { a: 'mobility' })], TODAY)), []);
});

test('sugere no máximo duas partes grandes, e nenhuma quando todas foram treinadas', () => {
  const some = readHistory([session('2026-12-18', { a: 'quads', b: 'chest' })], TODAY);
  assert.deepEqual(partsMissedThisWeek(some), ['back', 'hamstrings']);
  assert.equal(
    missedText(partsMissedThisWeek(some)),
    'Nos últimos 7 dias, você não fez exercícios de costas nem de posterior de coxa.'
  );
  const all = readHistory([session(TODAY, Object.fromEntries(BALANCE_PARTS.map((p) => [p, p])))], TODAY);
  assert.deepEqual(partsMissedThisWeek(all), []);
});

test('partes treinadas no mesmo dia viram um aviso só', () => {
  const plan = generate(
    loadCatalog(),
    { parts: ['chest', 'triceps', 'back'], equipment: ['machine', 'cable'], accessories: ['gym'], level: 'beginner', goal: 'health', minutes: 45 },
    { lastTrained: { chest: 1, triceps: 1, back: 2 } }
  );
  const recent = plan.notices.filter((n) => n.kind === 'trainedRecently');
  assert.equal(recent.length, 1);
  assert.equal(
    noticeText(recent[0], { equipment: [], level: 'beginner', minutes: 45, asked: 45, parts: PARTS }),
    'Você treinou peito e tríceps ontem. Pode valer dar mais um dia de descanso.'
  );
});
