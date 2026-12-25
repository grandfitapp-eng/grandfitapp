export type TabId = 'diary' | 'workout' | 'progress' | 'community' | 'profile';
export type ThemePreference = 'system' | 'light' | 'dark';
export type MealSlug = 'breakfast' | 'lunch' | 'snacks' | 'dinner' | 'custom';
export type SocialPrivacy = 'private' | 'followers' | 'public';

export interface AuthUser {
  id: string;
  email: string;
  displayName: string;
  themePreference: ThemePreference;
  emailVerified?: boolean;
  emailVerifiedAt?: string | null;
  pendingEmail?: string | null;
  passwordChangedAt?: string | null;
}

export interface ActiveSession {
  familyId: string;
  deviceLabel: string;
  ipPrefix: string | null;
  createdAt: string;
  lastUsedAt: string;
  expiresAt: string;
  isCurrent: boolean;
}

export interface ChallengeSentResult {
  sent: boolean;
  cooldownSeconds: number;
  expiresInSeconds: number;
  message: string;
}

/** Como é o dia da pessoa fora do treino. */
export type DailyRoutine = 'seated' | 'standing' | 'moving' | 'heavy';

/** Respostas da primeira configuração. Números ficam como a pessoa digitou. */
export interface SetupAnswers {
  name: string;
  birth: string;
  sex: 'male' | 'female' | '';
  height: string;
  weight: string;
  goal: 'lose' | 'maintain' | 'gain' | '';
  target: string;
  routine: DailyRoutine | '';
  days: number | null;
  level: 'beginner' | 'intermediate' | 'advanced' | '';
  minutes: 20 | 30 | 45 | 60;
  place: 'gym' | 'other' | '';
  equipment: string[];
  accessories: string[];
}

export interface ProfileData {
  displayName: string;
  email: string;
  themePreference: ThemePreference;
  sex: 'male' | 'female';
  birthDate: string;
  age: number;
  heightCm: number;
  currentWeightKg: number;
  activityLevel: 'sedentary' | 'light' | 'moderate' | 'active' | 'very_active';
  goalType: 'lose' | 'maintain' | 'gain';
  targetWeightKg: number | null;
  tmb: number;
  tdee: number;
  dailyKcalTarget: number;
  weekendKcalTarget?: number | null;
  proteinGTarget: number;
  carbsGTarget: number;
  fatGTarget: number;
  waterMlTarget: number;
  addExerciseToGoal: boolean;
  onboardingCompleted: boolean;
  /** Nulos até a pessoa responder à primeira configuração. */
  trainingDaysPerWeek?: number | null;
  dailyRoutine?: DailyRoutine | null;
  socialPrivacy?: SocialPrivacy;
  bio?: string | null;
}

export interface FoodServing {
  id: string;
  label: string;
  amountInBase: number;
  isDefault: boolean;
}

export interface FoodItem {
  id: string;
  source: 'taco' | 'tbca' | 'openfoodfacts' | 'community' | 'private' | string;
  barcode: string | null;
  name: string;
  brand: string | null;
  category: string | null;
  baseUnit: 'g' | 'ml' | string;
  kcalPer100: number;
  proteinPer100: number;
  carbsPer100: number;
  fatPer100: number;
  fiberPer100: number;
  sodiumMgPer100: number;
  isVerified: boolean;
  isFavorite: boolean;
  servings: FoodServing[];
}

export interface DiaryEntry {
  id: string;
  mealSlotId: string;
  foodId: string | null;
  foodName: string;
  servingLabel: string;
  quantity: number;
  gramsTotal: number;
  kcal: number;
  proteinG: number;
  carbsG: number;
  fatG: number;
  fiberG: number;
  sodiumMg: number;
}

export interface MealSlot {
  id: string;
  slug: MealSlug | string;
  name: string;
  sortOrder: number;
  /** Apagada pela pessoa. Continua nos dias que têm alimentos nela. */
  isArchived?: boolean;
  totalKcal: number;
  totalProteinG: number;
  totalCarbsG: number;
  totalFatG: number;
  entries: DiaryEntry[];
}

export interface ExerciseItem {
  id: string;
  activityName: string;
  durationMin: number | null;
  kcalBurned: number;
  source: 'met' | 'manual' | string;
}

