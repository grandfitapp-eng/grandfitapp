import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { ageFrom, calculateMifflinStJeor } from '../src/lib/utils/format.ts';
import {
  activityFrom, bmiBands, bmiOf, healthyWeights, isoFromBr, loseBlocked, maskDate, numberFrom, targetProblem, timeToTarget
} from '../src/lib/utils/plan.ts';

test('o app e o servidor calculam a mesma meta', () => {
  const cases = JSON.parse(readFileSync(new URL('../../backend/tests/fixtures/plan_cases.json', import.meta.url), 'utf8'));
  assert.ok(cases.length >= 100);
  for (const { expected, ...input } of cases) assert.deepEqual(calculateMifflinStJeor(input), expected, JSON.stringify(input));
});

test('IMC: faixas por idade e peso adequado para a altura', () => {
  const label = (bmi: number, age: number) => bmiBands(age)?.find((b) => bmi < b.below)?.label;
  assert.equal(bmiOf(176, 78.4), 25.3);
  assert.deepEqual([18.4, 18.5, 24.9, 25, 29.9, 30].map((v) => label(v, 40)), [
    'Abaixo do peso', 'Peso adequado', 'Peso adequado', 'Sobrepeso', 'Sobrepeso', 'Obesidade'
  ]);
  assert.deepEqual([22, 22.1, 26.9, 27].map((v) => label(v, 60)), ['Abaixo do peso', 'Peso adequado', 'Peso adequado', 'Acima do peso']);
  assert.equal(bmiBands(17), null);
  for (const [height, age] of [[150, 30], [176, 30], [201.5, 45], [160, 70]]) {
    const { min, max } = healthyWeights(height, age)!;
    assert.equal(label(bmiOf(height, min), age), 'Peso adequado');
    assert.equal(label(bmiOf(height, max), age), 'Peso adequado');
  }
});

test('metas de peso inseguras não passam', () => {
  const base = { age: 30, heightCm: 176, weightKg: 78.4 };
  assert.equal(targetProblem({ ...base, goal: 'lose', target: 72 }), null);
  assert.match(targetProblem({ ...base, goal: 'lose', target: 50 })!, /a partir de 57,4 kg/);
  assert.match(targetProblem({ ...base, goal: 'lose', target: 80 })!, /menor/);
  assert.match(targetProblem({ ...base, goal: 'gain', target: 70 })!, /maior/);
  assert.match(targetProblem({ ...base, goal: 'lose', target: NaN })!, /entre 30 e 300/);
  assert.equal(targetProblem({ ...base, goal: 'maintain', target: NaN }), null);
  assert.match(loseBlocked(16, 170, 90)!, /18 anos/);
  assert.match(loseBlocked(30, 176, 55)!, /abaixo/);
  assert.equal(loseBlocked(30, 176, 78.4), null);
});

test('rotina e treinos viram o nível de atividade', () => {
  assert.equal(activityFrom('seated', 0), 'sedentary');
  assert.equal(activityFrom('seated', 3), 'light');
  assert.equal(activityFrom('standing', 5), 'active');
  assert.equal(activityFrom('heavy', 7), 'very_active');
});

test('datas, números e prazos digitados do jeito brasileiro', () => {
  assert.equal(maskDate('15041997'), '15/04/1997');
  assert.equal(maskDate('15/0'), '15/0');
  assert.equal(isoFromBr('15/04/1997'), '1997-04-15');
  assert.equal(isoFromBr('31/02/1997'), null);
  assert.deepEqual([numberFrom('78,4'), numberFrom(' 78.4 ')], [78.4, 78.4]);
  assert.ok(Number.isNaN(numberFrom('78,')) && Number.isNaN(numberFrom('')));
  assert.equal(timeToTarget(2, 0.4), 'cerca de 5 semanas');
  assert.equal(timeToTarget(8, 0.37), 'cerca de 5 meses');
  const now = new Date();
  const birth = (y: number, d: Date) => `${d.getFullYear() - y}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  assert.equal(ageFrom(birth(30, now)), 30);
  assert.equal(ageFrom(birth(30, new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1))), 29);
});
