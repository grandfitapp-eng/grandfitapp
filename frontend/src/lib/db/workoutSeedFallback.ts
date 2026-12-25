import type { WorkoutExercise, WorkoutTemplateSummary } from '../types';

export const MUSCLE_OPTIONS: ReadonlyArray<{ id: string; label: string }> = [
  { id: 'all', label: 'Todos' },
  { id: 'chest', label: 'Peito' },
  { id: 'back', label: 'Costas' },
  { id: 'quads', label: 'Quadríceps' },
  { id: 'hamstrings', label: 'Posterior' },
  { id: 'glutes', label: 'Glúteos' },
  { id: 'shoulders', label: 'Ombros' },
  { id: 'biceps', label: 'Bíceps' },
  { id: 'triceps', label: 'Tríceps' },
  { id: 'forearms', label: 'Antebraços' },
  { id: 'core', label: 'Core' },
  { id: 'calves', label: 'Panturrilha' },
  { id: 'cardio', label: 'Cardio' },
  { id: 'mobility', label: 'Mobilidade' }
];

export const EQUIPMENT_OPTIONS: ReadonlyArray<{ id: string; label: string }> = [
  { id: 'all', label: 'Todos' },
  { id: 'bodyweight', label: 'Sem equip.' },
  { id: 'dumbbell', label: 'Halteres' },
  { id: 'barbell', label: 'Barra' },
  { id: 'machine', label: 'Máquinas' },
  { id: 'cable', label: 'Polia' },
  { id: 'kettlebell', label: 'Kettlebell' },
  { id: 'band', label: 'Elástico' },
  { id: 'other', label: 'Acessórios' }
];

export const MUSCLE_LABELS: Record<string, string> = {
  chest: 'Peito',
  back: 'Costas',
  quads: 'Quadríceps',
  hamstrings: 'Posterior de coxa',
  glutes: 'Glúteos',
  shoulders: 'Ombros',
  biceps: 'Bíceps',
  triceps: 'Tríceps',
  forearms: 'Antebraços',
  core: 'Core / Abdômen',
  calves: 'Panturrilha',
  cardio: 'Cardio',
  mobility: 'Mobilidade'
};

export const EQUIPMENT_LABELS: Record<string, string> = {
  bodyweight: 'Sem equipamento',
  dumbbell: 'Halteres',
  barbell: 'Barra',
  machine: 'Máquina',
  cable: 'Polia',
  kettlebell: 'Kettlebell',
  band: 'Elástico',
  bench: 'Banco',
  other: 'Acessório'
};

export const WEEKDAY_SHORT = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'] as const;

export const LOCAL_WORKOUT_TEMPLATES: ReadonlyArray<
  WorkoutTemplateSummary & {
    routines: Array<{
      name: string;
      description: string;
      weekdays: number[];
      exercises: Array<{ slug: string; sets: number; repsMin: number; repsMax: number; restSec: number }>;
    }>;
  }