export interface ExerciseCatalogItem {
  id: string;
  slug: string;
  name: string;
  category: string;
  metValue: number;
}

export interface WeekDayDot {
  date: string;
  dayLabel: string;
  dayNum: number;
  hasLogs: boolean;
  onTarget: boolean;
}

export interface DiaryDay {
  date: string;
  dailyKcalTarget: number;
  effectiveKcalTarget: number;
  consumedKcal: number;
  exerciseKcal: number;
  remainingKcal: number;
  addExerciseToGoal: boolean;
  proteinG: number;
  proteinTargetG: number;
  carbsG: number;
  carbsTargetG: number;
  fatG: number;
  fatTargetG: number;
  fiberG: number;
  sodiumMg: number;
  waterMl: number;
  waterTargetMl: number;
  streakDays: number;
  insight: string | null;
  weekDays: WeekDayDot[];
  meals: MealSlot[];
  exercises: ExerciseItem[];
}

export interface WeightPoint {
  id: string;
  logDate: string;
  weightKg: number;
  movingAvg7d: number;
  waistCm: number | null;
  hipCm: number | null;
  armCm: number | null;
  bodyFatPct: number | null;
}

export interface DailyCaloriePoint {
  date: string;
  label: string;
  kcal: number;
  overTarget: boolean;
  isToday: boolean;
}

export interface MealCalorieShare {
  slug: string;
  name: string;
  kcal: number;
  pct: number;
}

export interface TopFoodRank {
  name: string;
  count: number;
  totalKcal: number;
  avgKcal: number;
  sharePct: number;
}

export interface NutrientSummary {
  key: string;
  label: string;
  unit: string;
  avgValue: number;
  targetValue: number;
  pct: number;
}

export interface AnalyticsSummary {
  range: '7d' | '30d' | '90d' | string;
  dailyKcalTarget: number;
  avgKcal: number;
  daysOnTarget: number;
  totalDaysTracked: number;
  streakDays: number;
  initialWeightKg?: number;
  currentWeightKg: number;
  targetWeightKg: number | null;
  lostWeightKg?: number;
  remainingWeightKg?: number | null;
  bmi: number;
  bmiLabel: string;
  weightDeltaKg: number;
  weeklyPaceKg: number;
  weightSeries: WeightPoint[];
  calorieSeries: DailyCaloriePoint[];
  macros: {
    avgProteinG: number;
    avgCarbsG: number;
    avgFatG: number;
    proteinPct: number;
    carbsPct: number;
    fatPct: number;
  };
  mealBreakdown?: MealCalorieShare[];
  topFoods?: TopFoodRank[];
  nutrients?: NutrientSummary[];
}

export interface ReminderItem {
  id: string;
  mealName: string;
  timeHhmm: string;
  daysMask: 'all' | 'weekdays' | 'weekends';
  enabled: boolean;
}

export interface MilestoneItem {
  id: string;
  title: string;
  subtitle: string;
  category: string;
  achieved: boolean;
  progress: number;
  target: number;
}

export interface CommunityComment {
  id: string;
  authorId: string;
  authorName: string;
  body: string;
  createdAt: string;
}

export interface CommunityPost {
  id: string;
  authorId: string;
  authorName: string;
  authorInitials: string;
  kind: 'meal' | 'weight' | 'note' | string;
  caption: string;
  mealLabel: string | null;
  kcal: number | null;
  proteinG: number | null;
  photoData: string | null;
  visibility: SocialPrivacy | string;
  likesCount: number;
  likedByMe: boolean;
  commentsCount: number;
  isMine: boolean;
  createdAt: string;
}

export interface JournalSummary {
  postsCount: number;
  followersCount: number;
  followingCount: number;
  socialPrivacy: SocialPrivacy | string;
  initialWeightKg: number;
  currentWeightKg: number;
  targetWeightKg: number | null;
  posts: CommunityPost[];
}

export interface AlbumPhoto {
  postId: string;
  mealLabel: string | null;
  caption: string;
  kcal: number | null;
  photoData: string;
  createdAt: string;
}

export interface PersonSummary {
  id: string;
  displayName: string;
  initials: string;
  bio: string | null;
  goalType: string;
  isFollowing: boolean;
  postsCount: number;
}

