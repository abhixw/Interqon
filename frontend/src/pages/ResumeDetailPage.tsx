import { AlertTriangle, Briefcase, FolderGit2, GraduationCap, RefreshCw, ShieldCheck, Sparkles, Trash2, Trophy } from "lucide-react";
import { useState, type FormEvent, type ReactNode } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { GeneratedQuestionCard } from "../components/GeneratedQuestionCard";
import { EmptyState, ErrorState, InlineError, LoadingBlock, Spinner } from "../components/States";
import { Pill, ProgressBar, timeAgo } from "../components/ui";
import {
  useAnalyzeResume,
  useDeleteResume,
  useGenerate,
  useResume,
  useResumeQuestions,
  type QuestionFilters,
} from "../lib/queries";
import { CATEGORY_LABELS, type Category, type ResumeDetail } from "../lib/types";

const SKILL_GROUPS: [string, string][] = [
  ["languages", "Languages"],
  ["frameworks", "Frameworks & libraries"],
  ["databases", "Databases"],
  ["cloud", "Cloud"],
  ["tools", "Tools"],
  ["concepts", "Concepts"],
];

function Block({ icon, title, children }: { icon: ReactNode; title: string; children: ReactNode }) {
  return (
    <section>
      <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold">
        {icon}
        {title}
      </h3>
      {children}
    </section>
  );
}

