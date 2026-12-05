import { Link } from "react-router";
import { ErrorState, LoadingBlock } from "../components/States";
import { SubjectIcon } from "../components/subjectMeta";
import { ProgressBar } from "../components/ui";
import { useSubjects } from "../lib/queries";

export default function SubjectsPage() {
  const { data, isLoading, error, refetch } = useSubjects();
  if (isLoading) return <LoadingBlock label="Loading subjects" />;
  if (error || !data) return <ErrorState error={error} onRetry={refetch} />;
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Subjects</h1>
        <p className="mt-1 muted">Pick a subject, work through its topics, and mark each one complete.</p>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {data.map((s) => (
          <Link key={s.slug} to={`/subjects/${s.slug}`} className="card group flex flex-col p-5 transition-shadow hover:shadow-md">
            <div className="flex items-start gap-3">
              <SubjectIcon slug={s.slug} size="lg" />
              <div className="min-w-0">
                <h2 className="font-semibold group-hover:text-brand-600">{s.name}</h2>
                <p className="text-sm muted">{s.topic_count} topics{s.bookmarked_count ? ` · ${s.bookmarked_count} bookmarked` : ""}</p>
              </div>
            </div>
            <p className="mt-3 line-clamp-3 flex-1 text-sm text-zinc-600 dark:text-zinc-400">{s.description}</p>
            <div className="mt-4">
              <div className="mb-1.5 flex justify-between text-sm">
                <span className="muted">{s.completed_count} of {s.topic_count} completed</span>
                <span className="font-semibold tabular-nums">{s.progress}%</span>
              </div>
              <ProgressBar value={s.progress} label={`${s.name} progress`} />
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
