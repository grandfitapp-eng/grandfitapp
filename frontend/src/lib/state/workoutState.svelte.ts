import { untrack } from 'svelte';
import { workoutsApi } from '../api/workoutsClient';
import { localDb } from '../db/idb';
import { LOCAL_WORKOUT_TEMPLATES, OFFLINE_WORKOUT_EXERCISES } from '../db/workoutSeedFallback';
import { motionThumbUrl } from '../utils/exerciseMedia';
import type {
  ActiveWorkoutDraft,
  ActiveWorkoutExerciseDraft,
  ActiveWorkoutSetDraft,
  FinishWorkoutResponse,
  LastSessionSetSnap,
  WorkoutAnalytics,
  WorkoutExercise,
  WorkoutExerciseDetail,
  WorkoutPrefs,
  WorkoutPrRecord,
  WorkoutRoutine,
  WorkoutSessionRecord,
  WorkoutSetType,
  WorkoutTemplateSummary
} from '../types';
import { normalizeText, todayIso, uuidv7 } from '../utils/format';
import { app } from './appState.svelte';

export type WorkoutSubScreen = 'hub' | 'library' | 'editor' | 'active' | 'history' | 'generator';

export type LibrarySelectMode =
  | { kind: 'browse' }
  | { kind: 'pickForRoutine'; onPick: (ex: WorkoutExercise) => void }
  | { kind: 'pickForActive'; onPick: (ex: WorkoutExercise) => void }
  | { kind: 'substituteActive'; targetIndex: number; muscleGroup: string };

const DEFAULT_PREFS: WorkoutPrefs = {
  defaultRestSec: 90,
  soundEnabled: true,
  showRpe: false,
  syncToDiary: true,
  availableEquipment: []
};

export function computeEpley1rm(weightKg: number | null, reps: number | null): number | null {
  if (!weightKg || !reps || weightKg <= 0 || reps <= 0) return null;
  const est = reps === 1 ? weightKg : weightKg * (1 + reps / 30);
  return Math.round(est * 100) / 100;
}

export function playSoftRestChime() {
  if (typeof window === 'undefined') return;
  try {
    const AudioCtx =
      window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(660, now);
    osc.frequency.exponentialRampToValueAtTime(880, now + 0.14);
    gain.gain.setValueAtTime(0.001, now);
    gain.gain.exponentialRampToValueAtTime(0.14, now + 0.03);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.34);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.36);
    setTimeout(() => void ctx.close(), 500);
  } catch {
    // ignore audio autoplay block
  }
}

export function computeProgressionHint(ex: ActiveWorkoutExerciseDraft): string | null {
  const prev = ex.exercise.lastSessionSets.filter((s) => s.setType !== 'warmup');
  if (prev.length === 0) return null;
  const targetMax = ex.targetRepsMax ?? 12;
  const allHitTop = prev.every((s) => (s.reps ?? 0) >= targetMax && (s.weightKg ?? 0) > 0);
  if (allHitTop) {
    const maxW = Math.max(...prev.map((s) => s.weightKg ?? 0));
    const inc = maxW >= 40 ? 2.5 : 2;
    return `Meta batida na última vez · tente +${String(inc).replace('.', ',')} kg`;
  }
  return null;
}

/** Meta inicial: segundos em exercício por tempo, repetições nos demais. */
function defaultTarget(ex: WorkoutExercise): { targetRepsMin: number; targetRepsMax: number } {
  return ex.trackingMode === 'duration'
    ? { targetRepsMin: 30, targetRepsMax: 60 }
    : { targetRepsMin: 8, targetRepsMax: 12 };
}

/** O que está guardado no aparelho leva uma cópia do exercício: aponta para a demonstração atual. */
function withCurrentMedia(exercise: WorkoutExercise): WorkoutExercise {
  const current = OFFLINE_WORKOUT_EXERCISES.find((e) => e.id === exercise.id);
  return current?.mediaUrl
    ? { ...exercise, mediaUrl: current.mediaUrl, posterUrl: current.posterUrl }
    : exercise;
}

class WorkoutStore {
  initialized = $state(false);
  /** Aumenta a cada carga completa vinda do servidor. */
  serverLoads = $state(0);
  loading = $state(false);
  subScreen = $state<WorkoutSubScreen>('hub');
  libraryMode = $state<LibrarySelectMode>({ kind: 'browse' });

  // Catalog & Filters
  exercises = $state<WorkoutExercise[]>(OFFLINE_WORKOUT_EXERCISES);
  catalogResults = $state<WorkoutExercise[]>(OFFLINE_WORKOUT_EXERCISES);
  catalogTotal = $state<number>(OFFLINE_WORKOUT_EXERCISES.length);
  catalogLoading = $state(false);
  searchQuery = $state('');
  muscleFilter = $state('all');
  equipmentFilter = $state('all');
  favoritesOnly = $state(false);
  useMyEquipment = $state(false);

  // Modals
  detailExercise = $state<WorkoutExercise | null>(null);
  detailPayload = $state<WorkoutExerciseDetail | null>(null);
  detailLoading = $state(false);
  showCreateExerciseModal = $state(false);
  showPlateCalculator = $state(false);
  plateTargetKg = $state(60);
  summaryResult = $state<FinishWorkoutResponse | null>(null);
  summaryCanSaveAsRoutine = $state(false);

  // Routines, Templates, Sessions, Prefs
  templates = $state<WorkoutTemplateSummary[]>(
    LOCAL_WORKOUT_TEMPLATES.map(({ routines: _r, ...rest }) => rest)
  );
  routines = $state<WorkoutRoutine[]>([]);
  editingRoutine = $state<WorkoutRoutine | null>(null);
  sessions = $state<WorkoutSessionRecord[]>([]);
  openedSession = $state<WorkoutSessionRecord | null>(null);
  prefs = $state<WorkoutPrefs>(DEFAULT_PREFS);
  cachingRoutineId = $state<string | null>(null);

  // Active Workout & Rest Timer
  activeDraft = $state<ActiveWorkoutDraft | null>(null);
  elapsedSec = $state(0);
  restTotalSec = $state(0);
  restRemainingSec = $state(0);
  restRunning = $state(false);
  finishing = $state(false);

  // Strength Analytics (`Progresso > Força`)
  strengthAnalytics = $state<WorkoutAnalytics | null>(null);
  strengthLoading = $state(false);
  selectedStrengthExerciseId = $state<string | null>(null);

  private clockTimer: ReturnType<typeof setInterval> | null = null;
  private restTimer: ReturnType<typeof setInterval> | null = null;
  private searchTimer: ReturnType<typeof setTimeout> | null = null;

  todayRoutine = $derived.by<WorkoutRoutine | null>(() => {
    if (this.routines.length === 0) return null;
    const dow = new Date().getDay();
    return this.routines.find((r) => r.weekdays.includes(dow)) ?? this.routines[0] ?? null;
  });

