# Codex Change Log

Project: `IELTS/` under `C:\Users\srsur\Downloads\IELTS-1-main`

## Existing continuation changes verified in this session

| File | Problem | Change | Reason | Test performed | Result |
|---|---|---|---|---|---|
| `routes/bookings.py` | Non-student roles could book student slots. | Restricted slot booking to students. | Enforce the intended booking role. | Full backend pytest suite; deep authorization matrix. | Passed; 19 tests passed. |
| `routes/sessions.py` | Session creation accepted loosely validated types/IDs and teachers could target another teacher's student or batch. | Added type/ID validation, solo-session student requirement, and teacher ownership checks. | Prevent unauthorized session assignment and malformed session data. | Full backend pytest suite; deep authorization matrix. | Passed; 19 tests passed. |
| `routes/attendance.py` | Students could check in to unrelated sessions; teachers could mark/view attendance for sessions outside their ownership. | Restrict check-in to assigned solo/batch sessions and teacher attendance access to sessions they host. | Keep attendance actions within session ownership. | Full backend pytest suite; authorization cases. | Passed; 19 tests passed. |
| `tests/test_deep_verification.py` | New authorization restrictions lacked regression assertions. | Added staff booking rejection, cross-student session/attendance denial, and cross-teacher attendance/session denial assertions. | Make the intended access boundaries executable. | `python -m pytest -q --basetemp=.pytest-tmp-codex` using the existing local venv. | Passed; 19 tests passed. |
| `vite.config.js` | Terser production rendering exhausted the available Node memory. | Selected esbuild minification. | Keep a standard production build within this machine's memory budget. | `npm run build` (outside the sandbox due config-read restriction). | Passed; 1,243 modules transformed. Charts chunk remains 517.71 kB. |
| `src/utils.jsx` | Background refresh timer bypassed the API layer's single-flight refresh and could race with 401 refreshes in the same tab. | Routed timer refreshes through `refreshAccessToken()`. | Share refresh coordination. | Production build and frontend question-bank tests. | Passed. |

## Runtime checks

- Started Flask with `development` config and a new file-backed `instance/runtime-verification.db`. This database is separate from the existing `instance/ielts.db`.
- Started Vite at `http://127.0.0.1:5173/` and used the browser against the local backend.
- Registered and signed in a disposable local QA student.
- Reading: rendered 15 questions spanning all 13 supported types; submitted responses; checked 0/15 scoring, per-question correct answers and explanations; reloaded and confirmed the saved attempt remained in history.
- Listening: rendered 10 questions spanning Sections 1–4; checked the explicit missing-authentic-audio notice and TTS study-aid control; submitted responses; confirmed transcript feedback and saved history after reload.
- Writing: evaluated a 274-word Task 2 response; the UI showed a rule-based practice estimate and explicitly said it was not an official examiner score. Rewrite returned “Rewrite unavailable”. A submission appeared in history. External LLM behavior was not exercised in the browser.
- Speaking: switched prompts, requested follow-up questions, and analyzed a typed transcript. The UI labeled pronunciation “Unavailable” and showed “No official band score”. Microphone recording was not exercised; the browser did not expose microphone permission state and no permission prompt was accepted.

## Test commands and outcomes

- `python -m pytest -q` with the system Python: collection failed because Flask/Alembic/Werkzeug were unavailable there.
- `C:\Users\srsur\OneDrive\Desktop\IELTS-1\IELTS\.venv\Scripts\python.exe -m pytest -q`: 17 passed, 2 errors before test bodies because pytest could not access its default temp root under `AppData\Local\Temp`.
- `C:\Users\srsur\OneDrive\Desktop\IELTS-1\IELTS\.venv\Scripts\python.exe -m pytest -q --basetemp=.pytest-tmp-codex`: 19 passed, 119 warnings, in 34.25s. Warnings include legacy SQLAlchemy query APIs, `datetime.utcnow()`, in-memory rate-limit storage, and setup tests that return booleans.
- `node --test tests\questionBank.test.mjs`: 2 passed, 0 failed.
- `npm run build`: passed; build reports one 517.71 kB `charts` chunk warning.
- `python -m py_compile routes\bookings.py routes\sessions.py routes\attendance.py tests\test_deep_verification.py`: passed (syntax check only).

## Backup

