import { ChevronRight } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router";
import { EmptyState, ErrorState, LoadingBlock } from "../components/States";
import { SubjectIcon } from "../components/subjectMeta";
import { BookmarkButton, DifficultyBadge, ProgressBar, StatusIcon } from "../components/ui";
import { useSubject, useToggleBookmark } from "../lib/queries";
import type { TopicListItem } from "../lib/types";

const FILTERS = ["all", "pending", "completed", "bookmarked"] as const;
type Filter = (typeof FILTERS)[number];

function TopicRow({ t, subject }: { t: TopicListItem; subject: string }) {
  const bookmark = useToggleBookmark();
  const [optimistic, setOptimistic] = useState<boolean | null>(null);
  const bookmarked = optimistic ?? t.bookmarked;
  return (
    <li className="flex items-center gap-3 px-4 py-3.5 sm:px-5">
      <StatusIcon completed={t.status === "completed"} />
      <Link to={`/subjects/${subject}/${t.slug}`} className="group min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs tabular-nums muted">{String(t.position + 1).padStart(2, "0")}</span>
          <span className="font-medium group-hover:text-brand-600 group-hover:underline">{t.title}</span>
          <DifficultyBadge value={t.difficulty} />
        </div>
        <p className="mt-0.5 line-clamp-1 text-sm muted">{t.overview}</p>
      </Link>
      <span className="hidden shrink-0 text-xs muted sm:block">{t.question_count} Q</span>
      <BookmarkButton
        compact
        bookmarked={bookmarked}
        pending={bookmark.isPending}
        label={`Bookmark ${t.title}`}
        onToggle={() => {
          const next = !bookmarked;
          setOptimistic(next);
          bookmark.mutate({ kind: "topics", id: t.id, on: next }, { onSettled: () => setOptimistic(null) });
        }}
      />
      <ChevronRight className="hidden size-4 shrink-0 text-zinc-400 sm:block" aria-hidden="true" />
    </li>
  );
}

export default function SubjectPage() {
  const { subject = "" } = useParams();
  const { data, isLoading, error, refetch } = useSubject(subject);
  const [filter, setFilter] = useState<Filter>("all");
  const [difficulty, setDifficulty] = useState("all");

  if (isLoading) return <LoadingBlock label="Loading topics" />;
  if (error || !data) return <ErrorState error={error} onRetry={refetch} />;

  const topics = data.topics.filter(
    (t) =>
      (filter === "all" || (filter === "bookmarked" ? t.bookmarked : t.status === filter)) &&
      (difficulty === "all" || t.difficulty === difficulty),
  );
  const nextTopic = data.topics.find((t) => t.status !== "completed");

  return (
    <div className="space-y-6">
      <nav className="text-sm muted" aria-label="Breadcrumb">
        <Link to="/subjects" className="hover:underline">Subjects</Link> / <span>{data.short_name}</span>
      </nav>
      <div className="card flex flex-col gap-5 p-5 sm:flex-row sm:items-center">
        <SubjectIcon slug={data.slug} size="lg" />
        <div className="min-w-0 flex-1">
          <h1 className="text-2xl font-bold tracking-tight">{data.name}</h1>
          <p className="mt-1 text-sm muted">{data.description}</p>
        </div>
        <div className="w-full shrink-0 sm:w-56">
          <div className="mb-1.5 flex justify-between text-sm">
            <span className="muted">{data.completed_count}/{data.topic_count} topics</span>
            <span className="font-semibold tabular-nums">{data.progress}% completed</span>
          </div>
          <ProgressBar value={data.progress} label={`${data.name} progress`} />
          {nextTopic && (
            <Link to={`/subjects/${data.slug}/${nextTopic.slug}`} className="btn-primary mt-3 w-full">
              {data.completed_count ? "Continue" : "Start"}: {nextTopic.title}
            </Link>
          )}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2" role="toolbar" aria-label="Filter topics">
        {FILTERS.map((f) => (
          <button key={f} className="chip capitalize" aria-pressed={filter === f} onClick={() => setFilter(f)}>
            {f}
          </button>
        ))}
        <select className="input ml-auto w-auto" value={difficulty} onChange={(e) => setDifficulty(e.target.value)} aria-label="Difficulty">
          <option value="all">All difficulties</option>
          <option>Easy</option>
          <option>Medium</option>
          <option>Hard</option>
        </select>
      </div>

      {topics.length ? (
        <ul className="card divide-y divide-zinc-200 dark:divide-zinc-800">
          {topics.map((t) => (
            <TopicRow key={t.id} t={t} subject={data.slug} />
          ))}
        </ul>
      ) : (
        <EmptyState title="No topics match these filters">Try another filter or difficulty.</EmptyState>
      )}
    </div>
  );
}
