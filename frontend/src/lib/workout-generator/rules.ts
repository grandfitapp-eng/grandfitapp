/**
 * Regras do gerador de treinos, só dados (docs/GERADOR-TREINOS-PLAN.md, seção 5).
 * Mudou algo aqui? Aumente RULES_VERSION: ela identifica como um treino relatado foi montado.
 *
 * Sem importar Svelte nem usar sintaxe que precise de transformação: os testes rodam com `node --test`.
 */
export const RULES_VERSION = 1;

export const PARTS = [
  'chest',
  'back',
  'shoulders',
  'biceps',
  'triceps',
  'forearms',
  'core',
  'quads',
  'hamstrings',
  'glutes',
  'calves'
] as const;
export type Part = (typeof PARTS)[number];

export const EQUIPMENT = [
  'bodyweight',
  'dumbbell',
  'barbell',
  'machine',
  'cable',
  'kettlebell',
  'band',
  'other'
] as const;
export type Equipment = (typeof EQUIPMENT)[number];

export const ACCESSORIES = ['bench', 'incline_bench', 'pullup_bar', 'dip_bars', 'anchor', 'gym'] as const;
export type Accessory = (typeof ACCESSORIES)[number];

export type Level = 'beginner' | 'intermediate' | 'advanced';
export type Goal = 'health' | 'muscle' | 'strength';
export type Minutes = 20 | 30 | 45 | 60;

/** Quem tem um apoio também tem os da lista. */
export const ACCESSORY_INCLUDES: Partial<Record<Accessory, readonly Accessory[]>> = {
  incline_bench: ['bench'],
  gym: ACCESSORIES
};

/** Partes grandes primeiro: elas entram antes quando o tempo é curto. */
export const PART_PRIORITY: readonly Part[] = [
  'quads',
  'back',
  'chest',
  'hamstrings',
  'glutes',
  'shoulders',
  'triceps',
  'biceps',
  'core',
  'calves',
  'forearms'
];

/** Partes sugeridas quando passam a semana sem exercício. As pequenas trabalham junto com estas. */
export const BALANCE_PARTS: readonly Part[] = PART_PRIORITY.filter(
  (p) => !['triceps', 'biceps', 'calves', 'forearms'].includes(p)
);

/** Vagas de cada parte, em ordem. Cada vaga aceita qualquer um dos movimentos listados. */
export const RECIPES: Record<Part, readonly (readonly string[])[]> = {
  chest: [
    ['horizontal_push'],
    ['incline_push'],
    ['chest_fly'],
    ['horizontal_push', 'incline_push', 'decline_push', 'chest_pullover']
  ],
  back: [
    ['vertical_pull'],
    ['row'],
    ['row', 'vertical_pull', 'lat_isolation'],
    ['back_extension', 'shrug', 'scapular']
  ],
  shoulders: [['overhead_push'], ['lateral_raise'], ['rear_delt'], ['front_raise']],
  biceps: [['curl'], ['hammer_curl', 'reverse_curl'], ['supported_curl']],
  triceps: [
    ['triceps_pushdown', 'triceps_press'],
    ['overhead_extension'],
    ['kickback_triceps', 'lying_extension']
  ],
  forearms: [['wrist_flexion'], ['wrist_extension'], ['grip']],
  core: [['anti_movement'], ['trunk_flexion'], ['rotation'], ['leg_raise']],
  quads: [['squat'], ['lunge'], ['knee_extension'], ['adduction']],
  hamstrings: [['hip_hinge'], ['knee_flexion'], ['hip_hinge', 'knee_flexion']],
  glutes: [['hip_extension'], ['step_up'], ['abduction'], ['kickback_glute']],
  calves: [['calf_standing'], ['calf_seated']]
};

