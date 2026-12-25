import { api } from './client';
import type {
  FinishWorkoutResponse,
  WorkoutAnalytics,
  WorkoutExercise,
  WorkoutExerciseDetail,
  WorkoutPrefs,
  WorkoutRoutine,
  WorkoutSessionRecord,
  WorkoutTemplateSummary
} from '../types';

export interface ExerciseListResponse {
  items: WorkoutExercise[];
  total: number;
  page: number;
  pageSize: number;
}

export const workoutsApi = {
  listExercises(params: {
    q?: string;
    muscle?: string;
    equipment?: string;
    favoritesOnly?: boolean;
    page?: number;
    pageSize?: number;
  }): Promise<ExerciseListResponse> {
    const qs = new URLSearchParams();
    if (params.q) qs.set('q', params.q);
    if (params.muscle && params.muscle !== 'all') qs.set('muscle', params.muscle);
    if (params.equipment && params.equipment !== 'all') qs.set('equipment', params.equipment);
    if (params.favoritesOnly) qs.set('favoritesOnly', 'true');
    if (params.page) qs.set('page', String(params.page));
    if (params.pageSize) qs.set('pageSize', String(params.pageSize));
    const q = qs.toString();
    return api.request<ExerciseListResponse>(`/api/v1/workouts/exercises${q ? `?${q}` : ''}`);
  },

  getExerciseDetail(id: string): Promise<WorkoutExerciseDetail> {
    return api.request<WorkoutExerciseDetail>(`/api/v1/workouts/exercises/${id}`);
  },

  createCustomExercise(
    body: {
      id?: string;
      namePt: string;
      muscleGroup: string;
      equipment: string;
      trackingMode?: string;
      instructionsPt?: string[];
      pinnedNote?: string | null;
    },
    idempotencyKey?: string
  ): Promise<WorkoutExercise> {
    return api.request<WorkoutExercise>('/api/v1/workouts/exercises', {
      method: 'POST',
      body,
      idempotencyKey
    });
  },

  toggleFavorite(id: string): Promise<{ exerciseId: string; isFavorite: boolean }> {
    return api.request(`/api/v1/workouts/exercises/${id}/favorite`, { method: 'POST' });
  },

  updatePinnedNote(id: string, pinnedNote: string | null): Promise<{ exerciseId: string; pinnedNote: string | null }> {
    return api.request(`/api/v1/workouts/exercises/${id}/note`, {
      method: 'PUT',
      body: { pinnedNote }
    });
  },

  getPrefs(): Promise<WorkoutPrefs> {
    return api.request<WorkoutPrefs>('/api/v1/workouts/prefs');
  },

  updatePrefs(patch: Partial<WorkoutPrefs>): Promise<WorkoutPrefs> {
    return api.request<WorkoutPrefs>('/api/v1/workouts/prefs', {
      method: 'PATCH',
      body: patch
    });
  },

  listTemplates(): Promise<WorkoutTemplateSummary[]> {
    return api.request<WorkoutTemplateSummary[]>('/api/v1/workouts/templates');
  },

  listRoutines(): Promise<WorkoutRoutine[]> {
    return api.request<WorkoutRoutine[]>('/api/v1/workouts/routines');
  },

  createRoutine(
    body: {
      id?: string;
      name: string;
      description?: string | null;
      weekdays?: number[];
      position?: number;
      exercises: Array<{
        exerciseId: string;
        targetSets: number;
        targetRepsMin?: number | null;
        targetRepsMax?: number | null;
        restSeconds?: number;
        supersetGroup?: number | null;
        pinnedNote?: string | null;
      }>;
    },
    idempotencyKey?: string
  ): Promise<WorkoutRoutine> {
    return api.request<WorkoutRoutine>('/api/v1/workouts/routines', {
      method: 'POST',
      body,
      idempotencyKey
    });
  },

  updateRoutine(
    id: string,
    body: {
      name: string;
      description?: string | null;
      weekdays?: number[];
      position?: number;
      exercises: Array<{
        exerciseId: string;
        targetSets: number;
        targetRepsMin?: number | null;
        targetRepsMax?: number | null;
        restSeconds?: number;
        supersetGroup?: number | null;
        pinnedNote?: string | null;
      }>;
    }
  ): Promise<WorkoutRoutine> {
    return api.request<WorkoutRoutine>(`/api/v1/workouts/routines/${id}`, {
      method: 'PATCH',
      body
    });
  },

  deleteRoutine(id: string): Promise<void> {
    return api.request<void>(`/api/v1/workouts/routines/${id}`, { method: 'DELETE' });
  },

  cloneTemplate(slug: string): Promise<WorkoutRoutine[]> {
    return api.request<WorkoutRoutine[]>(`/api/v1/workouts/routines/templates/${slug}`, {
      method: 'POST'
    });
  },

  listSessions(limit = 30): Promise<WorkoutSessionRecord[]> {
    return api.request<WorkoutSessionRecord[]>(`/api/v1/workouts/sessions?limit=${limit}`);
  },

  listSessionsBetween(from: string, to: string): Promise<WorkoutSessionRecord[]> {
    return api.request<WorkoutSessionRecord[]>(
      `/api/v1/workouts/sessions?from=${from}&to=${to}&limit=100`
    );
  },

  deleteSession(id: string): Promise<void> {
    return api.request<void>(`/api/v1/workouts/sessions/${id}`, { method: 'DELETE' });
  },

  finishSession(
    body: {
      id?: string;
      routineId?: string | null;
      title: string;
      logDate: string;
      startedAt: string;
      finishedAt?: string;
      durationSec: number;
      notes?: string | null;
      syncToDiary?: boolean;
      exercises: Array<{
        exerciseId: string;
        supersetGroup?: number | null;
        restSeconds?: number;
        notes?: string | null;
        sets: Array<{
          setNumber: number;
          setType: string;
          weightKg: number | null;
          reps: number | null;
          durationSec: number | null;
          distanceM: number | null;
          rpe: number | null;
          completed: boolean;
        }>;
      }>;
    },
    idempotencyKey?: string
  ): Promise<FinishWorkoutResponse> {
    return api.request<FinishWorkoutResponse>('/api/v1/workouts/sessions/finish', {
      method: 'POST',
      body,
      idempotencyKey
    });
  },

  getAnalytics(range: '7d' | '30d' | '90d' = '30d', exerciseId?: string | null): Promise<WorkoutAnalytics> {
    const qs = new URLSearchParams({ range });
    if (exerciseId) qs.set('exerciseId', exerciseId);
    return api.request<WorkoutAnalytics>(`/api/v1/workouts/analytics?${qs.toString()}`);
  }
};
