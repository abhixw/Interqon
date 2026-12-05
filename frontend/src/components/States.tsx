import { AlertTriangle, Loader2 } from "lucide-react";
import type { ReactNode } from "react";
import { isRouteErrorResponse, Link, useRouteError } from "react-router";
import { ApiError } from "../lib/api";

export function Spinner({ className = "size-5" }: { className?: string }) {
  return <Loader2 className={`animate-spin ${className}`} aria-hidden="true" />;
}

export function FullPageSpinner() {
  return (
    <div className="grid min-h-screen place-items-center" role="status" aria-label="Loading">
      <Spinner className="size-8 text-brand-600" />
    </div>
  );
}

export function LoadingBlock({ label = "Loading" }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-3 py-16 muted" role="status">
      <Spinner />
      <span>{label}…</span>
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const notFound = error instanceof ApiError && error.status === 404;
  const message = error instanceof Error ? error.message : "Something went wrong.";
  return (
    <div className="card flex flex-col items-center gap-3 px-6 py-12 text-center">
      <AlertTriangle className="size-8 text-amber-500" aria-hidden="true" />
      <p className="font-semibold">{notFound ? "Not found" : "Couldn't load this"}</p>
      <p className="max-w-md text-sm muted">{notFound ? "It may have been deleted, or the link is wrong." : message}</p>
      {notFound ? (
        <Link to="/" className="btn-secondary">Go to dashboard</Link>
      ) : (
        onRetry && <button className="btn-secondary" onClick={onRetry}>Try again</button>
      )}
    </div>
  );
}

export function EmptyState({ icon, title, children, action }: { icon?: ReactNode; title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="card flex flex-col items-center gap-2 px-6 py-12 text-center">
      {icon && <div className="mb-1 text-zinc-400">{icon}</div>}
      <p className="font-semibold">{title}</p>
      {children && <div className="max-w-md text-sm muted">{children}</div>}
      {action && <div className="mt-3">{action}</div>}
    </div>
  );
}

export function InlineError({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800 dark:border-red-900 dark:bg-red-950 dark:text-red-300">
      {error instanceof Error ? error.message : String(error)}
    </p>
  );
}

export function RouteError() {
  const err = useRouteError();
  const msg = isRouteErrorResponse(err) ? `${err.status} ${err.statusText}` : err instanceof Error ? err.message : "Unknown error";
  return (
    <div className="grid min-h-screen place-items-center p-6">
      <div className="card max-w-md p-8 text-center">
        <p className="text-lg font-semibold">Something broke on this page</p>
        <p className="mt-2 text-sm muted">{msg}</p>
        <a href="/" className="btn-primary mt-6">Back to dashboard</a>
      </div>
    </div>
  );
}
