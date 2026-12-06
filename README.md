# PrepTrack: interview preparation platform

PrepTrack helps students and job seekers prepare for technical interviews:

- **Curated study content**: 10 subjects, 156 topics and 427 interview questions, including 78 DSA problems. Each topic has an overview, an explanation, key concepts, questions with answers and examples, likely follow-ups and a difficulty level. DSA problems go from brute force to the optimised approach with complexity and code. SQL queries come with real expected output.
- **Progress tracking**: mark topics completed or pending, bookmark topics and questions, see subject-wise and overall progress, and pick up where you left off.
- **Resume-based questions**: upload a PDF resume to get personalised interview questions about your own projects, internships and technologies. Every question is labelled *from your resume* (with the supporting quote) or *inferred*. You can regenerate, bookmark, complete, organise into collections, and practise an answer to get follow-up questions on it.

It is deliberately **not** a coding judge, a LeetCode clone, a course platform or a chatbot.

| | |
|---|---|
| Frontend | React 19, Vite, TypeScript, Tailwind CSS 4, TanStack Query, React Router |
| Backend | Python, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic |
| Database | PostgreSQL |
| AI | Any OpenAI-compatible Chat Completions API (Groq by default), JSON-mode output |
| Deploy | Render (API), Neon (PostgreSQL) and Vercel (SPA), see [DEPLOY.md](DEPLOY.md); or Docker Compose (Postgres + API + Nginx serving the SPA) |

The architecture, database schema, API list, resume pipeline, security notes and phased plan are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

To deploy (database on Neon, backend on Render, frontend on Vercel), follow [DEPLOY.md](DEPLOY.md).

---

## Quick start with Docker

```bash
cp backend/.env.example backend/.env
# Edit backend/.env: set JWT_SECRET to a long random string and LLM_API_KEY to your Groq key
docker compose up --build
```

Open http://localhost:8080 and create an account. On start-up the backend applies database migrations and loads the curated content automatically.

For production, also set `APP_ENV=production` and `COOKIE_SECURE=true`, serve the site over HTTPS (for example behind a load balancer or Caddy), and set `POSTGRES_PASSWORD`.

## Local development

You need Python 3.12+, Node 20+ and PostgreSQL 14+.

```bash
# 1. Database
createdb preptrack

# 2. Backend
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env              # set DATABASE_URL, JWT_SECRET, LLM_API_KEY
.venv/bin/alembic upgrade head    # create tables
.venv/bin/python -m app.seed      # load the curated content (safe to re-run)
.venv/bin/uvicorn app.main:app --reload --port 8000

# 3. Frontend (in another terminal)
cd frontend
npm install
npm run dev                       # http://localhost:5173, proxies /api to :8000
```

Interactive API docs: http://localhost:8000/api/docs (disabled when `APP_ENV=production`).

If port 8000 is taken, run uvicorn on another port and start Vite with `API_PROXY_TARGET=http://localhost:<port> npm run dev`.

## AI provider

AI is used for three things: analysing a resume, generating questions, and writing follow-ups to a practice answer. Everything else works without it. Without a key, uploads still extract text and detect technologies, and the UI explains that analysis is unavailable.

The client speaks the OpenAI-compatible Chat Completions format, so the provider is configuration only:

| Provider | `LLM_BASE_URL` | `LLM_MODEL` (example) |
|---|---|---|
| Groq (default) | `https://api.groq.com/openai/v1` | `openai/gpt-oss-120b` |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| Ollama (local, no key) | `http://localhost:11434/v1` | `llama3.1` |

Model names change over time; use one your provider currently lists that supports JSON mode. To add a provider with a different API format, implement `complete_json` in `backend/app/services/llm.py` and register it in `get_llm`.

### How questions stay grounded in the resume

1. A deterministic catalogue (about 200 technologies, with guards against false matches such as "Go", "Spring 2024" or a "C" grade) finds the technologies the resume actually names.
2. The model extracts experience, projects, achievements and certifications, each with an evidence quote.
3. Anything whose evidence isn't found in the resume text is dropped, as are technologies the resume doesn't mention. The UI shows how many items were removed.
4. A generated question is labelled **From your resume** only if its evidence quote is found in the resume; otherwise it becomes **Inferred**. Questions about unmentioned technologies are discarded.
5. The prompt tells the model that a listed technology doesn't prove the candidate built something with it.

