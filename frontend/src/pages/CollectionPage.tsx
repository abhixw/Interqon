import { Pencil, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { GeneratedQuestionCard } from "../components/GeneratedQuestionCard";
import { EmptyState, ErrorState, InlineError, LoadingBlock } from "../components/States";
import { ProgressBar } from "../components/ui";
import { useCollection, useCollectionItem, useDeleteCollection, useUpdateCollection } from "../lib/queries";

export default function CollectionPage() {
  const { id = "" } = useParams();
  const { data, isLoading, error, refetch } = useCollection(id);
  const update = useUpdateCollection(id);
  const del = useDeleteCollection();
  const item = useCollectionItem();
  const navigate = useNavigate();
  const [editing, setEditing] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");

  if (isLoading) return <LoadingBlock label="Loading collection" />;
  if (error || !data) return <ErrorState error={error} onRetry={refetch} />;

  function onSave(e: FormEvent) {
    e.preventDefault();
    update.mutate({ name: name.trim(), description: description.trim() }, { onSuccess: () => setEditing(false) });
  }

  return (
    <div className="space-y-6">
      <nav className="text-sm muted" aria-label="Breadcrumb">
        <Link to="/collections" className="hover:underline">Collections</Link> / <span>{data.name}</span>
      </nav>
      {editing ? (
        <form onSubmit={onSave} className="card space-y-3 p-5">
          <div>
            <label className="label" htmlFor="ename">Name</label>
            <input id="ename" className="input" required maxLength={120} value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="edesc">Description</label>
            <input id="edesc" className="input" maxLength={500} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <InlineError error={update.error} />
          <div className="flex gap-2">
            <button className="btn-primary" disabled={!name.trim() || update.isPending}>Save</button>
            <button type="button" className="btn-ghost" onClick={() => setEditing(false)}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <h1 className="text-3xl font-bold tracking-tight">{data.name}</h1>
            {data.description && <p className="mt-1 muted">{data.description}</p>}
            <div className="mt-3 w-64 max-w-full">
              <p className="mb-1.5 text-sm muted">{data.completed_count} of {data.item_count} completed</p>
              <ProgressBar value={data.item_count ? (data.completed_count * 100) / data.item_count : 0} label="Collection progress" />
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <button className="btn-secondary" onClick={() => { setName(data.name); setDescription(data.description); setEditing(true); }}>
              <Pencil className="size-4" aria-hidden="true" /> Rename
            </button>
            {confirm ? (
              <>
                <button className="btn-danger" disabled={del.isPending} onClick={() => del.mutate(data.id, { onSuccess: () => navigate("/collections") })}>
                  Delete collection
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
      )}
      <p className="text-xs muted">Deleting a collection keeps the questions; they stay in your resume question bank.</p>
      <InlineError error={del.error ?? item.error} />

      {data.items.length ? (
        <div className="space-y-4">
          {data.items.map((q) => (
            <div key={q.id} className="space-y-1.5">
              <div className="flex justify-end">
                <button className="text-xs font-medium muted hover:text-red-600" onClick={() => item.mutate({ collectionId: data.id, questionId: q.id, on: false })}>
                  Remove from collection
                </button>
              </div>
              <GeneratedQuestionCard q={q} showResume />
            </div>
          ))}
        </div>
      ) : (
        <EmptyState title="This collection is empty" action={<Link to="/resume" className="btn-primary">Go to your question bank</Link>}>
          Add questions with the Collections button on any generated question.
        </EmptyState>
      )}
    </div>
  );
}