function Analysis({ resume }: { resume: ResumeDetail }) {
  const a = resume.analysis;
  const skills = a.skills ?? {};
  return (
    <div className="card space-y-6 p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-semibold">What we found in your resume</h2>
        {a.model && <span className="text-xs muted">Analysed with {a.model}</span>}
      </div>
      {a.summary && <p className="text-sm text-zinc-700 dark:text-zinc-300">{a.summary}</p>}

      <div className="grid gap-4 sm:grid-cols-2">
        {SKILL_GROUPS.filter(([k]) => skills[k]?.length).map(([k, label]) => (
          <div key={k}>
            <p className="mb-1.5 text-xs font-semibold muted">{label}</p>
            <div className="flex flex-wrap gap-1.5">
              {skills[k].map((t) => (
                <Pill key={t.name}>{t.name}</Pill>
              ))}
            </div>
          </div>
        ))}
        {!SKILL_GROUPS.some(([k]) => skills[k]?.length) && <p className="text-sm muted">No known technologies were detected.</p>}
      </div>

      {resume.status === "analyzed" && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Block icon={<Briefcase className="size-4 text-brand-600" />} title="Experience">
            {a.experience?.length ? (
              <ul className="space-y-3 text-sm">
                {a.experience.map((e, i) => (
                  <li key={i}>
                    <p className="font-medium">
                      {e.role}
                      {e.organization && <span className="muted"> · {e.organization}</span>}
                    </p>
                    {e.duration && <p className="text-xs muted">{e.duration}</p>}
                    {e.highlights.length > 0 && (
                      <ul className="mt-1 list-disc space-y-0.5 pl-5 text-zinc-700 dark:text-zinc-300">
                        {e.highlights.map((h) => (
                          <li key={h}>{h}</li>
                        ))}
                      </ul>
                    )}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm muted">No internships or jobs found.</p>
            )}
          </Block>
          <Block icon={<FolderGit2 className="size-4 text-brand-600" />} title="Projects">
            {a.projects?.length ? (
              <ul className="space-y-3 text-sm">
                {a.projects.map((p, i) => (
                  <li key={i}>
                    <p className="font-medium">{p.name}</p>
                    {p.summary && <p className="text-zinc-700 dark:text-zinc-300">{p.summary}</p>}
                    {p.technologies.length > 0 && (
                      <div className="mt-1 flex flex-wrap gap-1">
                        {p.technologies.map((t) => (
                          <Pill key={t} tone="brand">{t}</Pill>
                        ))}
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm muted">No projects found.</p>
            )}
          </Block>
          <Block icon={<Trophy className="size-4 text-amber-500" />} title="Achievements and certifications">
            {a.achievements?.length || a.certifications?.length ? (
              <ul className="list-disc space-y-1 pl-5 text-sm">
                {a.achievements?.map((x) => <li key={x}>{x}</li>)}
                {a.certifications?.map((c) => (
                  <li key={c.name}>
                    {c.name}
                    {c.issuer && <span className="muted"> · {c.issuer}</span>}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm muted">None found.</p>
            )}
          </Block>
          <Block icon={<GraduationCap className="size-4 text-brand-600" />} title="Education">
            {a.education?.length ? (
              <ul className="space-y-1 text-sm">
                {a.education.map((e, i) => (
                  <li key={i}>
                    {e.degree}
                    {e.institution && <span className="muted"> · {e.institution}</span>}
                    {e.year && <span className="muted"> · {e.year}</span>}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm muted">None found.</p>
            )}
          </Block>
        </div>
      )}

      {Boolean(a.dropped_items) && (
        <p className="flex items-start gap-2 rounded-lg bg-zinc-50 px-3 py-2 text-xs muted dark:bg-zinc-800/50">
          <ShieldCheck className="mt-0.5 size-4 shrink-0 text-emerald-600" aria-hidden="true" />
          {a.dropped_items} item{a.dropped_items === 1 ? "" : "s"} suggested by the AI couldn't be found in your resume text and
          {a.dropped_items === 1 ? " was" : " were"} removed.
        </p>
      )}

      <details className="text-sm">
        <summary className="cursor-pointer font-medium muted">Show the extracted text</summary>
        <pre className="mt-2 max-h-80 overflow-auto whitespace-pre-wrap rounded-lg bg-zinc-50 p-3 text-xs dark:bg-zinc-800/50">{resume.text}</pre>
      </details>
    </div>
  );
}

const ALL_CATEGORIES = Object.keys(CATEGORY_LABELS) as Category[];
const ALL_DIFFS = ["Easy", "Medium", "Hard"];

function Generator({ resume }: { resume: ResumeDetail }) {
  const gen = useGenerate(resume.id);
  const [categories, setCategories] = useState<string[]>(ALL_CATEGORIES);
  const [difficulties, setDifficulties] = useState<string[]>(ALL_DIFFS);
  const [count, setCount] = useState(16);
  const [focus, setFocus] = useState("");
  const toggle = (list: string[], set: (v: string[]) => void, v: string) =>
    set(list.includes(v) ? list.filter((x) => x !== v) : [...list, v]);

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    gen.mutate({ categories, difficulties, count, focus });
  }

  return (
    <form onSubmit={onSubmit} className="card space-y-5 p-5">
      <div>
        <h2 className="text-lg font-semibold">{resume.runs.length ? "Generate a new set" : "Generate your questions"}</h2>
        <p className="text-sm muted">
          {resume.runs.length
            ? "Each new set avoids repeating your earlier questions. Earlier sets stay available below."
            : "Questions are based only on what your resume says."}
        </p>
      </div>
      <fieldset>
        <legend className="label">Question types</legend>
        <div className="flex flex-wrap gap-2">
          {ALL_CATEGORIES.map((c) => (
            <button type="button" key={c} className="chip" aria-pressed={categories.includes(c)} onClick={() => toggle(categories, setCategories, c)}>
              {CATEGORY_LABELS[c]}
            </button>
          ))}
        </div>
      </fieldset>
      <fieldset>
        <legend className="label">Difficulty</legend>
        <div className="flex flex-wrap gap-2">
          {ALL_DIFFS.map((d) => (
            <button type="button" key={d} className="chip" aria-pressed={difficulties.includes(d)} onClick={() => toggle(difficulties, setDifficulties, d)}>
              {d}
            </button>
          ))}
        </div>
      </fieldset>
      <div className="grid gap-4 sm:grid-cols-[160px_minmax(0,1fr)]">
        <div>
          <label className="label" htmlFor="count">How many</label>
          <select id="count" className="input" value={count} onChange={(e) => setCount(Number(e.target.value))}>
            {[8, 12, 16, 20, 25, 30].map((n) => (
              <option key={n} value={n}>{n} questions</option>
            ))}
          </select>
        </div>
        <div>
          <label className="label" htmlFor="focus">Focus (optional)</label>
          <input id="focus" className="input" maxLength={200} placeholder="e.g. my internship, authentication, databases" value={focus} onChange={(e) => setFocus(e.target.value)} />
        </div>
      </div>
      <InlineError error={gen.error} />
      <div className="flex flex-wrap items-center gap-3">
        <button className="btn-primary" disabled={gen.isPending || !categories.length || !difficulties.length}>
          {gen.isPending ? <Spinner className="size-4" /> : <Sparkles className="size-4" aria-hidden="true" />}
          {gen.isPending ? "Writing your questions…" : resume.runs.length ? "Regenerate questions" : "Generate questions"}
        </button>
        {gen.isPending && <span className="text-sm muted">This takes about 10-40 seconds.</span>}
        {gen.isSuccess && !gen.isPending && <span className="text-sm text-emerald-600">{gen.data.questions.length} new questions added below.</span>}
      </div>
    </form>
  );
}

function QuestionBank({ resume }: { resume: ResumeDetail }) {
  const [run, setRun] = useState<string>("latest");
  const [f, setF] = useState<QuestionFilters>({});
  const runId = run === "latest" ? resume.runs[0]?.id : run === "all" ? undefined : run;
  const questions = useResumeQuestions(resume.id, { ...f, run_id: runId });
  const set = (k: keyof QuestionFilters, v: string) => setF((prev) => ({ ...prev, [k]: v || undefined }));
  const list = questions.data ?? [];
  const done = list.filter((q) => q.completed).length;

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold">Your question bank</h2>
          <p className="text-sm muted">
            {resume.question_count} questions in {resume.runs.length} set{resume.runs.length === 1 ? "" : "s"} · {resume.completed_count} completed
          </p>
        </div>
        <div className="w-full sm:w-64">
          <ProgressBar value={resume.question_count ? (resume.completed_count * 100) / resume.question_count : 0} label="Questions completed" />
        </div>
      </div>
      <div className="grid gap-2 sm:grid-cols-3 lg:grid-cols-6" role="group" aria-label="Filter questions">
        <select className="input" value={run} onChange={(e) => setRun(e.target.value)} aria-label="Question set">
          <option value="latest">Latest set</option>
          <option value="all">All sets</option>
          {resume.runs.map((r, i) => (
            <option key={r.id} value={r.id}>
              Set {resume.runs.length - i} · {timeAgo(r.created_at)}
            </option>
          ))}
        </select>
        <select className="input" value={f.category ?? ""} onChange={(e) => set("category", e.target.value)} aria-label="Category">
          <option value="">All types</option>
          {ALL_CATEGORIES.map((c) => (
            <option key={c} value={c}>{CATEGORY_LABELS[c]}</option>
          ))}
        </select>
        <select className="input" value={f.difficulty ?? ""} onChange={(e) => set("difficulty", e.target.value)} aria-label="Difficulty">
          <option value="">All difficulties</option>
          {ALL_DIFFS.map((d) => <option key={d}>{d}</option>)}
        </select>
        <select className="input" value={f.grounding ?? ""} onChange={(e) => set("grounding", e.target.value)} aria-label="Source">
          <option value="">From resume and inferred</option>
          <option value="resume">From your resume</option>
          <option value="inferred">Inferred</option>
        </select>
        <select className="input" value={f.completed ?? ""} onChange={(e) => set("completed", e.target.value)} aria-label="Status">
          <option value="">Any status</option>
          <option value="false">Pending</option>
          <option value="true">Completed</option>
        </select>
        <select className="input" value={f.bookmarked ?? ""} onChange={(e) => set("bookmarked", e.target.value)} aria-label="Bookmarked">
          <option value="">Bookmarked or not</option>
          <option value="true">Bookmarked</option>
        </select>
      </div>
      {questions.isLoading ? (
        <LoadingBlock label="Loading questions" />
      ) : questions.error ? (
        <ErrorState error={questions.error} onRetry={questions.refetch} />
      ) : list.length ? (
        <>
          <p className="text-sm muted">Showing {list.length} · {done} completed</p>
          <div className="space-y-4">
            {list.map((q) => (
              <GeneratedQuestionCard key={q.id} q={q} />
            ))}
          </div>
        </>
      ) : (
        <EmptyState title="No questions match">Change the filters or generate a new set.</EmptyState>
      )}
    </section>
  );
}

export default function ResumeDetailPage() {
  const { id = "" } = useParams();
  const { data, isLoading, error, refetch } = useResume(id);
  const analyze = useAnalyzeResume(id);
  const del = useDeleteResume();
  const navigate = useNavigate();
  const [confirm, setConfirm] = useState(false);

  if (isLoading) return <LoadingBlock label="Loading resume" />;
  if (error || !data) return <ErrorState error={error} onRetry={refetch} />;

  return (
    <div className="space-y-6">
      <nav className="text-sm muted" aria-label="Breadcrumb">
        <Link to="/resume" className="hover:underline">Resume prep</Link> / <span>{data.filename}</span>
      </nav>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="truncate text-2xl font-bold tracking-tight">{data.filename}</h1>
          <p className="text-sm muted">
            Uploaded {timeAgo(data.created_at)} · {data.page_count} page{data.page_count === 1 ? "" : "s"} · {data.technology_count} technologies detected
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button className="btn-secondary" onClick={() => analyze.mutate()} disabled={analyze.isPending || !data.llm_configured}>
            {analyze.isPending ? <Spinner className="size-4" /> : <RefreshCw className="size-4" aria-hidden="true" />}
            {data.status === "analyzed" ? "Re-analyse" : "Analyse"}
          </button>
          {confirm ? (
            <>
              <button className="btn-danger" disabled={del.isPending} onClick={() => del.mutate(data.id, { onSuccess: () => navigate("/resume") })}>
                Delete resume and {data.question_count} questions
              </button>
              <button className="btn-ghost" onClick={() => setConfirm(false)}>Cancel</button>
            </>
          ) : (
            <button className="btn-ghost" onClick={() => setConfirm(true)}>
              <Trash2 className="size-4" aria-hidden="true" /> Delete
            </button>
          )}
        </div>
      </div>
      <InlineError error={analyze.error ?? del.error} />

      {data.error && (
        <div role="alert" className="flex items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-900 dark:bg-amber-950 dark:text-amber-200">
          <AlertTriangle className="mt-0.5 size-5 shrink-0" aria-hidden="true" />
          <div>
            <p className="font-semibold">AI analysis didn't run</p>
            <p>{data.error}</p>
            {data.llm_configured && <p className="mt-1">Use "Analyse" above to try again.</p>}
          </div>
        </div>
      )}

      <Analysis resume={data} />
      {data.status === "analyzed" ? (
        <>
          <Generator resume={data} />
          {data.runs.length > 0 && <QuestionBank resume={data} />}
        </>
      ) : (
        <EmptyState title="Analyse your resume to generate questions">
          Questions are written from the projects and experience found during analysis.
          {!data.llm_configured && " The server administrator needs to set LLM_API_KEY first."}
        </EmptyState>
      )}
    </div>
  );
}
