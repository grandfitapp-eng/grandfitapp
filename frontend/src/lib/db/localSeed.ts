import type { ExerciseCatalogItem, FoodItem } from '../types';

function f(
  id: string,
  name: string,
  brand: string | null,
  barcode: string | null,
  category: string,
  baseUnit: 'g' | 'ml',
  kcal: number,
  protein: number,
  carbs: number,
  fat: number,
  fiber: number,
  sodium: number,
  servings: [string, number][]
): FoodItem {
  return {
    id,
    source: 'taco',
    barcode,
    name,
    brand,
    category,
    baseUnit,
    kcalPer100: kcal,
    proteinPer100: protein,
    carbsPer100: carbs,
    fatPer100: fat,
    fiberPer100: fiber,
    sodiumMgPer100: sodium,
    isVerified: true,
    isFavorite: false,
    servings: servings.map(([label, amountInBase], idx) => ({
      id: `${id}-s${idx}`,
      label,
      amountInBase,
      isDefault: idx === 0
    }))
  };
}

/** Curated Brazilian TACO/TBCA starter subset for instant offline-first UX */
export const OFFLINE_STARTER_FOODS: FoodItem[] = [
  f('local-taco-01', 'Arroz branco cozido', 'TACO', null, 'Cereais', 'g', 128, 2.5, 28.1, 0.2, 1.6, 1, [
    ['4 col. sopa (100 g)', 100],
    ['1 col. sopa (25 g)', 25],
    ['1 escumadeira (90 g)', 90]
  ]),
  f('local-taco-02', 'Feijão carioca cozido', 'TACO', null, 'Leguminosas', 'g', 76, 4.8, 13.6, 0.5, 8.5, 2, [
    ['1 concha média (100 g)', 100],
    ['1 concha pequena (65 g)', 65]
  ]),
  f('local-taco-03', 'Peito de frango grelhado', 'TACO', null, 'Carnes', 'g', 159, 32.0, 0, 2.5, 0, 50, [
    ['1 filé médio (150 g)', 150],
    ['1 filé pequeno (100 g)', 100]
  ]),
  f('local-taco-04', 'Ovo de galinha cozido', 'TACO', null, 'Ovos', 'g', 146, 13.3, 0.6, 9.5, 0, 146, [
    ['2 unidades (100 g)', 100],
    ['1 unidade (50 g)', 50]
  ]),
  f('local-taco-05', 'Pão francês', 'TACO', null, 'Padaria', 'g', 300, 8.0, 58.6, 3.1, 2.3, 648, [
    ['1 unidade (50 g)', 50],
    ['Meio pão (25 g)', 25]
  ]),
  f('local-taco-06', 'Banana prata', 'TACO', null, 'Frutas', 'g', 98, 1.3, 26.0, 0.1, 2.0, 0, [
    ['1 unidade média (70 g)', 70],
    ['1 unidade grande (90 g)', 90]
  ]),
  f('local-taco-07', 'Aveia em flocos', 'TACO', null, 'Cereais', 'g', 394, 13.9, 66.6, 8.5, 9.1, 5, [
    ['2 col. sopa (30 g)', 30],
    ['1 col. sopa (15 g)', 15]
  ]),
  f('local-taco-08', 'Iogurte natural integral', 'Nestlé', '7891000100103', 'Laticínios', 'g', 69.4, 4.1, 5.3, 3.5, 0, 55, [
    ['1 pote (170 g)', 170],
    ['100 g', 100]
  ]),
  f('local-taco-09', 'Açaí polpa sem açúcar', 'TACO', null, 'Frutas', 'g', 58, 0.8, 6.2, 3.9, 2.6, 6, [
    ['1 tigela (200 g)', 200],
    ['100 g', 100]
  ]),
  f('local-taco-10', 'Tapioca goma hidratada', 'TACO', null, 'Cereais', 'g', 240, 0, 60.0, 0, 0.5, 5, [
    ['3 col. sopa (60 g)', 60],
    ['4 col. sopa (80 g)', 80]
  ]),
  f('local-taco-11', 'Queijo minas frescal', 'TACO', null, 'Laticínios', 'g', 264, 17.4, 3.2, 20.2, 0, 31, [
    ['1 fatia média (30 g)', 30],
    ['2 fatias (60 g)', 60]
  ]),
  f('local-taco-12', 'Patinho bovino moído refogado', 'TACO', null, 'Carnes', 'g', 219, 35.9, 0, 7.3, 0, 60, [
    ['4 col. sopa (120 g)', 120],
    ['100 g', 100]
  ]),
  f('local-taco-13', 'Batata doce cozida', 'TACO', null, 'Raízes', 'g', 77, 0.6, 18.4, 0.1, 2.2, 9, [
    ['1 unidade média (150 g)', 150],
    ['100 g', 100]
  ]),
  f('local-taco-14', 'Mandioca cozida (aipim)', 'TACO', null, 'Raízes', 'g', 125, 0.6, 30.1, 0.3, 1.6, 1, [
    ['2 pedaços (120 g)', 120],
    ['100 g', 100]
  ]),
  f('local-taco-15', 'Salmão grelhado', 'TACO', null, 'Peixes', 'g', 243, 26.1, 0, 14.5, 0, 65, [
    ['1 posta média (140 g)', 140],
    ['100 g', 100]
  ]),
  f('local-taco-16', 'Whey Protein Concentrado', 'Growth', '7898654321098', 'Suplementos', 'g', 400, 78.0, 10.0, 5.5, 0, 180, [
    ['1 scoop (30 g)', 30],
    ['2 scoops (60 g)', 60]
  ]),
  f('local-taco-17', 'Leite desnatado UHT', 'Italac', null, 'Laticínios', 'ml', 35, 3.2, 5.0, 0.2, 0, 50, [
    ['1 copo (200 ml)', 200],
    ['1 xícara (240 ml)', 240]
  ]),
  f('local-taco-18', 'Azeite de oliva extravirgem', 'TACO', null, 'Gorduras', 'ml', 884, 0, 0, 100, 0, 0, [
    ['1 col. sopa (13 ml)', 13],
    ['1 col. chá (5 ml)', 5]
  ]),
  f('local-taco-19', 'Café coado sem açúcar', 'TACO', null, 'Bebidas', 'ml', 2, 0.1, 0.3, 0, 0, 2, [
    ['1 xícara (150 ml)', 150],
    ['1 copo americano (180 ml)', 180]
  ]),
  f('local-taco-20', 'Pão de forma integral', 'Wickbold', null, 'Padaria', 'g', 253, 9.4, 49.9, 3.7, 6.9, 430, [
    ['2 fatias (50 g)', 50],
    ['1 fatia (25 g)', 25]
  ]),
  f('local-taco-21', 'Pasta de amendoim integral', 'TACO', null, 'Oleaginosas', 'g', 588, 25.0, 20.0, 50.0, 6.0, 15, [
    ['1 col. sopa (15 g)', 15],
    ['2 col. sopa (30 g)', 30]
  ]),
  f('local-taco-22', 'Cuscuz de milho cozido', 'TACO', null, 'Cereais', 'g', 113, 2.2, 25.3, 0.7, 2.1, 210, [
    ['1 fatia média (120 g)', 120],
    ['100 g', 100]
  ]),
  f('local-taco-23', 'Maçã fuji com casca', 'TACO', null, 'Frutas', 'g', 56, 0.3, 15.2, 0, 1.3, 0, [
    ['1 unidade média (130 g)', 130]
  ]),
  f('local-taco-24', 'Brócolis cozido no vapor', 'TACO', null, 'Vegetais', 'g', 25, 2.1, 4.4, 0.5, 3.4, 2, [
    ['1 xícara (90 g)', 90],
    ['100 g', 100]
  ])
];