  async init() {
    if (this.initialized) {
      this.syncFullscreenFlag();
      return;
    }
    this.initialized = true;
    this.loading = true;

    try {
      const [cachedEx, cachedRoutines, cachedSessions, savedDraft, savedPrefs] = await Promise.all([
        localDb.getWorkoutExercises(),
        localDb.getWorkoutRoutines(),
        localDb.getWorkoutSessions(),
        localDb.getActiveWorkout(),
        localDb.getWorkoutPrefs()
      ]);

      if (cachedEx.length > 0) {
        const merged = new Map<string, WorkoutExercise>();
        for (const e of OFFLINE_WORKOUT_EXERCISES) merged.set(e.id, e);
        for (const e of cachedEx) merged.set(e.id, withCurrentMedia(e));
        this.exercises = Array.from(merged.values());
        this.catalogResults = this.exercises;
        this.catalogTotal = this.exercises.length;
      } else {
        void localDb.saveWorkoutExercisesBulk(OFFLINE_WORKOUT_EXERCISES);
      }

      if (cachedRoutines.length > 0) {
        this.routines = cachedRoutines.map((r) => ({
          ...r,
          exercises: r.exercises.map((re) => ({ ...re, exercise: withCurrentMedia(re.exercise) }))
        }));
      }
      if (cachedSessions.length > 0) {
        this.sessions = cachedSessions.sort((a, b) => b.startedAt.localeCompare(a.startedAt));
      }
      if (savedPrefs) this.prefs = savedPrefs;
      if (savedDraft) {
        this.activeDraft = {
          ...savedDraft,
          exercises: savedDraft.exercises.map((ex) => ({ ...ex, exercise: withCurrentMedia(ex.exercise) }))
        };
        this.startStopwatch();
        this.updateMinimizedBanner();
      }
    } finally {
      this.loading = false;
      this.syncFullscreenFlag();
    }

    // A sessão pode ser restaurada, ou a pessoa entrar na conta, depois desta tela abrir.
    $effect.root(() => {
      $effect(() => {
        if (app.accountSyncs > 0) untrack(() => void this.refreshFromServer());
      });
    });
  }

  async refreshFromServer() {
    // Com envio pendente, a lista do servidor ainda não tem o que está só neste aparelho.
    if (!app.user || !app.isOnline || app.pendingSyncCount > 0) return;
    try {
      const [catRes, routines, sessions, prefs, templates] = await Promise.all([
        workoutsApi.listExercises({ page: 1, pageSize: 80 }),
        workoutsApi.listRoutines(),
        workoutsApi.listSessions(25),
        workoutsApi.getPrefs(),
        workoutsApi.listTemplates()
      ]);
      if (catRes.items.length > 0) {
        const merged = new Map<string, WorkoutExercise>();
        for (const e of this.exercises) merged.set(e.id, e);
        for (const e of catRes.items) merged.set(e.id, e);
        this.exercises = Array.from(merged.values());
        this.catalogResults = catRes.items;
        this.catalogTotal = catRes.total;
        void localDb.saveWorkoutExercisesBulk(catRes.items);
      }
      this.routines = routines;
      await localDb.replaceWorkoutRoutines(routines);
      this.sessions = sessions;
      await localDb.replaceWorkoutSessions(sessions);
      this.prefs = prefs;
      await localDb.saveWorkoutPrefs(prefs);
      if (templates.length > 0) this.templates = templates;
      this.serverLoads += 1;
    } catch {
      // Keep local IndexedDB data offline gracefully
    }
  }

  private syncFullscreenFlag() {
    app.workoutFullscreen = this.subScreen !== 'hub';
  }

  private updateMinimizedBanner() {
    if (!this.activeDraft) {
      app.minimizedWorkoutBanner = null;
      return;
    }
    const completedSets = this.activeDraft.exercises.reduce(
      (sum, ex) => sum + ex.sets.filter((s) => s.completed).length,
      0
    );
    app.minimizedWorkoutBanner = {
      title: this.activeDraft.title,
      startedAt: this.activeDraft.startedAt,
      completedSets
    };
  }

  goHub() {
    this.subScreen = 'hub';
    this.libraryMode = { kind: 'browse' };
    this.editingRoutine = null;
    this.syncFullscreenFlag();
  }

  openGenerator() {
    this.subScreen = 'generator';
    this.syncFullscreenFlag();
  }

  openHistory() {
    this.subScreen = 'history';
    this.syncFullscreenFlag();
  }

  /** Busca os treinos do período. Devolve `false` quando só há os que estão neste aparelho. */
  async loadSessionsBetween(from: string, to: string): Promise<boolean> {
    if (!app.user) return true;
    if (!app.isOnline) return false;
    try {
      const found = await workoutsApi.listSessionsBetween(from, to);
      const byId = new Map(this.sessions.map((s) => [s.id, s]));
      for (const session of found) byId.set(session.id, session);
      this.sessions = Array.from(byId.values()).sort((a, b) => b.startedAt.localeCompare(a.startedAt));
      return true;
    } catch {
      return false;
    }
  }

  openLibrary(mode: LibrarySelectMode = { kind: 'browse' }) {
    this.libraryMode = mode;
    if (mode.kind === 'substituteActive') {
      this.muscleFilter = mode.muscleGroup;
      this.equipmentFilter = 'all';
      this.searchQuery = '';
    }
    this.subScreen = 'library';
    this.syncFullscreenFlag();
    void this.runCatalogSearch();
  }

  openRoutineEditor(routine: WorkoutRoutine | null) {
    this.editingRoutine = routine ? JSON.parse(JSON.stringify(routine)) : null;
    this.subScreen = 'editor';
    this.syncFullscreenFlag();
  }

  openActiveWorkoutScreen() {
    if (!this.activeDraft) return;
    this.subScreen = 'active';
    this.syncFullscreenFlag();
    this.startStopwatch();
  }

  minimizeActiveWorkout() {
    this.subScreen = 'hub';
    this.syncFullscreenFlag();
    this.updateMinimizedBanner();
  }

  // -------------------------------------------------------------------------
  // Catalog Search, Detail, Favorites, Notes & Custom Exercise
  // -------------------------------------------------------------------------

  setSearchQuery(q: string) {
    this.searchQuery = q;
    if (this.searchTimer) clearTimeout(this.searchTimer);
    this.searchTimer = setTimeout(() => {
      void this.runCatalogSearch();
    }, 180);
  }

  setMuscleFilter(muscle: string) {
    this.muscleFilter = muscle;
    void this.runCatalogSearch();
  }

  setEquipmentFilter(eq: string) {
    this.equipmentFilter = eq;
    this.useMyEquipment = false;
    void this.runCatalogSearch();
  }

  toggleFavoritesOnly() {
    this.favoritesOnly = !this.favoritesOnly;
    void this.runCatalogSearch();
  }

  toggleUseMyEquipment() {
    this.useMyEquipment = !this.useMyEquipment;
    if (this.useMyEquipment) this.equipmentFilter = 'all';
    void this.runCatalogSearch();
  }

  resetCatalogFilters() {
    this.searchQuery = '';
    this.muscleFilter = 'all';
    this.equipmentFilter = 'all';
    this.favoritesOnly = false;
    this.useMyEquipment = false;
    void this.runCatalogSearch();
  }

