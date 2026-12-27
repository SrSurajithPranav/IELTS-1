# Master Engineering Audit — IELTS Training Platform

**Audit Date:** 2026-12-27  
**Authoritative Application Directory:** `IELTS/`  
**Deployment Blueprint:** `render.yaml` (`rootDir: IELTS` for both `ielts-backend` and `ielts-frontend`), `IELTS/vercel.json`

---

## 1. Repository & Architecture Inventory

The repository currently contains multiple overlapping copies of the application:

| Directory | Contents | Status |
|---|---|---|
| `IELTS/` | Complete React 18 + Vite 5 frontend (`IELTS/src/`) and Flask + SQLAlchemy + SocketIO backend (`IELTS/app.py`, `routes/`, `models/`, `utils/`) | **Authoritative** (`render.yaml` points here) |
| `backend/` | Older/divergent copy of the Flask backend (63 files; 23 files differ from `IELTS/`) | Legacy duplicate |
| `artifacts/api-server/python/` | Snapshot copy of `IELTS/` inside a Replit monorepo template | Snapshot / duplicate |
| `artifacts/ielts-platform/` | Snapshot copy of the React frontend inside a Replit monorepo template | Snapshot / duplicate |
| `artifacts/api-server/src/` & `lib/` | Minimal Express 5 / Drizzle / TypeScript Replit workspace boilerplate | Unused boilerplate |

### Authoritative Stack (`IELTS/`)
- **Frontend:** React 18.2, Vite 5, Recharts, Framer Motion, Socket.IO Client (`IELTS/src/main.jsx` → `IELTS/src/App.jsx`, `IELTS/src/services/api.js`)
- **Backend:** Flask 2.3.3, Flask-SQLAlchemy 3.0.5, SQLAlchemy 2.0.36+, Flask-JWT-Extended 4.5.2, Flask-CORS 4.0.0, Flask-Limiter 3.5.0, Flask-SocketIO 5.6.1, Flasgger 0.9.7.1 (`IELTS/app.py`, `IELTS/wsgi.py`)
- **Database:** SQLite (`sqlite:///ielts.db`) in development, PostgreSQL (Supabase/Render) in production via `DATABASE_URL`
- **Storage / Email:** Cloudinary (`IELTS/utils/storage.py`) with local `/uploads/` fallback; SMTP (`IELTS/utils/emailer.py`)

---

## 2. Database Models (`IELTS/models/`)

22 model files exist in `IELTS/models/`:
- `user.py` (`User` — `id`, `name`, `email`, `password`, `role` [`student`/`teacher`/`admin`], `teacher_id`, `score`, `streak`, band scores, `weak_areas`, `zoom_link`, `last_active_date`)
- `plan.py` (`Plan`), `student_plan.py` (`StudentPlan`), `task.py` (`Task`), `submission.py` (`Submission`)
- `batch.py` (`Batch`, `BatchMember`), `attendance.py` (`Attendance`), `booking_slot.py` (`BookingSlot`)
- `session.py` (`LiveSession`, `SessionRecording`), `quiz.py` (`Quiz`, `QuizQuestion`, `QuizAttempt`)
- `resource.py` (`Resource`), `announcement.py` (`Announcement`), `notification.py` (`Notification`)
- `mistake.py` (`Mistake`), `vocabulary.py` (`VocabularyWord`), `speaking_topic.py` (`SpeakingTopic`)
- `practice_attempt.py` (`PracticeAttempt`), `login_request.py` (`LoginRequest`)
- `job_token.py` (`JobToken`), `review_audit.py` (`ReviewAudit`)

**Schema Management:** Currently relies on `db.create_all()` plus ad-hoc `ALTER TABLE` statements in `IELTS/app.py` and `IELTS/utils/schema.py` / `IELTS/migrate_db.py`. No versioned Alembic migration history exists.

---

## 3. Backend Routes (`IELTS/routes/`)

23 route blueprints registered in `IELTS/app.py`:
- `auth.py` (`/api/auth`): `/register`, `/login`, `/refresh`, `/approve/<token>`, `/me`, `/setup/promote`
- `students.py` (`/api/students`): CRUD + password reset (enforces `teacher_id` isolation)
- `users.py` (`/api/users`), `plans.py` (`/api/plans`), `tasks.py` (`/api/tasks`)
- `submissions.py` (`/api/submissions`), `feedback.py` (`/api/feedback`)
- `batches.py` (`/api/batches`), `attendance.py` (`/api/attendance`), `bookings.py` (`/api/bookings`)
- `sessions.py` (`/api/sessions`), `quizzes.py` (`/api/quizzes`, `/api/resources`)
- `announcements.py` (`/api/announcements`), `notifications.py` (`/api/notifications`)
- `reports.py` (`/api/reports`), `leaderboard.py` (`/api/leaderboard`)
- `vocabulary.py` (`/api/vocabulary`), `mistakes.py` (`/api/mistakes`)
- `speaking.py` (`/api/speaking`), `reading.py` (`/api/reading`), `listening.py` (`/api/listening`)
- `practice.py` (`/api/practice`), `ai.py` (`/api/ai`)

---

## 4. Frontend Entry Point & Pages (`IELTS/src/`)

- **Entry:** `IELTS/src/main.jsx` renders `IELTS/src/App.jsx` directly.
- **Auth State:** `App.jsx` defines a local `AuthCtx` and `useAuth` instead of using `IELTS/src/contexts/AuthContext.jsx`.
- **Pages:**
  - Public: `Landing.jsx`, `LoginPage` (inline in `App.jsx`), `Register.jsx`
  - Student: `Dashboard`, `VocabularyPage`, `Plans`, `Tasks`, `Speaking`, `Writing`, `Debate`, `Progress`, `AICoach`, `MockTest`, `Practice`, `Games`, `Leaderboard`, `LiveSessionsPage`, `QuizzesPage`, `ResourcesPage`, `CalendarPage`, `StudentBookingsPage`, `SpeakingTopicBankPage`, `MistakeLogPage`, `ReportPage`, `ProfilePage`
  - Admin/Teacher: `AdminHome`, `Students`, `Plans`, `Tasks`, `Review`, `AdminSessionsMgr`, `AdminResourcesMgr`, `AdminQuizBuilder`, `AdminBatchesPage`, `AdminBookingsPage`, `AdminAttendancePage`, `AdminTopicBankPage`, `AdminAnnouncementsPage`, `AdminAnalyticsPage`, `ReviewAudits`, `JobTokens`

---

## 5. Baseline Test Results (Pre-Fix)

- `cd IELTS; node --test tests/questionBank.test.mjs`: 1/1 passed (`normalizeTrainingBankData`).
- `cd IELTS; python -m pytest tests/`: 1/1 passed (`test_schema.py`, mocked `db`).
- No backend API integration tests, auth tests, RBAC/isolation tests, or frontend component/E2E tests are currently executed in `IELTS/tests/`.
