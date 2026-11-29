# Deploying CINEMIND to Vercel

One Vercel project serves both the React frontend and the FastAPI backend:

```
https://your-domain
├── /assets/*, /*         → static Vite build (frontend/dist, CDN cached)
└── /api/*, /health, /docs → Python Function api/index.py → backend/app (FastAPI)
```

The frontend and API **must share one origin**. Login uses HttpOnly session and CSRF cookies; if you split them across domains, browsers drop the cookies.

## 1. Prerequisites

| Requirement | Why |
|---|---|
| **Vercel Pro plan** | A full story → shot planner run takes about 200–450 s. Hobby stops functions at 300 s; Pro allows up to 800 s (`maxDuration` in `vercel.json`). |
| **Managed PostgreSQL with a pooled endpoint** (Neon via the Vercel Marketplace, Supabase, or RDS + PgBouncer) | Serverless instances scale up and down, so connections must go through a pooler. |
| **MongoDB Atlas** (already in use) | Stores the authentication account and revoked tokens. |
| **OpenAI API key** | Generates stories and shot plans. |

## 2. Create the Vercel project

1. Vercel → **Add New → Project** → import this Git repository.
2. **Root Directory:** leave as the repo root. `vercel.json` controls the build:
   - install: `npm ci --prefix frontend`; build: `npm run build --prefix frontend`; output: `frontend/dist`
   - Python function: `api/index.py`. Dependencies come from the root `requirements.txt`, which includes `backend/requirements.txt`. Python version: `.python-version` (3.13).
3. **Framework preset:** *Other*. **Node.js version:** 20 or newer.

## 3. Environment variables (Project → Settings → Environment Variables, scope: Production)

| Variable | Value |
|---|---|
| `APP_ENV` | `production` (turns on Secure cookies) |
| `DEBUG` | `false` |
| `LOG_LEVEL` | `INFO` |
| `DATABASE_URL` | **Pooled** URL: `postgresql+asyncpg://USER:PASSWORD@HOST/DB?ssl=require` |
| `DB_USE_PGBOUNCER` | `true` |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` | `5` / `5` (per function instance; the pooler handles fan-in) |
| `MONGODB_URL` | Atlas `mongodb+srv://…/ai_story?…` |
| `MONGODB_COLLECTION` | `authentication` |
| `OPENAI_API_KEY` | your key |
| `OPENAI_MODEL` | e.g. `gpt-6.2-sol` |
| `OPENAI_REASONING_EFFORT` | `low` |
| `JWT_SECRET_KEY` | 64+ random characters (`python -c "import secrets;print(secrets.token_urlsafe(64))"`) |
| `CORS_ORIGINS` | `https://your-domain` |
| `AUTH_USERNAME` / `AUTH_PASSWORD` | Only for the first deploy, to create the login account; remove them afterwards |
| `GEMINI_API_KEY` | optional |

Leave `VITE_API_URL` **unset**. The frontend then calls `/api/...` on the same origin.

## 4. Database migrations (run once per release, before promoting)

Run Alembic against the **direct (non-pooled)** connection string:

```bash
cd backend
DATABASE_URL='postgresql+asyncpg://USER:PASSWORD@DIRECT_HOST/DB?ssl=require' .venv/bin/alembic upgrade head
```

## 5. MongoDB Atlas network access

Vercel functions don't have fixed outbound IPs. Either:
- buy **Vercel Static IPs** (Pro add-on) and add those IPs in Atlas → Network Access (recommended), or
- allow `0.0.0.0/0` in Atlas, with a strong, dedicated database user that can only use `ai_story`.

## 6. Deploy

```bash
npm i -g vercel
vercel link            # once
vercel                 # preview deployment, then test it
vercel --prod          # production
```

Or push to the production branch if Git integration is on.

**Smoke test after each deploy:**
- `GET https://your-domain/health` returns `{"status":"healthy","database":"connected"}`
- Log in, then generate one story and planner from start to finish.

## 7. Known limits before scaling to high traffic

1. **Long synchronous generation.** A planner run keeps one HTTP request open for minutes, up to the 800 s limit. For large-scale traffic, move generation to a background job (enqueue → worker → the client polls or streams progress).
2. **Login rate limiter is in memory.** Each function instance counts attempts separately. Move it to a shared store such as Redis or Upstash before relying on it.
3. **Shutdown hooks** get only 500 ms on Vercel. Don't put anything critical in them.
