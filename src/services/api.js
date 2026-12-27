// ═══════════════════════════════════════════════════════════
// src/services/api.js
// Centralized API layer — all endpoints, all helpers
// ═══════════════════════════════════════════════════════════

// ── URL Resolution ───────────────────────────────────────
const ENV_API_BASE_URL = (import.meta.env.VITE_API_URL || '').trim();
const _host = typeof window !== 'undefined' ? window.location.hostname : '';
const IS_CODESPACES = /\.app\.github\.dev$/.test(_host);

function _resolveApiBase() {
  // Always use VITE_API_URL if explicitly set (works for localhost too)
  if (ENV_API_BASE_URL) {
    const base = ENV_API_BASE_URL.replace(/\/$/, '');
    return base.endsWith('/api') ? base : `${base}/api`;
  }
  if (IS_CODESPACES) {
    const backendHost = _host.replace(/-\d+\.app\.github\.dev$/, '-5000.app.github.dev');
    return `${window.location.protocol}//${backendHost}/api`;
  }
  // Fallback: relative /api for local Vite proxy or a same-origin deployment.
  // Cross-origin deployments must set VITE_API_URL explicitly.
  return '/api';
}

export const API_BASE_URL = _resolveApiBase();

/** Turn a stored media path (/uploads/x.webm) into a playable URL even when the API is on another origin. */
export const mediaUrl = (u) => {
  if (!u || /^https?:/i.test(u)) return u || '';
  const origin = /^https?:/i.test(API_BASE_URL) ? API_BASE_URL.replace(/\/api$/, '') : '';
  return `${origin}${u}`;
};
const API_TIMEOUT = 12000;