  async runCatalogSearch() {
    const qNorm = normalizeText(this.searchQuery);
    const activeEqList =
      this.useMyEquipment && this.prefs.availableEquipment.length > 0
        ? this.prefs.availableEquipment
        : this.equipmentFilter !== 'all'
          ? [this.equipmentFilter]
          : null;

    // Instant local filter first (< 2 ms)
    const localFiltered = this.exercises.filter((ex) => {
      if (this.muscleFilter !== 'all' && ex.muscleGroup !== this.muscleFilter) return false;
      if (activeEqList && !activeEqList.includes(ex.equipment)) return false;
      if (this.favoritesOnly && !ex.isFavorite) return false;
      if (qNorm) {
        const hay = normalizeText(`${ex.namePt} ${ex.slug ?? ''} ${ex.muscleGroup} ${ex.equipment}`);
        return hay.includes(qNorm);
      }
      return true;
    });
    this.catalogResults = localFiltered;
    this.catalogTotal = localFiltered.length;

    if (app.user && app.isOnline) {
      this.catalogLoading = true;
      try {
        const res = await workoutsApi.listExercises({
          q: this.searchQuery.trim() || undefined,
          muscle: this.muscleFilter !== 'all' ? this.muscleFilter : undefined,
          equipment: activeEqList ? activeEqList.join(',') : undefined,
          favoritesOnly: this.favoritesOnly || undefined,
          page: 1,
          pageSize: 60
        });
        this.catalogResults = res.items;
        this.catalogTotal = res.total;
        if (res.items.length > 0) {
          const merged = new Map<string, WorkoutExercise>();
          for (const e of this.exercises) merged.set(e.id, e);
          for (const e of res.items) merged.set(e.id, e);
          this.exercises = Array.from(merged.values());
        }
      } catch {
        // fallback already displayed
      } finally {
        this.catalogLoading = false;
      }
    }
  }

  async openExerciseDetail(ex: WorkoutExercise) {
    this.detailExercise = ex;
    const localSubs = this.exercises
      .filter((e) => e.muscleGroup === ex.muscleGroup && e.id !== ex.id)
      .slice(0, 6);
    const localHistory = this.sessions
      .filter((s) => s.exercises.some((e) => e.exerciseId === ex.id))
      .slice(0, 8)
      .map((s) => {
        const found = s.exercises.find((e) => e.exerciseId === ex.id);
        const working = (found?.sets ?? []).filter((st) => st.setType !== 'warmup');
        const maxW = working.reduce((m, st) => Math.max(m, st.weightKg ?? 0), 0);
        const bestR = working.reduce((m, st) => Math.max(m, st.reps ?? 0), 0);
        const best1rm = working.reduce((m, st) => Math.max(m, st.est1rmKg ?? 0), 0);
        const vol = working.reduce((sum, st) => sum + (st.weightKg ?? 0) * (st.reps ?? 0), 0);
        return {
          date: s.logDate,
          sessionTitle: s.title,
          maxWeightKg: maxW > 0 ? maxW : null,
          bestReps: bestR > 0 ? bestR : null,
          est1rmKg: best1rm > 0 ? best1rm : null,
          volumeKg: vol
        };
      });

    this.detailPayload = { exercise: ex, history: localHistory, substitutes: localSubs };

    if (app.user && app.isOnline) {
      this.detailLoading = true;
      try {
        const remote = await workoutsApi.getExerciseDetail(ex.id);
        // A pessoa já fechou, ou abriu outro: a resposta atrasada não pode reabrir a janela.
        if (this.detailExercise?.id !== ex.id) return;
        this.detailPayload = remote;
        this.detailExercise = remote.exercise;
      } catch {
        // keep local detail
      } finally {
        this.detailLoading = false;
      }
    }
  }

  closeExerciseDetail() {
    this.detailExercise = null;
    this.detailPayload = null;
  }

  async toggleFavorite(ex: WorkoutExercise) {
    const nextFav = !ex.isFavorite;
    const patch = (item: WorkoutExercise) => (item.id === ex.id ? { ...item, isFavorite: nextFav } : item);
    this.exercises = this.exercises.map(patch);
    this.catalogResults = this.catalogResults.map(patch);
    if (this.detailExercise?.id === ex.id) {
      this.detailExercise = { ...this.detailExercise, isFavorite: nextFav };
    }
    if (this.detailPayload?.exercise.id === ex.id) {
      this.detailPayload = { ...this.detailPayload, exercise: { ...this.detailPayload.exercise, isFavorite: nextFav } };
    }
    void localDb.saveWorkoutExercise({ ...ex, isFavorite: nextFav });

    await app.enqueueWorkoutMutation('workout_exercise.favorite', { id: ex.id, isFavorite: nextFav });
  }

  async savePinnedNote(exerciseId: string, note: string | null) {
    const clean = note?.trim() || null;
    const patch = (item: WorkoutExercise) => (item.id === exerciseId ? { ...item, pinnedNote: clean } : item);
    this.exercises = this.exercises.map(patch);
    this.catalogResults = this.catalogResults.map(patch);
    if (this.detailExercise?.id === exerciseId) {
      this.detailExercise = { ...this.detailExercise, pinnedNote: clean };
    }
    if (this.detailPayload?.exercise.id === exerciseId) {
      this.detailPayload = { ...this.detailPayload, exercise: { ...this.detailPayload.exercise, pinnedNote: clean } };
    }
    if (this.activeDraft) {
      this.activeDraft = {
        ...this.activeDraft,
        exercises: this.activeDraft.exercises.map((e) =>
          e.exerciseId === exerciseId
            ? { ...e, notes: clean ?? '', exercise: { ...e.exercise, pinnedNote: clean } }
            : e
        )
      };
      void this.persistActiveDraft();
    }
    const target = this.exercises.find((e) => e.id === exerciseId);
    if (target) void localDb.saveWorkoutExercise(target);

    await app.enqueueWorkoutMutation('workout_exercise.note', { id: exerciseId, pinnedNote: clean });
  }

  async createCustomExercise(input: {
    namePt: string;
    muscleGroup: string;
    equipment: string;
    trackingMode: string;
    instructionsPt: string[];
  }): Promise<WorkoutExercise> {
    const id = uuidv7();
    const created: WorkoutExercise = {
      id,
      isCustom: true,
      slug: null,
      namePt: input.namePt.trim(),
      muscleGroup: input.muscleGroup,
      primaryMuscles: [input.muscleGroup],
      secondaryMuscles: [],
      equipment: input.equipment,
      trackingMode: input.trackingMode,
      level: 'intermediate',
      metValue: 5.0,
      instructionsPt: input.instructionsPt,
      commonMistakesPt: [],
      mediaKind: 'svg',
      mediaUrl: null,
      posterUrl: null,
      isFavorite: false,
      bestWeightKg: null,
      best1rmKg: null,
      lastSessionSets: [],
      pinnedNote: null
    };

    await app.enqueueWorkoutMutation('workout_exercise.create', {
      id,
      namePt: created.namePt,
      muscleGroup: created.muscleGroup,
      equipment: created.equipment,
      trackingMode: created.trackingMode,
      instructionsPt: created.instructionsPt
    });

    this.exercises = [created, ...this.exercises];
    await localDb.saveWorkoutExercise(created);
    await this.runCatalogSearch();
    this.showCreateExerciseModal = false;
    app.showToast(`Exercício "${created.namePt}" criado`, { durationMs: 2600 });
    return created;
  }

  // -------------------------------------------------------------------------
  // Preferences (W31)
  // -------------------------------------------------------------------------

  async updatePrefs(patch: Partial<WorkoutPrefs>) {
    this.prefs = { ...this.prefs, ...patch };
    await localDb.saveWorkoutPrefs(this.prefs);
    await app.enqueueWorkoutMutation('workout_prefs.update', patch);
  }

  // -------------------------------------------------------------------------
  // Routines CRUD, Duplicate, 6 BR Templates & Offline Pre-cache (W08-W10, W30)
  // -------------------------------------------------------------------------

