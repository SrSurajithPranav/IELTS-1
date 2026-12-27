# Changelog

## 2026-12-27 — Production Readiness & Security Audit Repairs

### Security & Authentication
- Redacted exposed Supabase PostgreSQL connection string from `IELTS/.github/ENVIRONMENT_SETUP.md` and `artifacts/api-server/python/.github/ENVIRONMENT_SETUP.md` (replaced with placeholders).
- Fixed `/api/auth/me` session restoration mismatch in `IELTS/src/App.jsx` and consolidated authentication state onto `IELTS/src/contexts/AuthContext.jsx` wrapped at `IELTS/src/main.jsx`.
- Added single-flight automatic JWT refresh (`refreshAccessToken`) in `IELTS/src/services/api.js` on HTTP 401 responses and `ielts:auth-expired` event handling.
- Added `TokenBlocklist` model (`IELTS/models/token_blocklist.py`), `@jwt.token_in_blocklist_loader` in `IELTS/app.py`, and `POST /api/auth/logout` in `IELTS/routes/auth.py` to revoke access and refresh tokens on logout.
- Replaced `!=` with `hmac.compare_digest` in `/api/auth/setup/promote` (`IELTS/routes/auth.py`).
- Replaced `dangerouslySetInnerHTML` in `IELTS/src/components/reading/AWLHighlighter.jsx` and `IELTS/src/components/writing/CohesiveDeviceAnalyzer.jsx` with safe React element rendering.
- Enforced `teacher_id` isolation in `IELTS/routes/reports.py`, `IELTS/routes/feedback.py`, `IELTS/routes/attendance.py`, and `IELTS/routes/batches.py`.

### Database & Migrations
- Added Alembic migration framework (`IELTS/alembic.ini`, `IELTS/migrations/env.py`, `IELTS/migrations/versions/0001_baseline_and_token_blocklist.py`) supporting SQLite (`render_as_batch=True`) and PostgreSQL.
- Added performance indexes on `users(teacher_id)`, `users(role)`, `submissions(student_id)`, `submissions(status)`, `student_plans(student_id, is_active)`, and `notifications(user_id, is_read)`.
- Updated `IELTS/migrate_db.py` to execute `alembic upgrade head` alongside idempotent column checks, and added `alembic>=1.13.0` to `IELTS/requirements.txt`.

### IELTS Question Bank & Content Validation
- Created `IELTS/utils/content_validator.py` to validate Reading passages, Listening sections, and MCQ items while rejecting template/garbage markers, placeholders, incomplete records, and duplicates.
- Created `IELTS/data/curated_ielts_bank.json` covering all 13 IELTS Reading question types, Listening Sections 1–4 with scripts, Academic & General Training Writing prompts, and Speaking Parts 1–3.
- Updated `IELTS/routes/practice.py` to serve and score both Reading and Listening practice sets with explanations and transcripts.
- Updated `IELTS/routes/quizzes.py` to use `utils.content_validator`.
- Replaced the 5.5 MB static JSON import in `IELTS/src/data/questionBank.js` with clean curated question sets.

### IELTS Evaluation Engine & Frontend
- Upgraded `IELTS/utils/ai_helpers.py` and `IELTS/routes/ai.py` with a 4-criterion Writing rubric, configurable OpenAI-compatible LLM & Whisper STT integration, honest rule-based fallbacks when unconfigured, and resolved `/api/ai/writing/rewrite` HTTP 503.
- Preserved honest `pronunciation_available: false` and `pronunciation_score: null` when acoustic pronunciation scoring is unavailable.
- Enhanced `IELTS/src/pages/student/Practice.jsx` with Reading/Listening mode toggle, option buttons for MCQ/TFNG/YNNG/Matching, Web Speech audio playback, and post-submission transcripts.