export interface RecipeItem {
  id: string;
  foodId: string;
  foodName: string;
  gramsTotal: number;
  kcal: number;
  proteinG: number;
  carbsG: number;
  fatG: number;
}

export interface Recipe {
  id: string;
  kind: 'recipe' | 'combo' | string;
  name: string;
  servingsYield: number;
  totalGrams: number;
  kcalPerServing: number;
  proteinPerServing: number;
  carbsPerServing: number;
  fatPerServing: number;
  items: RecipeItem[];
}

export interface SyncMutationItem {
  idempotencyKey: string;
  op:
    | 'meal_slot.create'
    | 'meal_slot.rename'
    | 'meal_slot.archive'
    | 'meal_slot.reorder'
    | 'food.create'
    | 'food.favorite'
    | 'food.report'
    | 'recipe.create'
    | 'recipe.delete'
    | 'profile.update'
    | 'reminder.update'
    | 'reminder.delete'
    | 'community_post.create'
    | 'community_post.delete'
    | 'community_post.report'
    | 'community_user.block'
    | 'workout_exercise.create'
    | 'workout_exercise.favorite'
    | 'workout_exercise.note'
    | 'workout_prefs.update'
    | 'diary_entry.create'
    | 'diary_entry.update'
    | 'diary_entry.delete'
    | 'diary_entry.restore'
    | 'water.add'
    | 'exercise.add'
    | 'exercise.delete'
    | 'weight.upsert'
    | 'workout_routine.upsert'
    | 'workout_routine.delete'
    | 'workout_session.finish';
  payload: Record<string, unknown>;
  createdAt: number;
  retries: number;
  /** Conta que fez a alteração. Vazio: feita antes de existir uma conta neste aparelho. */
  ownerId?: string | null;
}

export interface UndoToastState {
  id: string;
  message: string;
  undoLabel?: string;
  onUndo?: () => void;
  durationMs: number;
}

// ---------------------------------------------------------------------------
// Fitness / Workout Module Types (W01-W32)
// ---------------------------------------------------------------------------

export type MuscleGroup =
  | 'chest'
  | 'back'
  | 'quads'
  | 'hamstrings'
  | 'glutes'
  | 'shoulders'
  | 'biceps'
  | 'triceps'
  | 'forearms'
  | 'core'
  | 'calves'
  | 'cardio'
  | 'mobility';

export type EquipmentKind =
  | 'bodyweight'
  | 'dumbbell'
  | 'barbell'
  | 'machine'
  | 'cable'
  | 'kettlebell'
  | 'band'
  | 'bench'
  | 'other';

export type TrackingMode =
  | 'weight_reps'
  | 'bodyweight_reps'
  | 'assisted_reps'
  | 'duration'
  | 'distance_duration';

export type WorkoutSetType = 'working' | 'warmup' | 'drop' | 'failure';

export interface LastSessionSetSnap {
  setNumber: number;
  setType: WorkoutSetType | string;
  weightKg: number | null;
  reps: number | null;
  durationSec: number | null;
  distanceM: number | null;
}

export interface WorkoutExercise {
  id: string;
  isCustom: boolean;
  slug: string | null;
  namePt: string;
  muscleGroup: MuscleGroup | string;
  primaryMuscles: string[];
  secondaryMuscles: string[];
  equipment: EquipmentKind | string;
  trackingMode: TrackingMode | string;
  level: string;
  metValue: number;
  instructionsPt: string[];
  commonMistakesPt: string[];
  mediaKind: 'webp' | 'gif' | 'video' | 'svg' | string;
  mediaUrl: string | null;
  posterUrl: string | null;
  isFavorite: boolean;
  bestWeightKg: number | null;
  best1rmKg: number | null;
  lastSessionSets: LastSessionSetSnap[];
  pinnedNote: string | null;
}

export interface WorkoutExerciseHistoryPoint {
  date: string;
  sessionTitle: string;
  maxWeightKg: number | null;
  bestReps: number | null;
  est1rmKg: number | null;
  volumeKg: number;
}

export interface WorkoutExerciseDetail {
  exercise: WorkoutExercise;
  history: WorkoutExerciseHistoryPoint[];
  substitutes: WorkoutExercise[];
}

