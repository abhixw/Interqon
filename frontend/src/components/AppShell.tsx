import {
  BookMarked,
  FileText,
  FolderHeart,
  LayoutDashboard,
  Library,
  LogOut,
  Menu,
  Moon,
  Search,
  Sun,
  X,
} from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router";
import { useAuth } from "../lib/auth";
import { useSubjects } from "../lib/queries";
import { useTheme } from "../lib/theme";
import { ProgressBar } from "./ui";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/subjects", label: "Subjects", icon: Library },
  { to: "/resume", label: "Resume prep", icon: FileText },
  { to: "/collections", label: "Collections", icon: FolderHeart },
  { to: "/bookmarks", label: "Bookmarks", icon: BookMarked },
  { to: "/search", label: "Search", icon: Search },
];

function navClass({ isActive }: { isActive: boolean }) {
  return `flex min-h-10 items-center gap-3 rounded-lg px-3 text-sm font-medium transition-colors ${
    isActive
      ? "bg-brand-50 text-brand-700 dark:bg-brand-700/20 dark:text-brand-100"
      : "text-zinc-600 hover:bg-zinc-100 hover:text-zinc-900 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-100"
  }`;
}

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const subjects = useSubjects();
  return (
    <div className="flex h-full flex-col gap-6 overflow-y-auto px-3 py-5">
      <Link to="/" className="flex items-center gap-2 px-3" onClick={onNavigate}>
        <img src="/favicon.svg" alt="" className="size-8" />
        <span className="text-lg font-bold tracking-tight">PrepTrack</span>
      </Link>
      <nav aria-label="Main" className="flex flex-col gap-1">
        {NAV.map(({ to, label, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end} className={navClass} onClick={onNavigate}>
            <Icon className="size-4.5" aria-hidden="true" />
            {label}
          </NavLink>
        ))}
      </nav>
      <div>
        <p className="mb-2 px-3 text-xs font-semibold text-zinc-500 dark:text-zinc-400">Your subjects</p>
        <nav aria-label="Subjects" className="flex flex-col gap-0.5">
          {subjects.data?.map((s) => (
            <NavLink key={s.slug} to={`/subjects/${s.slug}`} onClick={onNavigate} className={navClass}>
              <span className="flex w-full flex-col gap-1.5 py-1.5">
                <span className="flex items-center justify-between gap-2">
                  <span className="truncate">{s.short_name}</span>
                  <span className="text-xs tabular-nums text-zinc-400">{s.progress}%</span>
                </span>
                <ProgressBar value={s.progress} size="sm" label={`${s.name} progress`} />
              </span>
            </NavLink>
          ))}
        </nav>
      </div>
    </div>
  );
}

export function AppShell() {
  const { user, logout } = useAuth();
  const { dark, toggle } = useTheme();
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    setOpen(false);
    window.scrollTo(0, 0);
  }, [location.pathname]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open]);

  function onSearch(e: FormEvent) {
    e.preventDefault();
    if (q.trim()) navigate(`/search?q=${encodeURIComponent(q.trim())}`);
  }

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[260px_minmax(0,1fr)]">
      <aside className="sticky top-0 hidden h-screen border-r border-zinc-200 bg-white lg:block dark:border-zinc-800 dark:bg-zinc-900">
        <Sidebar />
      </aside>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
          <button className="absolute inset-0 bg-black/40" aria-label="Close menu" onClick={() => setOpen(false)} />
          <div className="absolute inset-y-0 left-0 w-72 max-w-[85vw] bg-white shadow-xl dark:bg-zinc-900">
            <button className="btn-ghost absolute right-2 top-3 px-2" onClick={() => setOpen(false)} aria-label="Close menu">
              <X className="size-5" />
            </button>
            <Sidebar onNavigate={() => setOpen(false)} />
          </div>
        </div>
      )}

      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-zinc-200 bg-white/90 px-4 backdrop-blur sm:px-6 dark:border-zinc-800 dark:bg-zinc-900/90">
          <button className="btn-ghost px-2 lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu">
            <Menu className="size-5" />
          </button>
          <form onSubmit={onSearch} className="relative flex-1 sm:max-w-md" role="search">
            <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-zinc-400" aria-hidden="true" />
            <input
              className="input pl-9"
              placeholder="Search topics, questions, your resume questions…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              aria-label="Search"
            />
          </form>
          <div className="ml-auto flex items-center gap-1">
            <button className="btn-ghost px-2" onClick={toggle} aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}>
              {dark ? <Sun className="size-5" /> : <Moon className="size-5" />}
            </button>
            <span className="hidden max-w-40 truncate px-2 text-sm font-medium sm:block" title={user?.email}>
              {user?.name}
            </span>
            <button
              className="btn-ghost px-2"
              onClick={async () => {
                await logout();
                navigate("/login");
              }}
              aria-label="Log out"
              title="Log out"
            >
              <LogOut className="size-5" />
            </button>
          </div>
        </header>
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 lg:py-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