/** Com 7 partes ou mais, o treino vira corpo inteiro e segue esta ordem, cortada pelo tempo. */
export const FULL_BODY_FROM = 7;
export const FULL_BODY_PARTS: readonly Part[] = [
  'quads',
  'chest',
  'back',
  'hamstrings',
  'shoulders',
  'core',
  'calves'
];
export const FULL_BODY_RECIPE: readonly { part: Part; patterns: readonly string[] }[] = [
  { part: 'quads', patterns: ['squat', 'lunge'] },
  { part: 'chest', patterns: ['horizontal_push', 'incline_push', 'decline_push'] },
  { part: 'back', patterns: ['row', 'vertical_pull'] },
  { part: 'hamstrings', patterns: ['hip_hinge', 'knee_flexion'] },
  { part: 'shoulders', patterns: ['overhead_push', 'lateral_raise'] },
  { part: 'core', patterns: ['anti_movement', 'trunk_flexion'] },
  { part: 'calves', patterns: ['calf_standing', 'calf_seated'] },
  { part: 'glutes', patterns: ['hip_extension', 'step_up'] },
  { part: 'triceps', patterns: ['triceps_pushdown', 'triceps_press', 'overhead_extension'] },
  { part: 'biceps', patterns: ['curl', 'hammer_curl'] },
  { part: 'forearms', patterns: ['wrist_flexion', 'grip'] },
  { part: 'back', patterns: ['vertical_pull', 'lat_isolation'] }
];

export const MAX_EXERCISES = 8;
/** Exercícios por parte em uma sessão. As séries saem daqui: no máximo 3 por exercício. */
export const PART_LIMIT: Record<Level, number> = { beginner: 3, intermediate: 4, advanced: 5 };

export const SCORE = {
  // Baixo de propósito: com peso alto, quem é intermediário recebia variações raras no lugar dos básicos.
  level: 5,
  featured: 15,
  favorite: 12,
  knownLoad: 8,
  otherEquipment: 4,
  doneTwoDaysAgo: -25,
  justShown: -40
} as const;
export const FEATURED_POPULARITY = 100;
/** O sorteio escolhe entre os que ficam até esta distância do melhor. */
export const DRAW_RANGE = 15;
export const DRAW_SIZE = 5;

export interface Dose {
  repsMin: number;
  repsMax: number;
  rest: number;
}
/** Repetições e descanso: [movimento grande, isolado]. */
export const DOSES: Record<Goal | 'strength_gentle', readonly [Dose, Dose]> = {
  health: [
    { repsMin: 10, repsMax: 15, rest: 75 },
    { repsMin: 10, repsMax: 15, rest: 60 }
  ],
  muscle: [
    { repsMin: 8, repsMax: 12, rest: 90 },
    { repsMin: 10, repsMax: 15, rest: 60 }
  ],
  strength: [
    { repsMin: 4, repsMax: 6, rest: 150 },
    { repsMin: 8, repsMax: 12, rest: 90 }
  ],
  // Iniciantes e menores de 18 anos não fazem séries de 4 a 6 repetições.
  strength_gentle: [
    { repsMin: 8, repsMax: 12, rest: 120 },
    { repsMin: 10, repsMax: 15, rest: 60 }
  ]
};
export const BODYWEIGHT_REPS = { repsMin: 8, repsMax: 15 };
export const HOLD: Record<'beginner' | 'experienced', Dose> = {
  beginner: { repsMin: 20, repsMax: 30, rest: 60 },
  experienced: { repsMin: 30, repsMax: 45, rest: 60 }
};

export const TIME = {
  warmup: 300,
  perRep: 4,
  changeCompound: 90,
  changeIsolation: 60,
  /** O treino pode passar até 10% do tempo pedido. */
  tolerance: 1.1
} as const;

/** Partes que combinam quando sobra tempo. */
export const PAIRS_WELL: Record<Part, readonly Part[]> = {
  chest: ['triceps', 'shoulders'],
  back: ['biceps', 'forearms'],
  shoulders: ['triceps', 'chest'],
  biceps: ['back', 'triceps'],
  triceps: ['chest', 'biceps'],
  forearms: ['biceps', 'back'],
  core: ['quads', 'glutes'],
  quads: ['glutes', 'hamstrings'],
  hamstrings: ['quads', 'glutes'],
  glutes: ['quads', 'hamstrings'],
  calves: ['quads', 'hamstrings']
};
