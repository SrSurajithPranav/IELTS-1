# Implementation Roadmap

## Phase 0 — Repository Inventory and Baseline (Completed)
- Identified `IELTS/` as the authoritative full-stack application.
- Created `docs/MASTER_AUDIT.md`, `docs/IMPLEMENTATION_ROADMAP.md`, and `docs/KNOWN_ISSUES.md`.
- Recorded baseline test results.

## Phase 1 — Critical Security & Authentication
1. **Exposed Secrets:** Remove the live Supabase PostgreSQL connection string from `IELTS/.github/ENVIRONMENT_SETUP.md` and `artifacts/api-server/python/.github/ENVIRONMENT_SETUP.md`, replace with placeholders, and document credential rotation.
2. **Authentication Restoration & Token Lifecycle:**
   - Fix `/api/auth/me` contract mismatch (`App.jsx` expected `res.user` while `/api/auth/me` returned `user.to_dict()`).
   - Consolidate `App.jsx` onto `AuthContext.jsx` (or unify auth state cleanly) and store/use `refresh_token`.
   - Implement `/api/auth/logout` with server-side JWT blocklist/revocation (`TokenBlocklist` model + `@jwt.token_in_blocklist_loader`).
   - Add automatic 401 token refresh with single-flight concurrency lock in `IELTS/src/services/api.js`.
   - Harden `/api/auth/setup/promote` with `hmac.compare_digest` and rate limiting.
3. **XSS Remediation:**
   - Replace `dangerouslySetInnerHTML` in `AWLHighlighter.jsx` and `CohesiveDeviceAnalyzer.jsx` with safe React element rendering (no raw HTML injection).
4. **Teacher Isolation & Server-Side Authorization:**
   - Audit and enforce `teacher_id` scoping in `reports.py`, `submissions.py`, `feedback.py`, `batches.py`, `attendance.py`, `mistakes.py`, `users.py`, `plans.py`, and `ai.py`.

## Phase 2 — Database & Backend Integrity
1. Introduce Alembic migrations (`IELTS/migrations/` + `alembic.ini`) compatible with SQLite and PostgreSQL, preserving existing schemas and adding indexes for frequently queried columns.
2. Standardize error handling and API contracts across routes.
3. Add backend unit & integration tests for auth, RBAC, teacher isolation, and core workflows.

## Phase 3 — IELTS Question Bank & Content Validation
1. Inspect and repair `questionBank.js` (currently reads `trainingBank.reading` instead of `trainingBank.ielts_training_bank.reading` or curated bank).
2. Build a real, high-quality, diverse IELTS question bank covering all Reading question types (MCQ, TFNG, YNNG, Matching Headings/Information/Features/Sentence Endings, Sentence/Summary/Note/Table/Flow-chart completion, Short Answer), Listening sections with real Web Speech / audio synthesis or structured scripts, Academic & General Training Writing tasks, and Speaking Parts 1–3.
3. Upgrade the content validation pipeline (`_GARBAGE_RE` + structural validator) to reject template/placeholder items while passing valid IELTS items, with unit tests.

## Phase 4 — IELTS Evaluation Engine
1. Upgrade Writing evaluation (`routes/ai.py`, `utils/ai_helpers.py`): structured 4-criterion rubric (Task Achievement/Response, Coherence & Cohesion, Lexical Resource, Grammatical Range & Accuracy), specific examples, grammar corrections, vocabulary suggestions, and configurable LLM provider support with honest fallback when no external AI key is configured.
2. Resolve `/api/ai/writing/rewrite` 503 issue by implementing configurable AI provider integration with graceful deterministic fallback/guidance when unconfigured.
3. Upgrade Speaking evaluation: configurable STT provider integration (e.g. OpenAI Whisper / Deepgram / client Web Speech transcript), honest pronunciation capability flags, and 4-criterion rubric.

## Phase 5 — Frontend & User Workflows
1. Fix `App.jsx` auth integration, loading/error/empty states, and disconnected components.
2. Enhance Practice & MockTest pages for all Reading question types, Listening sections, Writing (Academic/GT, autosave, timer, word count), and Speaking (Part 1/2/3, recording, transcript, history).
3. Verify Student, Teacher, and Admin workflows end-to-end.

## Phase 6 — Testing & Performance
1. Expand `pytest` suite (auth, RBAC, teacher isolation, migrations, content validation, evaluation, API flows).
2. Add frontend tests (`node --test` / Vitest) and E2E verification.
3. Optimize Vite bundle splitting and database queries (avoid N+1 in `reports.py` / `students.py`).

## Phase 7 — Production Readiness
1. Verify `npm run build` in `IELTS/`.
2. Verify `render.yaml`, `vercel.json`, `.env.example`, health checks, and CORS.
3. Update `docs/CHANGELOG.md`, `docs/TEST_RESULTS.md`, and `docs/DEPLOYMENT_GUIDE.md`.
