import { ChevronDown, Clock, HardDrive, MessageCircleQuestion } from "lucide-react";
import { useState, type ReactNode } from "react";
import { useToggleBookmark } from "../lib/queries";
import type { Question } from "../lib/types";
import { CodeBlock, Markdown } from "./Markdown";
import { BookmarkButton, DifficultyBadge, Pill } from "./ui";

function FollowUps({ items }: { items: string[] }) {
  if (!items.length) return null;
  return (
    <div className="rounded-lg bg-zinc-50 p-4 dark:bg-zinc-800/50">
      <p className="mb-2 flex items-center gap-2 text-sm font-semibold">
        <MessageCircleQuestion className="size-4 text-brand-600" aria-hidden="true" />
        Likely follow-up questions
      </p>
      <ul className="list-disc space-y-1 pl-5 text-sm text-zinc-700 dark:text-zinc-300">
        {items.map((f) => (
          <li key={f}>{f}</li>
        ))}
      </ul>
    </div>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section>
      <h4 className="mb-1.5 text-sm font-semibold text-zinc-800 dark:text-zinc-200">{title}</h4>
      {children}
    </section>
  );
}

const KIND_LABEL: Record<string, string> = { problem: "Problem", sql: "SQL query", behavioral: "Behavioral", concept: "Question" };

export function StudyQuestionCard({ q, index, open, onToggle }: { q: Question; index: number; open: boolean; onToggle: () => void }) {
  const bookmark = useToggleBookmark();
  const [optimistic, setOptimistic] = useState<boolean | null>(null);
  const bookmarked = optimistic ?? q.bookmarked;
  const panelId = `q-${q.id}`;

  return (
    <article className="card overflow-hidden">
      <div className="flex items-start gap-3 p-4 sm:p-5">
        <span className="mt-0.5 grid size-7 shrink-0 place-items-center rounded-full bg-zinc-100 text-xs font-bold tabular-nums dark:bg-zinc-800">
          {index}
        </span>
        <div className="min-w-0 flex-1">
          <div className="mb-1.5 flex flex-wrap items-center gap-2">
            <Pill>{KIND_LABEL[q.kind] ?? "Question"}</Pill>
            <DifficultyBadge value={q.difficulty} />
          </div>
          <button
            type="button"
            onClick={onToggle}
            aria-expanded={open}
            aria-controls={panelId}
            className="group flex w-full items-start justify-between gap-3 text-left"
          >
            <h3 className="font-semibold leading-snug">{q.prompt}</h3>
            <ChevronDown className={`mt-0.5 size-5 shrink-0 text-zinc-400 transition-transform ${open ? "rotate-180" : ""}`} aria-hidden="true" />
          </button>
          {!open && <p className="mt-1 text-sm muted">{q.kind === "problem" ? "Show the approaches" : "Show the answer"}</p>}
        </div>
        <BookmarkButton
          compact
          bookmarked={bookmarked}
          pending={bookmark.isPending}
          label="Bookmark question"
          onToggle={() => {
            const next = !bookmarked;
            setOptimistic(next);
            bookmark.mutate({ kind: "questions", id: q.id, on: next }, { onSettled: () => setOptimistic(null) });
          }}
        />
      </div>

      {open && (
        <div id={panelId} className="space-y-5 border-t border-zinc-200 px-4 py-5 sm:px-5 dark:border-zinc-800">
          {q.kind === "problem" ? (
            <>
              <Section title="Problem">
                <Markdown>{q.details.statement ?? ""}</Markdown>
              </Section>
              <div className="grid gap-4 md:grid-cols-2">
                <Section title="Brute force">
                  <Markdown className="text-sm">{q.details.brute ?? ""}</Markdown>
                </Section>
                <Section title="Optimised approach">
                  <Markdown className="text-sm">{q.details.optimized ?? ""}</Markdown>
                </Section>
              </div>
              <Section title="Algorithm">
                <Markdown className="text-sm">{q.details.algorithm ?? ""}</Markdown>
              </Section>
              <div className="flex flex-wrap gap-2">
                <Pill tone="brand">
                  <Clock className="size-3.5" aria-hidden="true" /> Time: {q.details.time}
                </Pill>
                <Pill tone="brand">
                  <HardDrive className="size-3.5" aria-hidden="true" /> Space: {q.details.space}
                </Pill>
              </div>
              {q.example && <CodeBlock code={q.example} lang={q.example_lang} title={`Solution (${q.example_lang || "code"})`} />}
            </>
          ) : q.kind === "sql" ? (
            <>
              <Section title="Task">
                <Markdown>{q.details.task ?? ""}</Markdown>
              </Section>
              <CodeBlock code={q.example} lang="sql" title="Query" />
              <Section title="Explanation">
                <Markdown className="text-sm">{q.answer}</Markdown>
              </Section>
              {q.details.output && <CodeBlock code={q.details.output} title="Expected output" />}
            </>
          ) : (
            <>
              <Markdown>{q.answer}</Markdown>
              {q.example && <CodeBlock code={q.example} lang={q.example_lang} />}
            </>
          )}
          <FollowUps items={q.follow_ups} />
        </div>
      )}
    </article>
  );
}
