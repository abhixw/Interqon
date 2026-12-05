import { Bookmark, BookmarkCheck, CheckCircle2, Circle } from "lucide-react";
import type { Difficulty } from "../lib/types";
import { Spinner } from "./States";

const DIFF: Record<string, string> = {
  Easy: "bg-emerald-50 text-emerald-700 ring-emerald-600/20 dark:bg-emerald-950 dark:text-emerald-300 dark:ring-emerald-400/20",
  Medium: "bg-amber-50 text-amber-800 ring-amber-600/20 dark:bg-amber-950 dark:text-amber-300 dark:ring-amber-400/20",
  Hard: "bg-rose-50 text-rose-700 ring-rose-600/20 dark:bg-rose-950 dark:text-rose-300 dark:ring-rose-400/20",
};

export function DifficultyBadge({ value }: { value: Difficulty | string }) {
  return (
    <span className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-semibold ring-1 ring-inset ${DIFF[value] ?? DIFF.Medium}`}>
      {value}
    </span>
  );
}

export function Pill({ children, tone = "zinc" }: { children: React.ReactNode; tone?: "zinc" | "brand" | "emerald" | "amber" }) {
  const tones = {
    zinc: "bg-zinc-100 text-zinc-700 dark:bg-zinc-800 dark:text-zinc-300",
    brand: "bg-brand-50 text-brand-700 dark:bg-brand-700/20 dark:text-brand-100",
    emerald: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300",
    amber: "bg-amber-50 text-amber-800 dark:bg-amber-950 dark:text-amber-300",
  };
  return <span className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium ${tones[tone]}`}>{children}</span>;
}

export function ProgressBar({ value, label, size = "md" }: { value: number; label?: string; size?: "sm" | "md" }) {
  const v = Math.max(0, Math.min(100, Math.round(value)));
  return (
    <div
      className={`w-full overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-800 ${size === "sm" ? "h-1.5" : "h-2.5"}`}
      role="progressbar"
      aria-valuenow={v}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label={label ?? "Progress"}
    >
      <div className={`h-full rounded-full transition-[width] duration-500 ${v === 100 ? "bg-emerald-500" : "bg-brand-600"}`} style={{ width: `${v}%` }} />
    </div>
  );
}

export function BookmarkButton({
  bookmarked,
  onToggle,
  pending,
  label = "Bookmark",
  compact = false,
}: {
  bookmarked: boolean;
  onToggle: () => void;
  pending?: boolean;
  label?: string;
  compact?: boolean;
}) {
  const Icon = bookmarked ? BookmarkCheck : Bookmark;
  return (
    <button
      type="button"
      onClick={onToggle}
      disabled={pending}
      aria-pressed={bookmarked}
      title={bookmarked ? "Remove bookmark" : label}
      aria-label={bookmarked ? "Remove bookmark" : label}
      className={`${compact ? "btn-ghost px-2" : "btn-secondary"} ${bookmarked ? "text-brand-600 dark:text-brand-500" : ""}`}
    >
      {pending ? <Spinner className="size-4" /> : <Icon className={`size-4 ${bookmarked ? "fill-current" : ""}`} aria-hidden="true" />}
      {!compact && <span>{bookmarked ? "Bookmarked" : label}</span>}
    </button>
  );
}

export function StatusIcon({ completed }: { completed: boolean }) {
  return completed ? (
    <CheckCircle2 className="size-5 shrink-0 text-emerald-500" aria-label="Completed" />
  ) : (
    <Circle className="size-5 shrink-0 text-zinc-300 dark:text-zinc-600" aria-label="Pending" />
  );
}

export function StatCard({ label, value, sub, icon }: { label: string; value: React.ReactNode; sub?: React.ReactNode; icon?: React.ReactNode }) {
  return (
    <div className="card p-4">
      <div className="flex items-center justify-between gap-2 text-sm muted">
        <span>{label}</span>
        {icon}
      </div>
      <div className="mt-2 text-2xl font-bold tabular-nums">{value}</div>
      {sub && <div className="mt-1 text-xs muted">{sub}</div>}
    </div>
  );
}

export function timeAgo(iso: string | null | undefined): string {
  if (!iso) return "";
  const s = Math.round((Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return "just now";
  const m = Math.round(s / 60);
  if (m < 60) return `${m} min ago`;
  const h = Math.round(m / 60);
  if (h < 24) return `${h} h ago`;
  const d = Math.round(h / 24);
  if (d < 30) return `${d} day${d === 1 ? "" : "s"} ago`;
  return new Date(iso).toLocaleDateString();
}
