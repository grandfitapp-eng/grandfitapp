import type { DiaryDay, MealSlot } from '../types';

/** Quais refeições a pessoa tem, em que ordem e quais ela apagou. Vale para todos os dias. */
export type MealLayout = Array<Pick<MealSlot, 'id' | 'slug' | 'name' | 'sortOrder' | 'isArchived'>>;

const MEALS_KEY = 'grandfit_meals';

export function readMealLayout(): MealLayout | null {
  try {
    const stored = JSON.parse(localStorage.getItem(MEALS_KEY) ?? 'null');
    return Array.isArray(stored) && stored.length > 0 ? stored : null;
  } catch {
    return null;
  }
}

const metaOf = ({ id, slug, name, sortOrder, isArchived }: MealLayout[number]) => ({ id, slug, name, sortOrder, isArchived });

export const saveMealLayout = (meals: MealSlot[]) => localStorage.setItem(MEALS_KEY, JSON.stringify(meals.map(metaOf)));

export const clearMealLayout = () => localStorage.removeItem(MEALS_KEY);

/** Apagada só aparece no dia em que ainda tem alimentos: as calorias daquele dia não mudam. */
export const visibleMeals = (day: DiaryDay) => day.meals.filter((m) => !m.isArchived || m.entries.length > 0);

/** Aplica nomes, ordem e apagadas de hoje às refeições de um dia guardado neste aparelho. */
export function withLayout(saved: MealSlot[], layout: MealLayout): MealSlot[] {
  const left = [...saved];
  const take = (find: (m: MealSlot) => boolean) => {
    const at = left.findIndex(find);
    return at < 0 ? undefined : left.splice(at, 1)[0];
  };
  const placed = layout.map((meta): MealSlot => {
    // Depois de entrar na conta, as refeições padrão mudam de identificador, mas não de tipo.
    const day = take((m) => m.id === meta.id) ?? take((m) => m.slug === meta.slug && m.slug !== 'custom');
    return {
      totalKcal: 0,
      totalProteinG: 0,
      totalCarbsG: 0,
      totalFatG: 0,
      ...day,
      ...metaOf(meta),
      entries: (day?.entries ?? []).map((e) => (e.mealSlotId === meta.id ? e : { ...e, mealSlotId: meta.id }))
    };
  });
  return [...placed, ...left.filter((m) => m.entries.length > 0)];
}
