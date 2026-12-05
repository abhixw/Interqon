# PrepTrack — architecture and implementation plan

An interview-preparation platform: curated subject → topic → question content, per-user progress and bookmarks, and a resume-based question generator grounded in the candidate's own resume. It is deliberately **not** a coding judge, course platform or chatbot.

## 1. Requirements analysis

| Area | What "done" means |
|---|---|
| Curated content | 10 subjects, every listed topic, each with overview, explanation, key concepts, interview Q&A with examples, follow-ups and difficulty. DSA topics carry structured problems (statement, brute force, optimised, algorithm, time/space, follow-ups). SQL topics carry runnable queries with expected output. |
| Topic study | Topic page with all of the above, bookmark, mark completed/pending, previous/next navigation, "continue learning". |
| Tracking | Topic completion and bookmarks (topics, curated questions, generated questions) persisted per user in Postgres; subject and overall progress. |
| Resume generator | PDF upload → text extraction → structured analysis (skills, languages, frameworks, databases, tools, experience, projects, achievements, certifications) → questions in 5 categories × 3 difficulties, each labelled **from resume** or **inferred**, with evidence. Regenerate, bookmark, complete, collections, answer-driven follow-ups. |
| Dashboard | Totals, completed, pending, bookmarked, subject progress, recent topics, continue learning, resume question bank, recent generated questions. |
| Search | One endpoint across subjects, topics, curated questions and the user's generated questions, with subject / difficulty / status / bookmarked / category filters. |
| Auth | Register, login, logout, per-user isolation of progress, bookmarks, resumes, generated questions and collections. |

Content is the product, so it lives in version-controlled YAML (`backend/content/*.yaml`) and is seeded idempotently into Postgres. Editors change content by editing YAML and re-running the seed; user progress survives because rows are matched on stable slugs/keys.

## 2. Architecture

```
Browser ── React + Vite + TS + Tailwind (SPA)
   │  same-origin /api/* (Vite proxy in dev, nginx in Docker)
   ▼
FastAPI (Pydantic v2, SQLAlchemy 2, Alembic)
   ├─ routers/      auth, subjects, topics, progress, bookmarks, dashboard,
   │                search, resumes, generated, collections
   ├─ services/     pdf (pypdf), tech_catalog (deterministic skill detection),
   │                llm (provider-agnostic client), resume_analyzer,
   │                question_generator, grounding (evidence checks)
   ├─ content/      YAML loader + seeder
   └─ security      argon2 password hashing, JWT in httpOnly cookie, CSRF header
   ▼
PostgreSQL ── users, content tables, progress, bookmarks, resumes,
              generation runs, generated questions, collections
   ▲
LLM provider (configurable): any OpenAI-compatible Chat Completions API
(Groq by default; OpenAI, Together, OpenRouter, Ollama, vLLM work by changing
LLM_BASE_URL / LLM_MODEL / LLM_API_KEY). JSON-mode output, validated with Pydantic.
```

## 3. Database schema

| Table | Key columns | Notes |
|---|---|---|
| `users` | id (uuid), email (unique, lower-cased), name, password_hash, created_at | argon2id hashes |
| `subjects` | id, slug (unique), name, short_name, description, position | seeded |
| `topics` | id, subject_id → subjects, slug, title, difficulty, position, overview, explanation, concepts (json) | unique (subject_id, slug) |
| `questions` | id, topic_id → topics, key, kind (`concept`/`problem`/`sql`/`behavioral`), prompt, answer, example, example_lang, difficulty, follow_ups (json), details (json), position | unique (topic_id, key); `details` holds problem/SQL fields |
| `topic_progress` | user_id, topic_id (PK pair), status (`pending`/`completed`), completed_at, last_viewed_at | row created on first view; drives "recent" and "continue" |
| `bookmarks` | id, user_id, topic_id ∣ question_id ∣ generated_question_id, created_at | CHECK exactly one target; unique per user+target |
| `resumes` | id, user_id, filename, size_bytes, page_count, text, analysis (json), status, error, created_at | the PDF bytes are **not** stored; only extracted text |
| `generation_runs` | id, resume_id, user_id, model, params (json), created_at | one per generate/regenerate |
| `generated_questions` | id, user_id, resume_id, run_id, category, difficulty, question, grounding (`resume`/`inferred`), evidence, rationale, technologies (json), follow_ups (json), user_answer, answer_follow_ups (json), completed, created_at | |
| `collections` | id, user_id, name, description, created_at | unique (user_id, name) |
| `collection_items` | collection_id, generated_question_id (PK pair), added_at | |

Every user-owned row is deleted with its owner (`ON DELETE CASCADE`); deleting a resume deletes its runs and questions.

## 4. API (all under `/api`)

