# Deployment Guide

## Authoritative Application
Both backend and frontend live in `IELTS/` (configured in `render.yaml` and `IELTS/vercel.json`).

## 1. Required Environment Variables

### Backend (`IELTS/` on Render or Gunicorn)
- `FLASK_ENV=production`
- `FLASK_DEBUG=0`
- `DATABASE_URL`: PostgreSQL connection string (e.g., Supabase pooler with `?sslmode=require`)
- `JWT_SECRET_KEY`: Cryptographically random string (>= 32 characters)
- `CORS_ALLOWED_ORIGINS`: Comma-separated frontend origins (e.g., `https://your-frontend.vercel.app`)
- `FRONTEND_BASE_URL`: Primary frontend URL
- `BACKEND_BASE_URL`: Primary backend URL
- `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`: Required in production for persistent audio storage

### Optional AI & Email Variables
- `OPENAI_API_KEY`, `OPENAI_MODEL` (default `gpt-4o-mini`), `OPENAI_STT_MODEL` (default `whisper-1`), `OPENAI_BASE_URL`: Enables LLM writing evaluation/rewriting and Whisper speech-to-text. When unset, deterministic rubric evaluation and browser Web Speech API are used.
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM`: Optional email notifications.

### Frontend (`IELTS/` on Vercel or Static Host)
- `VITE_API_URL`: Backend origin URL (e.g., `https://your-backend.onrender.com`, no trailing slash).

## 2. Database Migrations
Run before starting the WSGI server (configured in `render.yaml`):
```bash
cd IELTS
python migrate_db.py
```
This runs idempotent column checks and `alembic upgrade head` (creating `token_blocklist` and performance indexes).

## 3. Production Start Commands
- **Backend:** `gunicorn wsgi:app --bind 0.0.0.0:$PORT --workers 2 --threads 2 --timeout 120`
- **Frontend Build:** `npm install && npm run build` (outputs to `IELTS/dist/`)
- **Health Check:** `GET /api/health` -> `200 {"status": "healthy"}`

## 4. Credential Rotation Notice
Any Supabase PostgreSQL password previously committed in `.github/ENVIRONMENT_SETUP.md` prior to redaction should be rotated in the Supabase Dashboard.