> = [
  {
    slug: 'home-bodyweight',
    name: 'Casa sem equipamentos',
    subtitle: 'Corpo inteiro usando apenas o peso corporal',
    environment: 'Em casa',
    daysPerWeek: 3,
    routineCount: 1,
    exerciseCount: 7,
    routines: [
      {
        name: 'Casa · Corpo Inteiro',
        description: 'Rotina completa sem aparelhos (Seg / Qua / Sex)',
        weekdays: [1, 3, 5],
        exercises: [
          { slug: 'bodyweight-squat', sets: 4, repsMin: 12, repsMax: 20, restSec: 60 },
          { slug: 'pushups', sets: 4, repsMin: 8, repsMax: 15, restSec: 60 },
          { slug: 'bodyweight-walking-lunge', sets: 3, repsMin: 10, repsMax: 14, restSec: 60 },
          { slug: 'inverted-row', sets: 3, repsMin: 8, repsMax: 14, restSec: 75 },
          { slug: 'single-leg-glute-bridge', sets: 3, repsMin: 12, repsMax: 16, restSec: 60 },
          { slug: 'bench-dips', sets: 3, repsMin: 10, repsMax: 15, restSec: 60 },
          { slug: 'plank', sets: 3, repsMin: 30, repsMax: 60, restSec: 45 }
        ]
      }
    ]
  },
  {
    slug: 'home-dumbbells',
    name: 'Só halteres (A / B)',
    subtitle: 'Superiores e inferiores completos com um par de halteres',
    environment: 'Em casa',
    daysPerWeek: 4,
    routineCount: 2,
    exerciseCount: 11,
    routines: [
      {
        name: 'Halteres A · Superiores',
        description: 'Peito, costas, ombros e braços com halteres',
        weekdays: [1, 4],
        exercises: [
          { slug: 'dumbbell-bench-press', sets: 4, repsMin: 8, repsMax: 12, restSec: 90 },
          { slug: 'bent-over-two-dumbbell-row', sets: 4, repsMin: 8, repsMax: 12, restSec: 90 },
          { slug: 'dumbbell-shoulder-press', sets: 3, repsMin: 8, repsMax: 12, restSec: 75 },
          { slug: 'side-lateral-raise', sets: 3, repsMin: 12, repsMax: 15, restSec: 60 },
          { slug: 'dumbbell-alternate-bicep-curl', sets: 3, repsMin: 10, repsMax: 14, restSec: 60 },
          { slug: 'standing-dumbbell-triceps-extension', sets: 3, repsMin: 10, repsMax: 14, restSec: 60 }
        ]
      },
      {
        name: 'Halteres B · Pernas e Core',
        description: 'Quadríceps, posteriores, glúteos e abdômen',
        weekdays: [2, 5],
        exercises: [
          { slug: 'goblet-squat', sets: 4, repsMin: 10, repsMax: 14, restSec: 90 },
          { slug: 'stiff-legged-dumbbell-deadlift', sets: 4, repsMin: 10, repsMax: 12, restSec: 90 },
          { slug: 'split-squat-with-dumbbells', sets: 3, repsMin: 8, repsMax: 12, restSec: 75 },
          { slug: 'dumbbell-lunges', sets: 3, repsMin: 10, repsMax: 12, restSec: 75 },
          { slug: 'plank', sets: 3, repsMin: 40, repsMax: 60, restSec: 45 }
        ]
      }
    ]
  },
  {
    slug: 'gym-beginner-fb',
    name: 'Iniciante Academia (Full Body)',
    subtitle: 'Adaptação segura em máquinas e polias 3× por semana',
    environment: 'Academia',
    daysPerWeek: 3,
    routineCount: 1,
    exerciseCount: 7,
    routines: [
      {
        name: 'Full Body · Academia',
        description: 'Treino equilibrado de adaptação geral (Seg / Qua / Sex)',
        weekdays: [1, 3, 5],
        exercises: [
          { slug: 'leg-press', sets: 3, repsMin: 10, repsMax: 14, restSec: 90 },
          { slug: 'leverage-chest-press', sets: 3, repsMin: 10, repsMax: 12, restSec: 75 },
          { slug: 'wide-grip-lat-pulldown', sets: 3, repsMin: 10, repsMax: 12, restSec: 75 },
          { slug: 'seated-leg-curl', sets: 3, repsMin: 10, repsMax: 14, restSec: 60 },
          { slug: 'dumbbell-shoulder-press', sets: 3, repsMin: 10, repsMax: 12, restSec: 75 },
          { slug: 'triceps-pushdown-rope-attachment', sets: 2, repsMin: 12, repsMax: 15, restSec: 60 },
          { slug: 'plank', sets: 3, repsMin: 30, repsMax: 45, restSec: 45 }
        ]
      }
    ]
  },
  {
    slug: 'gym-abc',
    name: 'Hipertrofia ABC Clássica',
    subtitle: 'Divisão favorita das academias brasileiras',
    environment: 'Academia',
    daysPerWeek: 3,
    routineCount: 3,
    exerciseCount: 19,
    routines: [
      {
        name: 'Treino A · Peito, Ombros e Tríceps',
        description: 'Empurrar completo com foco em hipertrofia',
        weekdays: [1, 4],
        exercises: [
          { slug: 'barbell-bench-press-medium-grip', sets: 4, repsMin: 8, repsMax: 12, restSec: 120 },
          { slug: 'incline-dumbbell-press', sets: 4, repsMin: 8, repsMax: 12, restSec: 90 },
          { slug: 'butterfly', sets: 3, repsMin: 12, repsMax: 15, restSec: 60 },
          { slug: 'side-lateral-raise', sets: 4, repsMin: 12, repsMax: 15, restSec: 60 },
          { slug: 'triceps-pushdown-rope-attachment', sets: 3, repsMin: 10, repsMax: 14, restSec: 60 },
          { slug: 'ez-bar-skullcrusher', sets: 3, repsMin: 10, repsMax: 12, restSec: 75 }
        ]
      },
      {
        name: 'Treino B · Costas, Posterior e Bíceps',
        description: 'Puxar completo para largura e espessura',
        weekdays: [2, 5],
        exercises: [
          { slug: 'wide-grip-lat-pulldown', sets: 4, repsMin: 8, repsMax: 12, restSec: 90 },
          { slug: 'seated-cable-rows', sets: 4, repsMin: 8, repsMax: 12, restSec: 90 },
          { slug: 'one-arm-dumbbell-row', sets: 3, repsMin: 10, repsMax: 12, restSec: 75 },
          { slug: 'face-pull', sets: 3, repsMin: 12, repsMax: 15, restSec: 60 },
          { slug: 'barbell-curl', sets: 3, repsMin: 8, repsMax: 12, restSec: 60 },
          { slug: 'alternate-hammer-curl', sets: 3, repsMin: 10, repsMax: 12, restSec: 60 }
        ]
      },
      {
        name: 'Treino C · Pernas, Glúteos e Core',
        description: 'Inferiores completos + abdômen',
        weekdays: [3, 6],
        exercises: [
          { slug: 'barbell-squat', sets: 4, repsMin: 6, repsMax: 10, restSec: 150 },
          { slug: 'leg-press', sets: 4, repsMin: 10, repsMax: 12, restSec: 120 },
          { slug: 'romanian-deadlift', sets: 4, repsMin: 8, repsMax: 12, restSec: 120 },
          { slug: 'leg-extensions', sets: 3, repsMin: 12, repsMax: 15, restSec: 60 },
          { slug: 'lying-leg-curls', sets: 3, repsMin: 10, repsMax: 14, restSec: 60 },
          { slug: 'standing-calf-raises', sets: 4, repsMin: 12, repsMax: 16, restSec: 45 },
          { slug: 'cable-crunch', sets: 3, repsMin: 12, repsMax: 16, restSec: 60 }
        ]
      }
    ]
  },
  {
    slug: 'gym-upper-lower',
    name: 'Upper / Lower (4× semana)',
    subtitle: 'Alta frequência para força e hipertrofia equilibrada',
    environment: 'Academia',
    daysPerWeek: 4,
    routineCount: 2,
    exerciseCount: 13,
    routines: [
      {
        name: 'Upper · Superiores',
        description: 'Compostos e acessórios de tronco e braços',
        weekdays: [1, 4],
        exercises: [
          { slug: 'barbell-bench-press-medium-grip', sets: 4, repsMin: 6, repsMax: 10, restSec: 120 },
          { slug: 'bent-over-barbell-row', sets: 4, repsMin: 6, repsMax: 10, restSec: 120 },
          { slug: 'barbell-shoulder-press', sets: 3, repsMin: 8, repsMax: 10, restSec: 90 },
          { slug: 'close-grip-front-lat-pulldown', sets: 3, repsMin: 10, repsMax: 12, restSec: 75 },
          { slug: 'side-lateral-raise', sets: 3, repsMin: 12, repsMax: 15, restSec: 60 },
          { slug: 'barbell-curl', sets: 3, repsMin: 10, repsMax: 12, restSec: 60 },
          { slug: 'triceps-pushdown-rope-attachment', sets: 3, repsMin: 10, repsMax: 14, restSec: 60 }
        ]
      },
      {
        name: 'Lower · Inferiores',
        description: 'Quadríceps, posteriores, glúteos e panturrilha',
        weekdays: [2, 5],
        exercises: [
          { slug: 'barbell-squat', sets: 4, repsMin: 6, repsMax: 8, restSec: 150 },
          { slug: 'romanian-deadlift', sets: 4, repsMin: 8, repsMax: 10, restSec: 120 },
          { slug: 'barbell-hip-thrust', sets: 3, repsMin: 8, repsMax: 12, restSec: 90 },
          { slug: 'leg-extensions', sets: 3, repsMin: 12, repsMax: 15, restSec: 60 },
          { slug: 'seated-leg-curl', sets: 3, repsMin: 10, repsMax: 14, restSec: 60 },
          { slug: 'seated-calf-raise', sets: 4, repsMin: 12, repsMax: 16, restSec: 45 }
        ]
      }
    ]
  },
  {
    slug: 'gym-ppl',
    name: 'Push / Pull / Legs (6×)',
    subtitle: 'Volume avançado dividido por padrão de movimento',
    environment: 'Academia',
    daysPerWeek: 6,
    routineCount: 3,
    exerciseCount: 19,
    routines: [
      {
        name: 'Push · Empurrar',
        description: 'Peitoral, deltoide anterior/medial e tríceps',
        weekdays: [1, 4],
        exercises: [
          { slug: 'barbell-bench-press-medium-grip', sets: 4, repsMin: 6, repsMax: 10, restSec: 120 },
          { slug: 'incline-dumbbell-press', sets: 4, repsMin: 8, repsMax: 12, restSec: 90 },
          { slug: 'cable-crossover', sets: 3, repsMin: 12, repsMax: 15, restSec: 60 },
          { slug: 'dumbbell-shoulder-press', sets: 3, repsMin: 8, repsMax: 12, restSec: 90 },
          { slug: 'side-lateral-raise', sets: 4, repsMin: 12, repsMax: 15, restSec: 60 },
          { slug: 'triceps-pushdown-rope-attachment', sets: 3, repsMin: 10, repsMax: 14, restSec: 60 }
        ]
      },
      {
        name: 'Pull · Puxar',
        description: 'Dorsais, costas, posterior de ombro e bíceps',
        weekdays: [2, 5],
        exercises: [
          { slug: 'pullups', sets: 4, repsMin: 6, repsMax: 12, restSec: 120 },
          { slug: 'bent-over-barbell-row', sets: 4, repsMin: 8, repsMax: 10, restSec: 120 },
          { slug: 'seated-cable-rows', sets: 3, repsMin: 10, repsMax: 12, restSec: 90 },
          { slug: 'face-pull', sets: 4, repsMin: 12, repsMax: 16, restSec: 60 },
          { slug: 'barbell-curl', sets: 3, repsMin: 8, repsMax: 12, restSec: 60 },
          { slug: 'alternate-hammer-curl', sets: 3, repsMin: 10, repsMax: 12, restSec: 60 }
        ]
      },
      {
        name: 'Legs · Pernas',
        description: 'Quadríceps, posteriores, glúteos, panturrilha e core',
        weekdays: [3, 6],
        exercises: [
          { slug: 'barbell-squat', sets: 4, repsMin: 6, repsMax: 10, restSec: 150 },
          { slug: 'romanian-deadlift', sets: 4, repsMin: 8, repsMax: 10, restSec: 120 },
          { slug: 'leg-press', sets: 3, repsMin: 10, repsMax: 12, restSec: 120 },
          { slug: 'barbell-hip-thrust', sets: 3, repsMin: 8, repsMax: 12, restSec: 90 },
          { slug: 'lying-leg-curls', sets: 3, repsMin: 10, repsMax: 14, restSec: 60 },
          { slug: 'standing-calf-raises', sets: 4, repsMin: 12, repsMax: 16, restSec: 45 },
          { slug: 'hanging-leg-raise', sets: 3, repsMin: 10, repsMax: 15, restSec: 60 }
        ]
      }
    ]
  }
];