export interface WorkoutPrefs {
  defaultRestSec: number;
  soundEnabled: boolean;
  showRpe: boolean;
  syncToDiary: boolean;
  availableEquipment: string[];
  /** Ausentes em cópias guardadas no aparelho antes do gerador de treinos. */
  availableAccessories?: string[];
  trainingLevel?: 'beginner' | 'intermediate' | 'advanced' | null;
  trainingGoal?: 'health' | 'muscle' | 'strength' | null;
  trainingMinutes?: number | null;
}

export interface WorkoutRoutineExercise {
  id: string;
  exerciseId: string;
  position: number;
  targetSets: number;
  targetRepsMin: number | null;
  targetRepsMax: number | null;
  restSeconds: number;
  supersetGroup: number | null;
  pinnedNote: string | null;
  exercise: WorkoutExercise;
}

export interface WorkoutRoutine {
  id: string;
  name: string;
  description: string | null;
  weekdays: number[];
  position: number;
  updatedAt: string;
  exercises: WorkoutRoutineExercise[];
}

export interface WorkoutTemplateSummary {
  slug: string;
  name: string;
  subtitle: string;
  environment: string;
  daysPerWeek: number;
  routineCount: number;
  exerciseCount: number;
}

export interface ActiveWorkoutSetDraft {
  id: string;
  setNumber: number;
  setType: WorkoutSetType;
  weightKg: number | null;
  reps: number | null;
  durationSec: number | null;
  distanceM: number | null;
  rpe: number | null;
  completed: boolean;
}

export interface ActiveWorkoutExerciseDraft {
  id: string;
  exerciseId: string;
  exercise: WorkoutExercise;
  supersetGroup: number | null;
  restSeconds: number;
  targetRepsMin: number | null;
  targetRepsMax: number | null;
  notes: string;
  sets: ActiveWorkoutSetDraft[];
}

export interface ActiveWorkoutDraft {
  id: string;
  routineId: string | null;
  title: string;
  logDate: string;
  startedAt: string;
  notes: string;
  exercises: ActiveWorkoutExerciseDraft[];
}

export interface WorkoutSetRecord {
  id: string;
  setNumber: number;
  setType: WorkoutSetType | string;
  weightKg: number | null;
  reps: number | null;
  durationSec: number | null;
  distanceM: number | null;
  rpe: number | null;
  est1rmKg: number | null;
  isPr: boolean;
}

export interface WorkoutSessionExerciseRecord {
  id: string;
  exerciseId: string;
  exerciseNamePt: string;
  muscleGroup: string;
  equipment: string;
  trackingMode: string;
  mediaUrl: string | null;
  posterUrl: string | null;
  position: number;
  supersetGroup: number | null;
  restSeconds: number;
  notes: string | null;
  sets: WorkoutSetRecord[];
}

export interface WorkoutSessionRecord {
  id: string;
  routineId: string | null;
  exerciseLogId: string | null;
  title: string;
  logDate: string;
  startedAt: string;
  finishedAt: string | null;
  durationSec: number;
  totalVolumeKg: number;
  totalSets: number;
  kcalBurned: number;
  prCount: number;
  notes: string | null;
  exercises: WorkoutSessionExerciseRecord[];
}

export interface WorkoutPrRecord {
  exerciseId: string;
  exerciseNamePt: string;
  kind: string;
  valueLabel: string;
  weightKg: number | null;
  reps: number | null;
  est1rmKg: number | null;
}

export interface FinishWorkoutResponse {
  session: WorkoutSessionRecord;
  prs: WorkoutPrRecord[];
  diaryExerciseLogId: string | null;
  kcalBurned: number;
}

export interface WorkoutAnalytics {
  rangeDays: number;
  totalSessions: number;
  totalVolumeKg: number;
  totalWorkingSets: number;
  totalPrs: number;
  muscleVolume: Array<{ muscleGroup: string; weeklySets: number; totalSets: number }>;
  trackedExercises: Array<{
    exerciseId: string;
    namePt: string;
    muscleGroup: string;
    best1rmKg: number | null;
    sessionsCount: number;
  }>;
  selectedExerciseId: string | null;
  progression: Array<{
    date: string;
    maxWeightKg: number;
    est1rmKg: number;
    volumeKg: number;
  }>;
  recentPrs: Array<{
    date: string;
    exerciseId: string;
    exerciseNamePt: string;
    weightKg: number;
    reps: number;
    est1rmKg: number;
  }>;
}