Initial source snapshot backup: `C:\Users\srsur\.codex\visualizations\2026\12\27\01a2b61f-ef74-7941-9932-e3fce8b130db\IELTS-local-backup-20261227-115508`.
It contains 224 files, verified by matching relative paths and sizes. It excludes dependency/build/cache directories. It was not overwritten.

## Follow-up runtime verification and test-quality fixes

| File | Problem | Change | Reason | Test performed | Result |
|---|---|---|---|---|---|
| `test_setup.py` | Smoke tests returned booleans; pytest warned that their return values were ignored, so passing did not prove their stated conditions. | Replaced return-value checks with explicit import, model identity, testing-config, database-table, and route assertions; retained a direct-run summary. | Ensure each test pass is based on an asserted expectation. | Full pytest suite and direct `python test_setup.py`. | Passed; 19 suite tests passed and setup script passed 5/5. |

### Current test outcomes (supersede earlier counts above)

- `C:\Users\srsur\OneDrive\Desktop\IELTS-1\IELTS\.venv\Scripts\python.exe -m pytest -q --basetemp=.pytest-tmp-codex`: **19 passed, 114 warnings, 32.95s**.
- `C:\Users\srsur\OneDrive\Desktop\IELTS-1\IELTS\.venv\Scripts\python.exe test_setup.py`: **5/5 passed**.
- The browser was tested against Flask `development` mode with `instance/runtime-verification.db`, not the test config's in-memory SQLite. Registration/login worked. Reading and Listening attempts and history survived reloads. Reading showed all 13 types. Listening showed Sections 1–4, missing authentic audio, and clearly labelled TTS.
- Browser Writing produced a rule-based practice estimate labelled non-official; rewrite was unavailable. Speaking transcript analysis showed pronunciation unavailable and no official band. Mic recording was not tested because the browser permission state was unsupported and no mic permission was granted.

### Current backup snapshot

`C:\Users\srsur\.codex\visualizations\2026\12\27\01a2b61f-ef74-7941-9932-e3fce8b130db\IELTS-local-backup-current-20261227-121411`

This second, non-overwriting snapshot contains 227 files, verified by relative path and size, and includes the existing `instance/ielts.db` plus the separate local runtime test database. The earlier snapshot remains intact.

## Final local state

- The local QA Flask processes started for this verification were stopped. A Flask listener on port 5000 and Vite listener on port 5173 that predated this turn remain active; their process start times and PIDs matched the pre-existing processes observed at the start, so they were left untouched.
- The final backup snapshot for the completed source state is: $dest.

## Phase 2 — student IELTS module experience

| File | Change | Verification |
|---|---|---|
| `src/pages/student/Practice.jsx` | Changed Reading/Listening practice to one-question navigation with a question map, answer state, elapsed/60-minute remaining timer, confirmation, score review, recent attempt analytics and section audio controls. Removed TTS from Listening practice; missing licensed recordings are explicitly identified. | Backend scoring/history tests and production build passed. Browser interaction was not repeated because Chrome control was not approved in this session. |
| `src/App.jsx` | Added Speaking Part 1 question-by-question controls, Part 2 preparation and recording timers, MediaRecorder start/pause/resume/stop, upload, local playback, saved audio submission, and permission/error states. Uploaded recordings request transcription through the existing Whisper-compatible endpoint; failure is reported separately from saved submission. Fixed standalone Speaking history recognition. Added Writing prompt entry and prompt-aware four-criterion evaluation, clearer criterion labels/source labeling, examples, grammar/vocabulary feedback, rewrite availability wording, and actual submission history fields/teacher feedback. | Production build passed. Recording upload, browser mic permissions, and LLM integration were not exercised in the browser this phase. |
| `routes/practice.py` | Updated missing-audio API notice to explain the licensed `audio_url` integration instead of advertising TTS. | Full backend suite passed. |
| `public/audio/listening/README.md` | Documented stable section audio filenames and how to configure `audio_url` in the curated bank. No recordings are present. | Content/configuration instructions reviewed. |
| `tests/test_deep_verification.py` | Added a Listening Sections 1–4 distinct-script, missing-audio, exact scoring and persistence test; strengthened Writing criterion/provider assertions. | Full backend suite: 20 passed. |

### Phase 2 test outcomes

