import { Binary, Blocks, Boxes, Cpu, Database, Globe, LayoutTemplate, MessagesSquare, Network, Server, Table2 } from "lucide-react";

const META: Record<string, { icon: typeof Boxes; color: string }> = {
  oops: { icon: Boxes, color: "text-violet-600 bg-violet-50 dark:bg-violet-950 dark:text-violet-300" },
  dbms: { icon: Database, color: "text-sky-600 bg-sky-50 dark:bg-sky-950 dark:text-sky-300" },
  dsa: { icon: Binary, color: "text-brand-600 bg-brand-50 dark:bg-brand-700/20 dark:text-brand-100" },
  sql: { icon: Table2, color: "text-cyan-700 bg-cyan-50 dark:bg-cyan-950 dark:text-cyan-300" },
  os: { icon: Cpu, color: "text-orange-600 bg-orange-50 dark:bg-orange-950 dark:text-orange-300" },
  cn: { icon: Network, color: "text-teal-600 bg-teal-50 dark:bg-teal-950 dark:text-teal-300" },
  frontend: { icon: LayoutTemplate, color: "text-pink-600 bg-pink-50 dark:bg-pink-950 dark:text-pink-300" },
  backend: { icon: Server, color: "text-emerald-700 bg-emerald-50 dark:bg-emerald-950 dark:text-emerald-300" },
  "system-design": { icon: Blocks, color: "text-amber-700 bg-amber-50 dark:bg-amber-950 dark:text-amber-300" },
  hr: { icon: MessagesSquare, color: "text-rose-600 bg-rose-50 dark:bg-rose-950 dark:text-rose-300" },
};

export function SubjectIcon({ slug, size = "md" }: { slug: string; size?: "sm" | "md" | "lg" }) {
  const m = META[slug] ?? { icon: Globe, color: "text-zinc-600 bg-zinc-100 dark:bg-zinc-800 dark:text-zinc-300" };
  const Icon = m.icon;
  const box = size === "sm" ? "size-7 rounded-md" : size === "lg" ? "size-12 rounded-xl" : "size-10 rounded-lg";
  const ic = size === "sm" ? "size-4" : size === "lg" ? "size-6" : "size-5";
  return (
    <span className={`inline-grid shrink-0 place-items-center ${box} ${m.color}`} aria-hidden="true">
      <Icon className={ic} />
    </span>
  );
}
