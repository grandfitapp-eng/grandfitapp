import type {
  ActiveWorkoutDraft,
  DiaryDay,
  FoodItem,
  ProfileData,
  Recipe,
  SyncMutationItem,
  WeightPoint,
  WorkoutExercise,
  WorkoutPrefs,
  WorkoutRoutine,
  WorkoutSessionRecord
} from '../types';

const DB_NAME = 'grandfit_local_v1';
const DB_VERSION = 3;

const STORES = [
  'diary_days',
  'foods_cache',
  'profile',
  'weights',
  'recipes',
  'sync_outbox',
  'workout_exercises',
  'workout_routines',
  'workout_sessions',
  'workout_active',
  'workout_prefs'
] as const;

export type StoreName = (typeof STORES)[number];

let dbPromise: Promise<IDBDatabase | null> | null = null;

function openDb(): Promise<IDBDatabase | null> {
  if (typeof indexedDB === 'undefined') return Promise.resolve(null);
  if (dbPromise) return dbPromise;

  dbPromise = new Promise((resolve) => {
    try {
      const req = indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = (event) => {
        const db = req.result;
        if (!db.objectStoreNames.contains('diary_days')) {
          db.createObjectStore('diary_days', { keyPath: 'date' });
        }
        if (!db.objectStoreNames.contains('foods_cache')) {
          db.createObjectStore('foods_cache', { keyPath: 'id' });
        }
        if (!db.objectStoreNames.contains('profile')) {
          db.createObjectStore('profile', { keyPath: 'key' });
        }
        if (!db.objectStoreNames.contains('weights')) {
          db.createObjectStore('weights', { keyPath: 'logDate' });
        }
        if (!db.objectStoreNames.contains('recipes')) {
          db.createObjectStore('recipes', { keyPath: 'id' });
        }
        if (!db.objectStoreNames.contains('sync_outbox')) {
          db.createObjectStore('sync_outbox', { keyPath: 'idempotencyKey' });
        }
        if (!db.objectStoreNames.contains('workout_exercises')) {
          db.createObjectStore('workout_exercises', { keyPath: 'id' });
        } else if (event.oldVersion < 3) {
          // v3: os textos do catálogo foram reescritos. Descarta a cópia antiga e mantém os
          // exercícios criados pela pessoa.
          const cursorReq = req.transaction?.objectStore('workout_exercises').openCursor();
          if (cursorReq) {
            cursorReq.onsuccess = () => {
              const cursor = cursorReq.result;
              if (!cursor) return;
              if (!(cursor.value as WorkoutExercise).isCustom) cursor.delete();
              cursor.continue();
            };
          }
        }
        if (!db.objectStoreNames.contains('workout_routines')) {
          db.createObjectStore('workout_routines', { keyPath: 'id' });
        }
        if (!db.objectStoreNames.contains('workout_sessions')) {
          db.createObjectStore('workout_sessions', { keyPath: 'id' });
        }
        if (!db.objectStoreNames.contains('workout_active')) {
          db.createObjectStore('workout_active', { keyPath: 'key' });
        }
        if (!db.objectStoreNames.contains('workout_prefs')) {
          db.createObjectStore('workout_prefs', { keyPath: 'key' });
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => resolve(null);
    } catch {
      resolve(null);
    }
  });
  return dbPromise;
}

async function idbGet<T>(store: StoreName, key: IDBValidKey): Promise<T | null> {
  const db = await openDb();
  if (!db) return null;
  return new Promise((resolve) => {
    const tx = db.transaction(store, 'readonly');
    const req = tx.objectStore(store).get(key);
    req.onsuccess = () => resolve((req.result as T | undefined) ?? null);
    req.onerror = () => resolve(null);
  });
}

async function idbGetAll<T>(store: StoreName): Promise<T[]> {
  const db = await openDb();
  if (!db) return [];
  return new Promise((resolve) => {
    const tx = db.transaction(store, 'readonly');
    const req = tx.objectStore(store).getAll();
    req.onsuccess = () => resolve((req.result as T[]) ?? []);
    req.onerror = () => resolve([]);
  });
}

function plain<T>(value: T): T {
  // Strip Svelte 5 $state proxies cleanly so IndexedDB structured-clone never throws DataCloneError
  return JSON.parse(JSON.stringify(value)) as T;
}

async function idbPut<T>(store: StoreName, value: T): Promise<void> {
  const db = await openDb();
  if (!db) return;
  const clean = plain(value);
  return new Promise((resolve) => {
    try {
      const tx = db.transaction(store, 'readwrite');
      tx.objectStore(store).put(clean);
      tx.oncomplete = () => resolve();
      tx.onerror = () => resolve();
    } catch {
      resolve();
    }
  });
}

async function idbDelete(store: StoreName, key: IDBValidKey): Promise<void> {
  const db = await openDb();
  if (!db) return;
  return new Promise((resolve) => {
    const tx = db.transaction(store, 'readwrite');
    tx.objectStore(store).delete(key);
    tx.oncomplete = () => resolve();
    tx.onerror = () => resolve();
  });
}

async function idbClear(store: StoreName): Promise<void> {
  const db = await openDb();
  if (!db) return;
  return new Promise((resolve) => {
    const tx = db.transaction(store, 'readwrite');
    tx.objectStore(store).clear();
    tx.oncomplete = () => resolve();
    tx.onerror = () => resolve();
  });
}

export const localDb = {
  getDiaryDay: (date: string) => idbGet<DiaryDay>('diary_days', date),
  getAllDiaryDays: () => idbGetAll<DiaryDay>('diary_days'),
  saveDiaryDay: (day: DiaryDay) => idbPut('diary_days', day),

  getFoodsCache: () => idbGetAll<FoodItem>('foods_cache'),
  saveFood: (food: FoodItem) => idbPut('foods_cache', food),
  async saveFoodsBulk(foods: FoodItem[]): Promise<void> {
    const db = await openDb();
    if (!db || foods.length === 0) return;
    const cleanList = plain(foods);
    return new Promise((resolve) => {
      try {
        const tx = db.transaction('foods_cache', 'readwrite');
        const os = tx.objectStore('foods_cache');
        for (const item of cleanList) os.put(item);
        tx.oncomplete = () => resolve();
        tx.onerror = () => resolve();
      } catch {
        resolve();
      }
    });
  },

  async getProfile(): Promise<ProfileData | null> {
    const row = await idbGet<{ key: string; data: ProfileData }>('profile', 'current');
    return row?.data ?? null;
  },
  saveProfile: (data: ProfileData) => idbPut('profile', { key: 'current', data }),

  getWeights: () => idbGetAll<WeightPoint>('weights'),
  saveWeight: (pt: WeightPoint) => idbPut('weights', pt),
  async replaceWeights(pts: WeightPoint[]): Promise<void> {
    await idbClear('weights');
    for (const p of pts) await idbPut('weights', p);
  },

  getRecipes: () => idbGetAll<Recipe>('recipes'),
  saveRecipe: (r: Recipe) => idbPut('recipes', r),
  deleteRecipe: (id: string) => idbDelete('recipes', id),
  async replaceRecipes(list: Recipe[]): Promise<void> {
    await idbClear('recipes');
    for (const r of list) await idbPut('recipes', r);
  },

  getOutbox: () => idbGetAll<SyncMutationItem>('sync_outbox'),
  enqueueOutbox: (item: SyncMutationItem) => idbPut('sync_outbox', item),
  removeOutbox: (key: string) => idbDelete('sync_outbox', key),
  clearOutbox: () => idbClear('sync_outbox'),

  // Workout stores (Phase 17-18 offline-first)
  getWorkoutExercises: () => idbGetAll<WorkoutExercise>('workout_exercises'),
  saveWorkoutExercise: (ex: WorkoutExercise) => idbPut('workout_exercises', ex),
  async saveWorkoutExercisesBulk(items: WorkoutExercise[]): Promise<void> {
    const db = await openDb();
    if (!db || items.length === 0) return;
    const cleanList = plain(items);
    return new Promise((resolve) => {
      try {
        const tx = db.transaction('workout_exercises', 'readwrite');
        const os = tx.objectStore('workout_exercises');
        for (const item of cleanList) os.put(item);
        tx.oncomplete = () => resolve();
        tx.onerror = () => resolve();
      } catch {
        resolve();
      }
    });
  },

  getWorkoutRoutines: () => idbGetAll<WorkoutRoutine>('workout_routines'),
  saveWorkoutRoutine: (r: WorkoutRoutine) => idbPut('workout_routines', r),
  deleteWorkoutRoutine: (id: string) => idbDelete('workout_routines', id),
  async replaceWorkoutRoutines(list: WorkoutRoutine[]): Promise<void> {
    await idbClear('workout_routines');
    for (const r of list) await idbPut('workout_routines', r);
  },

  getWorkoutSessions: () => idbGetAll<WorkoutSessionRecord>('workout_sessions'),
  saveWorkoutSession: (s: WorkoutSessionRecord) => idbPut('workout_sessions', s),
  deleteWorkoutSession: (id: string) => idbDelete('workout_sessions', id),
  async replaceWorkoutSessions(list: WorkoutSessionRecord[]): Promise<void> {
    await idbClear('workout_sessions');
    for (const s of list) await idbPut('workout_sessions', s);
  },

  async getActiveWorkout(): Promise<ActiveWorkoutDraft | null> {
    const row = await idbGet<{ key: string; data: ActiveWorkoutDraft }>('workout_active', 'current');
    return row?.data ?? null;
  },
  saveActiveWorkout: (data: ActiveWorkoutDraft) =>
    idbPut('workout_active', { key: 'current', data }),
  clearActiveWorkout: () => idbDelete('workout_active', 'current'),

  async getWorkoutPrefs(): Promise<WorkoutPrefs | null> {
    const row = await idbGet<{ key: string; data: WorkoutPrefs }>('workout_prefs', 'current');
    return row?.data ?? null;
  },
  saveWorkoutPrefs: (data: WorkoutPrefs) => idbPut('workout_prefs', { key: 'current', data }),
  /** Catálogo e últimas escolhas do gerador de treinos. */
  async getGeneratorData<T>(key: 'generator-catalog' | 'generator-choices'): Promise<T | null> {
    return (await idbGet<{ key: string; data: T }>('workout_prefs', key))?.data ?? null;
  },
  saveGeneratorData: (key: 'generator-catalog' | 'generator-choices', data: unknown) =>
    idbPut('workout_prefs', { key, data }),

  async clearAllUserData(): Promise<void> {
    for (const s of STORES) await idbClear(s);
  }
};