export const OFFLINE_EXERCISE_CATALOG: ExerciseCatalogItem[] = [
  { id: 'ex-1', slug: 'musculacao-moderada', name: 'Musculação (moderada)', category: 'Força', metValue: 5.0 },
  { id: 'ex-2', slug: 'musculacao-intensa', name: 'Musculação (intensa)', category: 'Força', metValue: 6.0 },
  { id: 'ex-3', slug: 'caminhada-rapida', name: 'Caminhada rápida', category: 'Cardio', metValue: 4.3 },
  { id: 'ex-4', slug: 'corrida-moderada', name: 'Corrida moderada (8 km/h)', category: 'Cardio', metValue: 8.3 },
  { id: 'ex-5', slug: 'corrida-intensa', name: 'Corrida intensa (11 km/h)', category: 'Cardio', metValue: 11.0 },
  { id: 'ex-6', slug: 'ciclismo-moderado', name: 'Ciclismo moderado', category: 'Cardio', metValue: 6.8 },
  { id: 'ex-7', slug: 'natacao-moderada', name: 'Natação moderada', category: 'Cardio', metValue: 7.0 },
  { id: 'ex-8', slug: 'futebol-recreativo', name: 'Futebol recreativo', category: 'Esportes', metValue: 7.0 },
  { id: 'ex-9', slug: 'jiu-jitsu', name: 'Jiu-jitsu / Luta', category: 'Esportes', metValue: 10.3 },
  { id: 'ex-10', slug: 'pilates', name: 'Pilates', category: 'Mobilidade', metValue: 3.0 },
  { id: 'ex-11', slug: 'yoga-vinyasa', name: 'Yoga (Vinyasa)', category: 'Mobilidade', metValue: 4.0 },
  { id: 'ex-12', slug: 'pular-corda', name: 'Pular corda', category: 'Cardio', metValue: 11.8 }
];