  async cloneTemplate(slug: string) {
    const localPack = LOCAL_WORKOUT_TEMPLATES.find((t) => t.slug === slug);
    if (!localPack) return;

    if (app.user && app.isOnline) {
      try {
        const created = await workoutsApi.cloneTemplate(slug);
        this.routines = [...this.routines, ...created];
        await localDb.replaceWorkoutRoutines(this.routines);
        app.showToast(`Modelo "${localPack.name}" adicionado às suas fichas`, { durationMs: 2800 });
        return;
      } catch {
        // fallback offline clone
      }
    }

    const bySlug = new Map<string, WorkoutExercise>();
    for (const e of this.exercises) {
      if (e.slug) bySlug.set(e.slug, e);
    }

    const added: WorkoutRoutine[] = [];
    for (const r of localPack.routines) {
      const id = uuidv7();
      const exercises = r.exercises
        .map((spec, idx) => {
          const ex = bySlug.get(spec.slug);
          if (!ex) return null;
          return {
            id: uuidv7(),
            exerciseId: ex.id,
            position: idx,
            targetSets: spec.sets,
            targetRepsMin: spec.repsMin,
            targetRepsMax: spec.repsMax,
            restSeconds: spec.restSec,
            supersetGroup: null,
            pinnedNote: ex.pinnedNote,
            exercise: ex
          };
        })
        .filter((x): x is NonNullable<typeof x> => x !== null);

      const routine: WorkoutRoutine = {
        id,
        name: r.name,
        description: r.description,
        weekdays: [...r.weekdays],
        position: this.routines.length + added.length,
        updatedAt: new Date().toISOString(),
        exercises
      };
      added.push(routine);
      await localDb.saveWorkoutRoutine(routine);
      await app.enqueueWorkoutMutation('workout_routine.upsert', {
        id: routine.id,
        name: routine.name,
        description: routine.description,
        weekdays: routine.weekdays,
        position: routine.position,
        exercises: routine.exercises.map((e) => ({
          exerciseId: e.exerciseId,
          targetSets: e.targetSets,
          targetRepsMin: e.targetRepsMin,
          targetRepsMax: e.targetRepsMax,
          restSeconds: e.restSeconds,
          supersetGroup: e.supersetGroup,
          pinnedNote: e.pinnedNote
        }))
      });
    }

    this.routines = [...this.routines, ...added];
    app.showToast(`Modelo "${localPack.name}" adicionado`, { durationMs: 2600 });
  }

  async saveRoutine(input: {
    id?: string;
    name: string;
    description: string | null;
    weekdays: number[];
    exercises: Array<{
      exercise: WorkoutExercise;
      targetSets: number;
      targetRepsMin: number | null;
      targetRepsMax: number | null;
      restSeconds: number;
      supersetGroup: number | null;
      pinnedNote: string | null;
    }>;
  }) {
    const id = input.id ?? uuidv7();
    const position =
      this.routines.find((r) => r.id === id)?.position ?? this.routines.length;

    let saved: WorkoutRoutine = {
      id,
      name: input.name.trim(),
      description: input.description?.trim() || null,
      weekdays: [...input.weekdays].sort((a, b) => a - b),
      position,
      updatedAt: new Date().toISOString(),
      exercises: input.exercises.map((e, idx) => ({
        id: uuidv7(),
        exerciseId: e.exercise.id,
        position: idx,
        targetSets: e.targetSets,
        targetRepsMin: e.targetRepsMin,
        targetRepsMax: e.targetRepsMax,
        restSeconds: e.restSeconds,
        supersetGroup: e.supersetGroup,
        pinnedNote: e.pinnedNote?.trim() || null,
        exercise: e.exercise
      }))
    };

    const payload = {
      id: saved.id,
      name: saved.name,
      description: saved.description,
      weekdays: saved.weekdays,
      position: saved.position,
      exercises: saved.exercises.map((e) => ({
        exerciseId: e.exerciseId,
        targetSets: e.targetSets,
        targetRepsMin: e.targetRepsMin,
        targetRepsMax: e.targetRepsMax,
        restSeconds: e.restSeconds,
        supersetGroup: e.supersetGroup,
        pinnedNote: e.pinnedNote
      }))
    };

    const exists = this.routines.some((r) => r.id === id);
    if (app.user && app.isOnline) {
      try {
        saved = exists
          ? await workoutsApi.updateRoutine(id, payload)
          : await workoutsApi.createRoutine(payload, uuidv7());
      } catch {
        await app.enqueueWorkoutMutation('workout_routine.upsert', payload);
      }
    } else {
      await app.enqueueWorkoutMutation('workout_routine.upsert', payload);
    }

    this.routines = exists
      ? this.routines.map((r) => (r.id === id ? saved : r))
      : [...this.routines, saved];
    await localDb.saveWorkoutRoutine(saved);
    this.goHub();
    app.showToast(`Ficha "${saved.name}" salva`, { durationMs: 2400 });
  }

  async duplicateRoutine(routine: WorkoutRoutine) {
    await this.saveRoutine({
      name: `${routine.name} (cópia)`,
      description: routine.description,
      weekdays: [],
      exercises: routine.exercises.map((e) => ({
        exercise: e.exercise,
        targetSets: e.targetSets,
        targetRepsMin: e.targetRepsMin,
        targetRepsMax: e.targetRepsMax,
        restSeconds: e.restSeconds,
        supersetGroup: e.supersetGroup,
        pinnedNote: e.pinnedNote
      }))
    });
  }

  async deleteRoutine(id: string) {
    const target = this.routines.find((r) => r.id === id);
    this.routines = this.routines.filter((r) => r.id !== id);
    await localDb.deleteWorkoutRoutine(id);

    if (app.user && app.isOnline) {
      try {
        await workoutsApi.deleteRoutine(id);
      } catch {
        await app.enqueueWorkoutMutation('workout_routine.delete', { id });
      }
    } else {
      await app.enqueueWorkoutMutation('workout_routine.delete', { id });
    }

    if (this.subScreen === 'editor') this.goHub();
    app.showToast(target ? `Ficha "${target.name}" excluída` : 'Ficha excluída', {
      durationMs: 2400
    });
  }

  /** W30 — Pre-cache animated WebPs for all exercises in a routine */
  async precacheRoutineMedia(routine: WorkoutRoutine) {
    if (typeof caches === 'undefined') {
      app.showToast('Cache offline indisponível neste navegador', { durationMs: 2400 });
      return;
    }
    this.cachingRoutineId = routine.id;
    try {
      const cache = await caches.open('grandfit-exercise-media-v1');
      const urls: string[] = [];
      for (const re of routine.exercises) {
        const { mediaUrl } = re.exercise;
        const thumbUrl = motionThumbUrl(mediaUrl);
        if (mediaUrl) urls.push(mediaUrl);
        if (thumbUrl && thumbUrl !== mediaUrl) urls.push(thumbUrl);
        if (re.exercise.posterUrl) urls.push(re.exercise.posterUrl);
      }
      let okCount = 0;
      for (const url of urls) {
        try {
          const res = await fetch(url);
          if (res.ok) {
            await cache.put(url, res);
            okCount += 1;
          }
        } catch {
          // ignore individual miss
        }
      }
      app.showToast(`${okCount} mídias salvas para uso offline`, { durationMs: 2800 });
    } finally {
      this.cachingRoutineId = null;
    }
  }

