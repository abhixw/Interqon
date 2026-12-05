import { BookMarked } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { GeneratedQuestionCard } from "../components/GeneratedQuestionCard";
import { EmptyState, ErrorState, LoadingBlock } from "../components/States";
import { StudyQuestionCard } from "../components/StudyQuestion";
import { SubjectIcon } from "../components/subjectMeta";
import { BookmarkButton, DifficultyBadge, StatusIcon } from "../components/ui";
import { useBookmarks, useToggleBookmark } from "../lib/queries";

type Tab = "topics" | "questions" | "generated";

export default function BookmarksPage() {
  const { data, isLoading, error, refetch } = useBookmarks();
  const remove = useToggleBookmark();
  const [tab, setTab] = useState<Tab>("topics");
  const [open, setOpen] = useState<Set<number>>(new Set());
  if (isLoading) return <LoadingBlock label="Loading bookmarks" />;
  if (error || !data) return <ErrorState error={error} onRetry={refetch} />;

  const tabs: { id: Tab; label: string; count: number }[] = [
    { id: "topics", label: "Topics", count: data.topics.length },
    { id: "questions", label: "Interview questions", count: data.questions.length },
    { id: "generated", label: "Resume questions", count: data.generated.length },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Bookmarks</h1>
        <p className="mt-1 muted">Everything you saved for revision, in one place.</p>
      </div>
      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Bookmark types">
        {tabs.map((t) => (
          <button key={t.id} role="tab" aria-selected={tab === t.id} aria-pressed={tab === t.id} className="chip" onClick={() => setTab(t.id)}>
            {t.label} <span className="ml-1.5 tabular-nums opacity-80">{t.count}</span>
          </button>
        ))}
      </div>

      {tab === "topics" &&
        (data.topics.length ? (
          <ul className="card divide-y divide-zinc-200 dark:divide-zinc-800">
            {data.topics.map(({ bookmark_id, topic }) => (
              <li key={bookmark_id} className="flex items-center gap-3 px-4 py-3">
                <SubjectIcon slug={topic.subject_slug} size="sm" />
                <Link to={`/subjects/${topic.subject_slug}/${topic.slug}`} className="min-w-0 flex-1 hover:text-brand-600">
                  <span className="block truncate font-medium">{topic.title}</span>
                  <span className="block text-xs muted">{topic.subject_name}</span>
                </Link>
                <StatusIcon completed={topic.status === "completed"} />
                <DifficultyBadge value={topic.difficulty} />
                <BookmarkButton compact bookmarked pending={remove.isPending} onToggle={() => remove.mutate({ kind: "topics", id: topic.id, on: false })} />
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState icon={<BookMarked className="size-8" />} title="No bookmarked topics" action={<Link to="/subjects" className="btn-primary">Browse subjects</Link>}>
            Use the bookmark button on any topic to save it here.
          </EmptyState>
        ))}

      {tab === "questions" &&
        (data.questions.length ? (
          <div className="space-y-4">
            {data.questions.map(({ bookmark_id, question }, i) => (
              <div key={bookmark_id}>
                <p className="mb-1.5 text-xs muted">
                  <Link to={`/subjects/${question.subject_slug}/${question.topic_slug}`} className="hover:underline">
                    {question.subject_name} · {question.topic_title}
                  </Link>
                </p>
                <StudyQuestionCard
                  q={question}
                  index={i + 1}
                  open={open.has(question.id)}
                  onToggle={() =>
                    setOpen((prev) => {
                      const n = new Set(prev);
                      if (n.has(question.id)) n.delete(question.id);
                      else n.add(question.id);
                      return n;
                    })
                  }
                />
              </div>
            ))}
          </div>
        ) : (
          <EmptyState title="No bookmarked questions">Bookmark individual interview questions inside any topic.</EmptyState>
        ))}

      {tab === "generated" &&
        (data.generated.length ? (
          <div className="space-y-4">
            {data.generated.map(({ bookmark_id, question }) => (
              <GeneratedQuestionCard key={bookmark_id} q={question} showResume />
            ))}
          </div>
        ) : (
          <EmptyState title="No bookmarked resume questions" action={<Link to="/resume" className="btn-primary">Go to resume prep</Link>}>
            Bookmark questions generated from your resume to revise them later.
          </EmptyState>
        ))}
    </div>
  );
}
