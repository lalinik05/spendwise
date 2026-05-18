import { HelpCircle } from "lucide-react";

const STYLES: Record<string, string> = {
  Food: "bg-orange-500/15 text-orange-600 dark:text-orange-400 border-orange-500/30",
  Shopping: "bg-pink-500/15 text-pink-600 dark:text-pink-400 border-pink-500/30",
  Travel: "bg-sky-500/15 text-sky-600 dark:text-sky-400 border-sky-500/30",
  Entertainment: "bg-purple-500/15 text-purple-600 dark:text-purple-400 border-purple-500/30",
  Groceries: "bg-lime-500/15 text-lime-700 dark:text-lime-400 border-lime-500/30",
  Utilities: "bg-amber-500/15 text-amber-700 dark:text-amber-400 border-amber-500/30",
  Healthcare: "bg-teal-500/15 text-teal-600 dark:text-teal-400 border-teal-500/30",
  Government: "bg-blue-500/15 text-blue-600 dark:text-blue-400 border-blue-500/30",
  Salary: "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30",
  Refund: "bg-cyan-500/15 text-cyan-600 dark:text-cyan-400 border-cyan-500/30",
  Income: "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30",
  Other: "bg-zinc-500/15 text-zinc-600 dark:text-zinc-400 border-zinc-500/30",
};

export default function CategoryBadge({ category }: { category: string }) {
  const cat = category?.trim() || "Other";
  const style = STYLES[cat] || STYLES.Other;
  const isOther = cat === "Other";

  return (
    <span
      className={`inline-flex items-center gap-1 text-xs px-2.5 py-0.5 rounded-full border font-medium ${style}`}
    >
      {isOther && <HelpCircle size={12} className="opacity-70" />}
      {cat}
    </span>
  );
}