  // -------------------------------------------------------------------------
  // Active Workout Execution, Sets, Substitutions & Rest Timer (W11-W28)
  // -------------------------------------------------------------------------

  private buildInitialSets(
    ex: WorkoutExercise,
    count: number,
    /** Em exercício por tempo, a meta vem em segundos. */
    repsMin: number | null
  ): ActiveWorkoutSetDraft[] {
    const prev = ex.lastSessionSets;
    const byTime = ex.trackingMode === 'duration';
    const list: ActiveWorkoutSetDraft[] = [];
    for (let i = 0; i < count; i++) {
      const snap = prev[i];
      list.push({
        id: uuidv7(),
        setNumber: i + 1,
        setType: (snap?.setType as WorkoutSetType) || 'working',
        weightKg: snap?.weightKg ?? (ex.trackingMode === 'weight_reps' ? null : null),
        reps: snap?.reps ?? (byTime ? null : (repsMin ?? 10)),
        durationSec:
          snap?.durationSec ??
          (byTime ? (repsMin ?? 45) : ex.trackingMode === 'distance_duration' ? 45 : null),
        distanceM: snap?.distanceM ?? null,
        rpe: null,
        completed: false
      });
    }
    return list;
  }

  /** Começar outro treino apagaria as séries já marcadas: volta para o que está em andamento. */
  private resumeOngoingWorkout(): boolean {
    if (!this.activeDraft?.exercises.some((ex) => ex.sets.some((set) => set.completed))) return false;
    this.openActiveWorkoutScreen();
    app.showToast('Finalize o treino em andamento antes de começar outro', { durationMs: 3600 });
    return true;
  }

  /** Treino gerado ainda não é uma ficha: passa `routineId` nulo e pode ser salvo no final. */
  async startRoutine(routine: WorkoutRoutine, routineId: string | null = routine.id) {
    if (this.resumeOngoingWorkout()) return;
    const draft: ActiveWorkoutDraft = {
      id: uuidv7(),
      routineId,
      title: routine.name,
      logDate: todayIso(),
      startedAt: new Date().toISOString(),
      notes: '',
      exercises: routine.exercises.map((re) => ({
        id: uuidv7(),
        exerciseId: re.exerciseId,
        exercise: re.exercise,
        supersetGroup: re.supersetGroup,
        restSeconds: re.restSeconds || this.prefs.defaultRestSec,
        targetRepsMin: re.targetRepsMin,
        targetRepsMax: re.targetRepsMax,
        notes: re.pinnedNote ?? re.exercise.pinnedNote ?? '',
        sets: this.buildInitialSets(re.exercise, Math.max(1, re.targetSets), re.targetRepsMin)
      }))
    };
    this.activeDraft = draft;
    await this.persistActiveDraft();
    this.subScreen = 'active';
    this.syncFullscreenFlag();
    this.startStopwatch();
  }

  async startFreeWorkout() {
    if (this.resumeOngoingWorkout()) return;
    const draft: ActiveWorkoutDraft = {
      id: uuidv7(),
      routineId: null,
      title: 'Treino livre',
      logDate: todayIso(),
      startedAt: new Date().toISOString(),
      notes: '',
      exercises: []
    };
    this.activeDraft = draft;
    await this.persistActiveDraft();
    this.subScreen = 'active';
    this.syncFullscreenFlag();
    this.startStopwatch();
  }

  async repeatSession(session: WorkoutSessionRecord) {
    if (this.resumeOngoingWorkout()) return;
    const byId = new Map(this.exercises.map((e) => [e.id, e]));
    const draft: ActiveWorkoutDraft = {
      id: uuidv7(),
      routineId: session.routineId,
      title: session.title,
      logDate: todayIso(),
      startedAt: new Date().toISOString(),
      notes: '',
      exercises: session.exercises.map((se) => {
        const ex = byId.get(se.exerciseId) ?? {
          id: se.exerciseId,
          isCustom: false,
          slug: null,
          namePt: se.exerciseNamePt,
          muscleGroup: se.muscleGroup,
          primaryMuscles: [se.muscleGroup],
          secondaryMuscles: [],
          equipment: se.equipment,
          trackingMode: se.trackingMode,
          level: 'intermediate',
          metValue: 5.2,
          instructionsPt: [],
          commonMistakesPt: [],
          mediaKind: se.mediaUrl ? 'webp' : 'svg',
          mediaUrl: se.mediaUrl,
          posterUrl: se.posterUrl,
          isFavorite: false,
          bestWeightKg: null,
          best1rmKg: null,
          lastSessionSets: se.sets.map((s) => ({
            setNumber: s.setNumber,
            setType: s.setType,
            weightKg: s.weightKg,
            reps: s.reps,
            durationSec: s.durationSec,
            distanceM: s.distanceM
          })),
          pinnedNote: se.notes
        };
        return {
          id: uuidv7(),
          exerciseId: ex.id,
          exercise: ex,
          supersetGroup: se.supersetGroup,
          restSeconds: se.restSeconds || this.prefs.defaultRestSec,
          targetRepsMin: null,
          targetRepsMax: null,
          notes: se.notes ?? '',
          sets: se.sets.map((s, idx) => ({
            id: uuidv7(),
            setNumber: idx + 1,
            setType: (s.setType as WorkoutSetType) || 'working',
            weightKg: s.weightKg,
            reps: s.reps,
            durationSec: s.durationSec,
            distanceM: s.distanceM,
            rpe: null,
            completed: false
          }))
        };
      })
    };
    this.activeDraft = draft;
    await this.persistActiveDraft();
    this.subScreen = 'active';
    this.syncFullscreenFlag();
    this.startStopwatch();
  }

  private startStopwatch() {
    if (this.clockTimer) clearInterval(this.clockTimer);
    const tick = () => {
      if (!this.activeDraft) return;
      const ms = Date.now() - new Date(this.activeDraft.startedAt).getTime();
      this.elapsedSec = Math.max(0, Math.floor(ms / 1000));
    };
    tick();
    this.clockTimer = setInterval(tick, 1000);
  }

  private stopStopwatch() {
    if (this.clockTimer) {
      clearInterval(this.clockTimer);
      this.clockTimer = null;
    }
    this.elapsedSec = 0;
  }

  startRestTimer(seconds: number) {
    const clean = Math.max(10, Math.min(600, Math.round(seconds)));
    this.restTotalSec = clean;
    this.restRemainingSec = clean;
    this.restRunning = true;
    if (this.restTimer) clearInterval(this.restTimer);
    this.restTimer = setInterval(() => {
      if (this.restRemainingSec <= 1) {
        this.skipRestTimer();
        if (typeof navigator !== 'undefined' && 'vibrate' in navigator) {
          navigator.vibrate([120, 60, 120]);
        }
        if (this.prefs.soundEnabled) playSoftRestChime();
        app.showToast('Descanso concluído · próxima série', { durationMs: 2400 });
        return;
      }
      this.restRemainingSec -= 1;
    }, 1000);
  }

  adjustRestTimer(deltaSec: number) {
    if (!this.restRunning) return;
    const next = Math.max(5, Math.min(600, this.restRemainingSec + deltaSec));
    this.restRemainingSec = next;
    if (next > this.restTotalSec) this.restTotalSec = next;
  }

