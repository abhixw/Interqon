import { CheckCircle2, Circle, FolderPlus, MessageSquareReply, Quote, Sparkles } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link } from "react-router";
import {
  useAnswerFollowUps,
  useCollectionItem,
  useCollections,
  useCreateCollection,
  useSetGeneratedCompleted,
  useToggleBookmark,
} from "../lib/queries";
import { CATEGORY_LABELS, type GeneratedQuestion } from "../lib/types";
import { InlineError, Spinner } from "./States";
import { BookmarkButton, DifficultyBadge, Pill } from "./ui";

function CollectionsMenu({ q }: { q: GeneratedQuestion }) {
  const ref = useRef<HTMLDetailsElement>(null);
  const collections = useCollections();
  const item = useCollectionItem();
  const create = useCreateCollection();
  const [name, setName] = useState("");

  useEffect(() => {
    function close(e: MouseEvent) {
      if (ref.current?.open && !ref.current.contains(e.target as Node)) ref.current.open = false;
    }
    document.addEventListener("click", close);
    return () => document.removeEventListener("click", close);
  }, []);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    const c = await create.mutateAsync({ name: name.trim() });
    await item.mutateAsync({ collectionId: c.id, questionId: q.id, on: true });
    setName("");
  }

  return (
    <details ref={ref} className="relative">
      <summary className="btn-secondary list-none [&::-webkit-details-marker]:hidden" aria-label="Add to collection">
        <FolderPlus className="size-4" aria-hidden="true" />
        <span className="hidden sm:inline">
          Collections{q.collection_ids.length ? ` (${q.collection_ids.length})` : ""}
        </span>
      </summary>
      <div className="card absolute right-0 z-20 mt-2 w-72 p-3 shadow-lg">
        <p className="mb-2 text-sm font-semibold">Save to a collection</p>
        {collections.isLoading && <Spinner className="size-4" />}
        <ul className="max-h-56 space-y-1 overflow-y-auto">
          {collections.data?.map((c) => {
            const checked = q.collection_ids.includes(c.id);
            return (
              <li key={c.id}>
                <label className="flex min-h-9 cursor-pointer items-center gap-2 rounded-md px-2 text-sm hover:bg-zinc-100 dark:hover:bg-zinc-800">
                  <input
                    type="checkbox"
                    className="size-4 accent-brand-600"
                    checked={checked}
                    disabled={item.isPending}
                    onChange={() => item.mutate({ collectionId: c.id, questionId: q.id, on: !checked })}
                  />
                  <span className="truncate">{c.name}</span>
                  <span className="ml-auto text-xs muted">{c.item_count}</span>
                </label>
              </li>
            );
          })}
          {collections.data?.length === 0 && <li className="px-2 text-sm muted">No collections yet.</li>}
        </ul>
        <form onSubmit={onCreate} className="mt-3 flex gap-2 border-t border-zinc-200 pt-3 dark:border-zinc-800">
          <input
            className="input"
            placeholder="New collection name"
            value={name}
            maxLength={120}
            onChange={(e) => setName(e.target.value)}
            aria-label="New collection name"
          />
          <button className="btn-primary px-3" disabled={!name.trim() || create.isPending}>
            Add
          </button>
        </form>
        <InlineError error={create.error ?? item.error} />
      </div>
    </details>
  );
}

function Practice({ q }: { q: GeneratedQuestion }) {
  const [open, setOpen] = useState(Boolean(q.user_answer));
  const [answer, setAnswer] = useState(q.user_answer);
  const followUps = useAnswerFollowUps();

  if (!open) {
    return (
      <button className="btn-ghost -ml-2 px-2 text-brand-700 dark:text-brand-100" onClick={() => setOpen(true)}>
        <MessageSquareReply className="size-4" aria-hidden="true" />
        Practise your answer and get follow-ups
      </button>
    );
  }
  return (
    <form
      className="space-y-3 rounded-lg border border-zinc-200 p-4 dark:border-zinc-800"
      onSubmit={(e) => {
        e.preventDefault();
        followUps.mutate({ id: q.id, answer });
      }}
    >
      <label className="label" htmlFor={`ans-${q.id}`}>
        Your answer
      </label>
      <textarea
        id={`ans-${q.id}`}
        className="input min-h-28 py-2"
        value={answer}
        onChange={(e) => setAnswer(e.target.value)}
        placeholder="Write or paste the answer you'd give in the interview…"
        maxLength={5000}
      />
      <div className="flex flex-wrap items-center gap-3">
        <button className="btn-primary" disabled={answer.trim().length < 10 || followUps.isPending}>
          {followUps.isPending ? <Spinner className="size-4" /> : <Sparkles className="size-4" aria-hidden="true" />}
          {followUps.isPending ? "Thinking of follow-ups…" : "Get follow-ups on my answer"}
        </button>
        <span className="text-xs muted">The interviewer's next questions, based on what you wrote.</span>
      </div>
      <InlineError error={followUps.error} />
      {q.answer_follow_ups.length > 0 && (
        <div>
          <p className="mb-1 text-sm font-semibold">Follow-ups to your answer</p>
          <ul className="list-disc space-y-1 pl-5 text-sm">
            {q.answer_follow_ups.map((f) => (
              <li key={f}>{f}</li>
            ))}
          </ul>
        </div>
      )}
    </form>
  );
}

