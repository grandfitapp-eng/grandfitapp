import type {
  ActiveSession,
  AlbumPhoto,
  AnalyticsSummary,
  AuthUser,
  ChallengeSentResult,
  CommunityComment,
  CommunityPost,
  DiaryDay,
  DiaryEntry,
  ExerciseCatalogItem,
  ExerciseItem,
  FoodItem,
  JournalSummary,
  MilestoneItem,
  PersonSummary,
  ProfileData,
  Recipe,
  ReminderItem,
  SyncMutationItem,
  WeightPoint
} from '../types';

export class ApiError extends Error {
  status: number;
  code: string;
  details?: unknown;

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export interface AuthPayload {
  accessToken: string;
  expiresIn: number;
  user: AuthUser;
  verificationEmailSent?: boolean;
}

export interface PaginatedFoods {
  data: FoodItem[];
  pagination: { page: number; pageSize: number; totalItems: number; totalPages: number };
}

export interface SyncBatchResponse {
  processed: number;
  results: Array<{
    idempotencyKey: string;
    status: 'ok' | 'replayed' | 'conflict' | 'error';
    result?: unknown;
    error?: string;
    /** `false`: o servidor nunca vai aceitar esta operação. */
    retryable?: boolean;
  }>;
}

const RENEWING_KEY = 'grandfit_renewing_at';
const RENEWAL_MAX_MS = 3000;

/**
 * Cada renovação troca o cookie da sessão, e usar o antigo de novo encerra a conta neste aparelho.
 * Se o app for fechado ou recarregado no meio, `keepalive` deixa a troca terminar, e a próxima
 * abertura (ou outra aba) espera por ela.
 */
async function renewSession(): Promise<Response> {
  const startedAt = Number(localStorage.getItem(RENEWING_KEY) ?? 0);
  while (localStorage.getItem(RENEWING_KEY)) {
    const elapsed = Date.now() - startedAt;
    if (elapsed < 0 || elapsed >= RENEWAL_MAX_MS) break;
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  localStorage.setItem(RENEWING_KEY, String(Date.now()));
  const res = await fetch('/api/v1/auth/refresh', { method: 'POST', credentials: 'include', keepalive: true });
  // Só sai quando a resposta chega: ao recarregar a página, o fetch falha aqui mas segue no servidor.
  localStorage.removeItem(RENEWING_KEY);
  return res;
}

class ApiClient {
  private accessToken: string | null = null;
  private refreshPromise: Promise<string | null> | null = null;

  setAccessToken(token: string | null) {
    this.accessToken = token;
  }

  hasToken(): boolean {
    return this.accessToken !== null;
  }

  /** `null` quando não há sessão. Falha se o servidor não conseguiu responder agora. */
  async restoreSession(): Promise<AuthPayload | null> {
    const res = await renewSession();
    if (!res.ok) {
      this.accessToken = null;
      if (res.status === 429 || res.status >= 500) {
        throw new ApiError(res.status, 'SESSION_UNAVAILABLE', 'Não foi possível abrir sua conta agora.');
      }
      return null;
    }
    const data = (await res.json()) as AuthPayload;
    this.accessToken = data.accessToken;
    return data;
  }

  private async ensureRefreshed(): Promise<string | null> {
    if (!this.refreshPromise) {
      this.refreshPromise = this.restoreSession()
        .then((r) => r?.accessToken ?? null)
        .catch(() => null)
        .finally(() => {
          this.refreshPromise = null;
        });
    }
    return this.refreshPromise;
  }

  async request<T>(
    path: string,
    opts: {
      method?: string;
      body?: unknown;
      idempotencyKey?: string;
      retryAuth?: boolean;
      rawText?: boolean;
    } = {}
  ): Promise<T> {
    const headers: Record<string, string> = { Accept: 'application/json' };
    if (opts.body !== undefined) headers['Content-Type'] = 'application/json';
    if (this.accessToken) headers.Authorization = `Bearer ${this.accessToken}`;
    if (opts.idempotencyKey) headers['Idempotency-Key'] = opts.idempotencyKey;

    const res = await fetch(path, {
      method: opts.method ?? 'GET',
      credentials: 'include',
      headers,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined
    });

    if (res.status === 401 && opts.retryAuth !== false && !path.includes('/auth/')) {
      const fresh = await this.ensureRefreshed();
      if (fresh) {
        return this.request<T>(path, { ...opts, retryAuth: false });
      }
    }

    if (res.status === 204) return undefined as T;

    if (!res.ok) {
      let code = 'HTTP_ERROR';
      let message = 'Não foi possível concluir a solicitação.';
      let details: unknown;
      try {
        const errJson = (await res.json()) as {
          error?: { code?: string; message?: string; details?: unknown };
        };
        if (errJson.error) {
          code = errJson.error.code ?? code;
          message = errJson.error.message ?? message;
          details = errJson.error.details;
        }
      } catch {
        // non-JSON response
      }
      throw new ApiError(res.status, code, message, details);
    }

    if (opts.rawText) return (await res.text()) as T;
    return (await res.json()) as T;
  }

  // Auth
  async register(email: string, password: string, displayName: string): Promise<AuthPayload> {
    const data = await this.request<AuthPayload>('/api/v1/auth/register', {
      method: 'POST',
      body: { email, password, displayName }
    });
    this.accessToken = data.accessToken;
    return data;
  }

  async login(email: string, password: string): Promise<AuthPayload> {
    const data = await this.request<AuthPayload>('/api/v1/auth/login', {
      method: 'POST',
      body: { email, password }
    });
    this.accessToken = data.accessToken;
    return data;
  }

  async logout(): Promise<void> {
    try {
      await this.request<void>('/api/v1/auth/logout', { method: 'POST' });
    } finally {
      this.accessToken = null;
    }
  }

  getMe = () => this.request<AuthUser>('/api/v1/auth/me');

  verifyEmail = (code: string, email?: string) =>
    this.request<{ verified: boolean; user: AuthUser }>('/api/v1/auth/verify-email', {
      method: 'POST',
      body: { code, email }
    });

  resendVerification = (email?: string) =>
    this.request<ChallengeSentResult>('/api/v1/auth/resend-verification', {
      method: 'POST',
      body: { email }
    });

  requestLoginOtp = (email: string) =>
    this.request<ChallengeSentResult>('/api/v1/auth/otp/request', {
      method: 'POST',
      body: { email }
    });

  async verifyLoginOtp(email: string, code: string): Promise<AuthPayload> {
    const data = await this.request<AuthPayload>('/api/v1/auth/otp/verify', {
      method: 'POST',
      body: { email, code }
    });
    this.accessToken = data.accessToken;
    return data;
  }

  forgotPassword = (email: string) =>
    this.request<ChallengeSentResult>('/api/v1/auth/password/forgot', {
      method: 'POST',
      body: { email }
    });

  async resetPassword(email: string, code: string, newPassword: string): Promise<AuthPayload> {
    const data = await this.request<AuthPayload>('/api/v1/auth/password/reset', {
      method: 'POST',
      body: { email, code, newPassword }
    });
    this.accessToken = data.accessToken;
    return data;
  }

  changePassword = (currentPassword: string, newPassword: string) =>
    this.request<{ updated: boolean; message: string }>('/api/v1/auth/password/change', {
      method: 'POST',
      body: { currentPassword, newPassword }
    });

  requestEmailChange = (newEmail: string, currentPassword: string) =>
    this.request<ChallengeSentResult>('/api/v1/auth/email/change/request', {
      method: 'POST',
      body: { newEmail, currentPassword }
    });

  async confirmEmailChange(code: string): Promise<AuthPayload> {
    const data = await this.request<AuthPayload>('/api/v1/auth/email/change/confirm', {
      method: 'POST',
      body: { code }
    });
    this.accessToken = data.accessToken;
    return data;
  }

  listSessions = () => this.request<{ sessions: ActiveSession[] }>('/api/v1/auth/sessions');

  revokeSession = (familyId: string) =>
    this.request<void>(`/api/v1/auth/sessions/${encodeURIComponent(familyId)}`, {
      method: 'DELETE'
    });

  revokeOtherSessions = () =>
    this.request<{ revokedCount: number }>('/api/v1/auth/sessions/revoke-others', {
      method: 'POST'
    });

  // Profile & LGPD
  getProfile = () => this.request<ProfileData>('/api/v1/profile');
  updateProfile = (patch: Partial<ProfileData> & { recalculate?: boolean }) =>
    this.request<ProfileData>('/api/v1/profile', { method: 'PATCH', body: patch });
  exportAccountJson = () => this.request<Record<string, unknown>>('/api/v1/account/export?format=json');
  exportAccountCsv = () =>
    this.request<string>('/api/v1/account/export?format=csv', { rawText: true });
  deleteAccount = () => this.request<void>('/api/v1/account', { method: 'DELETE' });

  // Foods
  searchFoods = (q: string, filter = 'all', page = 1) =>
    this.request<PaginatedFoods>(
      `/api/v1/foods/search?q=${encodeURIComponent(q)}&filter=${encodeURIComponent(filter)}&page=${page}&pageSize=30`
    );
  getFoodByBarcode = (ean: string) =>
    this.request<FoodItem>(`/api/v1/foods/barcode/${encodeURIComponent(ean)}`);
  createFood = (payload: Record<string, unknown>) =>
    this.request<FoodItem>('/api/v1/foods', { method: 'POST', body: payload });
  toggleFavorite = (foodId: string) =>
    this.request<{ foodId: string; isFavorite: boolean }>(`/api/v1/foods/${foodId}/favorite`, {
      method: 'POST'
    });
  listFavorites = () => this.request<FoodItem[]>('/api/v1/foods/favorites');
  listFrequent = () => this.request<FoodItem[]>('/api/v1/foods/frequent');
  listRecent = (mealSlotId?: string) =>
    this.request<FoodItem[]>(
      mealSlotId
        ? `/api/v1/foods/recent?mealSlotId=${encodeURIComponent(mealSlotId)}`
        : '/api/v1/foods/recent'
    );
  reportFood = (foodId: string, reason: string) =>
    this.request<void>(`/api/v1/foods/${foodId}/report`, { method: 'POST', body: { reason } });

  // Diary
  getDiary = (date: string) =>
    this.request<DiaryDay>(`/api/v1/diary?date=${encodeURIComponent(date)}`);
  getMonthDays = (year: number, month: number) =>
    this.request<{ year: number; month: number; loggedDates: string[] }>(
      `/api/v1/diary/month-days?year=${year}&month=${month}`
    );
  createDiaryEntry = (payload: Record<string, unknown>, idempotencyKey: string) =>
    this.request<DiaryEntry>('/api/v1/diary/entries', {
      method: 'POST',
      body: payload,
      idempotencyKey
    });
  updateDiaryEntry = (id: string, payload: Record<string, unknown>) =>
    this.request<DiaryEntry>(`/api/v1/diary/entries/${id}`, { method: 'PATCH', body: payload });
  deleteDiaryEntry = (id: string) =>
    this.request<void>(`/api/v1/diary/entries/${id}`, { method: 'DELETE' });
  restoreDiaryEntry = (id: string) =>
    this.request<void>(`/api/v1/diary/entries/${id}/restore`, { method: 'POST' });
  copyMeal = (payload: {
    fromDate: string;
    fromMealSlotId: string;
    toDate: string;
    toMealSlotId: string;
  }) => this.request<{ copiedCount: number }>('/api/v1/diary/copy-meal', { method: 'POST', body: payload });
  createMealSlot = (name: string) =>
    this.request<{ id: string; slug: string; name: string; sortOrder: number }>(
      '/api/v1/diary/meal-slots',
      { method: 'POST', body: { name } }
    );

  // Water, Exercises, Weights, Analytics
  addWater = (payload: { id?: string; logDate: string; amountMl: number }, idempotencyKey: string) =>
    this.request<{ id: string; logDate: string; totalMl: number }>('/api/v1/water', {
      method: 'POST',
      body: payload,
      idempotencyKey
    });
  getExerciseCatalog = () => this.request<ExerciseCatalogItem[]>('/api/v1/exercises/catalog');
  logExercise = (payload: Record<string, unknown>, idempotencyKey: string) =>
    this.request<ExerciseItem>('/api/v1/exercises', {
      method: 'POST',
      body: payload,
      idempotencyKey
    });
  deleteExercise = (id: string) =>
    this.request<void>(`/api/v1/exercises/${id}`, { method: 'DELETE' });

  getWeights = (days = 90) => this.request<{ points: WeightPoint[] }>(`/api/v1/weights?days=${days}`);
  upsertWeight = (date: string, payload: Record<string, unknown>) =>
    this.request<WeightPoint>(`/api/v1/weights/${encodeURIComponent(date)}`, {
      method: 'PUT',
      body: payload
    });
  getAnalyticsSummary = (range: '7d' | '30d' | '90d') =>
    this.request<AnalyticsSummary>(`/api/v1/analytics/summary?range=${range}`);

  // Recipes & Combos
  listRecipes = () => this.request<Recipe[]>('/api/v1/recipes');
  createRecipe = (payload: Record<string, unknown>) =>
    this.request<Recipe>('/api/v1/recipes', { method: 'POST', body: payload });
  deleteRecipe = (id: string) => this.request<void>(`/api/v1/recipes/${id}`, { method: 'DELETE' });
  logRecipe = (id: string, payload: { logDate: string; mealSlotId: string; servings: number }) =>
    this.request<DiaryEntry[]>(`/api/v1/recipes/${id}/log`, { method: 'POST', body: payload });

  // Reminders & Milestones (v2 Bloco D)
  listReminders = () => this.request<ReminderItem[]>('/api/v1/reminders');
  createReminder = (payload: Omit<ReminderItem, 'id'>) =>
    this.request<ReminderItem>('/api/v1/reminders', { method: 'POST', body: payload });
  updateReminder = (id: string, payload: Partial<Omit<ReminderItem, 'id'>>) =>
    this.request<ReminderItem>(`/api/v1/reminders/${id}`, { method: 'PATCH', body: payload });
  deleteReminder = (id: string) =>
    this.request<void>(`/api/v1/reminders/${id}`, { method: 'DELETE' });
  getMilestones = () => this.request<MilestoneItem[]>('/api/v1/milestones');

  // Community, Journal & Meal Photo Album (v2 Bloco E)
  getCommunityFeed = (scope: 'all' | 'following' | 'mine' = 'all') =>
    this.request<CommunityPost[]>(`/api/v1/community/feed?scope=${scope}`);
  getMyJournal = () => this.request<JournalSummary>('/api/v1/community/journal');
  getMealAlbum = () => this.request<AlbumPhoto[]>('/api/v1/community/album');
  createCommunityPost = (payload: {
    kind: 'meal' | 'weight' | 'note';
    caption: string;
    mealLabel?: string | null;
    kcal?: number | null;
    proteinG?: number | null;
    photoData?: string | null;
    visibility: 'private' | 'followers' | 'public';
  }) => this.request<CommunityPost>('/api/v1/community/posts', { method: 'POST', body: payload });
  deleteCommunityPost = (id: string) =>
    this.request<void>(`/api/v1/community/posts/${id}`, { method: 'DELETE' });
  togglePostLike = (id: string) =>
    this.request<{ postId: string; liked: boolean; likesCount: number }>(
      `/api/v1/community/posts/${id}/like`,
      { method: 'POST' }
    );
  listPostComments = (id: string) =>
    this.request<CommunityComment[]>(`/api/v1/community/posts/${id}/comments`);
  addPostComment = (id: string, body: string) =>
    this.request<CommunityComment>(`/api/v1/community/posts/${id}/comments`, {
      method: 'POST',
      body: { body }
    });
  reportCommunityPost = (id: string, reason: string) =>
    this.request<void>(`/api/v1/community/posts/${id}/report`, {
      method: 'POST',
      body: { reason }
    });
  searchPeople = (q: string) =>
    this.request<PersonSummary[]>(`/api/v1/community/people?q=${encodeURIComponent(q)}`);
  toggleFollowUser = (userId: string) =>
    this.request<{ userId: string; following: boolean }>(
      `/api/v1/community/users/${userId}/follow`,
      { method: 'POST' }
    );
  blockCommunityUser = (userId: string) =>
    this.request<void>(`/api/v1/community/users/${userId}/block`, { method: 'POST' });

  // Offline Sync Batch
  syncBatch = (mutations: SyncMutationItem[]) =>
    this.request<SyncBatchResponse>('/api/v1/sync/batch', {
      method: 'POST',
      body: {
        mutations: mutations.map((m) => ({
          idempotencyKey: m.idempotencyKey,
          op: m.op,
          payload: m.payload
        }))
      }
    });
}

export const api = new ApiClient();