  skipRestTimer() {
    if (this.restTimer) {
      clearInterval(this.restTimer);
      this.restTimer = null;
    }
    this.restRunning = false;
    this.restRemainingSec = 0;
    this.restTotalSec = 0;
  }

  async persistActiveDraft() {
    if (!this.activeDraft) {
      await localDb.clearActiveWorkout();
    } else {
      await localDb.saveActiveWorkout(this.activeDraft);
    }
    this.updateMinimizedBanner();
  }

  addExerciseToActive(ex: WorkoutExercise) {
    if (!this.activeDraft) return;
    const item: ActiveWorkoutExerciseDraft = {
      id: uuidv7(),
      exerciseId: ex.id,
      exercise: ex,
      supersetGroup: null,
      restSeconds: this.prefs.defaultRestSec,
      ...defaultTarget(ex),
      notes: ex.pinnedNote ?? '',
      sets: this.buildInitialSets(ex, 3, ex.trackingMode === 'duration' ? 45 : 10)
    };
    this.activeDraft = {
      ...this.activeDraft,
      exercises: [...this.activeDraft.exercises, item]
    };
    this.subScreen = 'active';
    this.libraryMode = { kind: 'browse' };
    this.syncFullscreenFlag();
    void this.persistActiveDraft();
  }

  substituteActiveExercise(targetIndex: number, replacement: WorkoutExercise) {
    if (!this.activeDraft) return;
    const prev = this.activeDraft.exercises[targetIndex];
    if (!prev) return;
    // Repetições não viram segundos: ao trocar entre os dois tipos, vale a meta inicial do novo.
    const sameUnit =
      (prev.exercise.trackingMode === 'duration') === (replacement.trackingMode === 'duration');
    const target = sameUnit
      ? { targetRepsMin: prev.targetRepsMin, targetRepsMax: prev.targetRepsMax }
      : defaultTarget(replacement);
    const replaced: ActiveWorkoutExerciseDraft = {
      id: uuidv7(),
      exerciseId: replacement.id,
      exercise: replacement,
      supersetGroup: prev.supersetGroup,
      restSeconds: prev.restSeconds,
      ...target,
      notes: replacement.pinnedNote ?? '',
      sets: this.buildInitialSets(replacement, Math.max(1, prev.sets.length), target.targetRepsMin)
    };
    const nextList = [...this.activeDraft.exercises];
    nextList[targetIndex] = replaced;
    this.activeDraft = { ...this.activeDraft, exercises: nextList };
    this.subScreen = 'active';
    this.libraryMode = { kind: 'browse' };
    this.syncFullscreenFlag();
    void this.persistActiveDraft();
    app.showToast(`Substituído por ${replacement.namePt}`, { durationMs: 2200 });
  }

  removeExerciseFromActive(exIdx: number) {
    if (!this.activeDraft) return;
    this.activeDraft = {
      ...this.activeDraft,
      exercises: this.activeDraft.exercises.filter((_, i) => i !== exIdx)
    };
    void this.persistActiveDraft();
  }

  toggleSupersetWithNext(exIdx: number) {
    if (!this.activeDraft) return;
    const list = [...this.activeDraft.exercises];
    const cur = list[exIdx];
    const next = list[exIdx + 1];
    if (!cur || !next) return;
    if (cur.supersetGroup !== null && cur.supersetGroup === next.supersetGroup) {
      list[exIdx] = { ...cur, supersetGroup: null };
      list[exIdx + 1] = { ...next, supersetGroup: null };
    } else {
      const grp = cur.supersetGroup ?? exIdx + 1;
      list[exIdx] = { ...cur, supersetGroup: grp };
      list[exIdx + 1] = { ...next, supersetGroup: grp };
    }
    this.activeDraft = { ...this.activeDraft, exercises: list };
    void this.persistActiveDraft();
  }

  addSetToActive(exIdx: number) {
    if (!this.activeDraft) return;
    const list = [...this.activeDraft.exercises];
    const ex = list[exIdx];
    if (!ex || ex.sets.length >= 25) return;
    const last = ex.sets.at(-1);
    const nextSet: ActiveWorkoutSetDraft = {
      id: uuidv7(),
      setNumber: ex.sets.length + 1,
      setType: 'working',
      weightKg: last?.weightKg ?? null,
      reps: last?.reps ?? ex.targetRepsMin ?? 10,
      durationSec: last?.durationSec ?? null,
      distanceM: last?.distanceM ?? null,
      rpe: null,
      completed: false
    };
    list[exIdx] = { ...ex, sets: [...ex.sets, nextSet] };
    this.activeDraft = { ...this.activeDraft, exercises: list };
    void this.persistActiveDraft();
  }

  removeSetFromActive(exIdx: number, setIdx: number) {
    if (!this.activeDraft) return;
    const list = [...this.activeDraft.exercises];
    const ex = list[exIdx];
    if (!ex || ex.sets.length <= 1) return;
    const filtered = ex.sets
      .filter((_, i) => i !== setIdx)
      .map((s, idx) => ({ ...s, setNumber: idx + 1 }));
    list[exIdx] = { ...ex, sets: filtered };
    this.activeDraft = { ...this.activeDraft, exercises: list };
    void this.persistActiveDraft();
  }

  updateActiveSet(exIdx: number, setIdx: number, patch: Partial<ActiveWorkoutSetDraft>) {
    if (!this.activeDraft) return;
    const list = [...this.activeDraft.exercises];
    const ex = list[exIdx];
    if (!ex) return;
    const sets = [...ex.sets];
    const target = sets[setIdx];
    if (!target) return;
    const wasCompleted = target.completed;
    const updated = { ...target, ...patch };
    sets[setIdx] = updated;
    list[exIdx] = { ...ex, sets };
    this.activeDraft = { ...this.activeDraft, exercises: list };
    void this.persistActiveDraft();

    // Auto-start rest timer when completing a set (for supersets, only if last exercise in superset!)
    if (!wasCompleted && updated.completed) {
      const nextEx = list[exIdx + 1];
      const isPartOfOngoingSuperset =
        ex.supersetGroup !== null && nextEx?.supersetGroup === ex.supersetGroup;
      if (!isPartOfOngoingSuperset && ex.restSeconds > 0) {
        this.startRestTimer(ex.restSeconds);
      }
      if (typeof navigator !== 'undefined' && 'vibrate' in navigator) {
        navigator.vibrate(25);
      }
    }
  }

  cycleSetType(exIdx: number, setIdx: number) {
    if (!this.activeDraft) return;
    const ex = this.activeDraft.exercises[exIdx];
    const st = ex?.sets[setIdx];
    if (!st) return;
    const order: WorkoutSetType[] = ['working', 'warmup', 'drop', 'failure'];
    const next = order[(order.indexOf(st.setType) + 1) % order.length];
    this.updateActiveSet(exIdx, setIdx, { setType: next });
  }

  updateActiveExerciseNote(exIdx: number, note: string) {
    if (!this.activeDraft) return;
    const list = [...this.activeDraft.exercises];
    const ex = list[exIdx];
    if (!ex) return;
    list[exIdx] = { ...ex, notes: note };
    this.activeDraft = { ...this.activeDraft, exercises: list };
    void this.persistActiveDraft();
  }

  async discardActiveWorkout() {
    this.skipRestTimer();
    this.stopStopwatch();
    this.activeDraft = null;
    await this.persistActiveDraft();
    this.goHub();
    app.showToast('Treino descartado', { durationMs: 2200 });
  }