- `python -m pytest -q --basetemp=C:\Users\srsur\AppData\Local\Temp\ielts-phase2-pytest-full -p no:cacheprovider`: **20 passed, 118 warnings**. The isolated test temp directory was outside the application data directory.
- `node --test tests\questionBank.test.mjs`: **2 passed**.
- `npm run build`: **passed**. Vite reports a 517.71 kB charts chunk warning.
- Pre-existing local services on ports 5000 and 5173 responded (Vite 200; unauthenticated practice API correctly returned 401). Existing Chrome UI control was not approved, so this phase has no new browser interaction verification.
- Existing backup directories and SQLite files were not changed by this phase. No Git operations or deployment were performed.

### Remaining module limits

- Listening cannot provide genuine audio until licensed recordings are supplied and each section's `audio_url` is configured. Playback of a real asset was not possible to verify.
- Speaking recordings rely on browser `getUserMedia`/`MediaRecorder` and the existing upload provider. Browser microphone permission, mobile compatibility, and real upload were not verified interactively here. Transcription needs the configured Whisper-compatible service; pronunciation scoring remains unavailable without acoustic assessment.
- Writing evaluation can use a configured compatible LLM; rule-based responses are explicitly labeled practice estimates. No live LLM provider was exercised in this phase.
- Reading and Listening performance analytics are limited to recent attempt history and average accuracy, not a longitudinal dashboard or official band conversion.

## Phase 3 — end-to-end reliability verification

| File | Issue or verification | Change/result |
|---|---|---|
| `src/App.jsx` | Live login form labels were not associated with the email/password fields, so accessible label lookup and assistive technology could not identify them. | Added stable input IDs, label associations and autocomplete hints to the active inline LoginPage. |
| `src/App.jsx` | Writing rewrite response field names did not match the API contract (`rewritten_text`/`changes`), causing a valid fallback rewrite to render as unavailable. | Render the API's actual response fields and label the source as LLM or rule-based. |
| `src/pages/student/Practice.jsx` | When the test timer reached zero, questions stayed editable and submission remained manual. | Reading now locks answers and automatically saves at 60 minutes. Listening uses a 30-minute countdown. An expiry test saved an unanswered attempt with score 0/15 and 3,600 seconds recorded. |
| `src/App.jsx` | Writing and Speaking history fetch failures (including HTTP 429) were silently rendered as empty history. | Show an inline alert when history cannot be fetched; the forced-429 browser check confirmed it is visible. |
| `tests/test_deep_verification.py` | Provider fallback coverage did not include all requested failure modes. | Added tests for no key, timeout, HTTP error and malformed JSON; each asserts that the returned source is the deterministic rubric, not the LLM. |
| `verification/phase3/*.png` | Browser evidence. | Saved actual student dashboard and 390 px mobile dashboard screenshots. |

### Browser and runtime verification

- Installed Playwright in a temporary directory and launched the installed Chrome executable in isolated headless contexts. Chrome DevTools was not listening, and the existing Chrome window could not be controlled by the computer-use connector. The test contexts used the existing app source, a disposable test account and an isolated temp SQLite database; the pre-existing services on ports 5000/5173 and their unknown database were left alone.
- Browser-verified registration, login, student dashboard, session restoration after refresh, logout, and mobile menu/logout.
- Reading: rendered 15 questions across all 13 types; navigated and edited an answer; submitted, reviewed feedback, submitted an unanswered second attempt, verified attempt history after refresh, then fast-forwarded the timer to expiration and verified automatic persistence at 3,600 seconds.
- Listening: tested the section URL/player using a temporary one-second generated 440 Hz test tone named `phase3-test-tone-not-ielts.wav`, labelled in the UI as synthetic test material and explicitly not authentic IELTS audio. Verified metadata/load, play/pause/resume, Section 2 switching, submission, scoring, transcript review, history after refresh, and a missing-file player error. The test asset was removed after verification; no copyrighted recordings were used.
- Writing: supplied a prompt and 250+ word response, verified four criteria and an estimated band, rule-based fallback label, rendered rewrite and submitted/history view. The UI now reads the correct rewrite response contract. LLM success was exercised with the existing mocked provider test; a real provider was not configured.
- Speaking: tested Part 1 next-question navigation, Part 2 cue card/preparation timer, Part 3 prompt, microphone permission grant, recording, pause/resume/stop, local playback, audio upload, transcription-unavailable message, and persisted history. A mobile-emulated 390 × 844 Chromium context also tested the Speaking parts and recording controls. The microphone stream was Chromium's fake media device; no physical microphone was exercised.
- Database: created/used a new temp SQLite DB, registered a student and saved Reading/Listening attempts plus Writing/Speaking submissions. After stopping and restarting the isolated Flask process, the student still had 4 practice attempts, 5 Writing submissions and 4 Speaking recordings. Migration/fresh-schema checks ran in pytest temp databases. PostgreSQL was not available.
- A long browser run reached the app's 50/hour request limiter and history initially appeared empty because the UI swallowed HTTP 429. The server was restarted only for the disposable test environment to clear its in-memory limiter; records were verified via the API and the UI history-error alert was added and tested. Repeated full flows then ran with no page errors.

