# Test & Build Results

**Date:** 2026-12-27  
**Environment:** Windows, Python 3.12.10 (`IELTS/.venv`), Node v24.19.0, Vite 5.4.21

## 1. Backend Test Suite (`pytest`)
Command:
```powershell
cd IELTS; .\.venv\Scripts\python.exe -m pytest tests/ -v
```
Result: **9 passed in 18.86s** (0 failed, 0 skipped):
- `tests/test_auth_and_security.py::test_register_login_me_refresh_and_logout` — PASSED
- `tests/test_auth_and_security.py::test_teacher_isolation_and_rbac` — PASSED
- `tests/test_evaluation_engine.py::test_writing_analyze_and_rewrite_honest_fallback` — PASSED
- `tests/test_evaluation_engine.py::test_speaking_analyze_honest_pronunciation_and_stt` — PASSED
- `tests/test_ielts_content.py::test_content_validator_rejects_garbage_and_placeholders` — PASSED
- `tests/test_ielts_content.py::test_curated_bank_covers_all_reading_types_and_listening_sections` — PASSED
- `tests/test_ielts_content.py::test_practice_reading_and_listening_endpoints` — PASSED
- `tests/test_migrations.py::test_alembic_upgrade_downgrade_cycle` — PASSED
- `tests/test_schema.py::SchemaMigrationTests::test_ensure_user_schema_columns_adds_missing_columns` — PASSED

*Note:* External HTTP calls (`LanguageTool`) in `test_evaluation_engine.py` were mocked to simulate offline fallback; all Flask routes, SQLAlchemy models, JWT issuance/revocation, and Alembic migrations ran against real in-memory/temp SQLite databases.

## 2. Frontend Unit Tests (`node --test`)
Command:
```powershell
cd IELTS; node --test tests/questionBank.test.mjs
```
Result: **2 passed in 636.74ms** (0 failed, 0 skipped):
- `normalizeTrainingBankData flattens object-based training bank payloads` — PASS
- `questionBank exports non-empty clean IELTS sections without template garbage` — PASS

## 3. Frontend Production Build (`vite build`)
Command:
```powershell
cd IELTS; npm run build
```
Result: **Succeeded in 26.68s** (1243 modules transformed):
- `dist/index.html`: `0.71 kB` (gzip `0.39 kB`)
- `dist/assets/index-elDBiJf-.css`: `7.71 kB` (gzip `2.04 kB`)
- `dist/assets/NotificationCenter-CN5KzatA.js`: `2.31 kB` (gzip `1.08 kB`)
- `dist/assets/index-Deo6Ak5u.js`: `42.54 kB` (gzip `13.08 kB`)
- `dist/assets/vendor-vA5oTHzz.js`: `139.93 kB` (gzip `44.94 kB`)
- `dist/assets/index-C9w42x_1.js`: `740.15 kB` (gzip `198.22 kB`) — down from `5,952.49 kB` before removing the static 5.5 MB JSON import.
