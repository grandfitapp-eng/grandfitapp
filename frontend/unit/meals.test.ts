import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { MealSlot } from '../src/lib/types.ts';
import { visibleMeals, withLayout } from '../src/lib/utils/meals.ts';
import { moved, reordered } from '../src/lib/utils/reorder.ts';

const meal = (id: string, slug: string, name: string, foods: string[] = [], isArchived = false) =>
  ({
    id, slug, name, sortOrder: 1, isArchived,
    totalKcal: foods.length * 100, totalProteinG: 0, totalCarbsG: 0, totalFatG: 0,
    entries: foods.map((f) => ({ id: f, mealSlotId: id, foodName: f }))
  }) as unknown as MealSlot;
const names = (meals: MealSlot[]) => meals.map((m) => m.name);

test('a ordem muda só entre as refeições da tela; a apagada fica no lugar', () => {
  const meals = [meal('a', 'breakfast', 'Café'), meal('b', 'lunch', 'Almoço', [], true), meal('c', 'snacks', 'Lanches'), meal('d', 'dinner', 'Jantar')];
  const next = reordered(meals, moved(['a', 'c', 'd'], 2, 0));
  assert.deepEqual(names(next), ['Jantar', 'Almoço', 'Café', 'Lanches']);
  assert.deepEqual(next.map((m) => m.sortOrder), [1, 2, 3, 4]);
});

test('um dia guardado recebe nomes, ordem e apagadas de hoje sem perder alimentos', () => {
  const saved = [meal('slot-lunch', 'lunch', 'Almoço', ['Arroz']), meal('x', 'custom', 'Ceia', ['Chá']), meal('y', 'custom', 'Vazia')];
  // Depois de entrar na conta, o almoço tem outro identificador.
  const day = withLayout(saved, [meal('n', 'custom', 'Pré-treino', ['Outro dia']), meal('uuid', 'lunch', 'Comida', [], true)]);
  assert.deepEqual(names(day), ['Pré-treino', 'Comida', 'Ceia']);
  assert.deepEqual([day[0].entries.length, day[0].totalKcal], [0, 0]);
  assert.deepEqual([day[1].entries[0].foodName, day[1].entries[0].mealSlotId, day[1].totalKcal], ['Arroz', 'uuid', 100]);
});

test('refeição apagada só aparece no dia que tem alimentos nela', () => {
  const day = (foods: string[]) => ({ meals: [meal('a', 'lunch', 'Almoço'), meal('b', 'snacks', 'Lanches', foods, true)] }) as never;
  assert.deepEqual(names(visibleMeals(day([]))), ['Almoço']);
  assert.deepEqual(names(visibleMeals(day(['Maçã']))), ['Almoço', 'Lanches']);
});