export const OFFLINE_WORKOUT_EXERCISES: WorkoutExercise[] = [
  {
    "id": "a8010121-a1a2-5f20-be2b-33e1a0879c52",
    "isCustom": false,
    "slug": "barbell-bench-press-medium-grip",
    "namePt": "Supino reto com barra",
    "muscleGroup": "chest",
    "primaryMuscles": [
      "chest"
    ],
    "secondaryMuscles": [
      "shoulders",
      "triceps"
    ],
    "equipment": "barbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 6.0,
    "instructionsPt": [
      "Deite no banco com os pés firmes no chão, escápulas retraídas e lombar em curvatura natural.",
      "Segure a barra um pouco além da largura dos ombros e retire do suporte com os braços estendidos.",
      "Desça a barra de forma controlada até tocar levemente a linha média do peito com cotovelos a ~45°.",
      "Empurre a barra de volta até quase travar os cotovelos, soltando o ar na subida."
    ],
    "commonMistakesPt": [
      "Abrir os cotovelos a 90° sobrecarregando o ombro.",
      "Quicar a barra no peito ou tirar o quadril do banco."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/barbell-bench-press-medium-grip-motion-9cf46fd0.webp",
    "posterUrl": "/media/exercises/barbell-bench-press-medium-grip-motion-9cf46fd0-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "6dc0fbbc-37af-50fe-813d-d231bb2ddb97",
    "isCustom": false,
    "slug": "incline-dumbbell-press",
    "namePt": "Supino inclinado com halteres",
    "muscleGroup": "chest",
    "primaryMuscles": [
      "chest"
    ],
    "secondaryMuscles": [
      "shoulders",
      "triceps"
    ],
    "equipment": "dumbbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.8,
    "instructionsPt": [
      "Ajuste o banco a 30°–45°, apoie os pés firmes e posicione os halteres na linha do peito superior.",
      "Empurre para cima até quase estender totalmente os cotovelos.",
      "Desça controladamente em 2–3 segundos mantendo cotovelos levemente à frente da linha dos ombros.",
      "Expire ao subir e mantenha o tronco estável no encosto."
    ],
    "commonMistakesPt": [
      "Usar peso excessivo e descer apenas metade do caminho.",
      "Elevar os ombros em direção às orelhas."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/incline-dumbbell-press-motion-24d79494.webp",
    "posterUrl": "/media/exercises/incline-dumbbell-press-motion-24d79494-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "e7965b7b-85f0-5389-8f2f-16281bbd7c4c",
    "isCustom": false,
    "slug": "dumbbell-bench-press",
    "namePt": "Supino reto com halteres",
    "muscleGroup": "chest",
    "primaryMuscles": [
      "chest"
    ],
    "secondaryMuscles": [
      "shoulders",
      "triceps"
    ],
    "equipment": "dumbbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.8,
    "instructionsPt": [
      "Deite no banco com um halter em cada mão apoiado próximo ao peito e pés firmes no chão.",
      "Empurre os halteres para cima mantendo leve convergência sem bater um no outro.",
      "Desça de forma controlada até sentir bom alongamento no peitoral, cotovelos a ~45°.",
      "Retorne à posição inicial contraindo o peito na subida."
    ],
    "commonMistakesPt": [
      "Deixar os halteres desalinhados ou dobrar os punhos para trás.",
      "Encurtar demais a descida perdendo amplitude."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/dumbbell-bench-press-motion-bea4da7b.webp",
    "posterUrl": "/media/exercises/dumbbell-bench-press-motion-bea4da7b-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "b89f82a0-5b55-5963-b8da-5ee53e12a24d",
    "isCustom": false,
    "slug": "butterfly",
    "namePt": "Crucifixo na máquina (Peck Deck)",
    "muscleGroup": "chest",
    "primaryMuscles": [
      "chest"
    ],
    "secondaryMuscles": [],
    "equipment": "machine",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.8,
    "instructionsPt": [
      "Ajuste o banco para que as manoplas fiquem na linha média do peito e encoste bem as costas.",
      "Feche os braços à frente contraindo o peitoral por 1 segundo.",
      "Retorne lentamente controlando a volta até alongar sem perder tensão."
    ],
    "commonMistakesPt": [
      "Soltar o peso de volta bruscamente batendo as placas.",
      "Projetar os ombros para frente ao fechar."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/butterfly-motion-c4408181.webp",
    "posterUrl": "/media/exercises/butterfly-motion-c4408181-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "900659e1-f675-524c-859d-23f73d01f6ac",
    "isCustom": false,
    "slug": "cable-crossover",
    "namePt": "Crossover na polia alta",
    "muscleGroup": "chest",
    "primaryMuscles": [
      "chest"
    ],
    "secondaryMuscles": [
      "shoulders"
    ],
    "equipment": "cable",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.0,
    "instructionsPt": [
      "Posicione as polias no ponto alto, dê um passo à frente e incline levemente o tronco.",
      "Com cotovelos semiflexionados, traga as mãos em arco até se encontrarem na frente do quadril.",
      "Controle o retorno abrindo os braços até sentir o peitoral alongar."
    ],
    "commonMistakesPt": [
      "Transformar o movimento em um empurrão dobrando demais os cotovelos.",
      "Usar o embalo do tronco para puxar a carga."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/cable-crossover-motion-6377f54a.webp",
    "posterUrl": "/media/exercises/cable-crossover-motion-6377f54a-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "8370bea6-54fe-5ad6-8cc2-f686c782a47e",
    "isCustom": false,
    "slug": "leverage-chest-press",
    "namePt": "Supino na máquina articulada",
    "muscleGroup": "chest",
    "primaryMuscles": [
      "chest"
    ],
    "secondaryMuscles": [
      "shoulders",
      "triceps"
    ],
    "equipment": "machine",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.2,
    "instructionsPt": [
      "Ajuste o assento para que as pegadas fiquem alinhadas à linha média do peito.",
      "Mantenha escápulas encostadas no banco e empurre as manoplas à frente sem travar totalmente os cotovelos.",
      "Retorne de forma controlada até próximo ao início mantendo tensão contínua."
    ],
    "commonMistakesPt": [
      "Descolar os ombros do encosto ao final da extensão.",
      "Ajustar o banco alto ou baixo demais."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/leverage-chest-press-motion-1a21b4fd.webp",
    "posterUrl": "/media/exercises/leverage-chest-press-motion-1a21b4fd-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "557f643b-3e2d-50a3-82ef-88385e053347",
    "isCustom": false,
    "slug": "pushups",
    "namePt": "Flexão de braço",
    "muscleGroup": "chest",
    "primaryMuscles": [
      "chest"
    ],
    "secondaryMuscles": [
      "shoulders",
      "triceps"
    ],
    "equipment": "bodyweight",
    "trackingMode": "bodyweight_reps",
    "level": "beginner",
    "metValue": 5.5,
    "instructionsPt": [
      "Apoie as mãos no chão pouco além da largura dos ombros com corpo alinhado da cabeça aos calcanhares.",
      "Contraia abdômen e glúteos para manter o quadril firme.",
      "Desça o peito próximo ao chão mantendo cotovelos a ~45° do tronco.",
      "Empurre o chão com força até estender os braços."
    ],
    "commonMistakesPt": [
      "Deixar o quadril cair formando arco exagerado na lombar.",
      "Abrir os cotovelos totalmente para os lados."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/pushups-motion-b947a53f.webp",
    "posterUrl": "/media/exercises/pushups-motion-b947a53f-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "06faff7f-1865-5775-87d3-b58cb8c4ac1b",
    "isCustom": false,
    "slug": "wide-grip-lat-pulldown",
    "namePt": "Puxada frente aberta na polia",
    "muscleGroup": "back",
    "primaryMuscles": [
      "back"
    ],
    "secondaryMuscles": [
      "biceps",
      "shoulders"
    ],
    "equipment": "cable",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.2,
    "instructionsPt": [
      "Ajuste o apoio das coxas e segure a barra com pegada pronada mais aberta que os ombros.",
      "Incline levemente o tronco para trás, estufe o peito e puxe a barra em direção à parte superior do peito.",
      "Aproxime as escápulas no final da puxada e suba a barra de forma controlada até alongar as dorsais."
    ],
    "commonMistakesPt": [
      "Balançar excessivamente o tronco para trás usando impulso.",
      "Puxar a barra atrás da nuca forçando a cervical."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/wide-grip-lat-pulldown-motion-7223dd59.webp",
    "posterUrl": "/media/exercises/wide-grip-lat-pulldown-motion-7223dd59-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "404cf98c-1706-56b9-abf7-47475e728309",
    "isCustom": false,
    "slug": "close-grip-front-lat-pulldown",
    "namePt": "Puxada fechada (triângulo)",
    "muscleGroup": "back",
    "primaryMuscles": [
      "back"
    ],
    "secondaryMuscles": [
      "biceps",
      "shoulders"
    ],
    "equipment": "cable",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.2,
    "instructionsPt": [
      "Encaixe as coxas sob o apoio e segure o triângulo com palmas voltadas uma para a outra.",
      "Puxe os cotovelos para baixo e para trás levando o puxador próximo ao peito.",
      "Retorne lentamente estendendo bem os braços no topo."
    ],
    "commonMistakesPt": [
      "Encolher os ombros durante a puxada.",
      "Deixar a carga subir sem controle."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/close-grip-front-lat-pulldown-motion-a290eb88.webp",
    "posterUrl": "/media/exercises/close-grip-front-lat-pulldown-motion-a290eb88-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "307ee373-51b7-5730-91d2-ea5c9a850b72",
    "isCustom": false,
    "slug": "pullups",
    "namePt": "Barra fixa pronada",
    "muscleGroup": "back",
    "primaryMuscles": [
      "back"
    ],
    "secondaryMuscles": [
      "biceps"
    ],
    "equipment": "bodyweight",
    "trackingMode": "bodyweight_reps",
    "level": "beginner",
    "metValue": 6.8,
    "instructionsPt": [
      "Segure a barra com palmas voltadas para frente, mãos pouco além da largura dos ombros.",
      "Ative as escápulas puxando os ombros para baixo e suba o peito em direção à barra.",
      "Desça controladamente até quase estender totalmente os braços."
    ],
    "commonMistakesPt": [
      "Dar tranco com as pernas (balanço) para passar o queixo.",
      "Fazer meias repetições sem descer os braços."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/pullups-motion-660c2e3f.webp",
    "posterUrl": "/media/exercises/pullups-motion-660c2e3f-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "3d2c751c-4fe2-5650-aa00-61d28eb7ed89",
    "isCustom": false,
    "slug": "bent-over-barbell-row",
    "namePt": "Remada curvada com barra",
    "muscleGroup": "back",
    "primaryMuscles": [
      "back"
    ],
    "secondaryMuscles": [
      "biceps",
      "shoulders"
    ],
    "equipment": "barbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 6.0,
    "instructionsPt": [
      "Segure a barra na largura dos ombros, flexione levemente os joelhos e incline o tronco a ~45° com coluna neutra.",
      "Puxe a barra em direção ao umbigo conduzindo o movimento pelos cotovelos.",
      "Contraia as costas no topo e desça a barra controladamente sem arredondar a lombar."
    ],
    "commonMistakesPt": [
      "Arredondar a coluna lombar sob carga.",
      "Ficar ereto demais reduzindo a ativação das costas."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/bent-over-barbell-row-motion-8efb4f38.webp",
    "posterUrl": "/media/exercises/bent-over-barbell-row-motion-8efb4f38-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "043824a3-d6af-53a6-9a5e-2b4f7c261e28",
    "isCustom": false,
    "slug": "one-arm-dumbbell-row",
    "namePt": "Remada unilateral com halter (Serrote)",
    "muscleGroup": "back",
    "primaryMuscles": [
      "back"
    ],
    "secondaryMuscles": [
      "biceps",
      "shoulders"
    ],
    "equipment": "dumbbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.5,
    "instructionsPt": [
      "Apoie uma mão e o joelho do mesmo lado no banco mantendo a coluna paralela ao chão.",
      "Segure o halter com o braço livre e puxe o cotovelo em direção ao quadril, rente ao corpo.",
      "Desça o halter de forma controlada alongando bem a dorsal antes da próxima repetição."
    ],
    "commonMistakesPt": [
      "Girar o tronco para ajudar a subir o peso.",
      "Puxar o halter reto para o ombro em vez de direcionar ao quadril."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/one-arm-dumbbell-row-motion-2b7ad568.webp",
    "posterUrl": "/media/exercises/one-arm-dumbbell-row-motion-2b7ad568-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "fd2ff9f5-9f97-5288-9871-54bd2800f499",
    "isCustom": false,
    "slug": "seated-cable-rows",
    "namePt": "Remada baixa na polia",
    "muscleGroup": "back",
    "primaryMuscles": [
      "back"
    ],
    "secondaryMuscles": [
      "biceps",
      "shoulders"
    ],
    "equipment": "cable",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.2,
    "instructionsPt": [
      "Sente-se com os pés apoiados, joelhos levemente flexionados e coluna ereta.",
      "Puxe o triângulo em direção ao abdômen aproximando as escápulas sem jogar o tronco para trás.",
      "Retorne lentamente estendendo os braços sem deixar a lombar curvar."
    ],
    "commonMistakesPt": [
      "Balançar o tronco para frente e para trás a cada repetição.",
      "Elevar os ombros tensionando o trapézio superior."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/seated-cable-rows-motion-083dcefe.webp",
    "posterUrl": "/media/exercises/seated-cable-rows-motion-083dcefe-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "39577b21-9764-516c-809b-58f46ea45108",
    "isCustom": false,
    "slug": "inverted-row",
    "namePt": "Remada invertida (australiana)",
    "muscleGroup": "back",
    "primaryMuscles": [
      "back"
    ],
    "secondaryMuscles": [],
    "equipment": "bodyweight",
    "trackingMode": "bodyweight_reps",
    "level": "beginner",
    "metValue": 5.2,
    "instructionsPt": [
      "Posicione-se sob uma barra baixa com mãos na largura dos ombros e corpo alinhado.",
      "Puxe o peito até tocar a barra aproximando as escápulas.",
      "Desça de forma controlada mantendo o quadril alinhado."
    ],
    "commonMistakesPt": [
      "Deixar o quadril cair durante a subida.",
      "Projetar o queixo à frente em vez de levar o peito à barra."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/inverted-row-motion-e0a54959.webp",
    "posterUrl": "/media/exercises/inverted-row-motion-e0a54959-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "b8b41c3a-9172-5bdc-8607-3e23733d0f76",
    "isCustom": false,
    "slug": "bent-over-two-dumbbell-row",
    "namePt": "Remada curvada com halteres",
    "muscleGroup": "back",
    "primaryMuscles": [
      "back"
    ],
    "secondaryMuscles": [
      "biceps",
      "shoulders"
    ],
    "equipment": "dumbbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.6,
    "instructionsPt": [
      "Segure um halter em cada mão, incline o tronco a ~45° com coluna neutra e joelhos levemente dobrados.",
      "Puxe os halteres em direção à linha do quadril aproximando as escápulas.",
      "Desça lentamente até estender os braços sem curvar as costas."
    ],
    "commonMistakesPt": [
      "Arredondar a lombar durante o exercício.",
      "Puxar os pesos para o peito abrindo demais os cotovelos."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/bent-over-two-dumbbell-row-motion-054a6743.webp",
    "posterUrl": "/media/exercises/bent-over-two-dumbbell-row-motion-054a6743-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "e6e56b4c-f6f0-5248-a090-5be7d70e03de",
    "isCustom": false,
    "slug": "barbell-squat",
    "namePt": "Agachamento livre com barra",
    "muscleGroup": "quads",
    "primaryMuscles": [
      "quads"
    ],
    "secondaryMuscles": [
      "back",
      "calves",
      "glutes",
      "hamstrings"
    ],
    "equipment": "barbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 6.5,
    "instructionsPt": [
      "Posicione a barra sobre o trapézio, pés na largura dos ombros com pontas levemente abertas.",
      "Inspire travando o abdômen e agache empurrando o quadril para trás e joelhos alinhados aos pés.",
      "Desça até as coxas ficarem ao menos paralelas ao chão mantendo o peito aberto.",
      "Empurre o chão com a planta inteira dos pés para subir."
    ],
    "commonMistakesPt": [
      "Deixar os joelhos caírem para dentro (valgo dinâmico).",
      "Tirar os calcanhares do chão ou arredondar a lombar no fundo."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/barbell-squat-motion-01c9adea.webp",
    "posterUrl": "/media/exercises/barbell-squat-motion-01c9adea-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "760bef20-d3f2-550c-8c3f-1d27d931df60",
    "isCustom": false,
    "slug": "bodyweight-squat",
    "namePt": "Agachamento livre (peso corporal)",
    "muscleGroup": "quads",
    "primaryMuscles": [
      "quads"
    ],
    "secondaryMuscles": [
      "glutes",
      "hamstrings"
    ],
    "equipment": "bodyweight",
    "trackingMode": "bodyweight_reps",
    "level": "beginner",
    "metValue": 5.2,
    "instructionsPt": [
      "Fique em pé com pés na largura dos ombros e pontas levemente voltadas para fora.",
      "Flexione quadris e joelhos simultaneamente mantendo o peito erguido e braços à frente para equilíbrio.",
      "Desça até as coxas ficarem paralelas ao chão e suba contraindo coxas e glúteos."
    ],
    "commonMistakesPt": [
      "Descarregar o peso apenas nas pontas dos pés.",
      "Curvar as costas para frente durante a descida."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/bodyweight-squat-motion-64231a6c.webp",
    "posterUrl": "/media/exercises/bodyweight-squat-motion-64231a6c-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "5824aefb-69e8-56f8-b4e0-13f8a76e3374",
    "isCustom": false,
    "slug": "goblet-squat",
    "namePt": "Agachamento goblet com halter",
    "muscleGroup": "quads",
    "primaryMuscles": [
      "quads"
    ],
    "secondaryMuscles": [
      "calves",
      "glutes",
      "hamstrings",
      "shoulders"
    ],
    "equipment": "dumbbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.8,
    "instructionsPt": [
      "Segure um halter verticalmente junto ao peito com as duas mãos e cotovelos apontados para baixo.",
      "Agache mantendo o tronco ereto até os cotovelos passarem próximos à parte interna dos joelhos.",
      "Empurre o chão pelos calcanhares e meio do pé para retornar em pé."
    ],
    "commonMistakesPt": [
      "Afastar o halter do peito sobrecarregando a lombar.",
      "Fechar os joelhos durante a subida."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/goblet-squat-motion-80346e60.webp",
    "posterUrl": "/media/exercises/goblet-squat-motion-80346e60-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "60bdaa51-5038-5c82-991d-138407140875",
    "isCustom": false,
    "slug": "leg-press",
    "namePt": "Leg press 45°",
    "muscleGroup": "quads",
    "primaryMuscles": [
      "quads"
    ],
    "secondaryMuscles": [
      "calves",
      "glutes",
      "hamstrings"
    ],
    "equipment": "machine",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.8,
    "instructionsPt": [
      "Apoie lombar e glúteos completamente no encosto e posicione os pés na plataforma na largura dos ombros.",
      "Destrave o aparelho e desça a plataforma controladamente até os joelhos formarem ~90° sem descolar o quadril.",
      "Empurre de volta quase estendendo as pernas, sem travar os joelhos no topo."
    ],
    "commonMistakesPt": [
      "Descolar o quadril do banco ao descer demais.",
      "Hiperestender (travar totalmente) os joelhos no topo."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/leg-press-motion-ef8d47bd.webp",
    "posterUrl": "/media/exercises/leg-press-motion-ef8d47bd-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "b0fe5ae3-cf47-50a9-b62e-8b8a5f20327b",
    "isCustom": false,
    "slug": "leg-extensions",
    "namePt": "Cadeira extensora",
    "muscleGroup": "quads",
    "primaryMuscles": [
      "quads"
    ],
    "secondaryMuscles": [],
    "equipment": "machine",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.8,
    "instructionsPt": [
      "Ajuste o encosto para que o eixo da máquina fique alinhado aos joelhos e o rolo acima dos tornozelos.",
      "Estenda as pernas até o topo segurando 1 segundo na contração máxima do quadríceps.",
      "Desça devagar controlando o peso até quase encostar as placas."
    ],
    "commonMistakesPt": [
      "Dar chutes rápidos usando impulso.",
      "Tirar o quadril do assento durante a subida."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/leg-extensions-motion-7cfa0751.webp",
    "posterUrl": "/media/exercises/leg-extensions-motion-7cfa0751-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "eb2982fd-698e-5c2a-965e-5b0f6a00b887",
    "isCustom": false,
    "slug": "lying-leg-curls",
    "namePt": "Mesa flexora",
    "muscleGroup": "hamstrings",
    "primaryMuscles": [
      "hamstrings"
    ],
    "secondaryMuscles": [],
    "equipment": "machine",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.8,
    "instructionsPt": [
      "Deite de barriga para baixo com o rolo logo acima dos calcanhares e joelhos logo fora do banco.",
      "Flexione os joelhos trazendo o rolo em direção aos glúteos mantendo o quadril colado ao banco.",
      "Retorne lentamente até quase estender totalmente as pernas."
    ],
    "commonMistakesPt": [
      "Levantar o quadril do banco para puxar a carga.",
      "Soltar o peso rápido na descida."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/lying-leg-curls-motion-7fc9c43f.webp",
    "posterUrl": "/media/exercises/lying-leg-curls-motion-7fc9c43f-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "d6b1bf8c-36b2-5ec6-98e0-cea4827a5370",
    "isCustom": false,
    "slug": "seated-leg-curl",
    "namePt": "Cadeira flexora",
    "muscleGroup": "hamstrings",
    "primaryMuscles": [
      "hamstrings"
    ],
    "secondaryMuscles": [],
    "equipment": "machine",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.8,
    "instructionsPt": [
      "Ajuste o encosto e trave bem o apoio sobre as coxas com o rolo atrás dos tornozelos.",
      "Puxe o rolo para baixo e para trás contraindo o posterior de coxa.",
      "Controle a subida lentamente até sentir bom alongamento."
    ],
    "commonMistakesPt": [
      "Deixar a almofada da coxa frouxa perdendo estabilidade.",
      "Fazer o movimento curto sem estender bem na volta."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/seated-leg-curl-motion-f6496ce5.webp",
    "posterUrl": "/media/exercises/seated-leg-curl-motion-f6496ce5-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "27eee674-137d-5393-8e84-9241561d878b",
    "isCustom": false,
    "slug": "romanian-deadlift",
    "namePt": "Levantamento terra romeno (RDL)",
    "muscleGroup": "hamstrings",
    "primaryMuscles": [
      "hamstrings"
    ],
    "secondaryMuscles": [
      "back",
      "calves",
      "glutes"
    ],
    "equipment": "barbell",
    "trackingMode": "weight_reps",
    "level": "intermediate",
    "metValue": 6.0,
    "instructionsPt": [
      "Em pé segurando a barra à frente das coxas, destrave levemente os joelhos.",
      "Empurre o quadril para trás mantendo a coluna neutra e a barra deslizando rente às pernas.",
      "Desça até sentir forte alongamento nos posteriores (próximo à metade da canela) e suba contraindo os glúteos."
    ],
    "commonMistakesPt": [
      "Transformar em agachamento dobrando demais os joelhos.",
      "Curvar a coluna para tentar levar a barra até o chão."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/romanian-deadlift-motion-d7e02669.webp",
    "posterUrl": "/media/exercises/romanian-deadlift-motion-d7e02669-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "f65045eb-bc47-55ad-acbf-74a3434a482b",
    "isCustom": false,
    "slug": "stiff-legged-dumbbell-deadlift",
    "namePt": "Stiff com halteres",
    "muscleGroup": "hamstrings",
    "primaryMuscles": [
      "hamstrings"
    ],
    "secondaryMuscles": [
      "back",
      "glutes"
    ],
    "equipment": "dumbbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.5,
    "instructionsPt": [
      "Segure os halteres à frente das coxas com ombros encaixados para trás e joelhos semiflexionados.",
      "Leve o quadril para trás deslizando os halteres próximos às pernas com a coluna reta.",
      "Suba contraindo glúteos e posteriores até ficar ereto."
    ],
    "commonMistakesPt": [
      "Deixar os ombros caírem para frente.",
      "Olhar para cima forçando o pescoço."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/stiff-legged-dumbbell-deadlift-motion-b49bcfe3.webp",
    "posterUrl": "/media/exercises/stiff-legged-dumbbell-deadlift-motion-b49bcfe3-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "88d61c8d-4ef3-5c10-b36f-b1f6cbd52fc7",
    "isCustom": false,
    "slug": "barbell-hip-thrust",
    "namePt": "Elevação pélvica com barra",
    "muscleGroup": "glutes",
    "primaryMuscles": [
      "glutes"
    ],
    "secondaryMuscles": [
      "calves",
      "hamstrings"
    ],
    "equipment": "barbell",
    "trackingMode": "weight_reps",
    "level": "intermediate",
    "metValue": 5.8,
    "instructionsPt": [
      "Apoie a região abaixo das escápulas em um banco firme e posicione a barra (com proteção) sobre o quadril.",
      "Pés firmes no chão de modo que as canelas fiquem verticais no topo do movimento.",
      "Empurre o quadril para cima até alinhar ombros, quadril e joelhos, contraindo forte os glúteos por 1 segundo.",
      "Desça controladamente mantendo o queixo levemente recolhido."
    ],
    "commonMistakesPt": [
      "Arquear a lombar no topo em vez de fazer retroversão pélvica com os glúteos.",
      "Posicionar os pés muito longe ou muito perto do banco."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/barbell-hip-thrust-motion-9233d67a.webp",
    "posterUrl": "/media/exercises/barbell-hip-thrust-motion-9233d67a-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "8824954d-d623-5629-b27e-b9f37ee92611",
    "isCustom": false,
    "slug": "single-leg-glute-bridge",
    "namePt": "Ponte de glúteo unilateral",
    "muscleGroup": "glutes",
    "primaryMuscles": [
      "glutes"
    ],
    "secondaryMuscles": [
      "hamstrings"
    ],
    "equipment": "bodyweight",
    "trackingMode": "bodyweight_reps",
    "level": "beginner",
    "metValue": 4.5,
    "instructionsPt": [
      "Deite de costas com um pé apoiado no chão e a outra perna elevada.",
      "Empurre o calcanhar de apoio contra o chão elevando o quadril até alinhar o tronco.",
      "Contraia o glúteo no topo por 1 segundo e desça lentamente."
    ],
    "commonMistakesPt": [
      "Deixar o quadril girar para o lado da perna suspensa.",
      "Forçar a subida com a lombar."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/single-leg-glute-bridge-motion-4a543c1d.webp",
    "posterUrl": "/media/exercises/single-leg-glute-bridge-motion-4a543c1d-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "1046dbd0-c91b-5f67-818d-2f2d50aab540",
    "isCustom": false,
    "slug": "split-squat-with-dumbbells",
    "namePt": "Agachamento búlgaro / afundo com halteres",
    "muscleGroup": "quads",
    "primaryMuscles": [
      "quads"
    ],
    "secondaryMuscles": [
      "glutes",
      "hamstrings"
    ],
    "equipment": "dumbbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.8,
    "instructionsPt": [
      "Segure um halter em cada mão, dê um passo largo mantendo o tronco firme e o calcanhar de trás elevado.",
      "Desça verticalmente levando o joelho de trás próximo ao chão.",
      "Empurre pelo pé da frente para retornar à posição inicial e repita do outro lado."
    ],
    "commonMistakesPt": [
      "Deixar o joelho da frente cair para dentro.",
      "Dar passo curto demais sobrecarregando o joelho."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/split-squat-with-dumbbells-motion-5b05d147.webp",
    "posterUrl": "/media/exercises/split-squat-with-dumbbells-motion-5b05d147-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "2a976f47-2bb5-5727-89aa-e41ec2c2684e",
    "isCustom": false,
    "slug": "dumbbell-lunges",
    "namePt": "Afundo com halteres",
    "muscleGroup": "quads",
    "primaryMuscles": [
      "quads"
    ],
    "secondaryMuscles": [
      "calves",
      "glutes",
      "hamstrings"
    ],
    "equipment": "dumbbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 5.8,
    "instructionsPt": [
      "Em pé segurando halteres ao lado do corpo, dê um passo firme à frente.",
      "Flexione os dois joelhos até formar cerca de 90° mantendo o tronco ereto.",
      "Empurre com a perna da frente para voltar à posição inicial e alterne."
    ],
    "commonMistakesPt": [
      "Bater o joelho de trás com força no chão.",
      "Inclinar o tronco excessivamente para frente."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/dumbbell-lunges-motion-e5dbfaaf.webp",
    "posterUrl": "/media/exercises/dumbbell-lunges-motion-e5dbfaaf-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "6ca647a7-5f8f-5a04-b47e-e853d84a2784",
    "isCustom": false,
    "slug": "bodyweight-walking-lunge",
    "namePt": "Passada livre (peso corporal)",
    "muscleGroup": "quads",
    "primaryMuscles": [
      "quads"
    ],
    "secondaryMuscles": [
      "calves",
      "glutes",
      "hamstrings"
    ],
    "equipment": "bodyweight",
    "trackingMode": "bodyweight_reps",
    "level": "beginner",
    "metValue": 5.5,
    "instructionsPt": [
      "Dê um passo largo à frente mantendo o abdômen contraído e o olhar para frente.",
      "Desça o joelho de trás em direção ao chão e empurre pelo calcanhar da frente para dar o próximo passo.",
      "Mantenha o alinhamento dos joelhos durante toda a caminhada."
    ],
    "commonMistakesPt": [
      "Caminhar em linha reta demais (como corda bamba), perdendo o equilíbrio.",
      "Encurtar os passos."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/bodyweight-walking-lunge-motion-ef1b213d.webp",
    "posterUrl": "/media/exercises/bodyweight-walking-lunge-motion-ef1b213d-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "cedc90f1-01dc-5148-8ad8-c288c30cdd90",
    "isCustom": false,
    "slug": "standing-calf-raises",
    "namePt": "Panturrilha em pé na máquina",
    "muscleGroup": "calves",
    "primaryMuscles": [
      "calves"
    ],
    "secondaryMuscles": [],
    "equipment": "machine",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.2,
    "instructionsPt": [
      "Apoie a ponta dos pés na plataforma deixando os calcanhares livres e joelhos quase estendidos.",
      "Desça os calcanhares até alongar bem a panturrilha e suba ao máximo na ponta dos pés.",
      "Segure 1 segundo no topo e desça lentamente."
    ],
    "commonMistakesPt": [
      "Fazer repetições curtas quicando no fundo sem pausa.",
      "Dobrar os joelhos para ajudar na subida."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/standing-calf-raises-motion-0f716746.webp",
    "posterUrl": "/media/exercises/standing-calf-raises-motion-0f716746-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "3cddca53-d17e-5fe8-9dbb-1642d5ccb835",
    "isCustom": false,
    "slug": "seated-calf-raise",
    "namePt": "Panturrilha sentado (banco sóleo)",
    "muscleGroup": "calves",
    "primaryMuscles": [
      "calves"
    ],
    "secondaryMuscles": [],
    "equipment": "machine",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.0,
    "instructionsPt": [
      "Sente-se com as almofadas sobre a ponta das coxas e a ponta dos pés apoiada na base.",
      "Desça os calcanhares ao máximo para alongar o sóleo e suba até contrair totalmente.",
      "Controle a descida por 2 segundos antes de repetir."
    ],
    "commonMistakesPt": [
      "Quicar rapidamente usando elasticidade do tendão.",
      "Não completar a amplitude superior."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/seated-calf-raise-motion-d5999106.webp",
    "posterUrl": "/media/exercises/seated-calf-raise-motion-d5999106-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "fe8e8903-554f-5d2a-ab61-30a0c2fab722",
    "isCustom": false,
    "slug": "dumbbell-shoulder-press",
    "namePt": "Desenvolvimento de ombros com halteres",
    "muscleGroup": "shoulders",
    "primaryMuscles": [
      "shoulders"
    ],
    "secondaryMuscles": [
      "triceps"
    ],
    "equipment": "dumbbell",
    "trackingMode": "weight_reps",
    "level": "intermediate",
    "metValue": 5.5,
    "instructionsPt": [
      "Sentado ou em pé com abdômen firme, posicione os halteres na altura das orelhas com cotovelos levemente à frente.",
      "Empurre os halteres para cima até quase estender totalmente os braços.",
      "Desça controladamente até a linha das orelhas mantendo a lombar estável."
    ],
    "commonMistakesPt": [
      "Arquear excessivamente a lombar ao empurrar.",
      "Abrir os cotovelos totalmente para trás na linha dos ombros."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/dumbbell-shoulder-press-motion-0b0ab609.webp",
    "posterUrl": "/media/exercises/dumbbell-shoulder-press-motion-0b0ab609-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "c6892a01-9ada-5453-82c9-2cc60baea6e4",
    "isCustom": false,
    "slug": "barbell-shoulder-press",
    "namePt": "Desenvolvimento militar com barra",
    "muscleGroup": "shoulders",
    "primaryMuscles": [
      "shoulders"
    ],
    "secondaryMuscles": [
      "chest",
      "triceps"
    ],
    "equipment": "barbell",
    "trackingMode": "weight_reps",
    "level": "intermediate",
    "metValue": 5.8,
    "instructionsPt": [
      "Em pé, segure a barra apoiada à frente dos ombros com mãos pouco além da largura dos ombros.",
      "Contraia abdômen e glúteos e empurre a barra verticalmente passando próxima ao rosto.",
      "Encaixe a cabeça levemente à frente no topo e desça com controle até a clavícula."
    ],
    "commonMistakesPt": [
      "Inclinar o tronco para trás transformando em supino em pé.",
      "Usar impulso das pernas quando o foco é estrito."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/barbell-shoulder-press-motion-7c657f36.webp",
    "posterUrl": "/media/exercises/barbell-shoulder-press-motion-7c657f36-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "815fd025-a048-5206-bc92-673229d7a2e3",
    "isCustom": false,
    "slug": "side-lateral-raise",
    "namePt": "Elevação lateral com halteres",
    "muscleGroup": "shoulders",
    "primaryMuscles": [
      "shoulders"
    ],
    "secondaryMuscles": [],
    "equipment": "dumbbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.5,
    "instructionsPt": [
      "Em pé com um halter em cada mão ao lado do corpo e cotovelos levemente flexionados.",
      "Eleve os braços lateralmente (ligeiramente à frente no plano da escápula) até a altura dos ombros.",
      "Desça devagar controlando o peso sem soltar os braços."
    ],
    "commonMistakesPt": [
      "Balançar o tronco para jogar os halteres para cima.",
      "Subir os punhos acima dos cotovelos tensionando o trapézio."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/side-lateral-raise-motion-71f93cb4.webp",
    "posterUrl": "/media/exercises/side-lateral-raise-motion-71f93cb4-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "c2173dc0-e441-5905-a8c1-ccaec336ac78",
    "isCustom": false,
    "slug": "face-pull",
    "namePt": "Face pull na polia (Corda)",
    "muscleGroup": "shoulders",
    "primaryMuscles": [
      "shoulders"
    ],
    "secondaryMuscles": [
      "back"
    ],
    "equipment": "cable",
    "trackingMode": "weight_reps",
    "level": "intermediate",
    "metValue": 4.2,
    "instructionsPt": [
      "Ajuste a polia na altura do rosto com corda e dê um passo para trás mantendo o tronco firme.",
      "Puxe a corda em direção à testa abrindo as mãos e levando os cotovelos para trás e para o alto.",
      "Segure 1 segundo contraindo posterior de ombro e retorne lentamente."
    ],
    "commonMistakesPt": [
      "Usar carga pesada demais e inclinar o corpo todo para trás.",
      "Deixar os cotovelos caídos abaixo dos punhos."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/face-pull-motion-33d765f8.webp",
    "posterUrl": "/media/exercises/face-pull-motion-33d765f8-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "c4183c18-82bf-53da-8a07-061aa587b367",
    "isCustom": false,
    "slug": "barbell-curl",
    "namePt": "Rosca direta com barra",
    "muscleGroup": "biceps",
    "primaryMuscles": [
      "biceps"
    ],
    "secondaryMuscles": [
      "forearms"
    ],
    "equipment": "barbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.5,
    "instructionsPt": [
      "Em pé segurando a barra com pegada supinada na largura dos ombros e cotovelos colados ao tronco.",
      "Flexione os cotovelos levando a barra em direção aos ombros sem balançar o corpo.",
      "Desça de forma controlada até quase estender totalmente os braços."
    ],
    "commonMistakesPt": [
      "Jogar o tronco para trás usando impulso da lombar.",
      "Avançar demais os cotovelos à frente no topo."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/barbell-curl-motion-a0581581.webp",
    "posterUrl": "/media/exercises/barbell-curl-motion-a0581581-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "b77f4995-bd6b-585c-88c7-cde162f1be06",
    "isCustom": false,
    "slug": "dumbbell-alternate-bicep-curl",
    "namePt": "Rosca alternada com halteres",
    "muscleGroup": "biceps",
    "primaryMuscles": [
      "biceps"
    ],
    "secondaryMuscles": [
      "forearms"
    ],
    "equipment": "dumbbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.5,
    "instructionsPt": [
      "Segure os halteres ao lado do corpo com palmas voltadas para dentro.",
      "Suba um braço por vez girando a palma para cima (supinação) durante a subida.",
      "Desça com controle e alterne para o outro braço."
    ],
    "commonMistakesPt": [
      "Inclinar o corpo para o lado oposto durante a subida.",
      "Começar o próximo braço antes de controlar a descida."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/dumbbell-alternate-bicep-curl-motion-5705bbe0.webp",
    "posterUrl": "/media/exercises/dumbbell-alternate-bicep-curl-motion-5705bbe0-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "6a350036-ad8c-583c-bd84-6308f98e6d4b",
    "isCustom": false,
    "slug": "alternate-hammer-curl",
    "namePt": "Rosca martelo com halteres",
    "muscleGroup": "biceps",
    "primaryMuscles": [
      "biceps"
    ],
    "secondaryMuscles": [
      "forearms"
    ],
    "equipment": "dumbbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.5,
    "instructionsPt": [
      "Em pé segurando halteres com pegada neutra (palmas voltadas uma para a outra).",
      "Flexione um cotovelo de cada vez mantendo o punho alinhado e cotovelo fixo ao lado do corpo.",
      "Desça lentamente e alterne os lados."
    ],
    "commonMistakesPt": [
      "Girar o punho durante o movimento.",
      "Balançar o tronco para levantar carga excessiva."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/alternate-hammer-curl-motion-2211f6f2.webp",
    "posterUrl": "/media/exercises/alternate-hammer-curl-motion-2211f6f2-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "ef682eb4-c4a5-5575-a762-847c70912c7a",
    "isCustom": false,
    "slug": "triceps-pushdown-rope-attachment",
    "namePt": "Tríceps corda na polia",
    "muscleGroup": "triceps",
    "primaryMuscles": [
      "triceps"
    ],
    "secondaryMuscles": [],
    "equipment": "cable",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.5,
    "instructionsPt": [
      "Segure a corda na polia alta com cotovelos fixos junto às costelas e leve inclinação do tronco.",
      "Estenda os braços para baixo afastando as pontas da corda no final para contrair forte o tríceps.",
      "Suba controladamente até os antebraços passarem levemente de 90° sem mover os ombros."
    ],
    "commonMistakesPt": [
      "Abrir os cotovelos para fora durante a extensão.",
      "Usar o peso do corpo debruçando sobre a corda."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/triceps-pushdown-rope-attachment-motion-244f379a.webp",
    "posterUrl": "/media/exercises/triceps-pushdown-rope-attachment-motion-244f379a-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "ca15ecda-f4ec-5da7-a71a-829205eb9605",
    "isCustom": false,
    "slug": "ez-bar-skullcrusher",
    "namePt": "Tríceps testa com barra W",
    "muscleGroup": "triceps",
    "primaryMuscles": [
      "triceps"
    ],
    "secondaryMuscles": [
      "forearms"
    ],
    "equipment": "barbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.8,
    "instructionsPt": [
      "Deite no banco segurando a barra W acima do peito com braços levemente inclinados para trás.",
      "Flexione apenas os cotovelos descendo a barra controladamente próximo à testa ou topo da cabeça.",
      "Estenda os cotovelos retornando à posição inicial mantendo-os apontados para cima."
    ],
    "commonMistakesPt": [
      "Abrir excessivamente os cotovelos para os lados.",
      "Descer rápido demais sem controle."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/ez-bar-skullcrusher-motion-b30d6ded.webp",
    "posterUrl": "/media/exercises/ez-bar-skullcrusher-motion-b30d6ded-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "4575e602-45f1-532a-a59f-06c50f91708c",
    "isCustom": false,
    "slug": "standing-dumbbell-triceps-extension",
    "namePt": "Tríceps francês com halter",
    "muscleGroup": "triceps",
    "primaryMuscles": [
      "triceps"
    ],
    "secondaryMuscles": [],
    "equipment": "dumbbell",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.5,
    "instructionsPt": [
      "Segure um halter com as duas mãos acima da cabeça, cotovelos apontados para cima e fechados.",
      "Desça o halter atrás da cabeça até sentir bom alongamento do tríceps.",
      "Estenda os cotovelos retornando ao topo sem arquear a lombar."
    ],
    "commonMistakesPt": [
      "Abrir demais os cotovelos para os lados.",
      "Hiperestender a lombar durante o esforço."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/standing-dumbbell-triceps-extension-motion-d7a28856.webp",
    "posterUrl": "/media/exercises/standing-dumbbell-triceps-extension-motion-d7a28856-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "412369d3-2a67-5f41-aad0-81971708a32b",
    "isCustom": false,
    "slug": "bench-dips",
    "namePt": "Tríceps no banco (mergulho)",
    "muscleGroup": "triceps",
    "primaryMuscles": [
      "triceps"
    ],
    "secondaryMuscles": [
      "chest",
      "shoulders"
    ],
    "equipment": "bodyweight",
    "trackingMode": "bodyweight_reps",
    "level": "beginner",
    "metValue": 4.8,
    "instructionsPt": [
      "Apoie as mãos na borda de um banco firme atrás do corpo com pernas flexionadas ou estendidas à frente.",
      "Desça o quadril rente ao banco até os cotovelos chegarem próximos a 90°.",
      "Empurre de volta até estender os braços focando no tríceps."
    ],
    "commonMistakesPt": [
      "Afastar o corpo do banco sobrecarregando a frente do ombro.",
      "Descer fundo demais além do conforto articular."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/bench-dips-motion-a9285446.webp",
    "posterUrl": "/media/exercises/bench-dips-motion-a9285446-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "b0831dd1-8992-5af1-8efe-18d337083c3a",
    "isCustom": false,
    "slug": "plank",
    "namePt": "Prancha abdominal isométrica",
    "muscleGroup": "core",
    "primaryMuscles": [
      "core"
    ],
    "secondaryMuscles": [],
    "equipment": "bodyweight",
    "trackingMode": "duration",
    "level": "beginner",
    "metValue": 4.0,
    "instructionsPt": [
      "Apoie os antebraços no chão sob os ombros e estenda as pernas apoiando a ponta dos pés.",
      "Contraia abdômen e glúteos mantendo o corpo em linha reta da cabeça aos calcanhares.",
      "Respire de forma constante pelo tempo alvo sem deixar o quadril cair."
    ],
    "commonMistakesPt": [
      "Deixar a lombar afundar ou levantar demais o quadril.",
      "Prender a respiração durante a sustentação."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/plank-motion-65c23530.webp",
    "posterUrl": "/media/exercises/plank-motion-65c23530-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "146f8bc8-cc0b-5315-98d6-c760a562f4f2",
    "isCustom": false,
    "slug": "crunches",
    "namePt": "Abdominal supra no solo",
    "muscleGroup": "core",
    "primaryMuscles": [
      "core"
    ],
    "secondaryMuscles": [],
    "equipment": "bodyweight",
    "trackingMode": "bodyweight_reps",
    "level": "beginner",
    "metValue": 4.2,
    "instructionsPt": [
      "Deite de costas com joelhos flexionados, pés no chão e mãos leves atrás das orelhas ou no peito.",
      "Enrole o tronco tirando as escápulas do chão ao expirar e contraindo forte o abdômen.",
      "Desça lentamente sem relaxar totalmente entre as repetições."
    ],
    "commonMistakesPt": [
      "Puxar o pescoço com as mãos.",
      "Subir usando impulso em vez de flexionar a coluna."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/crunches-motion-2720dbb5.webp",
    "posterUrl": "/media/exercises/crunches-motion-2720dbb5-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "fd1e126e-a897-5058-b1bd-f72018baa0c3",
    "isCustom": false,
    "slug": "cable-crunch",
    "namePt": "Abdominal na polia (ajoelhado)",
    "muscleGroup": "core",
    "primaryMuscles": [
      "core"
    ],
    "secondaryMuscles": [],
    "equipment": "cable",
    "trackingMode": "weight_reps",
    "level": "beginner",
    "metValue": 4.5,
    "instructionsPt": [
      "Ajoelhe-se diante da polia alta segurando a corda próxima às têmporas.",
      "Mantenha o quadril fixo e enrole o tronco levando os cotovelos em direção às coxas.",
      "Retorne lentamente controlando a extensão sem sentar nos calcanhares."
    ],
    "commonMistakesPt": [
      "Flexionar apenas o quadril sem enrolar o abdômen.",
      "Puxar a corda com os braços."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/cable-crunch-motion-38651cc6.webp",
    "posterUrl": "/media/exercises/cable-crunch-motion-38651cc6-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "be10d3e9-17a1-55a5-965b-fc99969e95d8",
    "isCustom": false,
    "slug": "hanging-leg-raise",
    "namePt": "Abdominal infra na barra fixa",
    "muscleGroup": "core",
    "primaryMuscles": [
      "core"
    ],
    "secondaryMuscles": [],
    "equipment": "bodyweight",
    "trackingMode": "bodyweight_reps",
    "level": "advanced",
    "metValue": 5.2,
    "instructionsPt": [
      "Pendure-se na barra fixa com braços estendidos e tronco estável.",
      "Eleve as pernas (ou joelhos flexionados) enrolando a pelve para cima na contração.",
      "Desça lentamente controlando o balanço do corpo."
    ],
    "commonMistakesPt": [
      "Balançar o corpo inteiro para jogar as pernas para cima.",
      "Subir apenas as pernas sem enrolar a pelve."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/hanging-leg-raise-motion-b7e6b5b7.webp",
    "posterUrl": "/media/exercises/hanging-leg-raise-motion-b7e6b5b7-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "b57a9a28-d94f-5081-9838-a6000b956856",
    "isCustom": false,
    "slug": "mountain-climbers",
    "namePt": "Escalador (Mountain Climber)",
    "muscleGroup": "cardio",
    "primaryMuscles": [
      "quads"
    ],
    "secondaryMuscles": [
      "chest",
      "hamstrings",
      "shoulders"
    ],
    "equipment": "bodyweight",
    "trackingMode": "duration",
    "level": "beginner",
    "metValue": 8.0,
    "instructionsPt": [
      "Assuma posição de prancha alta com mãos abaixo dos ombros e corpo alinhado.",
      "Traga um joelho de cada vez em direção ao peito em ritmo dinâmico e controlado.",
      "Mantenha o quadril estável e o abdômen firme durante toda a série."
    ],
    "commonMistakesPt": [
      "Elevar o quadril alto demais perdendo o alinhamento.",
      "Bater os pés pesadamente perdendo controle do core."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/mountain-climbers-motion-cbe23457.webp",
    "posterUrl": "/media/exercises/mountain-climbers-motion-cbe23457-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  },
  {
    "id": "b2587c14-2be6-58fd-a912-7caf82ecb830",
    "isCustom": false,
    "slug": "running-treadmill",
    "namePt": "Corrida na esteira",
    "muscleGroup": "cardio",
    "primaryMuscles": [
      "quads"
    ],
    "secondaryMuscles": [
      "calves",
      "glutes",
      "hamstrings"
    ],
    "equipment": "machine",
    "trackingMode": "distance_duration",
    "level": "beginner",
    "metValue": 9.2,
    "instructionsPt": [
      "Inicie caminhando para aquecer antes de aumentar gradualmente para a velocidade alvo.",
      "Mantenha tronco ereto, olhar à frente e passadas leves sob o centro de gravidade.",
      "Desacelere aos poucos ao final para desaquecimento."
    ],
    "commonMistakesPt": [
      "Segurar nas barras laterais prejudicando a postura natural.",
      "Dar passadas muito longas travando o calcanhar à frente."
    ],
    "mediaKind": "webp",
    "mediaUrl": "/media/exercises/running-treadmill-motion-2d23bdcc.webp",
    "posterUrl": "/media/exercises/running-treadmill-motion-2d23bdcc-poster.webp",
    "isFavorite": false,
    "bestWeightKg": null,
    "best1rmKg": null,
    "lastSessionSets": [],
    "pinnedNote": null
  }
];