// ── Core Fetch Utility ───────────────────────────────────
async function parseJsonSafely(response) {
  const text = await response.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

let _refreshPromise = null;

export async function refreshAccessToken() {
  if (_refreshPromise) return _refreshPromise;
  const rt = localStorage.getItem('refresh_token');
  if (!rt) return null;
  _refreshPromise = (async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${rt}` },
      });
      if ([401, 403, 422].includes(res.status)) {
        localStorage.removeItem('jwt_token');
        localStorage.removeItem('refresh_token');
        if (typeof window !== 'undefined') {
          window.dispatchEvent(new CustomEvent('ielts:auth-expired'));
        }
        return null;
      }
      const data = await parseJsonSafely(res);
      const next = data?.access_token || data?.token;
      if (next) {
        localStorage.setItem('jwt_token', next);
        return next;
      }
      return null;
    } catch {
      return null;
    } finally {
      _refreshPromise = null;
    }
  })();
  return _refreshPromise;
}

const _NO_REFRESH_PATHS = ['/auth/login', '/auth/register', '/auth/refresh', '/auth/logout'];

export async function apiCall(endpoint, options = {}, _retried = false) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), API_TIMEOUT);
  try {
    const url = `${API_BASE_URL}${endpoint}`;
    const token = localStorage.getItem('jwt_token');
    const headers = {
      'Content-Type': 'application/json',
      ...options.headers,
      ...(token && { Authorization: `Bearer ${token}` }),
    };
    const response = await fetch(url, {
      ...options,
      headers,
      signal: controller.signal,
    });
    if (
      response.status === 401 &&
      !_retried &&
      !_NO_REFRESH_PATHS.some((p) => endpoint.startsWith(p))
    ) {
      const nextToken = await refreshAccessToken();
      if (nextToken) {
        clearTimeout(timeout);
        return apiCall(endpoint, options, true);
      }
    }
    const data = await parseJsonSafely(response);
    if (!response.ok) {
      const message =
        data && typeof data === 'object' && data.error
          ? data.error
          : `API error: ${response.status}`;
      throw new Error(message);
    }
    return data;
  } catch (error) {
    if (error?.name === 'AbortError') {
      throw new Error('Request timed out. Check backend availability.');
    }
    if (error instanceof TypeError) {
      throw new Error(
        'Cannot reach backend API. Check backend/server availability and API URL settings.'
      );
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

// ── Multipart helper for file uploads ───────────────────
async function multipartCall(url, formData, _retried = false) {
  const token = localStorage.getItem('jwt_token');
  const headers = token ? { Authorization: `Bearer ${token}` } : {};
  const response = await fetch(`${API_BASE_URL}${url}`, {
    method: 'POST',
    headers,
    body: formData,
  });
  if (response.status === 401 && !_retried) {
    const nextToken = await refreshAccessToken();
    if (nextToken) {
      return multipartCall(url, formData, true);
    }
  }
  const data = await parseJsonSafely(response);
  if (!response.ok) {
    const message =
      data && typeof data === 'object' && data.error
        ? data.error
        : `API error: ${response.status}`;
    throw new Error(message);
  }
  return data;
}

// ═══════════════════════════════════════════════════════════
// API MODULES
// ═══════════════════════════════════════════════════════════

// ── Auth ─────────────────────────────────────────────────
export const authAPI = {
  login: (email, password) =>
    apiCall('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  register: (name, email, password) =>
    apiCall('/auth/register', { method: 'POST', body: JSON.stringify({ name, email, password }) }),
  getProfile: () => apiCall('/auth/me'),
  logout: () => {
    const refreshToken = localStorage.getItem('refresh_token');
    return apiCall('/auth/logout', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: refreshToken || '' }),
    });
  },
};

// ── Tasks ─────────────────────────────────────────────────
export const tasksAPI = {
  getToday: () => apiCall('/tasks/today'),
  getDay: (day) => apiCall(`/tasks/day/${day}`),
  getPlanDay: (planId, day) => apiCall(`/tasks/plan/${planId}/day/${day}`),
  create: (data) => apiCall('/tasks/', { method: 'POST', body: JSON.stringify(data) }),
  update: (taskId, data) =>
    apiCall(`/tasks/${taskId}`, { method: 'PATCH', body: JSON.stringify(data) }),
  delete: (taskId) => apiCall(`/tasks/${taskId}`, { method: 'DELETE' }),
};

// ── Submissions ───────────────────────────────────────────
export const submissionsAPI = {
  /** Standalone submission (mock test / practice) – no task_id required. */
  submitStandalone: (label, content) =>
    apiCall('/submissions/', {
      method: 'POST',
      body: JSON.stringify({ content: `${label}\n\n${content}` }),
    }),
  submit: (taskId, content, audioBlob) => {
    const formData = new FormData();
    formData.append('task_id', taskId);
    formData.append('content', content || '');
    if (audioBlob) formData.append('audio', audioBlob, 'recording.webm');
    return multipartCall('/submissions', formData);
  },
  /** Mock-test / practice submission with optional audio, no task needed. */
  submitPractice: (label, content, audioBlob) => {
    const formData = new FormData();
    formData.append('content', `${label}\n\n${content || ''}`.trim());
    if (audioBlob) formData.append('audio', audioBlob, 'recording.webm');
    return multipartCall('/submissions', formData);
  },
  getStudentSubs: (studentId) => apiCall(`/submissions/student/${studentId}`),
  getPending: () => apiCall('/submissions/pending'),
  getAll: () => apiCall('/submissions'),
};

const appendSearchParams = (basePath, params = {}) => {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && String(value).trim() !== '') {
      search.set(key, String(value));
    }
  });
  const suffix = search.toString() ? `?${search.toString()}` : '';
  return `${basePath}${suffix}`;
};

// ── Feedback ──────────────────────────────────────────────
export const feedbackAPI = {
  create: (submissionId, text, audioFile, bandScore = null) => {
    const formData = new FormData();
    formData.append('feedback_text', text || '');
    if (bandScore !== null && bandScore !== '') formData.append('band_score', String(bandScore));
    if (audioFile) formData.append('audio', audioFile, 'feedback.webm');
    return multipartCall(`/feedback/${submissionId}`, formData);
  },
  getReviewAudits: (filters = {}) => apiCall(appendSearchParams('/quizzes/review-audits', filters)),
  exportReviewAuditsCsv: (filters = {}) => apiCall(appendSearchParams('/quizzes/review-audits.csv', filters)),
};

export const adminAPI = {
  createJobToken: (name, days = 7) => apiCall('/quizzes/admin/job-tokens', { method: 'POST', body: JSON.stringify({ name, days }) }),
  listJobTokens: () => apiCall('/quizzes/admin/job-tokens'),
  deleteJobToken: (id) => apiCall(`/quizzes/admin/job-tokens/${id}`, { method: 'DELETE' }),
};

export const notificationsAPI = {
  getMy: () => apiCall('/notifications/me'),
  markRead: (id) => apiCall(`/notifications/${id}/read`, { method: 'POST' }),
};

// ── Plans ─────────────────────────────────────────────────
export const plansAPI = {
  getAll: () => apiCall('/plans'),
  getAssignments: () => apiCall('/plans/assignments'),
  getMy: () => apiCall('/plans/my'),
  select: (planId) =>
    apiCall('/plans/select', { method: 'POST', body: JSON.stringify({ plan_id: planId }) }),
  assign: (studentId, planId, options = {}) =>
    apiCall('/plans/assign', {
      method: 'POST',
      body: JSON.stringify({
        student_id: Number(studentId),
        plan_id: Number(planId),
        due_date: options.due_date || null,
        reminder_days: options.reminder_days != null ? Number(options.reminder_days) : 3,
      }),
    }),
  assignBulk: (planId, studentIds, options = {}) =>
    apiCall('/plans/assign/bulk', {
      method: 'POST',
      body: JSON.stringify({
        plan_id: Number(planId),
        student_ids: studentIds.map(Number),
        due_date: options.due_date || null,
        reminder_days: options.reminder_days != null ? Number(options.reminder_days) : 3,
      }),
    }),
  generateTasks: (planId, data = {}) =>
    apiCall(`/plans/${planId}/generate-tasks`, { method: 'POST', body: JSON.stringify(data) }),
  runReminders: (data = {}) =>
    apiCall('/plans/reminders/run', { method: 'POST', body: JSON.stringify(data) }),
  create: (data) => apiCall('/plans', { method: 'POST', body: JSON.stringify(data) }),
};

// ── Users ─────────────────────────────────────────────────
export const usersAPI = {
  getStudents: () => apiCall('/students/'),
  update: (userId, data) =>
    apiCall(`/students/${userId}`, { method: 'PATCH', body: JSON.stringify(data) }),
};

// ── Students ──────────────────────────────────────────────
export const studentsAPI = {
  getAll: () => apiCall('/students/'),
  create: (data) => apiCall('/students/', { method: 'POST', body: JSON.stringify(data) }),
  update: (studentId, data) =>
    apiCall(`/students/${studentId}`, { method: 'PATCH', body: JSON.stringify(data) }),
  delete: (studentId) => apiCall(`/students/${studentId}`, { method: 'DELETE' }),
  resetPassword: (studentId, password) =>
    apiCall(`/students/${studentId}/reset-password`, {
      method: 'POST',
      body: JSON.stringify({ password }),
    }),
};

// ── Batches ───────────────────────────────────────────────
export const batchesAPI = {
  getAll: () => apiCall('/batches/'),
  get: (id) => apiCall(`/batches/${id}`),
  create: (data) => apiCall('/batches/', { method: 'POST', body: JSON.stringify(data) }),
  update: (id, data) => apiCall(`/batches/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  remove: (id) => apiCall(`/batches/${id}`, { method: 'DELETE' }),
  addMember: (id, studentId) =>
    apiCall(`/batches/${id}/members`, { method: 'POST', body: JSON.stringify({ student_id: studentId }) }),
  removeMember: (id, studentId) => apiCall(`/batches/${id}/members/${studentId}`, { method: 'DELETE' }),
  assignPlan: (id, planId) =>
    apiCall(`/batches/${id}/assign-plan`, { method: 'POST', body: JSON.stringify({ plan_id: planId }) }),
};

// ── Sessions ──────────────────────────────────────────────
export const sessionsAPI = {
  getAll: () => apiCall('/sessions/'),
  getRecordings: () => apiCall('/sessions/recordings'),
  create: (data) => apiCall('/sessions/', { method: 'POST', body: JSON.stringify(data) }),
  addRecording: (sessionId, data) =>
    apiCall(`/sessions/${sessionId}/recording`, { method: 'POST', body: JSON.stringify(data) }),
};

// ── Quizzes ───────────────────────────────────────────────
export const quizzesAPI = {
  getAll: (category) =>
    apiCall(category && category !== 'all' ? `/quizzes/?category=${category}` : '/quizzes/'),
  getRecommended: (params = {}) => {
    const search = new URLSearchParams();
    if (params.limit) search.set('limit', String(params.limit));
    if (params.studentId) search.set('student_id', String(params.studentId));
    const suffix = search.toString() ? `?${search.toString()}` : '';
    return apiCall(`/quizzes/recommended${suffix}`);
  },
  getOne: (id) => apiCall(`/quizzes/${id}`),
  attempt: (id, answers) =>
    apiCall(`/quizzes/${id}/attempt`, { method: 'POST', body: JSON.stringify({ answers }) }),
  create: (data) => apiCall('/quizzes/', { method: 'POST', body: JSON.stringify(data) }),
  generateRandom: (data) =>
    apiCall('/quizzes/generate-random', { method: 'POST', body: JSON.stringify(data) }),
  reviewDrills: (opts = {}) => {
    const q = new URLSearchParams();
    if (opts.count) q.set('count', String(opts.count));
    if (opts.userId) q.set('user_id', String(opts.userId));
    const suffix = q.toString() ? `?${q.toString()}` : '';
    return apiCall(`/quizzes/mistakes/review${suffix}`);
  },
  createBulkReview: (opts = {}) =>
    apiCall('/quizzes/mistakes/create-bulk', {
      method: 'POST',
      body: JSON.stringify({
        user_ids: opts.userIds || undefined,
        count: opts.count || 8,
        min_frequency: opts.minFrequency || undefined,
        category: opts.category || undefined,
      }),
    }),
  addQuestion: (quizId, data) =>
    apiCall(`/quizzes/${quizId}/questions`, { method: 'POST', body: JSON.stringify(data) }),
  update: (id, data) => apiCall(`/quizzes/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  delete: (id) => apiCall(`/quizzes/${id}`, { method: 'DELETE' }),
};

// ── Resources ─────────────────────────────────────────────
export const resourcesAPI = {
  getAll: (category) =>
    apiCall(category && category !== 'all' ? `/resources/?category=${category}` : '/resources/'),
  create: (data) => apiCall('/resources/', { method: 'POST', body: JSON.stringify(data) }),
  delete: (id) => apiCall(`/resources/${id}`, { method: 'DELETE' }),
  update: (id, data) => apiCall(`/resources/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
};

// ── AI ────────────────────────────────────────────────────
export const aiAPI = {
  analyzeWriting: (text) =>
    apiCall('/ai/writing/analyze', { method: 'POST', body: JSON.stringify({ text }) }),
  brainstormWriting: (topic, stance = 'balanced') =>
    apiCall('/ai/writing/brainstorm', { method: 'POST', body: JSON.stringify({ topic, stance }) }),
  rewriteBand9: (text) =>
    apiCall('/ai/writing/rewrite', { method: 'POST', body: JSON.stringify({ text }) }),
  analyzeSpeaking: (transcript, audio_url) =>
    apiCall('/ai/speaking/analyze', { method: 'POST', body: JSON.stringify({ transcript, audio_url }) }),
  speakingFollowups: (topic, level = 'intermediate') =>
    apiCall('/ai/speaking/followups', { method: 'POST', body: JSON.stringify({ topic, level }) }),
  analyzeDebate: (topic, argument) =>
    apiCall('/ai/debate/analyze', { method: 'POST', body: JSON.stringify({ topic, argument }) }),
  analyzeQuiz: (data) =>
    apiCall('/ai/quiz/analyze', { method: 'POST', body: JSON.stringify(data) }),
  getStudyPlan: () => apiCall('/ai/study-plan'),
  getNextDrill: (data = {}) => apiCall('/ai/drill/next', { method: 'POST', body: JSON.stringify(data) }),
  getRiskReport: (studentId) =>
    apiCall(studentId ? `/ai/progress/risk-report?student_id=${studentId}` : '/ai/progress/risk-report'),
};

// ── Leaderboard ───────────────────────────────────────────
export const leaderboardAPI = {
  get: (filter) =>
    apiCall(filter ? `/leaderboard/?filter=${filter}` : '/leaderboard/'),
};

// ── Announcements ─────────────────────────────────────────
export const announcementsAPI = {
  getAll: () => apiCall('/announcements/'),
  create: (data) => apiCall('/announcements/', { method: 'POST', body: JSON.stringify(data) }),
  remove: (id) => apiCall(`/announcements/${id}`, { method: 'DELETE' }),
};

// ── Vocabulary ────────────────────────────────────────────
export const vocabularyAPI = {
  getWords: () => apiCall('/vocabulary/'),
  addWord: (data) => apiCall('/vocabulary/', { method: 'POST', body: JSON.stringify(data) }),
  practice: (wordId, correct) =>
    apiCall(`/vocabulary/${wordId}/review`, { method: 'POST', body: JSON.stringify({ correct }) }),
  getAll: () => apiCall('/vocabulary/'),
  add: (data) => apiCall('/vocabulary/', { method: 'POST', body: JSON.stringify(data) }),
  update: (id, data) => apiCall(`/vocabulary/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  delete: (id) => apiCall(`/vocabulary/${id}`, { method: 'DELETE' }),
  getDue: () => apiCall('/vocabulary/review-due'),
};

// ── Mistakes ──────────────────────────────────────────────
export const mistakesAPI = {
  get: () => apiCall('/mistakes/'),
  log: (items) => apiCall('/mistakes/', { method: 'POST', body: JSON.stringify({ items }) }),
  clear: (id) => apiCall(`/mistakes/${id}`, { method: 'DELETE' }),
};

// ── Bookings ──────────────────────────────────────────────
export const bookingsAPI = {
  getSlots: () => apiCall('/bookings/slots'),
  book: (slotId) => apiCall(`/bookings/book/${slotId}`, { method: 'POST' }),
  cancel: (slotId) => apiCall(`/bookings/${slotId}`, { method: 'DELETE' }),
  createSlot: (data) => apiCall('/bookings/slots', { method: 'POST', body: JSON.stringify(data) }),
  generate: (data) => apiCall('/bookings/slots/generate', { method: 'POST', body: JSON.stringify(data) }),
};

// ── Attendance ────────────────────────────────────────────
export const attendanceAPI = {
  me: () => apiCall('/attendance/me'),
  forSession: (sessionId) => apiCall(`/attendance/session/${sessionId}`),
  mark: (sessionId, studentId, status) =>
    apiCall('/attendance/', { method: 'POST', body: JSON.stringify({ session_id: sessionId, student_id: studentId, status }) }),
  checkIn: (sessionId) =>
    apiCall('/attendance/', { method: 'POST', body: JSON.stringify({ session_id: sessionId }) }),
};

// ── Speaking topic bank ───────────────────────────────────
export const speakingTopicsAPI = {
  random: (part) => apiCall(`/speaking/random${part ? `?part=${part}` : ''}`),
  list: () => apiCall('/speaking/topics'),
  create: (data) => apiCall('/speaking/topics', { method: 'POST', body: JSON.stringify(data) }),
  remove: (id) => apiCall(`/speaking/topics/${id}`, { method: 'DELETE' }),
};

// ── Reports / analytics / band history ────────────────────
export const reportsAPI = {
  me: () => apiCall('/reports/me'),
  student: (id) => apiCall(`/reports/student/${id}`),
  analytics: () => apiCall('/reports/analytics'),
  bandHistory: () => apiCall('/submissions/band-history'),
};

// ── Practice (server-scored reading) ──────────────────────
export const practiceAPI = {
  getQuestions: (skill = 'reading', limit = 10) =>
    apiCall(`/practice/questions?skill=${encodeURIComponent(skill)}&limit=${Number(limit)}`),
  getAttempts: () => apiCall('/practice/attempts'),
  submitAttempt: (data) => apiCall('/practice/attempts', { method: 'POST', body: JSON.stringify(data) }),
};

// ── Submission review (teacher/admin) ─────────────────────
export const submissionReviewAPI = {
  /** POST feedback + optional band_score (0–9) for a submission. */
  review: (submissionId, feedbackText, bandScore = null) =>
    apiCall(`/submissions/review/${submissionId}`, {
      method: 'POST',
      body: JSON.stringify({ feedback_text: feedbackText, band_score: bandScore }),
    }),
};

// ── Legacy helpers (backward compat) ─────────────────────
export { apiCall as default };

// ── Student list helper ───────────────────────────────────
// Email-based demo filter removed: it silently excluded real students whose
// email happened to match the list. All accounts are now shown.
export const visibleStudents = (rows) => (Array.isArray(rows) ? rows : []);

// ── Mistake memory (localStorage) ────────────────────────
export const loadMistakeMemory = () => {
  try {
    const raw = localStorage.getItem('mistake_memory_v1');
    const parsed = raw ? JSON.parse(raw) : {};
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
};
export const pushMistakeMemory = (items) => {
  if (!Array.isArray(items) || items.length === 0) return;
  const current = loadMistakeMemory();
  const next = { ...current };
  items.forEach((item) => {
    const key = String(item || '').toLowerCase().trim();
    if (!key) return;
    next[key] = (next[key] || 0) + 1;
  });
  localStorage.setItem('mistake_memory_v1', JSON.stringify(next));
};
