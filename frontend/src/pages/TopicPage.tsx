import { ArrowLeft, ArrowRight, CheckCircle2, Circle, Lightbulb } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { Markdown } from "../components/Markdown";
import { ErrorState, InlineError, LoadingBlock } from "../components/States";
import { StudyQuestionCard } from "../components/StudyQuestion";
import { SubjectIcon } from "../components/subjectMeta";
import { BookmarkButton, DifficultyBadge } from "../components/ui";
import { useSetTopicStatus, useToggleBookmark, useTopic } from "../lib/queries";

export default function TopicPage() {
  const { subject = "", topic = "" } = useParams();
  const { data, isLoading, error, refetch } = useTopic(subject, topic);
  const setStatus = useSetTopicStatus();
  const bookmark = useToggleBookmark();
  const [openIds, setOpenIds] = useState<Set<number>>(new Set());

  useEffect(() => setOpenIds(new Set()), [subject, topic]);

  if (isLoading) return <LoadingBlock label="Loading topic" />;
  if (error || !data) return <ErrorState error={error} onRetry={refetch} />;

  const completed = data.status === "completed";
  const allOpen = data.questions.length > 0 && data.questions.every((q) => openIds.has(q.id));
  const toggle = (id: number) =>
    setOpenIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  return (
    <div className="space-y-8">
      <nav className="flex flex-wrap items-center gap-1 text-sm muted" aria-label="Breadcrumb">
        <Link to="/subjects" className="hover:underline">Subjects</Link> /
        <Link to={`/subjects/${data.subject.slug}`} className="hover:underline">{data.subject.short_name}</Link> /
        <span className="text-zinc-700 dark:text-zinc-300">{data.title}</span>
      </nav>

      <header className="flex flex-col gap-4 sm:flex-row sm:items-start">
        <SubjectIcon slug={data.subject.slug} size="lg" />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2 text-sm muted">
            <span>Topic {data.position} of {data.total}</span>
            <DifficultyBadge value={data.difficulty} />
            {completed && <span className="font-medium text-emerald-600">Completed</span>}
          </div>
          <h1 className="mt-1 text-3xl font-bold tracking-tight">{data.title}</h1>
          <p className="mt-2 max-w-3xl text-zinc-600 dark:text-zinc-400">{data.overview}</p>
        </div>
        <div className="flex shrink-0 flex-wrap gap-2">
          <BookmarkButton
            bookmarked={data.bookmarked}
            pending={bookmark.isPending}
            onToggle={() => bookmark.mutate({ kind: "topics", id: data.id, on: !data.bookmarked })}
          />
          <button
            className={completed ? "btn-secondary" : "btn-primary"}
            disabled={setStatus.isPending}
            onClick={() => setStatus.mutate({ topicId: data.id, status: completed ? "pending" : "completed" })}
          >
            {completed ? <Circle className="size-4" aria-hidden="true" /> : <CheckCircle2 className="size-4" aria-hidden="true" />}
            {completed ? "Mark as pending" : "Mark as completed"}
          </button>
        </div>
      </header>
      <InlineError error={setStatus.error ?? bookmark.error} />

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_280px]">
        <section className="card p-5 sm:p-6">
          <h2 className="mb-3 text-lg font-semibold">Explanation</h2>
          <Markdown>{data.explanation}</Markdown>
        </section>
        <aside className="card h-fit p-5 lg:sticky lg:top-24">
          <h2 className="mb-3 flex items-center gap-2 font-semibold">
            <Lightbulb className="size-4 text-amber-500" aria-hidden="true" /> Key concepts
          </h2>
          <ul className="space-y-2 text-sm">
            {data.concepts.map((c) => (
              <li key={c} className="flex gap-2">
                <span className="mt-2 size-1.5 shrink-0 rounded-full bg-brand-500" aria-hidden="true" />
                <span className="[&_code]:rounded [&_code]:bg-zinc-100 [&_code]:px-1 dark:[&_code]:bg-zinc-800">
                  <Markdown className="prose-sm prose-p:my-0">{c}</Markdown>
                </span>
              </li>
            ))}
          </ul>
        </aside>
      </div>

      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-semibold">Interview questions</h2>
            <p className="text-sm muted">Try answering out loud before you open each one.</p>
          </div>
          <button
            className="btn-secondary"
            onClick={() => setOpenIds(allOpen ? new Set() : new Set(data.questions.map((q) => q.id)))}
          >
            {allOpen ? "Hide all answers" : "Show all answers"}
          </button>
        </div>
        {data.questions.map((q, i) => (
          <StudyQuestionCard key={q.id} q={q} index={i + 1} open={openIds.has(q.id)} onToggle={() => toggle(q.id)} />
        ))}
      </section>

      <nav className="grid gap-3 border-t border-zinc-200 pt-6 sm:grid-cols-2 dark:border-zinc-800" aria-label="Topic navigation">
        {data.prev ? (
          <Link to={`/subjects/${data.prev.subject_slug}/${data.prev.slug}`} className="card flex items-center gap-3 p-4 hover:border-brand-500">
            <ArrowLeft className="size-4 shrink-0" aria-hidden="true" />
            <span className="min-w-0">
              <span className="block text-xs muted">Previous</span>
              <span className="block truncate font-medium">{data.prev.title}</span>
            </span>
          </Link>
        ) : (
          <span />
        )}
        {data.next && (
          <Link
            to={`/subjects/${data.next.subject_slug}/${data.next.slug}`}
            className="card flex items-center justify-end gap-3 p-4 text-right hover:border-brand-500"
          >
            <span className="min-w-0">
              <span className="block text-xs muted">{data.next.subject_slug === data.subject.slug ? "Next" : "Next subject"}</span>
              <span className="block truncate font-medium">{data.next.title}</span>
            </span>
            <ArrowRight className="size-4 shrink-0" aria-hidden="true" />
          </Link>
        )}
      </nav>
    </div>
  );
}
