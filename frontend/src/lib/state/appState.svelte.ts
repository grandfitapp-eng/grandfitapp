import { api, ApiError, type AuthPayload } from '../api/client';
import { localDb } from '../db/idb';
import { OFFLINE_EXERCISE_CATALOG, OFFLINE_STARTER_FOODS } from '../db/localSeed';
import type {
  ActiveSession,
  AlbumPhoto,
  AnalyticsSummary,
  AuthUser,
  CommunityPost,
  DailyCaloriePoint,
  DiaryDay,
  DiaryEntry,
  ExerciseCatalogItem,
  ExerciseItem,
  FoodItem,
  JournalSummary,
  MealCalorieShare,
  MealSlot,
  MilestoneItem,
  NutrientSummary,
  PersonSummary,
  ProfileData,
  Recipe,
  ReminderItem,
  SetupAnswers,
  SyncMutationItem,
  TabId,
  ThemePreference,
  TopFoodRank,
  UndoToastState,
  WeightPoint
} from '../types';
import {
  addDaysIso,
  ageFrom,
  calculateMifflinStJeor,
  normalizeText,
  ptWeekdayLetter,
  ptWeekdayShort,
  todayIso,
  uuidv7
} from '../utils/format';
import { type MealLayout, clearMealLayout, readMealLayout, saveMealLayout, visibleMeals, withLayout } from '../utils/meals';

export type SyncStatus = 'local' | 'synced' | 'syncing' | 'pending' | 'offline';
export type SearchScope = 'all' | 'recent' | 'frequent' | 'favorites' | 'recipes';
export type AuthSheetView = 'register' | 'login' | 'login_otp' | 'forgot_password' | 'verify_email';

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>;
}

const DEFAULT_REMINDERS: ReminderItem[] = [
  { id: 'rem-lunch', mealName: 'Almoço', timeHhmm: '12:30', daysMask: 'weekdays', enabled: true },
  { id: 'rem-snack', mealName: 'Lanches', timeHhmm: '16:00', daysMask: 'all', enabled: false },
  { id: 'rem-dinner', mealName: 'Jantar', timeHhmm: '20:00', daysMask: 'all', enabled: true }
];

function isWeekendIso(iso: string): boolean {
  const [y, m, d] = iso.split('-').map(Number);
  const wd = new Date(y, (m || 1) - 1, d || 1).getDay();
  return wd === 0 || wd === 6;
}

const DEFAULT_MEALS: MealLayout = [
  { id: 'slot-breakfast', slug: 'breakfast', name: 'Café da manhã', sortOrder: 1 },
  { id: 'slot-lunch', slug: 'lunch', name: 'Almoço', sortOrder: 2 },
  { id: 'slot-snacks', slug: 'snacks', name: 'Lanches', sortOrder: 3 },
  { id: 'slot-dinner', slug: 'dinner', name: 'Jantar', sortOrder: 4 }
];

/** Respostas da primeira configuração ainda não terminada. */
export const SETUP_KEY = 'grandfit_setup';
const LAST_ACCOUNT_KEY = 'grandfit_last_account';
/** Há uma conta aberta neste aparelho, mesmo sem internet para confirmar a sessão. */
const SIGNED_IN_KEY = 'grandfit_signed_in';
const FLASH_KEY = 'grandfit_flash';
/** Saída feita sem internet: a sessão ainda precisa ser encerrada no servidor. */
const PENDING_LOGOUT_KEY = 'grandfit_pending_logout';
const SYNC_BATCH_ITEMS = 50;
const SYNC_BATCH_BYTES = 1_200_000;
const SYNC_MAX_RETRIES = 20;

function lastAccountId(): string | null {
  return typeof localStorage === 'undefined' ? null : localStorage.getItem(LAST_ACCOUNT_KEY);
}

function createDefaultProfile(): ProfileData {
  const calc = calculateMifflinStJeor({
    sex: 'male',
    age: 29,
    heightCm: 176,
    weightKg: 78.4,
    activityLevel: 'moderate',
    goalType: 'lose'
  });
  return {
    displayName: 'Visitante',
    email: '',
    themePreference: (typeof localStorage !== 'undefined'
      ? (localStorage.getItem('grandfit_theme') as ThemePreference)
      : null) || 'system',
    sex: 'male',
    birthDate: '1997-04-15',
    age: 29,
    heightCm: 176,
    currentWeightKg: 78.4,
    activityLevel: 'moderate',
    goalType: 'lose',
    targetWeightKg: 74.0,
    ...calc,
    weekendKcalTarget: null,
    addExerciseToGoal: false,
    onboardingCompleted: false,
    socialPrivacy: 'private',
    bio: null
  };
}

function buildEmptyDiary(date: string, profile: ProfileData, slotMeta = DEFAULT_MEALS): DiaryDay {
  const meals: MealSlot[] = slotMeta.map((s) => ({
    ...s,
    totalKcal: 0,
    totalProteinG: 0,
    totalCarbsG: 0,
    totalFatG: 0,
    entries: []
  }));
  return recomputeDiaryTotals(
    {
      date,
      dailyKcalTarget: profile.dailyKcalTarget,
      effectiveKcalTarget: profile.dailyKcalTarget,
      consumedKcal: 0,
      exerciseKcal: 0,
      remainingKcal: profile.dailyKcalTarget,
      addExerciseToGoal: profile.addExerciseToGoal,
      proteinG: 0,
      proteinTargetG: profile.proteinGTarget,
      carbsG: 0,
      carbsTargetG: profile.carbsGTarget,
      fatG: 0,
      fatTargetG: profile.fatGTarget,
      fiberG: 0,
      sodiumMg: 0,
      waterMl: 0,
      waterTargetMl: profile.waterMlTarget,
      streakDays: 0,
      insight: null,
      weekDays: buildWeekStrip(date, new Set()),
      meals,
      exercises: []
    },
    profile
  );
}

function buildWeekStrip(anchorDate: string, loggedDates: Set<string>) {
  const dots = [];
  for (let i = -5; i <= 1; i++) {
    const d = addDaysIso(anchorDate, i);
    const dayNum = Number(d.split('-')[2] ?? '1');
    dots.push({
      date: d,
      dayLabel: ptWeekdayLetter(d),
      dayNum,
      hasLogs: loggedDates.has(d),
      onTarget: loggedDates.has(d)
    });
  }
  return dots;
}

function recomputeDiaryTotals(day: DiaryDay, profile: ProfileData): DiaryDay {
  let consumedKcal = 0;
  let proteinG = 0;
  let carbsG = 0;
  let fatG = 0;
  let fiberG = 0;
  let sodiumMg = 0;

  const meals = day.meals.map((m) => {
    let mk = 0;
    let mp = 0;
    let mc = 0;
    let mf = 0;
    for (const e of m.entries) {
      mk += e.kcal;
      mp += e.proteinG;
      mc += e.carbsG;
      mf += e.fatG;
      fiberG += e.fiberG;
      sodiumMg += e.sodiumMg;
    }
    consumedKcal += mk;
    proteinG += mp;
    carbsG += mc;
    fatG += mf;
    return {
      ...m,
      totalKcal: Math.round(mk),
      totalProteinG: Math.round(mp * 10) / 10,
      totalCarbsG: Math.round(mc * 10) / 10,
      totalFatG: Math.round(mf * 10) / 10
    };
  });

  const exerciseKcal = day.exercises.reduce((acc, ex) => acc + ex.kcalBurned, 0);
  const dailyKcalTarget =
    isWeekendIso(day.date) && profile.weekendKcalTarget
      ? profile.weekendKcalTarget
      : profile.dailyKcalTarget;
  const effectiveKcalTarget = profile.addExerciseToGoal
    ? dailyKcalTarget + exerciseKcal
    : dailyKcalTarget;
  const remainingKcal = Math.round(effectiveKcalTarget - consumedKcal);

  let insight: string | null = null;
  if (consumedKcal > 0) {
    const protPct = profile.proteinGTarget > 0 ? proteinG / profile.proteinGTarget : 0;
    if (protPct >= 0.9 && remainingKcal >= 0) {
      insight = 'Excelente ritmo: proteína perto da meta dentro das calorias do dia.';
    } else if (protPct < 0.55 && consumedKcal > dailyKcalTarget * 0.5) {
      const missing = Math.max(10, Math.round(profile.proteinGTarget - proteinG));
      insight = `Faltam ${missing} g de proteína hoje — boa hora para uma opção proteica.`;
    } else if (day.waterMl < profile.waterMlTarget * 0.45) {
      insight = 'Hidratação abaixo da metade da meta. Que tal registrar um copo de água?';
    } else if (remainingKcal < -120) {
      insight = 'Você passou um pouco da meta hoje — tudo bem, retome o ritmo amanhã.';
    }
  }

  return {
    ...day,
    dailyKcalTarget,
    effectiveKcalTarget,
    consumedKcal: Math.round(consumedKcal),
    exerciseKcal,
    remainingKcal,
    addExerciseToGoal: profile.addExerciseToGoal,
    proteinG: Math.round(proteinG * 10) / 10,
    proteinTargetG: profile.proteinGTarget,
    carbsG: Math.round(carbsG * 10) / 10,
    carbsTargetG: profile.carbsGTarget,
    fatG: Math.round(fatG * 10) / 10,
    fatTargetG: profile.fatGTarget,
    fiberG: Math.round(fiberG * 10) / 10,
    sodiumMg: Math.round(sodiumMg),
    waterTargetMl: profile.waterMlTarget,
    insight,
    meals
  };
}

class GrandFitStore {
  // Navigation & Overlays
  activeTab = $state<TabId>('diet');
  selectedDate = $state<string>(todayIso());
  targetMealSlotId = $state<string>('slot-lunch');

  // Active modals / sub-screens
  showSearchScreen = $state(false);
  activeMealModalId = $state<string | null>(null);
  editingEntry = $state<DiaryEntry | null>(null);
  portionFoodTarget = $state<FoodItem | null>(null);
  reportFoodTarget = $state<FoodItem | null>(null);
  showScanner = $state(false);
  showCreateScreen = $state(false);
  createInitialBarcode = $state<string>('');
  createInitialTab = $state<'food' | 'recipe'>('food');
  showWeightSheet = $state(false);
  showExerciseSheet = $state(false);
  showWaterSheet = $state(false);
  showGoalsSheet = $state(false);
  showRemindersSheet = $state(false);
  showMilestonesSheet = $state(false);
  showOnboardingSheet = $state(false);
  showAuthSheet = $state(false);
  authSheetView = $state<AuthSheetView>('register');
  showAccountSecuritySheet = $state(false);
  activeSessions = $state<ActiveSession[]>([]);
  sessionsLoading = $state(false);
  showLgpdSheet = $state(false);
  showNewMealSlotSheet = $state(false);
  showOrganizeMeals = $state(false);
  showSimulationSheet = $state(false);
  /** Respostas da simulação, só na memória: quem cria a conta em seguida não digita de novo. */
  simulation: Partial<SetupAnswers> | null = null;
  /** A conta ainda não passou pela primeira configuração. Conferido no servidor. */
  private setupDue = $state(false);
  private setupPostponed = $state(false);
  /** Folha de renomear aberta sobre o modal da refeição. */
  renamingMeal = $state(false);
  showWorkoutPrefsSheet = $state(false);
  workoutFullscreen = $state(false);
  minimizedWorkoutBanner = $state<{ title: string; startedAt: string; completedSets: number } | null>(null);
  reopenWorkoutNonce = $state(0);
  /** Aumenta quando a conta termina de sincronizar, para o treino buscar os dados dela. */
  accountSyncs = $state(0);

  // Calendar, Search History, Routine & Community state (v2 Blocos A-E)
  monthLoggedDates = $state<Set<string>>(new Set());
  recentSearchTerms = $state<string[]>([]);
  mealFrequentFoodNames = $state<Set<string>>(new Set());
  reminders = $state<ReminderItem[]>(DEFAULT_REMINDERS);
  milestones = $state<MilestoneItem[]>([]);
  communityFeed = $state<CommunityPost[]>([]);
  journalSummary = $state<JournalSummary | null>(null);
  mealAlbum = $state<AlbumPhoto[]>([]);
  peopleResults = $state<PersonSummary[]>([]);
  communityLoading = $state(false);
  deferredInstallPrompt = $state<BeforeInstallPromptEvent | null>(null);
  isStandalonePwa = $state(false);

