import { FileText, ShieldCheck, Trash2, UploadCloud } from "lucide-react";
import { useRef, useState, type DragEvent } from "react";
import { Link, useNavigate } from "react-router";
import { EmptyState, ErrorState, InlineError, LoadingBlock, Spinner } from "../components/States";
import { Pill, timeAgo } from "../components/ui";
import { useDeleteResume, useResumes, useUploadResume } from "../lib/queries";

const MAX_MB = 5;

export default function ResumesPage() {
  const resumes = useResumes();
  const upload = useUploadResume();
  const del = useDeleteResume();
  const navigate = useNavigate();
  const input = useRef<HTMLInputElement>(null);
  const [drag, setDrag] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const [confirmId, setConfirmId] = useState<string | null>(null);

  function pick(file: File | undefined) {
    setLocalError(null);
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".pdf")) return setLocalError("Choose a PDF file.");
    if (file.size > MAX_MB * 1024 * 1024) return setLocalError(`The file is larger than ${MAX_MB} MB.`);
    upload.mutate(file, { onSuccess: (r) => navigate(`/resume/${r.id}`) });
  }

  function onDrop(e: DragEvent) {
    e.preventDefault();
    setDrag(false);
    pick(e.dataTransfer.files[0]);
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Resume prep</h1>
        <p className="mt-1 muted">Upload your resume to get interview questions about your own projects, internships and skills.</p>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={onDrop}
        className={`card flex flex-col items-center gap-3 border-2 border-dashed px-6 py-12 text-center transition-colors ${
          drag ? "border-brand-500 bg-brand-50 dark:bg-brand-700/10" : ""
        }`}
      >
        {upload.isPending ? (
          <>
            <Spinner className="size-8 text-brand-600" />
            <p className="font-semibold">Reading and analysing your resume…</p>
            <p className="text-sm muted">This usually takes 10-30 seconds.</p>
          </>
        ) : (
          <>
            <UploadCloud className="size-10 text-brand-600" aria-hidden="true" />
            <p className="font-semibold">Drop your resume PDF here</p>
            <p className="text-sm muted">PDF exported from a word processor, up to {MAX_MB} MB and 10 pages.</p>
            <button className="btn-primary mt-2" onClick={() => input.current?.click()}>
              Choose a PDF
            </button>
            <input ref={input} type="file" accept="application/pdf,.pdf" className="sr-only" onChange={(e) => pick(e.target.files?.[0])} aria-label="Resume PDF" />
          </>
        )}
        <div className="w-full max-w-md">
          <InlineError error={localError ?? upload.error} />
        </div>
      </div>

      <p className="flex items-start gap-2 text-sm muted">
        <ShieldCheck className="mt-0.5 size-4 shrink-0 text-emerald-600" aria-hidden="true" />
        Only you can see your resumes. The PDF file itself isn't stored: the extracted text is saved to your account and sent to
        this server's AI provider to analyse it and write questions. Deleting a resume deletes its text and every question generated
        from it.
      </p>

      {resumes.isLoading ? (
        <LoadingBlock label="Loading resumes" />
      ) : resumes.error ? (
        <ErrorState error={resumes.error} onRetry={resumes.refetch} />
      ) : resumes.data?.length ? (
        <section>
          <h2 className="mb-3 text-lg font-semibold">Your resumes</h2>
          <ul className="card divide-y divide-zinc-200 dark:divide-zinc-800">
            {resumes.data.map((r) => (
              <li key={r.id} className="flex flex-wrap items-center gap-3 px-4 py-3">
                <FileText className="size-5 shrink-0 text-brand-600" aria-hidden="true" />
                <Link to={`/resume/${r.id}`} className="min-w-0 flex-1 hover:text-brand-600">
                  <span className="block truncate font-medium">{r.filename}</span>
                  <span className="block text-xs muted">
                    Uploaded {timeAgo(r.created_at)} · {r.page_count} page{r.page_count === 1 ? "" : "s"} · {r.question_count} questions ·{" "}
                    {r.completed_count} completed
                  </span>
                </Link>
                {r.status === "analyzed" ? <Pill tone="emerald">Analysed</Pill> : <Pill tone="amber">Needs analysis</Pill>}
                {confirmId === r.id ? (
                  <span className="flex items-center gap-2">
                    <button className="btn-danger" disabled={del.isPending} onClick={() => del.mutate(r.id, { onSettled: () => setConfirmId(null) })}>
                      {del.isPending ? <Spinner className="size-4" /> : null} Delete resume and its questions
                    </button>
                    <button className="btn-ghost" onClick={() => setConfirmId(null)}>Cancel</button>
                  </span>
                ) : (
                  <button className="btn-ghost px-2" onClick={() => setConfirmId(r.id)} aria-label={`Delete ${r.filename}`}>
                    <Trash2 className="size-4" />
                  </button>
                )}
              </li>
            ))}
          </ul>
          <InlineError error={del.error} />
        </section>
      ) : (
        <EmptyState title="No resumes yet">Upload one above to build your personal question bank.</EmptyState>
      )}
    </div>
  );
}
