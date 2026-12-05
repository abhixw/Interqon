# Deploying: backend on Voroa, frontend on Vercel

```
GitHub repo
├── backend/   → Voroa web service (Dockerfile) + Voroa managed PostgreSQL
└── frontend/  → Vercel project (Vite static build)
```

The browser only ever talks to the Vercel domain. Vercel forwards every `/api/*` request to the Voroa backend (see `frontend/vercel.json`), so the session cookie stays on one site and no CORS setup is needed.

Deploy in this order: database, then backend, then frontend. The frontend needs the backend's URL.

## 1. Database (Voroa)

1. In Voroa, create a **Managed PostgreSQL** database. Any size works; free databases have no backups.
2. Copy its **connection string**. A `postgres://…` or `postgresql://…` string can be used as is: the backend adds the driver name itself.

## 2. Backend (Voroa web service)

Create a **Web service** from this GitHub repository:

| Setting | Value |
|---|---|
| Branch | `main` |
| Root directory | `backend` |
| Runtime | Docker (Dockerfile) |
| Dockerfile path | `Dockerfile` (this is relative to the root directory, and can't be changed after the service is created) |
| Health check path | `/api/health` |
| Build filter: included paths (optional) | `backend/**` (so frontend-only pushes don't rebuild the backend) |

There is no separate start or migration command. The container runs migrations, loads the curated content and then starts the server, on the port Voroa gives it in `PORT`.

**Environment variables** (Environment tab; you can paste them as one block):

```env
APP_ENV=production
COOKIE_SECURE=true
DATABASE_URL=<connection string from step 1>
JWT_SECRET=<run: python3 -c "import secrets; print(secrets.token_urlsafe(48))">
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_API_KEY=<your Groq key>
LLM_MODEL=openai/gpt-oss-120b
WEB_WORKERS=1
```

`WEB_WORKERS=1` suits the small instance sizes (512 MB), and it keeps the in-process rate limits exact. Raise it on a bigger instance.

Deploy, then copy the service's public URL, for example `https://preptrack-api.onvoroa.com`. Check it: `https://<that URL>/api/health` should return `{"status":"ok",…}`.

## 3. Frontend (Vercel)

1. In `frontend/vercel.json`, replace `https://REPLACE-WITH-YOUR-BACKEND.onvoroa.com` with the backend URL from step 2 (keep `/api/:path*` at the end). Commit and push.
2. In Vercel, **Add New → Project**, import this GitHub repository, and set **Root Directory** to `frontend`. Vercel detects Vite; the build settings come from `vercel.json`. No environment variables are needed.
3. Deploy, open the Vercel URL and create an account.

Vercel rewrites can't read environment variables, which is why the backend URL lives in `vercel.json`. If the backend URL changes (for example, a custom domain), update that line and push.

## Notes

- **Free Voroa services sleep** after 15 minutes without requests. The first request after that waits for the backend to start, which includes running migrations.
- **Request limits through Vercel.** Resume uploads and AI generation go through Vercel's proxy. Resumes are capped at 5 MB by the API; typical resumes are well under 1 MB. If very large uploads or slow AI responses fail on Vercel but work against the backend URL directly, Vercel's proxy limits are the cause.
- **API docs** (`/api/docs`) are turned off when `APP_ENV=production`.
- **Local Docker** still works unchanged: `docker compose up --build` uses `frontend/Dockerfile` and `frontend/nginx.conf`, which Vercel ignores.
