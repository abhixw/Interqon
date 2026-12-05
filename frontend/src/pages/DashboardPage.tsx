import { ArrowRight, BookMarked, CheckCircle2, FileText, ListTodo, Sparkles, Upload } from "lucide-react";
import { Link } from "react-router";
import { ErrorState, LoadingBlock } from "../components/States";
import { SubjectIcon } from "../components/subjectMeta";
import { DifficultyBadge, Pill, ProgressBar, StatCard, StatusIcon, timeAgo } from "../components/ui";
import { useAuth } from "../lib/auth";
import { useDashboard } from "../lib/queries";
import { CATEGORY_LABELS } from "../lib/types";

export default function DashboardPage() {
  const { user } = useAuth();
  const { data, isLoading, error, refetch } = useDashboard();
  if (isLoading) return <LoadingBlock label="Loading your dashboard" />;
  if (error || !data) return <ErrorState error={error} onRetry={refetch} />;
  const t = data.totals;
  const next = data.continue_learning;

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Hi {user?.name.split(" ")[0]}, here's where you stand</h1>
          <p className="mt-1 muted">
            {t.completed} of {t.topics} topics completed across {data.subjects.length} subjects.
          </p>
        </div>
        {next && (
          <Link to={`/subjects/${next.subject_slug}/${next.slug}`} className="btn-primary">
            Continue learning <ArrowRight className="size-4" aria-hidden="true" />
          </Link>
        )}
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <div className="card col-span-2 p-4 lg:col-span-1">
          <p className="text-sm muted">Overall preparation</p>
          <p className="mt-2 text-3xl font-bold tabular-nums">{data.overall_progress}%</p>
          <div className="mt-3">
            <ProgressBar value={data.overall_progress} label="Overall progress" />
          </div>
        </div>
        <StatCard label="Completed topics" value={t.completed} icon={<CheckCircle2 className="size-4 text-emerald-500" />} />
        <StatCard label="Pending topics" value={t.pending} icon={<ListTodo className="size-4" />} />
        <StatCard
          label="Bookmarked"
          value={t.bookmarked_topics + t.bookmarked_questions + t.bookmarked_generated}
          sub={`${t.bookmarked_topics} topic${t.bookmarked_topics === 1 ? "" : "s"} · ${t.bookmarked_questions + t.bookmarked_generated} question${t.bookmarked_questions + t.bookmarked_generated === 1 ? "" : "s"}`}
          icon={<BookMarked className="size-4" />}
        />
        <StatCard
          label="Resume questions"
          value={`${t.generated_completed}/${t.generated_questions}`}
          sub={t.resumes ? `practised, from ${t.resumes} resume${t.resumes === 1 ? "" : "s"}` : "upload a resume to start"}
          icon={<Sparkles className="size-4 text-brand-600" />}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <section className="card p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-lg font-semibold">Subject-wise progress</h2>
            <Link to="/subjects" className="text-sm font-medium text-brand-600 hover:underline">All subjects</Link>
          </div>
          <ul className="space-y-4">
            {data.subjects.map((s) => (
              <li key={s.slug}>
                <Link to={`/subjects/${s.slug}`} className="group flex items-center gap-3">
                  <SubjectIcon slug={s.slug} size="sm" />
                  <div className="min-w-0 flex-1">
                    <div className="mb-1.5 flex items-baseline justify-between gap-2 text-sm">
                      <span className="truncate font-medium group-hover:underline">{s.name}</span>
                      <span className="shrink-0 tabular-nums muted">
                        {s.completed_count}/{s.topic_count} · <span className="font-semibold text-zinc-900 dark:text-zinc-100">{s.progress}%</span>
                      </span>
                    </div>
                    <ProgressBar value={s.progress} size="sm" label={`${s.name} progress`} />
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        </section>

        <div className="space-y-6">
          <section className="card p-5">
            <h2 className="mb-3 text-lg font-semibold">Continue learning</h2>
            {next ? (
              <Link to={`/subjects/${next.subject_slug}/${next.slug}`} className="flex items-center gap-3 rounded-lg border border-zinc-200 p-3 hover:border-brand-500 dark:border-zinc-800">
                <SubjectIcon slug={next.subject_slug} />
                <div className="min-w-0 flex-1">
                  <p className="truncate font-semibold">{next.title}</p>
                  <p className="text-sm muted">{next.subject_name}</p>
                </div>
                <ArrowRight className="size-4 text-brand-600" aria-hidden="true" />
              </Link>
            ) : (
              <p className="text-sm muted">You've completed every topic. Review your bookmarks before the interview.</p>
            )}
          </section>

          <section className="card p-5">
            <h2 className="mb-3 text-lg font-semibold">Recently studied</h2>
            {data.recent.length ? (
              <ul className="divide-y divide-zinc-200 dark:divide-zinc-800">
                {data.recent.map((r) => (
                  <li key={r.id}>
                    <Link to={`/subjects/${r.subject_slug}/${r.slug}`} className="flex items-center gap-3 py-2.5 hover:text-brand-600">
                      <StatusIcon completed={r.status === "completed"} />
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-sm font-medium">{r.title}</span>
                        <span className="block text-xs muted">{r.subject_name} · {timeAgo(r.last_viewed_at)}</span>
                      </span>
                      <DifficultyBadge value={r.difficulty} />
                    </Link>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm muted">Topics you open will show up here.</p>
            )}
          </section>
        </div>
      </div>

      <div className="grid items-start gap-6 lg:grid-cols-2">
        <section className="card p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-semibold">Resume question bank</h2>
            <Link to="/resume" className="text-sm font-medium text-brand-600 hover:underline">Manage</Link>
          </div>
          {data.resumes.length ? (
            <ul className="space-y-3">
              {data.resumes.map((r) => (
                <li key={r.id}>
                  <Link to={`/resume/${r.id}`} className="flex items-center gap-3 rounded-lg border border-zinc-200 p-3 hover:border-brand-500 dark:border-zinc-800">
                    <FileText className="size-5 shrink-0 text-brand-600" aria-hidden="true" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium">{r.filename}</p>
                      <p className="text-xs muted">
                        {r.question_count} questions · {r.completed_count} completed · {r.technology_count} technologies
                      </p>
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <div className="flex flex-col items-start gap-3">
              <p className="text-sm muted">Upload your resume to get interview questions about your own projects, internships and skills.</p>
              <Link to="/resume" className="btn-primary">
                <Upload className="size-4" aria-hidden="true" /> Upload resume
              </Link>
            </div>
          )}
        </section>

        <section className="card p-5">
          <h2 className="mb-3 text-lg font-semibold">Recently generated questions</h2>
          {data.recent_generated.length ? (
            <ul className="divide-y divide-zinc-200 dark:divide-zinc-800">
              {data.recent_generated.map((g) => (
                <li key={g.id} className="py-3">
                  <Link to={`/resume/${g.resume_id}`} className="block hover:text-brand-600">
                    <div className="mb-1 flex flex-wrap gap-1.5">
                      <Pill tone="brand">{CATEGORY_LABELS[g.category]}</Pill>
                      <DifficultyBadge value={g.difficulty} />
                    </div>
                    <p className="line-clamp-2 text-sm font-medium">{g.question}</p>
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm muted">Generated questions will appear here.</p>
          )}
        </section>
      </div>
    </div>
  );
}