## Tests

```bash
createdb preptrack_test
cd backend && .venv/bin/python -m pytest
```

There are 33 API and service tests. They cover auth and CSRF, progress, bookmarks, search filters, the full resume pipeline with a fake AI provider (including deliberately invented output that must be removed), isolation between users, cascade deletes and rate limits. Set `TEST_DATABASE_URL` to use a different test database; the tests drop and recreate its tables.

Frontend checks: `cd frontend && npm run build` (type-checks, then builds).

## Editing the curated content

Content lives in `backend/content/*.yaml`, one file per subject. Edit it and run `python -m app.seed`. Rows are matched by slug and question key, so users' progress and bookmarks survive edits. The loader validates every file and reports the file name and field on error.

```yaml
topics:
  - title: Deadlocks
    difficulty: Medium            # Easy | Medium | Hard
    overview: One or two sentences.
    explanation: |                # Markdown
      ...
    concepts: [Four Coffman conditions, ...]
    questions:                    # concept / behavioural questions
      - q: What are the necessary conditions for deadlock?
        difficulty: Easy
        answer: |                 # Markdown
          ...
        example: |                # optional code
          ...
        lang: java
        follow_ups: [...]
    problems: [...]               # DSA: title, statement, brute, optimized, algorithm, time, space, code
    queries: [...]                # SQL: title, task, query, explanation, output
```

How the content was checked:
- Every DSA solution was run against its examples and edge cases; the 40 problems added later were also cross-checked against brute-force solutions on random inputs (over 10,000 checks).
- Every SQL `SELECT` was run on PostgreSQL against the sample dataset, and its printed output matches.
- The JavaScript event-loop, closure and hoisting outputs were verified in Node.

## Project structure

```
backend/
  app/
    main.py            app, CSRF + security-header middleware, error handlers
    config.py          settings from environment (refuses insecure production config)
    models.py          SQLAlchemy models        schemas.py   Pydantic request/response models
    security.py        argon2 hashing, JWT      deps.py      current user, rate limiter
    routers/           auth, subjects, progress, bookmarks, dashboard, search,
                       resumes, generated, collections
    services/          pdf, tech_catalog, llm, grounding, resume_analyzer, question_generator
    content/loader.py  YAML validation + idempotent seeding
  content/             curated subject YAML files
  alembic/             migrations
  tests/               pytest suite, fake LLM, PDF generator
  samples/             sample_resume.pdf for trying the resume flow
frontend/
  src/lib/             API client, auth, query hooks, types
  src/components/      app shell, cards, Markdown, UI primitives
  src/pages/           dashboard, subjects, topic, bookmarks, resume, collections, search, auth
docs/ARCHITECTURE.md
docker-compose.yml
```

## Security and privacy

- Passwords are hashed with argon2id. Login responses don't reveal whether an email exists, and login and registration are rate limited.
- Sessions use a JWT in an `HttpOnly`, `SameSite=Lax` cookie (`Secure` in production). State-changing requests also need an `X-Requested-With` header as CSRF defence in depth.
- Every user-owned query is scoped to the current user. Other users' resumes, questions and collections return 404, never 403.
- The uploaded PDF is never stored: only the extracted text is kept. Deleting a resume deletes its text and everything generated from it. The upload page tells users the text is sent to the configured AI provider.
- Uploads are limited to 5 MB and 10 pages, the PDF magic bytes are checked, and scanned (image-only) PDFs are rejected with an explanation.
- Markdown is rendered without raw HTML.

## Known limitations

- The AI rate limiter (`LLM_RATE_LIMIT_PER_HOUR`) and the login limiter are in-process. With several workers or instances each one counts separately. Move them to Redis for strict limits.
- Analysis and generation run inside the request, typically 10–40 seconds. At larger scale, move them to a background queue and have the UI poll.
