import { localDb } from '../db/idb';
import { uuidv7 } from '../utils/format';
import { withLayout } from '../utils/meals';
import { reordered } from '../utils/reorder';
import { app } from './appState.svelte';

/** F03: criar, renomear, apagar e mudar a ordem das refeições. Carregado só quando alguém mexe nelas. */

export async function createMeal(name: string) {
  const clean = name.trim();
  if (!clean) return;
  app.showNewMealSlotSheet = false;
  const archived = app.diary.meals.find((m) => m.isArchived && m.name.toLowerCase() === clean.toLowerCase());
  if (archived) return restoreMeal(archived.id);
  const id = uuidv7();
  const sortOrder = Math.max(0, ...app.diary.meals.map((m) => m.sortOrder)) + 1;
  await app.setMeals([
    ...app.diary.meals,
    { id, slug: 'custom', name: clean, sortOrder, isArchived: false, totalKcal: 0, totalProteinG: 0, totalCarbsG: 0, totalFatG: 0, entries: [] }
  ]);
  await app.dispatchMutation('meal_slot.create', { id, name: clean });
  app.showToast(`Refeição "${clean}" criada`, { durationMs: 2400 });
}

export async function renameActiveMeal(name: string) {
  const meal = app.activeMealSlot;
  const clean = name.trim();
  app.renamingMeal = false;
  if (!meal || !clean || clean === meal.name) return;
  await app.setMeals(app.diary.meals.map((m) => (m.id === meal.id ? { ...m, name: clean } : m)));
  // O resumo de calorias por refeição lê os dias guardados neste aparelho.
  for (const day of await localDb.getAllDiaryDays()) {
    await localDb.saveDiaryDay({ ...day, meals: withLayout(day.meals, app.diary.meals) });
  }
  await app.dispatchMutation('meal_slot.rename', { ...app.mealRef(meal.id), name: clean });
  app.showToast(`Refeição renomeada para "${clean}"`, { durationMs: 2400 });
}

async function setArchived(id: string, isArchived: boolean) {
  await app.setMeals(app.diary.meals.map((m) => (m.id === id ? { ...m, isArchived } : m)));
  await app.dispatchMutation('meal_slot.archive', { ...app.mealRef(id), isArchived });
}

export async function archiveMeal(id: string) {
  const meal = app.diary.meals.find((m) => m.id === id);
  if (!meal || app.diary.meals.filter((m) => !m.isArchived).length < 2) return;
  await setArchived(id, true);
  app.showToast(
    meal.entries.length > 0
      ? `${meal.name} apagada. Neste dia ela continua, porque tem alimentos.`
      : `${meal.name} apagada`,
    { undoLabel: 'Desfazer', durationMs: 6000, onUndo: () => void restoreMeal(id) }
  );
}

export async function restoreMeal(id: string) {
  await setArchived(id, false);
  const name = app.diary.meals.find((m) => m.id === id)?.name;
  app.showToast(`${name} voltou para o diário`, { durationMs: 2400 });
}

/** `ids`: a nova ordem das refeições que estão na tela. */
export async function orderMeals(ids: string[]) {
  const meals = reordered(app.diary.meals, ids);
  await app.setMeals(meals);
  await app.dispatchMutation('meal_slot.reorder', {
    meals: meals.map((m) => ({ mealSlotId: m.id, mealSlug: m.slug }))
  });
}