  // User, Profile & Theme
  user = $state<AuthUser | null>(null);
  profile = $state<ProfileData>(createDefaultProfile());
  themePreference = $state<ThemePreference>('system');
  resolvedDark = $state<boolean>(false);

  // Domain Data
  diary = $state<DiaryDay>(buildEmptyDiary(todayIso(), createDefaultProfile()));
  foodsCache = $state<FoodItem[]>(OFFLINE_STARTER_FOODS);
  searchQuery = $state('');
  searchScope = $state<SearchScope>('all');
  searchResults = $state<FoodItem[]>(OFFLINE_STARTER_FOODS);
  searchLoading = $state(false);
  exerciseCatalog = $state<ExerciseCatalogItem[]>(OFFLINE_EXERCISE_CATALOG);
  recipes = $state<Recipe[]>([]);
  weights = $state<WeightPoint[]>([]);
  analyticsRange = $state<'7d' | '30d' | '90d'>('30d');
  analytics = $state<AnalyticsSummary | null>(null);

  // Connectivity & Sync
  isOnline = $state<boolean>(typeof navigator !== 'undefined' ? navigator.onLine : true);
  pendingSyncCount = $state<number>(0);
  syncing = $state<boolean>(false);
  initialized = $state<boolean>(false);

  // Toast (Undo / Feedback)
  toast = $state<UndoToastState | null>(null);
  private toastTimer: ReturnType<typeof setTimeout> | null = null;
  private searchDebounce: ReturnType<typeof setTimeout> | null = null;

  private signedIn = $state(
    typeof localStorage !== 'undefined' && localStorage.getItem(SIGNED_IN_KEY) === '1'
  );

  /** Libera o que é da conta. Continua valendo ao abrir o app sem internet. */
  hasAccount = $derived(this.user !== null || this.signedIn);

  /** Sem conta, só existem Treino e Perfil. O convite para entrar fica no Perfil e em nenhum outro lugar. */
  visibleTab = $derived<TabId>(this.hasAccount || this.activeTab === 'workout' ? this.activeTab : 'profile');

  /** A primeira configuração espera a pessoa terminar o que estiver fazendo. */
  setupOpen = $derived(
    this.setupDue &&
      !this.setupPostponed &&
      this.user !== null &&
      !this.showAuthSheet &&
      !this.showSearchScreen &&
      !this.showCreateScreen &&
      !this.showScanner &&
      !this.workoutFullscreen &&
      this.activeMealModalId === null
  );

  usedAccountHere = () => lastAccountId() !== null;

  closeSetup(done: boolean) {
    if (done) this.setupDue = false;
    this.setupPostponed = true; // volta na próxima abertura, enquanto não terminar
    this.activeTab = 'diet';
  }

  private rememberSignedIn(value: boolean) {
    this.signedIn = value;
    if (value) localStorage.setItem(SIGNED_IN_KEY, '1');
    else localStorage.removeItem(SIGNED_IN_KEY);
  }

  syncStatus = $derived.by<SyncStatus>(() => {
    if (!this.isOnline) return 'offline';
    if (!this.user) return 'local';
    if (this.syncing) return 'syncing';
    if (this.pendingSyncCount > 0) return 'pending';
    return 'synced';
  });

  activeMealSlot = $derived.by<MealSlot | null>(() => {
    if (!this.activeMealModalId) return null;
    return this.diary.meals.find((m) => m.id === this.activeMealModalId) ?? null;
  });

  meals = $derived(visibleMeals(this.diary));

  targetMealSlot = $derived.by<MealSlot>(() => {
    return (
      this.meals.find((m) => m.id === this.targetMealSlotId) ??
      this.meals[1] ??
      this.meals[0]
    );
  });