  async finishActiveWorkout() {
    if (!this.activeDraft || this.finishing) return;
    const draft = this.activeDraft;

    const exercisesWithCompleted = draft.exercises
      .map((ex) => ({
        ...ex,
        completedSets: ex.sets.filter((s) => s.completed)
      }))
      .filter((ex) => ex.completedSets.length > 0);

    if (exercisesWithCompleted.length === 0) {
      app.showToast('Marque ao menos 1 série concluída antes de finalizar', { durationMs: 2800 });
      return;
    }

    this.finishing = true;
    this.skipRestTimer();

    try {
      const durationSec = Math.max(60, this.elapsedSec);
      const finishedAt = new Date().toISOString();

      // Local Epley 1RM, volume, kcal & PR computation (instant offline & local mode)
      const avgMet =
        exercisesWithCompleted.reduce((acc, e) => acc + (e.exercise.metValue || 5.2), 0) /
        exercisesWithCompleted.length;
      const kcalLocal = Math.max(
        1,
        Math.min(
          6000,
          Math.round(avgMet * app.profile.currentWeightKg * (durationSec / 3600) * 0.72)
        )
      );

      let totalVolume = 0;
      let totalWorkingSets = 0;
      const localPrs: WorkoutPrRecord[] = [];
      const builtExercises = exercisesWithCompleted.map((ex, pos) => {
        const prevBestW = ex.exercise.bestWeightKg ?? 0;
        const prevBest1rm = ex.exercise.best1rmKg ?? 0;
        const hadHistory = prevBestW > 0 || prevBest1rm > 0;
        let runBestW = prevBestW;
        let runBest1rm = prevBest1rm;

        const setsRec = ex.completedSets.map((s, idx) => {
          const isWarmup = s.setType === 'warmup';
          const est1rm = isWarmup ? null : computeEpley1rm(s.weightKg, s.reps);
          let isPr = false;
          if (!isWarmup) {
            totalWorkingSets += 1;
            const w = s.weightKg ?? 0;
            const r = s.reps ?? 0;
            totalVolume += w * r;
            const e1 = est1rm ?? 0;
            if (hadHistory && ((w > runBestW + 0.05 && r > 0) || (e1 > runBest1rm + 0.05 && w > 0 && r > 0))) {
              isPr = true;
              localPrs.push({
                exerciseId: ex.exerciseId,
                exerciseNamePt: ex.exercise.namePt,
                kind: w > runBestW + 0.05 ? 'max_weight' : 'est_1rm',
                valueLabel:
                  w > runBestW + 0.05 ? `${w} kg × ${r}` : `1RM ${e1.toFixed(1).replace('.', ',')} kg`,
                weightKg: s.weightKg,
                reps: s.reps,
                est1rmKg: est1rm
              });
            }
            if (w > runBestW) runBestW = w;
            if (e1 > runBest1rm) runBest1rm = e1;
          }
          return {
            id: s.id,
            setNumber: idx + 1,
            setType: s.setType,
            weightKg: s.weightKg,
            reps: s.reps,
            durationSec: s.durationSec,
            distanceM: s.distanceM,
            rpe: s.rpe,
            est1rmKg: est1rm,
            isPr
          };
        });

        // Update local exercise stats for instant "Anterior" on next workout!
        const newSnaps: LastSessionSetSnap[] = ex.completedSets.map((s, idx) => ({
          setNumber: idx + 1,
          setType: s.setType,
          weightKg: s.weightKg,
          reps: s.reps,
          durationSec: s.durationSec,
          distanceM: s.distanceM
        }));
        const updatedEx: WorkoutExercise = {
          ...ex.exercise,
          bestWeightKg: runBestW > 0 ? runBestW : ex.exercise.bestWeightKg,
          best1rmKg: runBest1rm > 0 ? runBest1rm : ex.exercise.best1rmKg,
          lastSessionSets: newSnaps,
          pinnedNote: ex.notes.trim() || ex.exercise.pinnedNote
        };
        this.exercises = this.exercises.map((item) => (item.id === updatedEx.id ? updatedEx : item));
        void localDb.saveWorkoutExercise(updatedEx);

        return {
          id: ex.id,
          exerciseId: ex.exerciseId,
          exerciseNamePt: ex.exercise.namePt,
          muscleGroup: ex.exercise.muscleGroup,
          equipment: ex.exercise.equipment,
          trackingMode: ex.exercise.trackingMode,
          mediaUrl: ex.exercise.mediaUrl,
          posterUrl: ex.exercise.posterUrl,
          position: pos,
          supersetGroup: ex.supersetGroup,
          restSeconds: ex.restSeconds,
          notes: ex.notes.trim() || null,
          sets: setsRec
        };
      });

      const finishPayload = {
        id: draft.id,
        routineId: draft.routineId,
        title: draft.title.trim() || 'Treino',
        logDate: draft.logDate,
        startedAt: draft.startedAt,
        finishedAt,
        durationSec,
        notes: draft.notes.trim() || null,
        syncToDiary: this.prefs.syncToDiary,
        exercises: exercisesWithCompleted.map((ex) => ({
          exerciseId: ex.exerciseId,
          supersetGroup: ex.supersetGroup,
          restSeconds: ex.restSeconds,
          notes: ex.notes.trim() || null,
          sets: ex.completedSets.map((s, idx) => ({
            setNumber: idx + 1,
            setType: s.setType,
            weightKg: s.weightKg,
            reps: s.reps,
            durationSec: s.durationSec,
            distanceM: s.distanceM,
            rpe: s.rpe,
            completed: true
          }))
        }))
      };

      let result: FinishWorkoutResponse = {
        session: {
          id: draft.id,
          routineId: draft.routineId,
          exerciseLogId: this.prefs.syncToDiary ? uuidv7() : null,
          title: finishPayload.title,
          logDate: draft.logDate,
          startedAt: draft.startedAt,
          finishedAt,
          durationSec,
          totalVolumeKg: Math.round(totalVolume * 100) / 100,
          totalSets: totalWorkingSets,
          kcalBurned: kcalLocal,
          prCount: localPrs.length,
          notes: finishPayload.notes,
          exercises: builtExercises
        },
        prs: localPrs,
        diaryExerciseLogId: this.prefs.syncToDiary ? uuidv7() : null,
        kcalBurned: kcalLocal
      };

      if (app.user && app.isOnline) {
        try {
          result = await workoutsApi.finishSession(finishPayload, uuidv7());
        } catch {
          await app.enqueueWorkoutMutation('workout_session.finish', finishPayload);
        }
      } else {
        await app.enqueueWorkoutMutation('workout_session.finish', finishPayload);
      }

      // Persist session locally & update Diary immediately (W17)
      this.sessions = [result.session, ...this.sessions.filter((s) => s.id !== result.session.id)];
      await localDb.saveWorkoutSession(result.session);

      if (this.prefs.syncToDiary && result.kcalBurned > 0) {
        await app.syncFinishedWorkoutToDiary(
          {
            id: result.diaryExerciseLogId ?? result.session.exerciseLogId ?? uuidv7(),
            activityName: result.session.title.slice(0, 80),
            durationMin: Math.max(1, Math.round(result.session.durationSec / 60)),
            kcalBurned: result.kcalBurned,
            source: 'met'
          },
          result.session.logDate
        );
      }

      this.summaryCanSaveAsRoutine = draft.routineId === null && builtExercises.length > 0;
      this.summaryResult = result;
      this.stopStopwatch();
      this.activeDraft = null;
      await this.persistActiveDraft();
      this.goHub();
    } finally {
      this.finishing = false;
    }
  }