| Method | Path | Purpose |
|---|---|---|
| POST | /auth/register, /auth/login, /auth/logout | session cookie in/out |
| GET | /auth/me | current user |
| GET | /subjects | subjects with topic counts and the user's progress |
| GET | /subjects/{slug} | subject + topics with status/bookmark flags |
| GET | /subjects/{slug}/topics/{topic} | full topic, questions, prev/next, user flags; records a view |
| PUT | /progress/topics/{topic_id} | `{status: completed|pending}` |
| GET | /bookmarks | all bookmarks, grouped |
| POST / DELETE | /bookmarks/topics/{id}, /bookmarks/questions/{id}, /bookmarks/generated/{id} | toggle |
| GET | /dashboard | stats, subject progress, recent, continue, resume bank summary |
| GET | /search?q=&subject=&difficulty=&status=&bookmarked=&category=&type= | global search |
| POST | /resumes (multipart PDF) | upload, extract, analyse |
| GET | /resumes, /resumes/{id} | list / detail with analysis |
| DELETE | /resumes/{id} | delete resume and everything generated from it |
| POST | /resumes/{id}/analyze | re-run analysis |
| POST | /resumes/{id}/generate | `{categories, difficulties, count}` → new run |
| GET | /resumes/{id}/questions?run_id=&category=&difficulty=&grounding=&completed= | question bank |
| GET | /generated?… | all of the user's generated questions |
| PATCH | /generated/{id} | `{completed}` |
| POST | /generated/{id}/follow-ups | `{answer}` → follow-ups based on the candidate's answer |
| GET/POST | /collections | list / create |
| GET/PATCH/DELETE | /collections/{id} | detail / rename / delete |
| POST/DELETE | /collections/{id}/items/{generated_id} | add / remove |
| GET | /health | liveness + DB check |

## 5. Frontend

Pages: Login, Register, Dashboard, Subjects, Subject (topic list), Topic, Bookmarks, Resume list + upload, Resume detail (analysis, generator, question bank), Collections, Collection detail, Search.

Shared components: AppShell (sidebar + top bar + theme toggle), ProgressBar, StatCard, DifficultyBadge, BookmarkButton, CompleteButton, Markdown, CodeBlock, ConceptQuestionCard, ProblemCard, SqlCard, GeneratedQuestionCard, FilterBar, EmptyState, ErrorState, Spinner. Data fetching via TanStack Query; optimistic updates for bookmark and completion toggles.

## 6. Resume processing and question generation

1. **Upload validation**: `.pdf` extension, `%PDF-` magic bytes, ≤ 5 MB, ≤ 10 pages, non-empty extractable text (scanned PDFs are rejected with a clear message).
2. **Extraction**: pypdf text per page, whitespace normalised, capped at 30 000 characters.
3. **Deterministic detection**: a curated catalogue of ~200 technologies with aliases and word-boundary regexes finds languages, frameworks, databases, tools and cloud services. This works without any LLM and is the ground truth for "which technologies appear".
4. **LLM structural extraction** (JSON mode): experience, projects (name, summary, technologies, evidence quote), achievements, certifications, education. The prompt forbids invention, and every item carries an evidence quote.
5. **Grounding filter**: an extracted item is kept only if its evidence quote appears in the resume text (normalised fuzzy match); project technologies are kept only if they appear in the resume. Nothing the resume does not say survives.
6. **Generation** (JSON mode): given the verified analysis and the requested categories/difficulties/count, the model returns questions with `category`, `difficulty`, `question`, `grounding`, `evidence`, `technologies`, `rationale`, `follow_ups`. The prompt says a mentioned technology is not proof of implementation, so questions are phrased "You list X… how did you use it?" rather than assuming depth.
7. **Post-validation**: invalid enums dropped; `grounding: resume` requires evidence found in the text, otherwise the question is relabelled `inferred`; technologies not in the verified set are removed; duplicates removed.
8. **Regenerate** creates a new run; earlier runs stay browsable, and bookmarks/collections keep working.
9. **Answer-driven follow-ups**: the candidate types their answer to a question; the model returns follow-ups that probe that answer and the resume claim.

## 7. Security and privacy

- Passwords hashed with argon2id; login errors don't reveal whether an email exists.
- JWT (HS256, 7-day expiry, secret from env) in an `HttpOnly`, `SameSite=Lax` cookie, `Secure` in production. State-changing requests also require an `X-Requested-With` header the browser won't send cross-site without CORS approval (CSRF defence in depth).
- Every user-owned query filters by `user_id`; other users' resources return 404, never 403, so their existence isn't leaked.
- The PDF is never written to disk or the database; only extracted text is kept, and the user can delete it (cascading to generated questions).
- Resume text sent to the LLM provider is stated in the UI before upload.
- Upload size and page limits, request validation with Pydantic, Markdown rendered without raw HTML.
- Per-user rate limit on LLM-backed endpoints (in-process sliding window; swap for Redis in multi-instance deployments).
- Secrets only from environment; `.env.example` documents every variable.

## 8. Phased plan

1. Backend foundation: config, DB, models, Alembic migration, auth.
2. Content: YAML schema, loader, seeder, all subject content.
3. Study APIs: subjects, topics, progress, bookmarks, dashboard, search.
4. Resume pipeline: PDF, catalogue, LLM client, analyser, generator, grounding, collections.
5. Tests: API tests against Postgres with a fake LLM provider.
6. Frontend: shell, auth, dashboard, subjects/topics, bookmarks, search, resume flows, collections.
7. Delivery: Dockerfiles, docker-compose, nginx, `.env.example`, README.
