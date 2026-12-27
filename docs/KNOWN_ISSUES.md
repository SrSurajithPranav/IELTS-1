# Known Issues Inventory

Identified during Phase 0 source-code inspection:

## Critical Security & Auth
1. **Exposed Supabase PostgreSQL Credential:** `IELTS/.github/ENVIRONMENT_SETUP.md` (line 12) and `artifacts/api-server/python/.github/ENVIRONMENT_SETUP.md` (line 12) contain a committed Supabase pooler connection string with a 25-character password.
2. **Broken Session Restoration on Refresh:** `IELTS/src/App.jsx` (line 2937) checks `if (res && res.user)` on `authAPI.getProfile()` (`/api/auth/me`), whereas `IELTS/routes/auth.py` (line 202) returns `user.to_dict()` directly without a `user` wrapper. Refreshing the browser logs the user out.
3. **Unused `AuthContext.jsx` & Missing Refresh Token Flow:** `IELTS/src/App.jsx` defines its own `AuthCtx` instead of using `IELTS/src/contexts/AuthContext.jsx`, does not store `refresh_token` in `LoginPage`, and `IELTS/src/services/api.js` does not automatically refresh expired access tokens on HTTP 401.
4. **No Logout / Token Revocation:** `IELTS/routes/auth.py` has no `/logout` endpoint and no JWT blocklist; logged-out tokens remain valid until expiry.
5. **XSS via `dangerouslySetInnerHTML`:** `IELTS/src/components/reading/AWLHighlighter.jsx` (line 101) and `IELTS/src/components/writing/CohesiveDeviceAnalyzer.jsx` (line 120) inject backend-returned strings via `dangerouslySetInnerHTML`.
6. **Teacher Isolation Gaps (IDOR):**
   - `IELTS/routes/reports.py` (`student_report`, `analytics`) allows any `teacher` to view any student's report and school-wide analytics without `teacher_id` scoping.
   - Need to audit and fix `submissions.py`, `feedback.py`, `batches.py`, `attendance.py`, `mistakes.py`, `users.py`, `plans.py`, `ai.py`.
7. **Timing-Unsafe Setup Token Comparison:** `IELTS/routes/auth.py` (`setup_promote`) uses `token != expected` instead of `hmac.compare_digest`.

## IELTS Content & Evaluation
8. **Empty Question Bank Arrays in Frontend:** `IELTS/src/data/questionBank.js` reads `trainingBank.reading` from `IELTS/ielts_massive_training_bank.json` or `IELTS/src/ielts_massive_training_bank.json`, where `IELTS/ielts_massive_training_bank.json` wraps sections under `ielts_training_bank`.
9. **Template/Garbage Training Bank:** `IELTS/src/ielts_massive_training_bank.json` has 0/4008 clean reading items and 0/2004 clean listening items (all rejected by `_GARBAGE_RE` in `IELTS/routes/quizzes.py`).
10. **Writing Rewrite Returns 503:** `/api/ai/writing/rewrite` in `IELTS/routes/ai.py` unconditionally returns HTTP 503.
11. **Server-Side STT Placeholder:** `IELTS/utils/ai_helpers.py` `speech_to_text()` is a stub returning `mock: True` and empty transcript.
12. **Listening Practice Disabled:** `IELTS/routes/practice.py` returns `available: False` for `skill=listening`.

## Database & Architecture
13. **No Versioned Migrations:** Schema changes are done via ad-hoc `ALTER TABLE` statements in `app.py` / `utils/schema.py` rather than Alembic.
14. **Duplicate Codebases:** `backend/` and `artifacts/` contain divergent copies of `IELTS/`.