  async saveSummaryAsRoutine() {
    const res = this.summaryResult;
    if (!res) return;
    const byId = new Map(this.exercises.map((e) => [e.id, e]));
    const items = res.session.exercises
      .map((se) => {
        const ex = byId.get(se.exerciseId);
        if (!ex) return null;
        return {
          exercise: ex,
          targetSets: Math.max(1, se.sets.length),
          targetRepsMin: 8,
          targetRepsMax: 12,
          restSeconds: se.restSeconds || this.prefs.defaultRestSec,
          supersetGroup: se.supersetGroup,
          pinnedNote: se.notes
        };
      })
      .filter((x): x is NonNullable<typeof x> => x !== null);
    if (items.length === 0) return;

    await this.saveRoutine({
      name: res.session.title === 'Treino livre' ? `Treino ${res.session.logDate.slice(5)}` : res.session.title,
      description: 'Salvo a partir de treino livre',
      weekdays: [],
      exercises: items
    });
    this.summaryCanSaveAsRoutine = false;
  }

  /** W29 — Share workout summary to Meu Jornal (private by default) */
  async shareSummaryToJournal() {
    const res = this.summaryResult;
    if (!res) return;
    const mins = Math.max(1, Math.round(res.session.durationSec / 60));
    const vol = Math.round(res.session.totalVolumeKg).toLocaleString('pt-BR');
    const prText = res.prs.length > 0 ? ` · ${res.prs.length} novo(s) recorde(s)!` : '';
    const caption = `Concluí ${res.session.title}: ${mins} min · ${res.session.totalSets} séries válidas · ${vol} kg de volume${prText}`;
    await app.createCommunityPost({
      kind: 'note',
      caption,
      mealLabel: res.session.title,
      kcal: res.kcalBurned,
      visibility: 'private'
    });
    this.summaryResult = null;
    app.showToast('Resumo publicado no seu Jornal', { durationMs: 2800 });
  }

  // -------------------------------------------------------------------------
  // Strength Analytics (`Progresso > Força` — W21)
  // -------------------------------------------------------------------------

  async loadStrengthAnalytics(range: '7d' | '30d' | '90d' = '30d', exerciseId?: string | null) {
    if (!this.initialized) await this.init();
    this.strengthLoading = true;
    const rangeDays = range === '7d' ? 7 : range === '90d' ? 90 : 30;

    try {
      if (app.user && app.isOnline) {
        try {
          const remote = await workoutsApi.getAnalytics(range, exerciseId ?? this.selectedStrengthExerciseId);
          this.strengthAnalytics = remote;
          this.selectedStrengthExerciseId = remote.selectedExerciseId;
          return;
        } catch {
          // Servidor fora do ar: calcula com os treinos deste aparelho.
        }
      }

      // Full local calculation for Guest / Offline mode
      const cutoff = new Date();
      cutoff.setDate(cutoff.getDate() - (rangeDays - 1));
      const cutoffIso = cutoff.toISOString().slice(0, 10);
      const filtered = this.sessions.filter((s) => s.logDate >= cutoffIso);
      const weeks = Math.max(1, rangeDays / 7);

      const muscleMap = new Map<string, number>();
      const exAgg = new Map<
        string,
        { namePt: string; muscleGroup: string; best1rm: number; sessions: Set<string> }
      >();
      const recentPrs: WorkoutAnalytics['recentPrs'] = [];

      let totalVol = 0;
      let totalSets = 0;
      let totalPrs = 0;

      for (const s of filtered) {
        totalVol += s.totalVolumeKg;
        totalSets += s.totalSets;
        for (const ex of s.exercises) {
          for (const st of ex.sets) {
            if (st.setType === 'warmup') continue;
            muscleMap.set(ex.muscleGroup, (muscleMap.get(ex.muscleGroup) ?? 0) + 1);
            if (st.isPr) {
              totalPrs += 1;
              recentPrs.push({
                date: s.logDate,
                exerciseId: ex.exerciseId,
                exerciseNamePt: ex.exerciseNamePt,
                weightKg: st.weightKg ?? 0,
                reps: st.reps ?? 0,
                est1rmKg: st.est1rmKg ?? 0
              });
            }
            if ((st.weightKg ?? 0) > 0) {
              const cur = exAgg.get(ex.exerciseId) ?? {
                namePt: ex.exerciseNamePt,
                muscleGroup: ex.muscleGroup,
                best1rm: 0,
                sessions: new Set<string>()
              };
              cur.sessions.add(s.id);
              cur.best1rm = Math.max(cur.best1rm, st.est1rmKg ?? 0);
              exAgg.set(ex.exerciseId, cur);
            }
          }
        }
      }

      const trackedExercises = Array.from(exAgg.entries())
        .map(([id, v]) => ({
          exerciseId: id,
          namePt: v.namePt,
          muscleGroup: v.muscleGroup,
          best1rmKg: v.best1rm > 0 ? Math.round(v.best1rm * 10) / 10 : null,
          sessionsCount: v.sessions.size
        }))
        .sort((a, b) => b.sessionsCount - a.sessionsCount || (b.best1rmKg ?? 0) - (a.best1rmKg ?? 0));

      const selectedId =
        exerciseId ?? this.selectedStrengthExerciseId ?? trackedExercises[0]?.exerciseId ?? null;
      this.selectedStrengthExerciseId = selectedId;

      const progMap = new Map<string, { maxWeightKg: number; est1rmKg: number; volumeKg: number }>();
      if (selectedId) {
        for (const s of [...filtered].reverse()) {
          for (const ex of s.exercises) {
            if (ex.exerciseId !== selectedId) continue;
            const cur = progMap.get(s.logDate) ?? { maxWeightKg: 0, est1rmKg: 0, volumeKg: 0 };
            for (const st of ex.sets) {
              if (st.setType === 'warmup') continue;
              cur.maxWeightKg = Math.max(cur.maxWeightKg, st.weightKg ?? 0);
              cur.est1rmKg = Math.max(cur.est1rmKg, st.est1rmKg ?? 0);
              cur.volumeKg += (st.weightKg ?? 0) * (st.reps ?? 0);
            }
            progMap.set(s.logDate, cur);
          }
        }
      }

      this.strengthAnalytics = {
        rangeDays,
        totalSessions: filtered.length,
        totalVolumeKg: Math.round(totalVol),
        totalWorkingSets: totalSets,
        totalPrs,
        muscleVolume: Array.from(muscleMap.entries())
          .map(([muscleGroup, sets]) => ({
            muscleGroup,
            weeklySets: Math.round((sets / weeks) * 10) / 10,
            totalSets: sets
          }))
          .sort((a, b) => b.totalSets - a.totalSets),
        trackedExercises,
        selectedExerciseId: selectedId,
        progression: Array.from(progMap.entries())
          .sort(([a], [b]) => a.localeCompare(b))
          .map(([date, p]) => ({ date, ...p })),
        recentPrs: recentPrs.slice(0, 8)
      };
    } finally {
      this.strengthLoading = false;
    }
  }
}

export const workout = new WorkoutStore();
