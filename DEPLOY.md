# Deploying: database on Neon, backend on Render, frontend on Vercel

```
GitHub repo
├── backend/   → Render web service (Docker)  ──→  Neon PostgreSQL
└── frontend/  → Vercel project (Vite static build)
```

The browser only ever talks to the Vercel domain. Vercel forwards every `/api/*` request to the Render backend (see `frontend/vercel.json`), so the session cookie stays on one site and no CORS setup is needed.

Deploy in this order: database, then backend, then frontend. Each step needs an address from the one before it.

## 1. Database (Neon)

1. At [neon.tech](https://neon.tech), create a project. Pick the region closest to where you'll run the backend (for example AWS Singapore for a Render Singapore backend).
2. Open **Connect** on the project dashboard and copy the connection string. Turn **Connection pooling off** to get the direct address (no `-pooler` in the host name); this app keeps its own connection pool. It looks like:
   ```
   postgresql://USER:PASSWORD@ep-xxxx.REGION.aws.neon.tech/neondb?sslmode=require&channel_binding=require
   ```
   Use it as is: the backend adds the driver name itself, and the `sslmode` and `channel_binding` options are supported.

There's nothing else to set up in Neon. The backend creates the tables and loads the curated content each time it starts.

## 2. Backend (Render web service)

In Render, **New → Web Service**, connect the GitHub repository, and set:

| Setting | Value |
|---|---|
| Branch | `main` |
| Root Directory | `backend` |
| Language / Runtime | Docker |
| Dockerfile Path | `./Dockerfile` (relative to the root directory, so it finds `backend/Dockerfile`) |
| Region | Same as the Neon database, or as close as possible |
| Instance type | Free works; see the notes below |
| Health Check Path (Advanced) | `/api/health` |
| Build Filters (Advanced, optional) | Included paths: `backend/**` |

Leave the build and start commands empty. The container runs migrations, loads the curated content and then starts the server, on the port Render gives it in `PORT`.

**Environment variables:**

```env
APP_ENV=production
COOKIE_SECURE=true
DATABASE_URL=<Neon connection string from step 1>
JWT_SECRET=<run: python3 -c "import secrets; print(secrets.token_urlsafe(48))">
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_API_KEY=<your Groq key>
LLM_MODEL=openai/gpt-oss-120b
WEB_WORKERS=1
```

`WEB_WORKERS=1` suits the free instance (512 MB) and keeps the in-process rate limits exact. Raise it on a bigger instance.

Deploy, then copy the service's address, for example `https://preptrack-api.onrender.com`. Check it: `https://<that address>/api/health` should return `{"status":"ok","database":true,"llm_configured":true}`.

## 3. Frontend (Vercel)

1. In `frontend/vercel.json`, replace `https://REPLACE-WITH-YOUR-BACKEND.onrender.com` with the backend address from step 2 (keep `/api/:path*` at the end). Commit and push.
2. In Vercel, **Add New → Project**, import this GitHub repository, and set **Root Directory** to `frontend`. Vercel detects Vite; the build settings come from `vercel.json`. No environment variables are needed.
3. Deploy, open the Vercel address and create an account.

Vercel rewrites can't read environment variables, which is why the backend address lives in `vercel.json`. If it changes (for example, a custom domain), update that line and push.

## Notes

- **Free Render services sleep** after 15 minutes without requests. The next request waits for the backend to start, which can take up to a minute and includes running migrations. If the first page load after a quiet period shows an error, reload once the backend is awake. A paid instance doesn't sleep.
- **Free Neon databases suspend** when idle and wake on the next connection, adding a short delay. The backend's connection pool checks connections before use, so a dropped idle connection is replaced rather than causing an error.
- **Request limits through Vercel.** Resume uploads and AI generation go through Vercel's proxy. Resumes are capped at 5 MB by the API; typical resumes are well under 1 MB. If very large uploads or slow AI responses fail on Vercel but work against the backend address directly, Vercel's proxy limits are the cause.
- **API docs** (`/api/docs`) are turned off when `APP_ENV=production`.
- **Local development** keeps using the local database in `backend/.env`; never point it at the Neon database. `docker compose up --build` also still works, using `frontend/Dockerfile` and `frontend/nginx.conf`, which Vercel ignores.