  async init() {
    if (this.initialized) return;
    this.initialized = true;

    // 1. Apply stored theme immediately
    const storedTheme =
      (typeof localStorage !== 'undefined'
        ? (localStorage.getItem('grandfit_theme') as ThemePreference | null)
        : null) ?? 'system';
    this.setTheme(storedTheme, false);

    if (typeof window !== 'undefined' && window.matchMedia) {
      this.isStandalonePwa =
        window.matchMedia('(display-mode: standalone)').matches ||
        Boolean((navigator as Navigator & { standalone?: boolean }).standalone);
      window.addEventListener('beforeinstallprompt', (e) => {
        e.preventDefault();
        this.deferredInstallPrompt = e as BeforeInstallPromptEvent;
      });
      window.addEventListener('appinstalled', () => {
        this.deferredInstallPrompt = null;
        this.isStandalonePwa = true;
      });
      window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
        if (this.themePreference === 'system') this.applyThemeToDom('system');
      });
      window.addEventListener('online', () => {
        this.isOnline = true;
        // Quem abriu o app sem internet ainda não teve a sessão restaurada.
        void (this.user ? this.flushSyncQueue() : this.tryHydrateBackend());
      });
      window.addEventListener('offline', () => {
        this.isOnline = false;
      });
      document.addEventListener('visibilitychange', () => {
        if (document.visibilityState !== 'visible' || !this.isOnline) return;
        if (this.sessionRetry) void this.tryHydrateBackend();
        else void this.flushSyncQueue();
      });
    }

    // 2. Instant local-first hydration from IndexedDB (<16ms)
    const [savedProfile, cachedFoods, savedWeights, savedRecipes, outbox, activeDraft] =
      await Promise.all([
        localDb.getProfile(),
        localDb.getFoodsCache(),
        localDb.getWeights(),
        localDb.getRecipes(),
        localDb.getOutbox(),
        localDb.getActiveWorkout()
      ]);

    if (activeDraft) {
      const completedSets = activeDraft.exercises.reduce(
        (acc, ex) => acc + ex.sets.filter((s) => s.completed).length,
        0
      );
      this.minimizedWorkoutBanner = {
        title: activeDraft.title,
        startedAt: activeDraft.startedAt,
        completedSets
      };
    }

    if (savedProfile) this.profile = savedProfile;
    if (cachedFoods.length > 0) {
      const merged = new Map<string, FoodItem>();
      for (const f of OFFLINE_STARTER_FOODS) merged.set(f.id, f);
      for (const f of cachedFoods) merged.set(f.id, f);
      this.foodsCache = Array.from(merged.values());
      this.searchResults = this.foodsCache;
    } else {
      void localDb.saveFoodsBulk(OFFLINE_STARTER_FOODS);
    }

    if (savedWeights.length > 0) {
      this.weights = savedWeights.sort((a, b) => a.logDate.localeCompare(b.logDate));
    }
    this.recipes = savedRecipes;
    this.pendingSyncCount = outbox.filter((item) => this.ownsMutation(item)).length;

    if (typeof localStorage !== 'undefined') {
      try {
        const terms = JSON.parse(localStorage.getItem('grandfit_search_history') ?? '[]');
        if (Array.isArray(terms)) this.recentSearchTerms = terms.slice(0, 8);
      } catch {
        // ignore invalid json
      }
      try {
        const rems = JSON.parse(localStorage.getItem('grandfit_reminders') ?? 'null');
        if (Array.isArray(rems)) this.reminders = rems;
      } catch {
        // ignore
      }
      try {
        const localPosts = JSON.parse(localStorage.getItem('grandfit_local_posts') ?? '[]');
        if (Array.isArray(localPosts)) this.communityFeed = localPosts;
      } catch {
        // ignore
      }
    }

    await this.loadDiaryDayLocal(this.selectedDate);
    await this.recomputeLocalAnalytics();
    await this.computeLocalMilestones();

    const flash = sessionStorage.getItem(FLASH_KEY);
    if (flash) {
      sessionStorage.removeItem(FLASH_KEY);
      this.showToast(flash, { durationMs: 3200 });
    }

    // 3. Try silent backend session restore + live catalog hydration (non-blocking)
    if (this.isOnline) {
      void this.tryHydrateBackend();
    }
  }

  private sessionRetry: ReturnType<typeof setTimeout> | undefined;
  private sessionRetries = 0;

  /** O servidor não respondeu ao abrir o app: tenta de novo sozinho, cada vez com mais intervalo. */
  private retrySessionLater() {
    const delayMs = Math.min(4000 * 2 ** this.sessionRetries, 120_000);
    this.sessionRetries += 1;
    this.sessionRetry = setTimeout(() => void this.tryHydrateBackend(), delayMs);
  }

  private async tryHydrateBackend() {
    clearTimeout(this.sessionRetry);
    this.sessionRetry = undefined;
    if (this.user) return;
    let session: AuthPayload | null;
    try {
      await this.closeServerSession();
      session = await api.restoreSession();
    } catch {
      if (this.isOnline && !this.user) this.retrySessionLater();
      return;
    }
    this.sessionRetries = 0;
    try {
      if (session) {
        await this.enterAccount(session.user);
        await this.syncFromServer();
        if (typeof Notification !== 'undefined' && Notification.permission === 'granted') {
          const { refreshDevice } = await import('../utils/push');
          await refreshDevice().catch(() => {});
        }
      } else {
        this.rememberSignedIn(false);
        // Even unauthenticated, hydrate full TACO catalog from public search endpoint
        const res = await api.searchFoods('', 'all', 1);
        if (res.data.length > 0) {
          this.mergeFoodsIntoCache(res.data);
          if (!this.searchQuery) this.searchResults = this.filterLocalFoods('', this.searchScope);
        }
      }
      const ex = await api.getExerciseCatalog();
      if (ex.length > 0) this.exerciseCatalog = ex;
    } catch {
      // Offline or API not running yet -> seamless local-first mode
    }
  }

  async syncFromServer() {
    if (!this.user || !this.isOnline) return;
    try {
      await this.flushSyncQueue();
      // Ainda há algo só neste aparelho: baixar agora esconderia esse registro.
      this.pullAfterFlush = this.pendingSyncCount > 0;
      if (this.pullAfterFlush) return;
      const lastQueuedAt = this.lastQueuedAt;
      const [prof, day, recipes, summary, foodsRes] = await Promise.all([
        api.getProfile(),
        api.getDiary(this.selectedDate),
        api.listRecipes(),
        api.getAnalyticsSummary(this.analyticsRange),
        api.searchFoods('', 'all', 1)
      ]);
      if (this.lastQueuedAt !== lastQueuedAt) {
        this.pullAgain();
        return;
      }
      this.profile = prof;
      this.setupDue = !prof.onboardingCompleted || prof.trainingDaysPerWeek == null;
      this.setTheme(prof.themePreference, false);
      await localDb.saveProfile(prof);

      if (day.date === this.selectedDate) this.showDiaryDay(day);
      await localDb.saveDiaryDay(day);

      // Receitas antigas que só existem neste aparelho (versões anteriores) continuam na lista.
      this.recipes = [...recipes, ...this.recipes.filter((r) => r.id.startsWith('local-'))];
      await localDb.replaceRecipes(this.recipes);

      this.analytics = summary;
      this.weights = summary.weightSeries;
      await localDb.replaceWeights(summary.weightSeries);

      if (foodsRes.data.length > 0) {
        this.mergeFoodsIntoCache(foodsRes.data);
        this.searchResults = this.filterLocalFoods(this.searchQuery, this.searchScope);
      }
      localStorage.removeItem('grandfit_local_posts'); // já estão no jornal da conta
      void this.loadReminders();
    } catch {
      // keep local state intact
    } finally {
      this.accountSyncs += 1;
    }
  }

  private mergeFoodsIntoCache(incoming: FoodItem[]) {
    const map = new Map<string, FoodItem>();
    for (const f of this.foodsCache) map.set(f.id, f);
    for (const f of incoming) map.set(f.id, f);
    this.foodsCache = Array.from(map.values());
    void localDb.saveFoodsBulk(incoming);
  }

  // Theme (Watermelon `switch-mode` smooth transition on user toggle, zero FOUC on init)
  setTheme(pref: ThemePreference, persistRemote = true) {
    if (persistRemote && typeof document !== 'undefined') {
      document.documentElement.classList.add('theme-switching');
      setTimeout(() => document.documentElement.classList.remove('theme-switching'), 250);
    }
    this.themePreference = pref;
    this.profile = { ...this.profile, themePreference: pref };
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem('grandfit_theme', pref);
    }
    this.applyThemeToDom(pref);
    void localDb.saveProfile(this.profile);
    if (persistRemote && this.user) {
      void this.dispatchMutation('profile.update', { themePreference: pref });
    }
  }

  private applyThemeToDom(pref: ThemePreference) {
    if (typeof document === 'undefined') return;
    const prefersDark =
      typeof window !== 'undefined' &&
      window.matchMedia &&
      window.matchMedia('(prefers-color-scheme: dark)').matches;
    const isDark = pref === 'dark' || (pref === 'system' && prefersDark);
    this.resolvedDark = isDark;
    document.documentElement.dataset.theme = isDark ? 'dark' : 'light';
    document.documentElement.dataset.themePref = pref;
    const meta = document.getElementById('meta-theme-color');
    if (meta) meta.setAttribute('content', isDark ? '#050A08' : '#F4F8F6');
  }

  // Toast helper
  showToast(message: string, opts?: { undoLabel?: string; onUndo?: () => void; durationMs?: number }) {
    if (this.toastTimer) clearTimeout(this.toastTimer);
    const id = uuidv7();
    const durationMs = opts?.durationMs ?? 5000;
    this.toast = {
      id,
      message,
      undoLabel: opts?.undoLabel,
      onUndo: opts?.onUndo,
      durationMs
    };
    this.toastTimer = setTimeout(() => {
      if (this.toast?.id === id) this.toast = null;
    }, durationMs);
  }

  dismissToast() {
    if (this.toastTimer) clearTimeout(this.toastTimer);
    this.toast = null;
  }

  // Navigation helpers das 5 abas
  openTab(tab: TabId) {
    this.showSearchScreen = false;
    this.activeTab = tab;
    if (tab === 'profile') void this.loadReminders();
  }

  /** `Outra atividade`, no Treino: abre sempre no dia de hoje. A janela deixa voltar para outro dia. */
  openActivitySheet() {
    if (this.selectedDate !== todayIso()) void this.selectDate(todayIso());
    this.showExerciseSheet = true;
  }

  resumeMinimizedWorkout() {
    this.showSearchScreen = false;
    this.activeTab = 'workout';
    this.reopenWorkoutNonce += 1;
  }

  async syncFinishedWorkoutToDiary(item: ExerciseItem, logDate: string) {
    if (logDate === this.selectedDate) {
      if (!this.diary.exercises.some((e) => e.id === item.id)) {
        this.diary = {
          ...this.diary,
          exercises: [...this.diary.exercises, item]
        };
        await this.persistDiaryLocal();
      }
      return;
    }
    const other = await localDb.getDiaryDay(logDate);
    if (other && !other.exercises.some((e) => e.id === item.id)) {
      const updated = recomputeDiaryTotals(
        { ...other, exercises: [...other.exercises, item] },
        this.profile
      );
      await localDb.saveDiaryDay(updated);
    }
  }

  async enqueueWorkoutMutation(op: Extract<SyncMutationItem['op'], `workout_${string}`>, payload: object) {
    await this.dispatchMutation(op, payload);
  }

  openMealModal(mealSlotId: string) {
    this.targetMealSlotId = mealSlotId;
    this.activeMealModalId = mealSlotId;
  }

  /** Smart search from top-right [🔍] button: selects meal matching current hour */
  openSearchSmart() {
    const hour = new Date().getHours();
    const targetSlug =
      hour < 11 ? 'breakfast' : hour < 15 ? 'lunch' : hour < 19 ? 'snacks' : 'dinner';
    const match = this.meals.find((m) => m.slug === targetSlug);
    this.openSearchForMeal(match?.id ?? this.meals[0]?.id);
  }

  /** Locked linear flow: Meal Modal CTA or [+] -> closes modal -> opens contextual 03 · Buscar */
  openSearchForMeal(mealSlotId?: string) {
    if (mealSlotId) this.targetMealSlotId = mealSlotId;
    this.activeMealModalId = null;
    this.showSearchScreen = true;
    void this.refreshMealContextFoods(this.targetMealSlotId);
    void this.runSearch(this.searchQuery, this.searchScope);
  }

  closeSearch() {
    this.showSearchScreen = false;
  }

  async promptInstallPwa() {
    if (!this.deferredInstallPrompt) {
      this.showToast(
        'No iPhone: toque em Compartilhar → "Adicionar à Tela de Início". No Android: menu ⋮ → "Instalar app".',
        { durationMs: 5200 }
      );
      return;
    }
    await this.deferredInstallPrompt.prompt();
    const choice = await this.deferredInstallPrompt.userChoice;
    if (choice.outcome === 'accepted') {
      this.showToast('GrandFit instalado na tela inicial!', { durationMs: 3000 });
    }
    this.deferredInstallPrompt = null;
  }

  async loadMonthLoggedDates(year: number, month: number) {
    const allDays = await localDb.getAllDiaryDays();
    const prefix = `${year}-${String(month).padStart(2, '0')}-`;
    const next = new Set<string>(
      allDays.filter((d) => d.consumedKcal > 0 && d.date.startsWith(prefix)).map((d) => d.date)
    );
    if (this.diary.consumedKcal > 0 && this.diary.date.startsWith(prefix)) {
      next.add(this.diary.date);
    }
    this.monthLoggedDates = next;

    if (this.user && this.isOnline) {
      try {
        const res = await api.getMonthDays(year, month);
        const merged = new Set(next);
        for (const d of res.loggedDates) merged.add(d);
        this.monthLoggedDates = merged;
      } catch {
        // keep local dots
      }
    }
  }

  recordSearchTerm(term: string) {
    const clean = term.trim();
    if (clean.length < 2) return;
    const next = [clean, ...this.recentSearchTerms.filter((t) => t.toLowerCase() !== clean.toLowerCase())].slice(0, 6);
    this.recentSearchTerms = next;
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem('grandfit_search_history', JSON.stringify(next));
    }
  }

  private async refreshMealContextFoods(mealSlotId: string) {
    const days = await localDb.getAllDiaryDays();
    const names = new Set<string>();
    for (const d of days) {
      const m = d.meals.find((slot) => slot.id === mealSlotId);
      if (m) {
        for (const e of m.entries) names.add(normalizeText(e.foodName));
      }
    }
    this.mealFrequentFoodNames = names;
  }

  async addFoodsBatchToMeal(foods: FoodItem[], mealSlotId?: string) {
    const slotId = mealSlotId ?? this.targetMealSlot.id;
    const mealName = this.diary.meals.find((m) => m.id === slotId)?.name ?? 'Refeição';
    for (const food of foods) {
      await this.addFoodToMeal(food, { mealSlotId: slotId, silent: true });
    }
    this.showSearchScreen = false;
    this.showToast(
      `${foods.length} ${foods.length === 1 ? 'item adicionado' : 'itens adicionados'} em ${mealName}`,
      { durationMs: 2800 }
    );
  }

  openScannerForMeal(mealSlotId?: string) {
    if (mealSlotId) this.targetMealSlotId = mealSlotId;
    this.dismissToast();
    this.showScanner = true;
  }

  openCreateFood(opts?: { barcode?: string; tab?: 'food' | 'recipe' }) {
    this.createInitialBarcode = opts?.barcode ?? '';
    this.createInitialTab = opts?.tab ?? 'food';
    this.dismissToast();
    this.showScanner = false;
    this.showCreateScreen = true;
  }

  // Date switching
  async selectDate(date: string) {
    this.selectedDate = date;
    await this.loadDiaryDayLocal(date);
    if (this.user && this.isOnline) {
      try {
        await this.flushSyncQueue();
        const lastQueuedAt = this.lastQueuedAt;
        const remote = await api.getDiary(date);
        if (this.selectedDate !== date) return;
        if (this.pendingSyncCount > 0 || this.lastQueuedAt !== lastQueuedAt) {
          this.pullAgain();
          return;
        }
        this.showDiaryDay(remote);
        await localDb.saveDiaryDay(remote);
      } catch {
        // keep local
      }
    }
  }

  private async loadDiaryDayLocal(date: string) {
    const allDays = await localDb.getAllDiaryDays();
    const logged = new Set<string>(
      allDays.filter((d) => d.consumedKcal > 0).map((d) => d.date)
    );
    const existing = allDays.find((d) => d.date === date);
    // Quem já usava o app ainda não tem a lista guardada: vale a do último dia.
    const newest = allDays.reduce<DiaryDay | null>((last, d) => (!last || d.date > last.date ? d : last), null);
    const layout = readMealLayout() ?? newest?.meals ?? DEFAULT_MEALS;
    const base = existing
      ? { ...existing, meals: withLayout(existing.meals, layout) }
      : buildEmptyDiary(date, this.profile, layout);
    base.weekDays = buildWeekStrip(date, logged);
    base.streakDays = this.computeLocalStreak(logged, date);
    this.showDiaryDay(recomputeDiaryTotals(base, this.profile));
  }

  /**
   * Troca o dia na tela. As refeições têm outro id depois de entrar na conta: a refeição aberta e a
   * escolhida para receber o alimento continuam sendo as mesmas.
   */
  private showDiaryDay(day: DiaryDay) {
    const previous = this.diary.meals;
    const meals = visibleMeals(day);
    const sameMeal = (id: string | null) => {
      if (meals.some((m) => m.id === id)) return id;
      const slug = previous.find((m) => m.id === id)?.slug;
      return meals.find((m) => m.slug === slug)?.id ?? null;
    };
    const openMeal = sameMeal(this.activeMealModalId);
    const targetMeal = sameMeal(this.targetMealSlotId);
    this.diary = day;
    saveMealLayout(day.meals);
    this.activeMealModalId = openMeal;
    this.targetMealSlotId = targetMeal ?? meals[1]?.id ?? meals[0]?.id ?? this.targetMealSlotId;
  }

  /** Houve registro durante a busca: a resposta já está velha. Envia o novo e busca outra vez. */
  private pullAgain() {
    this.pullAfterFlush = true;
    void this.flushSyncQueue();
  }

  private computeLocalStreak(logged: Set<string>, refDate: string): number {
    let streak = 0;
    let cursor = refDate;
    if (!logged.has(cursor)) cursor = addDaysIso(cursor, -1);
    while (logged.has(cursor)) {
      streak += 1;
      cursor = addDaysIso(cursor, -1);
    }
    return streak;
  }

  private async persistDiaryLocal() {
    this.diary = recomputeDiaryTotals(this.diary, this.profile);
    const allDays = await localDb.getAllDiaryDays();
    const logged = new Set<string>(
      allDays.filter((d) => d.consumedKcal > 0 && d.date !== this.diary.date).map((d) => d.date)
    );
    if (this.diary.consumedKcal > 0) logged.add(this.diary.date);
    this.diary = {
      ...this.diary,
      weekDays: buildWeekStrip(this.diary.date, logged),
      streakDays: this.computeLocalStreak(logged, this.diary.date)
    };
    saveMealLayout(this.diary.meals);
    await localDb.saveDiaryDay(this.diary);
    void this.recomputeLocalAnalytics();
    void this.computeLocalMilestones();
  }

  // Diary mutations (optimistic local-first + idempotent sync outbox)
  async addFoodToMeal(
    food: FoodItem,
    opts?: {
      mealSlotId?: string;
      gramsTotal?: number;
      servingLabel?: string;
      quantity?: number;
      silent?: boolean;
    }
  ) {
    const mealSlotId = opts?.mealSlotId ?? this.targetMealSlot.id;
    const defServing = food.servings.find((s) => s.isDefault) ?? food.servings[0];
    const gramsTotal = opts?.gramsTotal ?? defServing?.amountInBase ?? 100;
    const servingLabel = opts?.servingLabel ?? defServing?.label ?? `${gramsTotal} ${food.baseUnit}`;
    const quantity = opts?.quantity ?? 1;

    const ratio = gramsTotal / 100;
    const entryId = uuidv7();
    const newEntry: DiaryEntry = {
      id: entryId,
      mealSlotId,
      foodId: food.id.startsWith('local-') ? null : food.id,
      foodName: food.name,
      servingLabel,
      quantity,
      gramsTotal,
      kcal: Math.round(food.kcalPer100 * ratio * 10) / 10,
      proteinG: Math.round(food.proteinPer100 * ratio * 10) / 10,
      carbsG: Math.round(food.carbsPer100 * ratio * 10) / 10,
      fatG: Math.round(food.fatPer100 * ratio * 10) / 10,
      fiberG: Math.round(food.fiberPer100 * ratio * 10) / 10,
      sodiumMg: Math.round(food.sodiumMgPer100 * ratio * 10) / 10
    };

    const mealName = this.diary.meals.find((m) => m.id === mealSlotId)?.name ?? 'Refeição';
    this.diary = {
      ...this.diary,
      meals: this.diary.meals.map((m) =>
        m.id === mealSlotId ? { ...m, entries: [...m.entries, newEntry] } : m
      )
    };
    await this.persistDiaryLocal();
    if (!opts?.silent) {
      this.showToast(`Adicionado em ${mealName}`, { durationMs: 2600 });
    }

    const payload = {
      id: entryId,
      logDate: this.selectedDate,
      ...this.mealRef(mealSlotId),
      foodId: newEntry.foodId,
      foodName: newEntry.foodName,
      servingLabel,
      quantity,
      gramsTotal,
      kcal: newEntry.kcal,
      proteinG: newEntry.proteinG,
      carbsG: newEntry.carbsG,
      fatG: newEntry.fatG,
      fiberG: newEntry.fiberG,
      sodiumMg: newEntry.sodiumMg
    };

    await this.dispatchMutation('diary_entry.create', payload);
  }

  /** Sem conta, as refeições padrão ainda não têm o identificador do servidor: vai o tipo junto. */
  mealRef(mealSlotId: string) {
    return { mealSlotId, mealSlug: this.diary.meals.find((m) => m.id === mealSlotId)?.slug };
  }

  async updateEntryPortion(entry: DiaryEntry, servingLabel: string, quantity: number, gramsTotal: number) {
    const scale = gramsTotal / Math.max(entry.gramsTotal, 0.01);
    const updated: DiaryEntry = {
      ...entry,
      servingLabel,
      quantity,
      gramsTotal,
      kcal: Math.round(entry.kcal * scale * 10) / 10,
      proteinG: Math.round(entry.proteinG * scale * 10) / 10,
      carbsG: Math.round(entry.carbsG * scale * 10) / 10,
      fatG: Math.round(entry.fatG * scale * 10) / 10,
      fiberG: Math.round(entry.fiberG * scale * 10) / 10,
      sodiumMg: Math.round(entry.sodiumMg * scale * 10) / 10
    };

    this.diary = {
      ...this.diary,
      meals: this.diary.meals.map((m) =>
        m.id === entry.mealSlotId
          ? { ...m, entries: m.entries.map((e) => (e.id === entry.id ? updated : e)) }
          : m
      )
    };
    await this.persistDiaryLocal();
    this.editingEntry = null;
    this.showToast('Porção atualizada', { durationMs: 2200 });

    await this.dispatchMutation('diary_entry.update', {
      id: entry.id,
      servingLabel,
      quantity,
      gramsTotal
    });
  }

  async deleteEntryWithUndo(entry: DiaryEntry) {
    const mealName = this.diary.meals.find((m) => m.id === entry.mealSlotId)?.name ?? 'refeição';
    this.diary = {
      ...this.diary,
      meals: this.diary.meals.map((m) =>
        m.id === entry.mealSlotId
          ? { ...m, entries: m.entries.filter((e) => e.id !== entry.id) }
          : m
      )
    };
    await this.persistDiaryLocal();

    await this.dispatchMutation('diary_entry.delete', { id: entry.id });

    this.showToast(`Removido de ${mealName}`, {
      undoLabel: 'Desfazer',
      durationMs: 5000,
      onUndo: () => {
        void this.restoreEntry(entry);
      }
    });
  }

  async restoreEntry(entry: DiaryEntry) {
    this.dismissToast();
    this.diary = {
      ...this.diary,
      meals: this.diary.meals.map((m) =>
        m.id === entry.mealSlotId ? { ...m, entries: [...m.entries, entry] } : m
      )
    };
    await this.persistDiaryLocal();
    await this.dispatchMutation('diary_entry.restore', { id: entry.id });
    this.showToast('Item restaurado', { durationMs: 2200 });
  }

  async duplicateEntry(entry: DiaryEntry) {
    const copyId = uuidv7();
    const copy: DiaryEntry = { ...entry, id: copyId };
    this.diary = {
      ...this.diary,
      meals: this.diary.meals.map((m) =>
        m.id === entry.mealSlotId ? { ...m, entries: [...m.entries, copy] } : m
      )
    };
    await this.persistDiaryLocal();
    this.showToast('Item duplicado', { durationMs: 2200 });
    await this.dispatchMutation('diary_entry.create', {
      id: copyId,
      logDate: this.selectedDate,
      ...this.mealRef(copy.mealSlotId),
      foodId: copy.foodId,
      foodName: copy.foodName,
      servingLabel: copy.servingLabel,
      quantity: copy.quantity,
      gramsTotal: copy.gramsTotal,
      kcal: copy.kcal,
      proteinG: copy.proteinG,
      carbsG: copy.carbsG,
      fatG: copy.fatG,
      fiberG: copy.fiberG,
      sodiumMg: copy.sodiumMg
    });
  }

  async copyMealFromYesterday(mealSlotId: string) {
    const yesterday = addDaysIso(this.selectedDate, -1);
    if (this.user && this.isOnline) {
      try {
        await this.flushSyncQueue();
        const res = await api.copyMeal({
          fromDate: yesterday,
          fromMealSlotId: mealSlotId,
          toDate: this.selectedDate,
          toMealSlotId: mealSlotId
        });
        if (res.copiedCount === 0) {
          this.showToast('Nenhum item registrado ontem nessa refeição', { durationMs: 2600 });
          return;
        }
        await this.selectDate(this.selectedDate);
        this.showToast(`${res.copiedCount} item(ns) copiados de ontem`, { durationMs: 2600 });
        return;
      } catch {
        // fall through to local
      }
    }

    const yDay = await localDb.getDiaryDay(yesterday);
    const yMeal = yDay?.meals.find((m) => m.id === mealSlotId);
    if (!yMeal || yMeal.entries.length === 0) {
      this.showToast('Nenhum item registrado ontem nessa refeição', { durationMs: 2600 });
      return;
    }
    for (const e of yMeal.entries) {
      await this.duplicateEntry({ ...e, mealSlotId });
    }
    this.showToast(`${yMeal.entries.length} item(ns) copiados de ontem`, { durationMs: 2600 });
  }

  /** F03: nova lista de refeições, com nomes, ordem e apagadas. Vale para todos os dias. */
  async setMeals(meals: MealSlot[]) {
    this.diary = { ...this.diary, meals };
    await this.persistDiaryLocal();
  }

  // Water (F20)
  async addWater(amountMl: number) {
    const id = uuidv7();
    this.diary = {
      ...this.diary,
      waterMl: Math.max(0, this.diary.waterMl + amountMl)
    };
    await this.persistDiaryLocal();
    const label = amountMl > 0 ? `+${amountMl} ml registrados` : `${amountMl} ml ajustados`;
    this.showToast(label, {
      undoLabel: amountMl > 0 ? 'Desfazer' : undefined,
      durationMs: 4000,
      onUndo: amountMl > 0 ? () => void this.addWater(-amountMl) : undefined
    });
    await this.dispatchMutation('water.add', {
      id,
      logDate: this.selectedDate,
      amountMl
    });
  }

  // Exercises (F21, F22, F23)
  async logExercise(input: {
    activityName: string;
    metValue?: number;
    durationMin?: number;
    kcalBurned?: number;
  }) {
    const id = uuidv7();
    const kcalBurned =
      input.kcalBurned ??
      Math.max(
        1,
        Math.round((input.metValue ?? 5) * this.profile.currentWeightKg * ((input.durationMin ?? 30) / 60))
      );
    const item: ExerciseItem = {
      id,
      activityName: input.activityName,
      durationMin: input.durationMin ?? null,
      kcalBurned,
      source: input.kcalBurned ? 'manual' : 'met'
    };
    this.diary = {
      ...this.diary,
      exercises: [...this.diary.exercises, item]
    };
    await this.persistDiaryLocal();
    this.showExerciseSheet = false;
    this.showToast(`${item.activityName} · ${kcalBurned} kcal`, { durationMs: 2600 });

    await this.dispatchMutation('exercise.add', {
      id,
      logDate: this.selectedDate,
      activityName: input.activityName,
      metValue: input.metValue ?? null,
      durationMin: input.durationMin ?? null,
      kcalBurned: input.kcalBurned ?? null
    });
  }

  async deleteExercise(exId: string) {
    this.diary = {
      ...this.diary,
      exercises: this.diary.exercises.filter((e) => e.id !== exId)
    };
    await this.persistDiaryLocal();
    await this.dispatchMutation('exercise.delete', { id: exId });
    this.showToast('Exercício removido', { durationMs: 2200 });
  }

  // Search, Barcode, Custom Food, Favorites & Report
  setSearchQuery(q: string) {
    this.searchQuery = q;
    if (this.searchDebounce) clearTimeout(this.searchDebounce);
    // Instant local filter first (0ms perceived latency)
    this.searchResults = this.filterLocalFoods(q, this.searchScope);
    this.searchDebounce = setTimeout(() => {
      void this.runSearch(q, this.searchScope);
    }, 180);
  }

  setSearchScope(scope: SearchScope) {
    this.searchScope = scope;
    this.searchResults = this.filterLocalFoods(this.searchQuery, scope);
    void this.runSearch(this.searchQuery, scope);
  }

  private filterLocalFoods(q: string, scope: SearchScope): FoodItem[] {
    const norm = normalizeText(q);
    const base = this.foodsCache.filter((f) => {
      if (scope === 'favorites' && !f.isFavorite) return false;
      if (!norm) return true;
      return (
        normalizeText(f.name).includes(norm) ||
        normalizeText(f.brand ?? '').includes(norm) ||
        (f.barcode ?? '').includes(norm)
      );
    });
    if (scope === 'recent') {
      return [...base].sort((a, b) => {
        const aHit = this.mealFrequentFoodNames.has(normalizeText(a.name)) ? 1 : 0;
        const bHit = this.mealFrequentFoodNames.has(normalizeText(b.name)) ? 1 : 0;
        return bHit - aHit;
      });
    }
    return base;
  }

  async runSearch(q: string, scope: SearchScope) {
    if (q.trim().length >= 2) this.recordSearchTerm(q);
    if (scope === 'recipes') {
      this.searchResults = [];
      return;
    }
    if (!this.isOnline) {
      this.searchResults = this.filterLocalFoods(q, scope);
      return;
    }
    this.searchLoading = true;
    try {
      if (scope === 'favorites' && this.user) {
        const favs = await api.listFavorites();
        this.mergeFoodsIntoCache(favs);
        this.searchResults = favs.filter(
          (f) => !q.trim() || normalizeText(f.name).includes(normalizeText(q))
        );
      } else if (scope === 'recent' && this.user) {
        const rec = await api.listRecent(this.targetMealSlotId);
        this.mergeFoodsIntoCache(rec);
        this.searchResults = rec.filter(
          (f) => !q.trim() || normalizeText(f.name).includes(normalizeText(q))
        );
      } else if (scope === 'frequent' && this.user) {
        const freq = await api.listFrequent();
        this.mergeFoodsIntoCache(freq);
        this.searchResults = freq.filter(
          (f) => !q.trim() || normalizeText(f.name).includes(normalizeText(q))
        );
      } else {
        const res = await api.searchFoods(q, 'all', 1);
        this.mergeFoodsIntoCache(res.data);
        // O servidor não conhece os alimentos criados sem conta ou ainda não enviados.
        const known = new Set(res.data.map((f) => f.id));
        const mine = this.filterLocalFoods(q, 'all').filter(
          (f) => (f.source === 'private' || f.source === 'community') && !known.has(f.id)
        );
        this.searchResults = [...mine, ...res.data];
      }
    } catch {
      this.searchResults = this.filterLocalFoods(q, scope);
    } finally {
      this.searchLoading = false;
    }
  }

  async lookupBarcode(ean: string): Promise<FoodItem | null> {
    const clean = ean.replace(/\D/g, '');
    if (clean.length < 8) return null;
    if (this.isOnline) {
      try {
        const food = await api.getFoodByBarcode(clean);
        this.mergeFoodsIntoCache([food]);
        return food;
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) {
          // check local cache as fallback before returning null
        }
      }
    }
    return this.foodsCache.find((f) => f.barcode === clean) ?? null;
  }

  async createCustomFoodAndAdd(input: {
    name: string;
    brand?: string;
    barcode?: string;
    baseUnit: 'g' | 'ml';
    servingLabel: string;
    servingGrams: number;
    kcalPerServing: number;
    proteinPerServing: number;
    carbsPerServing: number;
    fatPerServing: number;
    shareWithCommunity: boolean;
    addToMealSlotId?: string;
  }): Promise<FoodItem> {
    const factor = 100 / Math.max(input.servingGrams, 1);
    const created: FoodItem = {
      id: uuidv7(),
      source: input.shareWithCommunity ? 'community' : 'private',
      barcode: input.barcode?.trim() || null,
      name: input.name.trim(),
      brand: input.brand?.trim() || null,
      category: 'Personalizado',
      baseUnit: input.baseUnit,
      kcalPer100: Math.round(input.kcalPerServing * factor * 10) / 10,
      proteinPer100: Math.round(input.proteinPerServing * factor * 10) / 10,
      carbsPer100: Math.round(input.carbsPerServing * factor * 10) / 10,
      fatPer100: Math.round(input.fatPerServing * factor * 10) / 10,
      fiberPer100: 0,
      sodiumMgPer100: 0,
      isVerified: false,
      isFavorite: false,
      servings: [
        {
          id: uuidv7(),
          label: input.servingLabel.trim() || `${input.servingGrams} ${input.baseUnit}`,
          amountInBase: input.servingGrams,
          isDefault: true
        }
      ]
    };

    await this.dispatchMutation('food.create', {
      id: created.id,
      name: input.name,
      brand: input.brand || null,
      barcode: input.barcode || null,
      baseUnit: input.baseUnit,
      servingLabel: input.servingLabel,
      servingGrams: input.servingGrams,
      kcalPerServing: input.kcalPerServing,
      proteinPerServing: input.proteinPerServing,
      carbsPerServing: input.carbsPerServing,
      fatPerServing: input.fatPerServing,
      shareWithCommunity: input.shareWithCommunity
    });

    this.mergeFoodsIntoCache([created]);
    if (input.addToMealSlotId) {
      await this.addFoodToMeal(created, {
        mealSlotId: input.addToMealSlotId,
        gramsTotal: input.servingGrams,
        servingLabel: created.servings[0]?.label ?? `${input.servingGrams} ${input.baseUnit}`,
        quantity: 1
      });
    }
    this.showCreateScreen = false;
    this.showSearchScreen = false;
    this.activeTab = 'diet';
    return created;
  }

  async toggleFavorite(food: FoodItem) {
    const next = !food.isFavorite;
    const updated = { ...food, isFavorite: next };
    this.foodsCache = this.foodsCache.map((f) => (f.id === food.id ? updated : f));
    this.searchResults = this.searchResults.map((f) => (f.id === food.id ? updated : f));
    await localDb.saveFood(updated);

    if (!food.id.startsWith('local-')) {
      await this.dispatchMutation('food.favorite', { id: food.id, isFavorite: next });
    }
  }

  async reportFood(food: FoodItem, reason: string) {
    if (!food.id.startsWith('local-')) {
      await this.dispatchMutation('food.report', { id: food.id, reason });
    }
    this.reportFoodTarget = null;
    this.showToast('Obrigado! Revisaremos os dados nutricionais.', { durationMs: 3200 });
  }

  /** Os alimentos iniciais do aparelho não existem na conta: a receita usa uma cópia própria. */
  private async accountFood(food: FoodItem): Promise<FoodItem> {
    if (!food.id.startsWith('local-')) return food;
    const known = this.foodsCache.find(
      (f) => f.source === 'private' && f.name === food.name && f.kcalPer100 === food.kcalPer100
    );
    if (known && !known.id.startsWith('local-')) return known;

    const copy: FoodItem = { ...food, id: uuidv7(), source: 'private', isVerified: false };
    await this.dispatchMutation('food.create', {
      id: copy.id,
      name: copy.name,
      brand: copy.brand,
      baseUnit: copy.baseUnit,
      servingLabel: `100 ${copy.baseUnit}`,
      servingGrams: 100,
      kcalPerServing: copy.kcalPer100,
      proteinPerServing: copy.proteinPer100,
      carbsPerServing: copy.carbsPer100,
      fatPerServing: copy.fatPer100,
      fiberPerServing: copy.fiberPer100,
      sodiumMgPerServing: copy.sodiumMgPer100
    });
    this.mergeFoodsIntoCache([copy]);
    return copy;
  }

  // Recipes & Combos (F18, F19)
  async createRecipeAndOptionallyLog(input: {
    kind: 'recipe' | 'combo';
    name: string;
    servingsYield: number;
    items: Array<{ food: FoodItem; gramsTotal: number }>;
    logToMealSlotId?: string;
  }) {
    const items: Array<{ food: FoodItem; gramsTotal: number }> = [];
    for (const item of input.items) {
      items.push({ ...item, food: await this.accountFood(item.food) });
    }
    let totalGrams = 0;
    let totalKcal = 0;
    let totalP = 0;
    let totalC = 0;
    let totalF = 0;
    const recipeItems = items.map(({ food, gramsTotal }) => {
      const ratio = gramsTotal / 100;
      const kcal = Math.round(food.kcalPer100 * ratio * 10) / 10;
      const proteinG = Math.round(food.proteinPer100 * ratio * 10) / 10;
      const carbsG = Math.round(food.carbsPer100 * ratio * 10) / 10;
      const fatG = Math.round(food.fatPer100 * ratio * 10) / 10;
      totalGrams += gramsTotal;
      totalKcal += kcal;
      totalP += proteinG;
      totalC += carbsG;
      totalF += fatG;
      return {
        id: uuidv7(),
        foodId: food.id,
        foodName: food.name,
        gramsTotal,
        kcal,
        proteinG,
        carbsG,
        fatG
      };
    });

    const yieldVal = Math.max(0.1, input.servingsYield);
    const saved: Recipe = {
      id: uuidv7(),
      kind: input.kind,
      name: input.name.trim(),
      servingsYield: yieldVal,
      totalGrams: Math.round(totalGrams * 10) / 10,
      kcalPerServing: Math.round((totalKcal / yieldVal) * 10) / 10,
      proteinPerServing: Math.round((totalP / yieldVal) * 10) / 10,
      carbsPerServing: Math.round((totalC / yieldVal) * 10) / 10,
      fatPerServing: Math.round((totalF / yieldVal) * 10) / 10,
      items: recipeItems
    };

    await this.dispatchMutation('recipe.create', {
      id: saved.id,
      kind: input.kind,
      name: input.name,
      servingsYield: yieldVal,
      items: items.map((i) => ({ foodId: i.food.id, gramsTotal: i.gramsTotal }))
    });

    this.recipes = [saved, ...this.recipes];
    await localDb.saveRecipe(saved);

    if (input.logToMealSlotId) {
      await this.logRecipeToMeal(saved, input.logToMealSlotId, 1);
    }
    this.showCreateScreen = false;
    this.showSearchScreen = false;
    this.activeTab = 'diet';
  }

  async logRecipeToMeal(recipe: Recipe, mealSlotId?: string, servings = 1) {
    const slotId = mealSlotId ?? this.targetMealSlot.id;
    if (this.user && this.isOnline && !recipe.id.startsWith('local-')) {
      try {
        await this.flushSyncQueue();
        await api.logRecipe(recipe.id, {
          logDate: this.selectedDate,
          mealSlotId: slotId,
          servings
        });
        await this.selectDate(this.selectedDate);
        this.showToast(`${recipe.name} lançado na Dieta`, { durationMs: 2600 });
        return;
      } catch {
        // fallback local
      }
    }

    const grams = Math.round((recipe.totalGrams / Math.max(0.1, recipe.servingsYield)) * servings);
    const lines =
      recipe.kind === 'combo'
        ? recipe.items.map((it) => ({
            foodId: it.foodId.startsWith('local-') ? null : it.foodId,
            foodName: it.foodName,
            servingLabel: `${Math.round(it.gramsTotal * servings)} g`,
            gramsTotal: it.gramsTotal * servings,
            kcal: it.kcal * servings,
            proteinG: it.proteinG * servings,
            carbsG: it.carbsG * servings,
            fatG: it.fatG * servings
          }))
        : [
            {
              foodId: null,
              foodName: recipe.name,
              servingLabel: `1 porção (${grams} g)`,
              gramsTotal: grams,
              kcal: recipe.kcalPerServing * servings,
              proteinG: recipe.proteinPerServing * servings,
              carbsG: recipe.carbsPerServing * servings,
              fatG: recipe.fatPerServing * servings
            }
          ];
    const round1 = (value: number) => Math.round(value * 10) / 10;
    const entries: DiaryEntry[] = lines.map((line) => ({
      ...line,
      id: uuidv7(),
      mealSlotId: slotId,
      quantity: servings,
      kcal: round1(line.kcal),
      proteinG: round1(line.proteinG),
      carbsG: round1(line.carbsG),
      fatG: round1(line.fatG),
      fiberG: 0,
      sodiumMg: 0
    }));
    this.diary = {
      ...this.diary,
      meals: this.diary.meals.map((m) => (m.id === slotId ? { ...m, entries: [...m.entries, ...entries] } : m))
    };
    await this.persistDiaryLocal();
    for (const entry of entries) {
      await this.dispatchMutation('diary_entry.create', {
        ...entry,
        logDate: this.selectedDate,
        ...this.mealRef(slotId)
      });
    }
    this.showToast(`${recipe.name} lançado na Dieta`, { durationMs: 2600 });
  }

  async deleteRecipe(id: string) {
    this.recipes = this.recipes.filter((r) => r.id !== id);
    await localDb.deleteRecipe(id);
    if (!id.startsWith('local-')) await this.dispatchMutation('recipe.delete', { id });
    this.showToast('Receita removida', { durationMs: 2200 });
  }

  // Weights & Analytics (F27, F28, F29)
  async logWeight(input: {
    logDate?: string;
    weightKg: number;
    waistCm?: number | null;
    hipCm?: number | null;
    armCm?: number | null;
    bodyFatPct?: number | null;
  }) {
    const logDate = input.logDate ?? todayIso();
    const point: WeightPoint = {
      id: uuidv7(),
      logDate,
      weightKg: input.weightKg,
      movingAvg7d: input.weightKg,
      waistCm: input.waistCm ?? null,
      hipCm: input.hipCm ?? null,
      armCm: input.armCm ?? null,
      bodyFatPct: input.bodyFatPct ?? null
    };

    const next = this.weights.filter((w) => w.logDate !== logDate);
    next.push(point);
    next.sort((a, b) => a.logDate.localeCompare(b.logDate));
    this.weights = next;
    await localDb.saveWeight(point);

    this.profile = { ...this.profile, currentWeightKg: input.weightKg };
    await localDb.saveProfile(this.profile);
    this.recomputeLocalAnalytics();
    this.showWeightSheet = false;
    this.showToast(`Peso ${input.weightKg.toFixed(1).replace('.', ',')} kg salvo`, { durationMs: 2600 });

    await this.dispatchMutation('weight.upsert', {
      logDate,
      weightKg: input.weightKg,
      waistCm: input.waistCm ?? null,
      hipCm: input.hipCm ?? null,
      armCm: input.armCm ?? null,
      bodyFatPct: input.bodyFatPct ?? null
    });
  }

  async loadAnalytics(range: '7d' | '30d' | '90d') {
    this.analyticsRange = range;
    await this.recomputeLocalAnalytics();
    if (this.user && this.isOnline) {
      try {
        const remote = await api.getAnalyticsSummary(range);
        this.analytics = remote;
        this.weights = remote.weightSeries;
        await localDb.replaceWeights(remote.weightSeries);
      } catch {
        // keep local analytics
      }
    }
  }

  private async recomputeLocalAnalytics() {
    const today = todayIso();
    const daysCount = this.analyticsRange === '7d' ? 7 : this.analyticsRange === '90d' ? 90 : 30;
    const minDate = addDaysIso(today, -(daysCount - 1));

    const pts = this.weights.filter((w) => w.logDate >= minDate);
    const series: WeightPoint[] = pts.map((p, idx) => {
      const start = Math.max(0, idx - 6);
      const slice = pts.slice(start, idx + 1);
      const avg = slice.reduce((a, b) => a + b.weightKg, 0) / slice.length;
      return { ...p, movingAvg7d: Math.round(avg * 100) / 100 };
    });

    const initialWeightKg = this.weights[0]?.weightKg ?? this.profile.currentWeightKg;
    const currentWeightKg = series.at(-1)?.weightKg ?? this.profile.currentWeightKg;
    const lostWeightKg = Math.round((initialWeightKg - currentWeightKg) * 10) / 10;
    const remainingWeightKg =
      this.profile.targetWeightKg !== null
        ? Math.round(Math.abs(currentWeightKg - this.profile.targetWeightKg) * 10) / 10
        : null;
    const firstWeight = series[0]?.weightKg ?? currentWeightKg;
    const weightDeltaKg = Math.round((currentWeightKg - firstWeight) * 10) / 10;
    const heightM = this.profile.heightCm / 100;
    const bmi = Math.round((currentWeightKg / (heightM * heightM)) * 10) / 10;
    const bmiLabel =
      bmi < 18.5 ? 'Abaixo do peso' : bmi < 25 ? 'Normal' : bmi < 30 ? 'Sobrepeso' : 'Obesidade';

    const allDays = await localDb.getAllDiaryDays();
    const byDate = new Map<string, DiaryDay>();
    for (const d of allDays) byDate.set(d.date, d);
    byDate.set(this.diary.date, this.diary);

    const calorieSeries: DailyCaloriePoint[] = [];
    let daysOnTarget = 0;
    for (let i = -6; i <= 0; i++) {
      const d = addDaysIso(today, i);
      const isToday = d === today;
      const kcal = Math.round(byDate.get(d)?.consumedKcal ?? 0);
      if (kcal > 0 && kcal <= this.profile.dailyKcalTarget * 1.05) daysOnTarget += 1;
      calorieSeries.push({
        date: d,
        label: isToday ? 'Hoje' : ptWeekdayShort(d),
        kcal,
        overTarget: kcal > this.profile.dailyKcalTarget * 1.05,
        isToday
      });
    }

    const periodDays = Array.from(byDate.values()).filter(
      (d) => d.date >= minDate && d.date <= today && d.consumedKcal > 0
    );
    const trackedCount = periodDays.length;
    const div = Math.max(1, trackedCount);
    const sumKcal = periodDays.reduce((a, d) => a + d.consumedKcal, 0);
    const sumP = periodDays.reduce((a, d) => a + d.proteinG, 0);
    const sumC = periodDays.reduce((a, d) => a + d.carbsG, 0);
    const sumF = periodDays.reduce((a, d) => a + d.fatG, 0);
    const sumFiber = periodDays.reduce((a, d) => a + d.fiberG, 0);
    const sumSodium = periodDays.reduce((a, d) => a + d.sodiumMg, 0);

    const avgP = Math.round(sumP / div);
    const avgC = Math.round(sumC / div);
    const avgF = Math.round(sumF / div);
    const avgFiber = Math.round(sumFiber / div);
    const avgSodium = Math.round(sumSodium / div);

    const macroKcal = Math.max(1, avgP * 4 + avgC * 4 + avgF * 9);
    const proteinPct = Math.round(((avgP * 4) / macroKcal) * 100);
    const fatPct = Math.round(((avgF * 9) / macroKcal) * 100);
    const carbsPct = Math.max(0, 100 - proteinPct - fatPct);

    // Meal calorie share + Top foods ranking (Bloco C)
    const mealMap = new Map<string, { slug: string; name: string; kcal: number }>();
    const foodMap = new Map<string, { count: number; kcal: number }>();
    for (const d of periodDays) {
      for (const m of d.meals) {
        if (m.totalKcal > 0) {
          const prev = mealMap.get(m.name) ?? { slug: m.slug, name: m.name, kcal: 0 };
          prev.kcal += m.totalKcal;
          mealMap.set(m.name, prev);
        }
        for (const e of m.entries) {
          const prev = foodMap.get(e.foodName) ?? { count: 0, kcal: 0 };
          prev.count += 1;
          prev.kcal += e.kcal;
          foodMap.set(e.foodName, prev);
        }
      }
    }

    const totalPeriodKcal = Math.max(1, sumKcal);
    const mealBreakdown: MealCalorieShare[] = Array.from(mealMap.values())
      .sort((a, b) => b.kcal - a.kcal)
      .map((m) => ({
        slug: m.slug,
        name: m.name,
        kcal: Math.round(m.kcal),
        pct: Math.round((m.kcal / totalPeriodKcal) * 100)
      }));

    const topFoods: TopFoodRank[] = Array.from(foodMap.entries())
      .map(([name, st]) => ({
        name,
        count: st.count,
        totalKcal: Math.round(st.kcal),
        avgKcal: Math.round(st.kcal / Math.max(1, st.count)),
        sharePct: Math.round((st.kcal / totalPeriodKcal) * 100)
      }))
      .sort((a, b) => b.totalKcal - a.totalKcal)
      .slice(0, 8);

    const pctOf = (v: number, t: number) => (t > 0 ? Math.round((v / t) * 100) : 0);
    const nutrients: NutrientSummary[] = [
      { key: 'protein', label: 'Proteína', unit: 'g', avgValue: avgP, targetValue: Math.round(this.profile.proteinGTarget), pct: pctOf(avgP, this.profile.proteinGTarget) },
      { key: 'carbs', label: 'Carboidratos', unit: 'g', avgValue: avgC, targetValue: Math.round(this.profile.carbsGTarget), pct: pctOf(avgC, this.profile.carbsGTarget) },
      { key: 'fat', label: 'Gorduras', unit: 'g', avgValue: avgF, targetValue: Math.round(this.profile.fatGTarget), pct: pctOf(avgF, this.profile.fatGTarget) },
      { key: 'fiber', label: 'Fibras', unit: 'g', avgValue: avgFiber, targetValue: 28, pct: pctOf(avgFiber, 28) },
      { key: 'sodium', label: 'Sódio', unit: 'mg', avgValue: avgSodium, targetValue: 2300, pct: pctOf(avgSodium, 2300) }
    ];

    this.analytics = {
      range: this.analyticsRange,
      dailyKcalTarget: this.profile.dailyKcalTarget,
      avgKcal: Math.round(sumKcal / div),
      daysOnTarget,
      totalDaysTracked: trackedCount,
      streakDays: this.diary.streakDays,
      initialWeightKg,
      currentWeightKg,
      targetWeightKg: this.profile.targetWeightKg,
      lostWeightKg,
      remainingWeightKg,
      bmi,
      bmiLabel,
      weightDeltaKg,
      weeklyPaceKg: Math.round((weightDeltaKg / Math.max(1, daysCount / 7)) * 100) / 100,
      weightSeries: series,
      calorieSeries,
      macros: {
        avgProteinG: avgP,
        avgCarbsG: avgC,
        avgFatG: avgF,
        proteinPct: avgP + avgC + avgF === 0 ? 30 : proteinPct,
        carbsPct: avgP + avgC + avgF === 0 ? 43 : carbsPct,
        fatPct: avgP + avgC + avgF === 0 ? 27 : fatPct
      },
      mealBreakdown,
      topFoods,
      nutrients
    };
  }

  // Reminders & Milestones (v2 Bloco D)
  private remindersLoading: Promise<void> | null = null;

  loadReminders(): Promise<void> {
    this.remindersLoading ??= this.syncReminders().finally(() => {
      this.remindersLoading = null;
    });
    return this.remindersLoading;
  }

  private async syncReminders() {
    if (!this.user || !this.isOnline) return;
    try {
      await this.flushSyncQueue();
      await this.uploadLocalReminders('local-');
      const remote = await api.listReminders();
      // Sem nada no servidor, mantém as sugestões iniciais (`rem-`), que ainda não foram enviadas.
      this.reminders = remote.length > 0 ? remote : this.reminders.filter((r) => /^(rem|local)-/.test(r.id));
      this.persistRemindersLocal();
    } catch {
      // keep local reminders
    }
  }

  /** Envia ao servidor os lembretes que só existem neste aparelho (`local-` ou sugestões `rem-`). */
  private async uploadLocalReminders(prefix: 'local-' | 'rem-') {
    for (const { id, ...input } of this.reminders.filter((r) => r.id.startsWith(prefix))) {
      const created = await api.createReminder(input);
      this.reminders = this.reminders.map((r) => (r.id === id ? created : r));
      this.persistRemindersLocal();
    }
  }

  /** O servidor só avisa sobre lembretes que conhece: garante que todos da lista estejam lá. */
  async publishReminders() {
    await this.loadReminders();
    await this.uploadLocalReminders('rem-');
  }

  private persistRemindersLocal() {
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem('grandfit_reminders', JSON.stringify(this.reminders));
    }
  }

  async addReminder(input: Omit<ReminderItem, 'id'>) {
    let created: ReminderItem = { ...input, id: `local-rem-${uuidv7()}` };
    if (this.user && this.isOnline) {
      try {
        created = await api.createReminder(input);
      } catch {
        // keep local
      }
    }
    this.reminders = [...this.reminders, created].sort((a, b) => a.timeHhmm.localeCompare(b.timeHhmm));
    this.persistRemindersLocal();
    this.showToast(`Lembrete "${created.mealName}" salvo`, { durationMs: 2400 });
  }

  async toggleReminder(rem: ReminderItem) {
    const nextEnabled = !rem.enabled;
    this.reminders = this.reminders.map((r) => (r.id === rem.id ? { ...r, enabled: nextEnabled } : r));
    this.persistRemindersLocal();
    if (!/^(local|rem)-/.test(rem.id)) {
      await this.dispatchMutation('reminder.update', { id: rem.id, enabled: nextEnabled });
    }
  }

  async deleteReminder(id: string) {
    this.reminders = this.reminders.filter((r) => r.id !== id);
    this.persistRemindersLocal();
    if (!/^(local|rem)-/.test(id)) await this.dispatchMutation('reminder.delete', { id });
    this.showToast('Lembrete removido', { durationMs: 2200 });
  }

  async loadMilestones() {
    await this.computeLocalMilestones();
    if (this.user && this.isOnline) {
      try {
        this.milestones = await api.getMilestones();
      } catch {
        // keep local milestones
      }
    }
  }

  private async computeLocalMilestones() {
    const days = await localDb.getAllDiaryDays();
    let entries = 0;
    let waterDays = 0;
    let exercises = 0;
    for (const d of days) {
      for (const m of d.meals) entries += m.entries.length;
      if (d.waterMl > 0) waterDays += 1;
      exercises += d.exercises.length;
    }
    const streak = this.diary.streakDays;
    const weightsCount = this.weights.length;

    this.milestones = [
      { id: 'first_log', title: 'Primeiro registro', subtitle: 'Registre seu primeiro alimento', category: 'diario', achieved: entries >= 1, progress: Math.min(entries, 1), target: 1 },
      { id: 'ten_logs', title: 'Ritmo em movimento', subtitle: 'Registre 10 alimentos', category: 'diario', achieved: entries >= 10, progress: Math.min(entries, 10), target: 10 },
      { id: 'streak_3', title: 'Constância 3 dias', subtitle: '3 dias seguidos com registros', category: 'sequencia', achieved: streak >= 3, progress: Math.min(streak, 3), target: 3 },
      { id: 'streak_7', title: 'Semana completa', subtitle: '7 dias seguidos de constância', category: 'sequencia', achieved: streak >= 7, progress: Math.min(streak, 7), target: 7 },
      { id: 'streak_14', title: 'Rotina sólida', subtitle: '14 dias seguidos sem quebrar o hábito', category: 'sequencia', achieved: streak >= 14, progress: Math.min(streak, 14), target: 14 },
      { id: 'streak_30', title: 'Mês consistente', subtitle: '30 dias seguidos com registros', category: 'sequencia', achieved: streak >= 30, progress: Math.min(streak, 30), target: 30 },
      { id: 'first_weight', title: 'Ponto de partida', subtitle: 'Registre sua primeira pesagem', category: 'peso', achieved: weightsCount >= 1, progress: Math.min(weightsCount, 1), target: 1 },
      { id: 'five_weights', title: 'Evolução acompanhada', subtitle: 'Registre 5 pesagens ao longo do tempo', category: 'peso', achieved: weightsCount >= 5, progress: Math.min(weightsCount, 5), target: 5 },
      { id: 'water_5', title: 'Hidratação em dia', subtitle: 'Registre água em 5 dias diferentes', category: 'rotina', achieved: waterDays >= 5, progress: Math.min(waterDays, 5), target: 5 },
      { id: 'exercise_3', title: 'Corpo em movimento', subtitle: 'Registre 3 sessões de exercício', category: 'rotina', achieved: exercises >= 3, progress: Math.min(exercises, 3), target: 3 }
    ];
  }

  // Community, Journal & Meal Photo Album (v2 Bloco E)
  private syncLocalJournalAndAlbum() {
    const mine = this.communityFeed.filter((p) => p.isMine);
    this.mealAlbum = mine
      .filter((p) => Boolean(p.photoData))
      .map((p) => ({
        postId: p.id,
        mealLabel: p.mealLabel,
        caption: p.caption,
        kcal: p.kcal,
        photoData: p.photoData!,
        createdAt: p.createdAt
      }));
    const initialW = this.weights[0]?.weightKg ?? this.profile.currentWeightKg;
    this.journalSummary = {
      postsCount: mine.length,
      followersCount: this.journalSummary?.followersCount ?? 0,
      followingCount: this.journalSummary?.followingCount ?? 0,
      socialPrivacy: this.profile.socialPrivacy ?? 'private',
      initialWeightKg: initialW,
      currentWeightKg: this.profile.currentWeightKg,
      targetWeightKg: this.profile.targetWeightKg,
      posts: mine
    };
    if (typeof localStorage !== 'undefined' && !this.user) {
      localStorage.setItem('grandfit_local_posts', JSON.stringify(this.communityFeed.slice(0, 30)));
    }
  }

  async loadCommunityData(scope: 'all' | 'following' | 'mine' = 'all') {
    this.syncLocalJournalAndAlbum();
    if (!this.user || !this.isOnline) return;
    this.communityLoading = true;
    try {
      await this.flushSyncQueue();
      const [feed, journal, album, people] = await Promise.all([
        api.getCommunityFeed(scope),
        api.getMyJournal(),
        api.getMealAlbum(),
        api.searchPeople('')
      ]);
      this.communityFeed = feed;
      this.journalSummary = journal;
      this.mealAlbum = album;
      this.peopleResults = people;
    } catch {
      // keep local data
    } finally {
      this.communityLoading = false;
    }
  }

  async createCommunityPost(input: {
    kind: 'meal' | 'weight' | 'note';
    caption: string;
    mealLabel?: string | null;
    kcal?: number | null;
    proteinG?: number | null;
    photoData?: string | null;
    visibility: 'private' | 'followers' | 'public';
  }) {
    const initials = (this.profile.displayName || 'GF')
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((w) => w[0]?.toUpperCase() ?? '')
      .join('');
    const created: CommunityPost = {
      id: uuidv7(),
      authorId: this.user?.id ?? 'local',
      authorName: this.profile.displayName || 'Você',
      authorInitials: initials || 'GF',
      kind: input.kind,
      caption: input.caption.trim(),
      mealLabel: input.mealLabel ?? null,
      kcal: input.kcal ?? null,
      proteinG: input.proteinG ?? null,
      photoData: input.photoData ?? null,
      visibility: input.visibility,
      likesCount: 0,
      likedByMe: false,
      commentsCount: 0,
      isMine: true,
      createdAt: new Date().toISOString()
    };

    await this.dispatchMutation('community_post.create', { ...input, id: created.id });

    this.communityFeed = [created, ...this.communityFeed];
    this.syncLocalJournalAndAlbum();
    this.showToast('Publicação salva no seu jornal', { durationMs: 2600 });
  }

  /** Curtir, seguir e comentar acontecem na hora, com outras pessoas: não entram na fila. */
  needsConnection(): boolean {
    if (!this.user || this.isOnline) return false;
    this.showToast('Você está sem internet. Tente de novo quando voltar.', { durationMs: 3200 });
    return true;
  }

  async togglePostLike(post: CommunityPost) {
    if (this.needsConnection()) return;
    const setLike = (liked: boolean, likesCount: number) => {
      this.communityFeed = this.communityFeed.map((p) =>
        p.id === post.id ? { ...p, likedByMe: liked, likesCount } : p
      );
      this.syncLocalJournalAndAlbum();
    };
    setLike(!post.likedByMe, Math.max(0, post.likesCount + (post.likedByMe ? -1 : 1)));
    if (!this.user) return;
    try {
      const res = await api.togglePostLike(post.id);
      setLike(res.liked, res.likesCount);
    } catch {
      setLike(post.likedByMe, post.likesCount);
    }
  }

  async deleteCommunityPost(postId: string) {
    this.communityFeed = this.communityFeed.filter((p) => p.id !== postId);
    this.syncLocalJournalAndAlbum();
    if (!postId.startsWith('local-')) await this.dispatchMutation('community_post.delete', { id: postId });
    this.showToast('Publicação excluída', { durationMs: 2200 });
  }

  async searchCommunityPeople(q: string) {
    if (!this.user || !this.isOnline) {
      this.peopleResults = [];
      return;
    }
    try {
      this.peopleResults = await api.searchPeople(q);
    } catch {
      this.peopleResults = [];
    }
  }

  async toggleFollow(person: PersonSummary) {
    if (this.needsConnection()) return;
    const setFollowing = (isFollowing: boolean) => {
      this.peopleResults = this.peopleResults.map((p) => (p.id === person.id ? { ...p, isFollowing } : p));
    };
    setFollowing(!person.isFollowing);
    try {
      await api.toggleFollowUser(person.id);
    } catch {
      setFollowing(person.isFollowing);
    }
  }

  async reportAndHidePost(post: CommunityPost, reason: string) {
    await this.dispatchMutation('community_post.report', { id: post.id, reason });
    this.communityFeed = this.communityFeed.filter((p) => p.id !== post.id);
    this.showToast('Denúncia enviada. Publicação ocultada.', { durationMs: 3000 });
  }

  async blockAuthor(authorId: string) {
    if (authorId !== 'local') await this.dispatchMutation('community_user.block', { id: authorId });
    this.communityFeed = this.communityFeed.filter((p) => p.authorId !== authorId);
    this.peopleResults = this.peopleResults.filter((p) => p.id !== authorId);
    this.showToast('Usuário bloqueado', { durationMs: 2600 });
  }

  // Profile & Goals (F23-F26)
  /** Falso quando o servidor recusou a mudança: nada foi alterado e a pessoa já viu o motivo. */
  async updateProfile(patch: Partial<ProfileData> & { recalculate?: boolean }): Promise<boolean> {
    const previous = this.profile;
    let next: ProfileData = { ...this.profile, ...patch };
    if (patch.recalculate) {
      const age = ageFrom(next.birthDate);
      const calc = calculateMifflinStJeor({
        sex: next.sex,
        age,
        heightCm: next.heightCm,
        weightKg: next.currentWeightKg,
        activityLevel: next.activityLevel,
        goalType: next.goalType
      });
      next = { ...next, age, ...calc };
    }
    this.profile = next;
    await localDb.saveProfile(next);
    await this.persistDiaryLocal();

    if (this.user && this.isOnline) {
      try {
        const remote = await api.updateProfile(patch);
        this.profile = remote;
        await localDb.saveProfile(remote);
        await this.persistDiaryLocal();
        return true;
      } catch (error) {
        if (error instanceof ApiError && error.status < 500 && error.status !== 429) {
          this.profile = previous;
          await localDb.saveProfile(previous);
          await this.persistDiaryLocal();
          this.showToast(error.message, { durationMs: 4200 });
          return false;
        }
      }
    }
    await this.dispatchMutation('profile.update', patch);
    return true;
  }

  // Auth (F32 & Phase 11 Email Auth) & LGPD (F35)
  openAuthSheet(view: AuthSheetView = 'register') {
    this.authSheetView = view;
    this.showAuthSheet = true;
  }

  async openAccountSecurity() {
    if (!this.user) {
      this.showToast('Conecte-se à internet para abrir sua conta', { durationMs: 3200 });
      return;
    }
    this.showAccountSecuritySheet = true;
    await Promise.all([this.refreshCurrentUser(), this.loadActiveSessions()]);
  }

  async refreshCurrentUser() {
    if (!this.user || !this.isOnline) return;
    try {
      const fresh = await api.getMe();
      this.user = fresh;
      this.profile = { ...this.profile, email: fresh.email, displayName: fresh.displayName };
    } catch {
      // keep cached user when offline
    }
  }

  /**
   * Associa o aparelho à conta. O que foi registrado antes de entrar sobe para ela na próxima
   * sincronização. Se a última conta usada aqui era outra, os dados dela saem da tela primeiro.
   */
  private async enterAccount(user: AuthUser, origin?: 'new' | 'existing') {
    const previous = lastAccountId();
    localStorage.setItem(LAST_ACCOUNT_KEY, user.id);
    localStorage.removeItem(PENDING_LOGOUT_KEY);
    if (previous && previous !== user.id) {
      await this.clearDeviceData();
      this.reloadWith(`Bem-vindo, ${user.displayName}`);
      await new Promise(() => {}); // a página está recarregando já na conta nova
    }
    if (origin) {
      // Ajustes feitos sem conta não substituem os de quem já tinha uma. O perfil da conta nova
      // já vai completo no cadastro.
      const superseded = origin === 'new' ? ['profile.update'] : ['profile.update', 'workout_prefs.update', 'meal_slot.rename', 'meal_slot.archive', 'meal_slot.reorder'];
      for (const item of await localDb.getOutbox()) {
        // Refeição criada sem conta é nova para ela: o nome e o que foi feito com ela sobem juntos.
        const ownMeal = item.payload.mealSlug === 'custom';
        if (!item.ownerId && !ownMeal && superseded.includes(item.op)) await localDb.removeOutbox(item.idempotencyKey);
      }
    }
    this.user = user;
    this.rememberSignedIn(true);
    // Quem entra pelo Perfil começa pela Dieta, que acabou de aparecer.
    if (origin && this.activeTab !== 'workout') this.activeTab = 'diet';
  }

  /** Apaga os dados deste aparelho. Mantém só o que outra conta ainda não conseguiu enviar. */
  private async clearDeviceData(ownerId?: string | null) {
    const waiting = (await localDb.getOutbox()).filter((item) => item.ownerId && item.ownerId !== ownerId);
    await localDb.clearAllUserData();
    for (const item of waiting) await localDb.enqueueOutbox(item);
    for (const key of ['grandfit_reminders', 'grandfit_local_posts', 'grandfit_search_history', SETUP_KEY]) {
      localStorage.removeItem(key);
    }
    clearMealLayout();
    // A busca inclui os alimentos próprios da conta.
    if (typeof caches !== 'undefined') await caches.delete('grandfit-catalog-v2').catch(() => false);
  }

  private reloadWith(message: string) {
    sessionStorage.setItem(FLASH_KEY, message);
    location.reload();
  }

  async registerAccount(email: string, password: string, displayName: string) {
    await this.closeServerSession().catch(() => {});
    const res = await api.register(email, password, displayName);
    await this.enterAccount(res.user, 'new');
    // Só vai para a conta o que a pessoa preencheu: os números de exemplo ficam de fora.
    const filled = this.profile.onboardingCompleted;
    await api.updateProfile(!filled ? { displayName, themePreference: this.themePreference } : {
      displayName,
      sex: this.profile.sex,
      birthDate: this.profile.birthDate,
      heightCm: this.profile.heightCm,
      currentWeightKg: this.profile.currentWeightKg,
      targetWeightKg: this.profile.targetWeightKg,
      activityLevel: this.profile.activityLevel,
      goalType: this.profile.goalType,
      dailyKcalTarget: this.profile.dailyKcalTarget,
      proteinGTarget: this.profile.proteinGTarget,
      carbsGTarget: this.profile.carbsGTarget,
      fatGTarget: this.profile.fatGTarget,
      waterMlTarget: this.profile.waterMlTarget,
      addExerciseToGoal: this.profile.addExerciseToGoal,
      themePreference: this.themePreference,
      onboardingCompleted: true
    });
    await this.syncFromServer();
    if (res.verificationEmailSent) {
      this.authSheetView = 'verify_email';
      this.showToast('Código de confirmação enviado para o seu e-mail', { durationMs: 3200 });
    } else {
      this.showAuthSheet = false;
    }
  }

  async loginAccount(email: string, password: string) {
    await this.closeServerSession().catch(() => {});
    const res = await api.login(email, password);
    await this.enterAccount(res.user, 'existing');
    await this.syncFromServer();
    this.showAuthSheet = false;
    this.showToast(`Bem-vindo de volta, ${res.user.displayName}`, { durationMs: 3000 });
  }

  async verifyEmailCode(code: string, email?: string) {
    const res = await api.verifyEmail(code, email ?? this.user?.email);
    this.user = res.user;
    this.showAuthSheet = false;
    this.showToast('E-mail confirmado', { durationMs: 3000 });
  }

  async loginWithEmailOtp(email: string, code: string) {
    await this.closeServerSession().catch(() => {});
    const res = await api.verifyLoginOtp(email, code);
    await this.enterAccount(res.user, 'existing');
    await this.syncFromServer();
    this.showAuthSheet = false;
    this.showToast(`Bem-vindo, ${res.user.displayName}`, { durationMs: 3000 });
  }

  async resetPasswordWithCode(email: string, code: string, newPassword: string) {
    await this.closeServerSession().catch(() => {});
    const res = await api.resetPassword(email, code, newPassword);
    await this.enterAccount(res.user, 'existing');
    await this.syncFromServer();
    this.showAuthSheet = false;
    this.showToast('Senha redefinida e outras sessões encerradas', { durationMs: 3200 });
  }

  async confirmEmailChangeCode(code: string) {
    const res = await api.confirmEmailChange(code);
    this.user = res.user;
    this.profile = { ...this.profile, email: res.user.email };
    await localDb.saveProfile(this.profile);
    this.showToast('E-mail atualizado e confirmado', { durationMs: 3000 });
  }

  async loadActiveSessions() {
    if (!this.user || !this.isOnline) return;
    this.sessionsLoading = true;
    try {
      const res = await api.listSessions();
      this.activeSessions = res.sessions;
    } catch {
      // silent fallback
    } finally {
      this.sessionsLoading = false;
    }
  }

  async revokeSessionById(familyId: string) {
    await api.revokeSession(familyId);
    this.activeSessions = this.activeSessions.filter((s) => s.familyId !== familyId);
    this.showToast('Sessão encerrada', { durationMs: 2400 });
  }

  async revokeOtherDeviceSessions() {
    const res = await api.revokeOtherSessions();
    await this.loadActiveSessions();
    this.showToast(
      res.revokedCount > 0
        ? `${res.revokedCount} ${res.revokedCount === 1 ? 'sessão encerrada' : 'sessões encerradas'}`
        : 'Nenhuma outra sessão ativa',
      { durationMs: 2800 }
    );
  }

  private closingSession: Promise<void> | null = null;

  /** Conclui no servidor uma saída já feita neste aparelho. Falha se não houver conexão. */
  private closeServerSession(): Promise<void> {
    if (!localStorage.getItem(PENDING_LOGOUT_KEY)) return Promise.resolve();
    this.closingSession ??= api
      .logout()
      .then(() => localStorage.removeItem(PENDING_LOGOUT_KEY))
      .finally(() => (this.closingSession = null));
    return this.closingSession;
  }

  async logoutAccount() {
    await this.flushSyncQueue();
    try {
      const { detachDevice } = await import('../utils/push');
      await detachDevice();
    } catch {
      // Sair da conta nunca depende das notificações.
    }
    localStorage.setItem(PENDING_LOGOUT_KEY, '1');
    await this.closeServerSession().catch(() => {
      // Sem internet: a sessão é encerrada no servidor assim que a conexão voltar.
    });
    localStorage.removeItem(SETUP_KEY);
    this.setupDue = false;
    this.setupPostponed = false;
    this.user = null;
    this.rememberSignedIn(false);
    this.activeSessions = [];
    this.showAccountSecuritySheet = false;
    this.showToast('Você saiu da conta', { durationMs: 2600 });
  }

  async exportData(format: 'json' | 'csv') {
    let content = '';
    let mime = 'application/json';
    let filename = 'grandfit-dados.json';

    if (this.user && this.isOnline) {
      if (format === 'csv') {
        content = await api.exportAccountCsv();
        mime = 'text/csv;charset=utf-8';
        filename = 'grandfit-dados.csv';
      } else {
        const data = await api.exportAccountJson();
        content = JSON.stringify(data, null, 2);
      }
    } else {
      const days = await localDb.getAllDiaryDays();
      const weights = await localDb.getWeights();
      const workoutRoutines = await localDb.getWorkoutRoutines();
      const workoutSessions = await localDb.getWorkoutSessions();
      if (format === 'csv') {
        mime = 'text/csv;charset=utf-8';
        filename = 'grandfit-dados.csv';
        const rows = ['data,alimento,porcao,gramas,kcal,proteina_g,carbo_g,gordura_g'];
        for (const d of days) {
          for (const m of d.meals) {
            for (const e of m.entries) {
              rows.push(
                `${d.date},"${e.foodName.replaceAll('"', '""')}","${e.servingLabel.replaceAll('"', '""')}",${e.gramsTotal},${e.kcal},${e.proteinG},${e.carbsG},${e.fatG}`
              );
            }
          }
        }
        content = rows.join('\n');
      } else {
        content = JSON.stringify(
          {
            exportedAt: new Date().toISOString(),
            profile: this.profile,
            diaryDays: days,
            weights,
            workoutRoutines,
            workoutSessions
          },
          null,
          2
        );
      }
    }

    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    this.showToast(`Arquivo ${filename} baixado`, { durationMs: 2800 });
  }

  async deleteAccountAndLocalData() {
    if (this.hasAccount) {
      if (!this.isOnline || !this.user) {
        this.showToast('Conecte-se à internet para excluir sua conta', { durationMs: 3600 });
        return;
      }
      try {
        await api.deleteAccount();
      } catch {
        this.showToast('Não foi possível excluir a conta agora. Tente de novo em instantes.', { durationMs: 3600 });
        return;
      }
    }
    await this.clearDeviceData(this.user?.id ?? lastAccountId());
    localStorage.removeItem(LAST_ACCOUNT_KEY);
    this.rememberSignedIn(false);
    this.reloadWith('Conta e dados removidos definitivamente');
  }

  // Offline Sync Engine (F33)
  /** Guarda a alteração na fila. Sem conta, ela espera a pessoa entrar. */
  async dispatchMutation(op: SyncMutationItem['op'], payload: object) {
    // Sempre crescente: o alimento criado agora precisa subir antes da refeição que o usa.
    this.lastQueuedAt = Math.max(Date.now(), this.lastQueuedAt + 1);
    await localDb.enqueueOutbox({
      idempotencyKey: uuidv7(),
      op,
      payload: payload as Record<string, unknown>,
      createdAt: this.lastQueuedAt,
      retries: 0,
      ownerId: this.user?.id ?? lastAccountId()
    });
    this.pendingSyncCount = (await this.pendingMutations()).length;
    void this.flushSyncQueue();
  }

  private ownsMutation(item: SyncMutationItem): boolean {
    return !item.ownerId || item.ownerId === (this.user?.id ?? lastAccountId());
  }

  private async pendingMutations(): Promise<SyncMutationItem[]> {
    return (await localDb.getOutbox())
      .filter((item) => this.ownsMutation(item))
      .sort((a, b) => a.createdAt - b.createdAt);
  }

  private flushing: Promise<void> | null = null;
  private pullAfterFlush = false;
  private lastQueuedAt = 0;

  /** Envia a fila inteira. Chamadas simultâneas esperam o mesmo envio. */
  flushSyncQueue(): Promise<void> {
    if (!this.user || !this.isOnline) return Promise.resolve();
    this.flushing ??= this.sendPendingMutations().finally(() => {
      this.flushing = null;
      this.syncing = false;
      if (this.pullAfterFlush && this.pendingSyncCount === 0) void this.syncFromServer();
    });
    return this.flushing;
  }

  private async sendPendingMutations() {
    const attempted = new Set<string>();
    let rejected = 0;
    try {
      for (;;) {
        // Relê a cada lote para incluir o que foi registrado durante o envio.
        const batch: SyncMutationItem[] = [];
        let bytes = 0;
        for (const item of await this.pendingMutations()) {
          if (attempted.has(item.idempotencyKey)) continue;
          bytes += JSON.stringify(item.payload).length;
          if (batch.length === SYNC_BATCH_ITEMS || (batch.length > 0 && bytes > SYNC_BATCH_BYTES)) break;
          batch.push(item);
        }
        if (batch.length === 0) break;

        this.syncing = true;
        const { results } = await api.syncBatch(batch);
        const outcome = new Map(results.map((res) => [res.idempotencyKey, res]));
        for (const item of batch) {
          attempted.add(item.idempotencyKey);
          const res = outcome.get(item.idempotencyKey);
          const done = res?.status === 'ok' || res?.status === 'replayed';
          if (done || res?.retryable === false || item.retries >= SYNC_MAX_RETRIES) {
            await localDb.removeOutbox(item.idempotencyKey);
            // Alterar algo que já não existe não é perda. Um registro novo recusado é.
            if (!done && /\.(create|add|upsert|finish)$/.test(item.op)) rejected += 1;
          } else {
            await localDb.enqueueOutbox({ ...item, retries: item.retries + 1 });
          }
        }
      }
    } catch {
      // Sem conexão: a fila continua guardada para a próxima tentativa.
    }
    this.pendingSyncCount = (await this.pendingMutations()).length;
    if (rejected > 0) {
      this.showToast(
        rejected === 1
          ? 'Um registro não pôde ser salvo na sua conta'
          : `${rejected} registros não puderam ser salvos na sua conta`,
        { durationMs: 4200 }
      );
    }
  }
}

export const app = new GrandFitStore();