### Phase 3 test outcomes

- `python -m pytest -q --basetemp=C:\Users\srsur\AppData\Local\Temp\ielts-phase3-pytest-final -p no:cacheprovider`: **21 passed, 124 warnings**. This includes auth/RBAC, cross-student and cross-teacher ownership, bookings, sessions, attendance, practice scoring/history, Speaking upload/STT honesty, migrations and provider fallback cases.
- `node --test tests\questionBank.test.mjs`: **2 passed**.
- `npm run build`: **passed**. Vite still reports the Charts chunk at **517.71 kB** minified (**148.65 kB gzip**); it is produced by the existing Recharts split. No code was removed to silence the warning.
- Browser screenshots: `verification/phase3/student-dashboard.png` and `verification/phase3/mobile-dashboard.png`.

### Remaining Phase 3 limitations

- The Listening test tone only exercised the player integration. Authentic licensed recordings remain absent; no exam-audio claim is made.
- Browser recording used Chromium fake media input and mobile emulation, not a physical device or microphone. The local development upload succeeded; production Cloudinary persistence was not tested.
- No live OpenAI-compatible LLM or Whisper key was configured. LLM success was mocked; production provider latency, quotas and real audio transcription remain external dependencies.
- The full first long-run browser sequence can hit the configured 50/hour endpoint limiter. History now reports that failure instead of appearing empty. Rate limits were not changed.
- Browser role flows were not run for teacher/admin; backend automated role/ownership tests passed. PostgreSQL was unavailable. These results do not establish production readiness.

## Local multi-provider environment configuration

- Flask now loads the project-root `.env` explicitly in non-production mode, without overriding variables already supplied by the process and without creating or rewriting the file.
- Startup reports only whether OpenRouter, Groq and Gemini keys are present; key contents are never included in that diagnostic.
- `.gitignore` ignores `.env` and environment-specific `.env.*` files while allowing `.env.example` templates.
- Added blank provider key fields and configurable provider-order preferences to `.env.example`; documented safe setup in `BACKEND_README.md` and `QUICK_SETUP.md`.
- Provider-order settings are configuration placeholders and do not enable general OpenRouter/Groq/Gemini routing. This later integration adds Groq only for Speaking transcription; other existing AI integrations continue to use their current configuration.
- No `.env` existed at the project root during this change. No credentials were read, changed, or added, and no live provider calls were made.

## ZIP fix integration

- Added the missing Vocabulary API methods and owner-scoped delete endpoint using the repository's actual `Vocabulary.user_id` model; Vocabulary load failures now remain visible.
- Session restoration now retains credentials after temporary profile/network errors, while the API layer clears credentials only for definitive refresh-token rejection. Successful login updates the browser URL.
- Added analysis actions for saved Speaking recordings and persists server transcription with the submission so a later analysis does not need to upload the recording again.
- Speaking transcription prefers Groq Whisper (`GROQ_API_KEY`, configurable `GROQ_STT_MODEL`) and uses the existing OpenAI Whisper configuration when Groq is unset. Transcription accepts only locally stored uploads or the exact Cloudinary media host; arbitrary URLs are rejected.
- Automated regression coverage verifies Vocabulary CRUD and ownership, saved Speaking transcription/history analysis, and that external audio URLs are not fetched.

## Speaking transcript feedback correction

- Removed synthetic 0–100 Fluency, Lexical Resource, and Grammar values. The previous formulas mapped word count and unique-word ratio to confident-looking scores without measuring IELTS criteria.
- The transcript endpoint now reports word/sentence counts and a unique-word ratio as descriptive statistics; it includes grammar findings only when the external language checker returns specific findings.
- The UI labels these outputs as transcript checks, explains which speaking criteria cannot be assessed from text, and no longer presents generic advice as detected feedback.
- The Speaking UI rejects legacy response payloads from a Flask process that has not reloaded the new endpoint, and asks the student to restart the backend rather than showing the old scores or boilerplate suggestions.
