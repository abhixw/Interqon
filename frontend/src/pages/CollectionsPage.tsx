import { FolderHeart } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link } from "react-router";
import { EmptyState, ErrorState, InlineError, LoadingBlock } from "../components/States";
import { ProgressBar } from "../components/ui";
import { useCollections, useCreateCollection } from "../lib/queries";

export default function CollectionsPage() {
  const { data, isLoading, error, refetch } = useCollections();
  const create = useCreateCollection();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    create.mutate({ name: name.trim(), description: description.trim() }, { onSuccess: () => { setName(""); setDescription(""); } });
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Collections</h1>
        <p className="mt-1 muted">Group generated questions into preparation sets, such as "Company X round 1" or "Auth deep dive".</p>
      </div>
      <form onSubmit={onSubmit} className="card grid gap-3 p-5 sm:grid-cols-[1fr_2fr_auto] sm:items-end">
        <div>
          <label className="label" htmlFor="cname">Name</label>
          <input id="cname" className="input" required maxLength={120} value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Backend round" />
        </div>
        <div>
          <label className="label" htmlFor="cdesc">Description (optional)</label>
          <input id="cdesc" className="input" maxLength={500} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="What this set is for" />
        </div>
        <button className="btn-primary" disabled={!name.trim() || create.isPending}>Create collection</button>
        <div className="sm:col-span-3"><InlineError error={create.error} /></div>
      </form>

      {isLoading ? (
        <LoadingBlock label="Loading collections" />
      ) : error || !data ? (
        <ErrorState error={error} onRetry={refetch} />
      ) : data.length ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {data.map((c) => (
            <Link key={c.id} to={`/collections/${c.id}`} className="card flex flex-col p-5 hover:shadow-md">
              <div className="flex items-center gap-2">
                <FolderHeart className="size-5 text-brand-600" aria-hidden="true" />
                <h2 className="truncate font-semibold">{c.name}</h2>
              </div>
              {c.description && <p className="mt-2 line-clamp-2 text-sm muted">{c.description}</p>}
              <div className="mt-auto pt-4">
                <div className="mb-1.5 flex justify-between text-sm">
                  <span className="muted">{c.item_count} question{c.item_count === 1 ? "" : "s"}</span>
                  <span className="tabular-nums">{c.completed_count} done</span>
                </div>
                <ProgressBar value={c.item_count ? (c.completed_count * 100) / c.item_count : 0} size="sm" label={`${c.name} progress`} />
              </div>
            </Link>
          ))}
        </div>
      ) : (
        <EmptyState icon={<FolderHeart className="size-8" />} title="No collections yet">
          Create one above, or use the Collections button on any generated question.
        </EmptyState>
      )}
    </div>
  );
}