export function GeneratedQuestionCard({ q, showResume = false }: { q: GeneratedQuestion; showResume?: boolean }) {
  const complete = useSetGeneratedCompleted();
  const bookmark = useToggleBookmark();
  const [optimisticDone, setOptimisticDone] = useState<boolean | null>(null);
  const [optimisticBm, setOptimisticBm] = useState<boolean | null>(null);
  const done = optimisticDone ?? q.completed;
  const bookmarked = optimisticBm ?? q.bookmarked;

  return (
    <article className={`card p-4 sm:p-5 ${done ? "opacity-80" : ""}`}>
      <div className="flex flex-wrap items-center gap-2">
        <Pill tone="brand">{CATEGORY_LABELS[q.category] ?? q.category}</Pill>
        <DifficultyBadge value={q.difficulty} />
        {q.grounding === "resume" ? (
          <Pill tone="emerald">From your resume</Pill>
        ) : (
          <Pill tone="amber">Inferred from related skills</Pill>
        )}
        {showResume && (
          <Link to={`/resume/${q.resume_id}`} className="ml-auto truncate text-xs muted hover:underline">
            {q.resume_filename}
          </Link>
        )}
      </div>

      <h3 className={`mt-3 font-semibold leading-snug ${done ? "line-through decoration-zinc-400" : ""}`}>{q.question}</h3>

      {q.grounding === "resume" && q.evidence ? (
        <blockquote className="mt-3 flex gap-2 rounded-lg bg-emerald-50/60 px-3 py-2 text-sm text-zinc-700 dark:bg-emerald-950/40 dark:text-zinc-300">
          <Quote className="mt-0.5 size-4 shrink-0 text-emerald-600" aria-hidden="true" />
          <span>{q.evidence}</span>
        </blockquote>
      ) : (
        <p className="mt-2 text-sm muted">
          {q.evidence
            ? `Prompted by: ${q.evidence}`
            : "Not stated in your resume. It tests fundamentals of skills you listed, so prepare in case they ask."}
        </p>
      )}

      {(q.technologies.length > 0 || q.rationale) && (
        <div className="mt-3 flex flex-wrap items-center gap-1.5">
          {q.technologies.map((t) => (
            <Pill key={t}>{t}</Pill>
          ))}
          {q.rationale && <span className="text-xs muted">{q.rationale}</span>}
        </div>
      )}

      {q.follow_ups.length > 0 && (
        <details className="mt-3 text-sm">
          <summary className="cursor-pointer font-medium text-zinc-700 dark:text-zinc-300">
            {q.follow_ups.length} likely follow-up{q.follow_ups.length === 1 ? "" : "s"}
          </summary>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-zinc-700 dark:text-zinc-300">
            {q.follow_ups.map((f) => (
              <li key={f}>{f}</li>
            ))}
          </ul>
        </details>
      )}

      <div className="mt-4">
        <Practice q={q} />
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-zinc-200 pt-4 dark:border-zinc-800">
        <button
          className={done ? "btn-secondary text-emerald-700 dark:text-emerald-400" : "btn-secondary"}
          aria-pressed={done}
          disabled={complete.isPending}
          onClick={() => {
            const next = !done;
            setOptimisticDone(next);
            complete.mutate({ id: q.id, completed: next }, { onSettled: () => setOptimisticDone(null) });
          }}
        >
          {done ? <CheckCircle2 className="size-4" aria-hidden="true" /> : <Circle className="size-4" aria-hidden="true" />}
          {done ? "Completed" : "Mark completed"}
        </button>
        <BookmarkButton
          bookmarked={bookmarked}
          pending={bookmark.isPending}
          onToggle={() => {
            const next = !bookmarked;
            setOptimisticBm(next);
            bookmark.mutate({ kind: "generated", id: q.id, on: next }, { onSettled: () => setOptimisticBm(null) });
          }}
        />
        <div className="ml-auto">
          <CollectionsMenu q={q} />
        </div>
      </div>
    </article>
  );
}
