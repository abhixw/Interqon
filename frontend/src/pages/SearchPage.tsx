import { FileText, Search } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router";
import { EmptyState, ErrorState, LoadingBlock } from "../components/States";
import { SubjectIcon } from "../components/subjectMeta";
import { DifficultyBadge, Pill, StatusIcon } from "../components/ui";
import { useSearch, useSubjects } from "../lib/queries";
import { CATEGORY_LABELS, type Category, type SearchHit } from "../lib/types";

const TYPES = [
  ["all", "Everything"],
  ["topic", "Topics"],
  ["question", "Interview questions"],
  ["generated", "Resume questions"],
  ["subject", "Subjects"],
] as const;

function hitLink(h: SearchHit): string {
  if (h.type === "subject") return `/subjects/${h.subject_slug}`;
  if (h.type === "generated") return `/resume/${h.resume_id}`;
  return `/subjects/${h.subject_slug}/${h.topic_slug}`;
}

function Hit({ h }: { h: SearchHit }) {
  return (
    <li>
      <Link to={hitLink(h)} className="flex gap-3 px-4 py-3.5 hover:bg-zinc-50 dark:hover:bg-zinc-800/50">
        {h.type === "generated" ? (
          <span className="grid size-7 shrink-0 place-items-center rounded-md bg-brand-50 text-brand-600 dark:bg-brand-700/20" aria-hidden="true">
            <FileText className="size-4" />
          </span>
        ) : (
          <SubjectIcon slug={h.subject_slug} size="sm" />
        )}
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-medium">{h.title}</span>
            {h.difficulty && <DifficultyBadge value={h.difficulty} />}
            {h.category && <Pill tone="brand">{CATEGORY_LABELS[h.category as Category] ?? h.category}</Pill>}
            {h.bookmarked && <Pill>Bookmarked</Pill>}
          </div>
          <p className="mt-0.5 text-xs muted">
            {h.type === "subject" ? "Subject" : h.type === "topic" ? `Topic · ${h.subject_name}` : h.type === "question" ? `Question · ${h.subject_name} › ${h.topic_title}` : `Resume question · ${h.subject_name}`}
          </p>
          {h.snippet && <p className="mt-1 line-clamp-2 text-sm text-zinc-600 dark:text-zinc-400">{h.snippet}</p>}
        </div>
        {h.type !== "subject" && <StatusIcon completed={h.status === "completed"} />}
      </Link>
    </li>
  );
}

export default function SearchPage() {
  const [params, setParams] = useSearchParams();
  const subjects = useSubjects();
  const [text, setText] = useState(params.get("q") ?? "");
  useEffect(() => setText(params.get("q") ?? ""), [params]);

  const filters = {
    q: params.get("q") ?? "",
    type: params.get("type") ?? "all",
    subject: params.get("subject") ?? "",
    difficulty: params.get("difficulty") ?? "",
    status: params.get("status") ?? "",
    bookmarked: params.get("bookmarked") ?? "",
    category: params.get("category") ?? "",
  };
  const search = useSearch(filters);
  const setParam = (k: string, v: string) => {
    const next = new URLSearchParams(params);
    if (v && v !== "all") next.set(k, v);
    else next.delete(k);
    setParams(next, { replace: true });
  };
  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    setParam("q", text.trim());
  };
  const hasQuery = Object.entries(filters).some(([k, v]) => v && !(k === "type" && v === "all"));

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold tracking-tight">Search</h1>
      <form onSubmit={onSubmit} className="relative" role="search">
        <Search className="pointer-events-none absolute left-3 top-1/2 size-5 -translate-y-1/2 text-zinc-400" aria-hidden="true" />
        <input className="input min-h-12 pl-10 text-base" value={text} onChange={(e) => setText(e.target.value)} placeholder="Try “deadlock”, “JWT”, “second highest salary”…" aria-label="Search query" autoFocus />
      </form>
      <div className="flex flex-wrap gap-2" role="toolbar" aria-label="Result type">
        {TYPES.map(([v, label]) => (
          <button key={v} className="chip" aria-pressed={filters.type === v} onClick={() => setParam("type", v)}>
            {label}
          </button>
        ))}
      </div>
      <div className="grid gap-2 sm:grid-cols-3 lg:grid-cols-5" role="group" aria-label="Filters">
        <select className="input" value={filters.subject} onChange={(e) => setParam("subject", e.target.value)} aria-label="Subject">
          <option value="">All subjects</option>
          {subjects.data?.map((s) => <option key={s.slug} value={s.slug}>{s.name}</option>)}
        </select>
        <select className="input" value={filters.difficulty} onChange={(e) => setParam("difficulty", e.target.value)} aria-label="Difficulty">
          <option value="">All difficulties</option>
          <option>Easy</option>
          <option>Medium</option>
          <option>Hard</option>
        </select>
        <select className="input" value={filters.status} onChange={(e) => setParam("status", e.target.value)} aria-label="Status">
          <option value="">Completed or pending</option>
          <option value="completed">Completed</option>
          <option value="pending">Pending</option>
        </select>
        <select className="input" value={filters.bookmarked} onChange={(e) => setParam("bookmarked", e.target.value)} aria-label="Bookmarked">
          <option value="">Bookmarked or not</option>
          <option value="true">Bookmarked only</option>
        </select>
        <select className="input" value={filters.category} onChange={(e) => setParam("category", e.target.value)} aria-label="Resume question category">
          <option value="">Any question category</option>
          {(Object.keys(CATEGORY_LABELS) as Category[]).map((c) => <option key={c} value={c}>{CATEGORY_LABELS[c]}</option>)}
        </select>
      </div>

      {!hasQuery ? (
        <EmptyState icon={<Search className="size-8" />} title="Search everything you're preparing">
          Subjects, topics, curated interview questions and the questions generated from your resumes. Filters work without a query too:
          pick "Bookmarked only" to list everything you've saved.
        </EmptyState>
      ) : search.isLoading ? (
        <LoadingBlock label="Searching" />
      ) : search.error ? (
        <ErrorState error={search.error} onRetry={search.refetch} />
      ) : search.data?.hits.length ? (
        <>
          <p className="text-sm muted">{search.data.total} result{search.data.total === 1 ? "" : "s"}</p>
          <ul className="card divide-y divide-zinc-200 overflow-hidden dark:divide-zinc-800">
            {search.data.hits.map((h) => <Hit key={`${h.type}-${h.id}`} h={h} />)}
          </ul>
        </>
      ) : (
        <EmptyState title="No results">Try different words or fewer filters.</EmptyState>
      )}
    </div>
  );
}
