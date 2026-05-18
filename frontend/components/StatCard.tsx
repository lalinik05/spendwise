"use client";

import { motion } from "framer-motion";
import { LucideIcon } from "lucide-react";
import { formatCurrency } from "../lib/utils";

interface StatCardProps {
  title: string;
  value: number | string;
  subtitle?: string;
  icon?: LucideIcon;
  accent?: "indigo" | "emerald" | "rose" | "amber";
  isCurrency?: boolean;
}

const accents = {
  indigo: "from-indigo-500/20 to-violet-500/10 border-indigo-500/30",
  emerald: "from-emerald-500/20 to-teal-500/10 border-emerald-500/30",
  rose: "from-rose-500/20 to-pink-500/10 border-rose-500/30",
  amber: "from-amber-500/20 to-orange-500/10 border-amber-500/30",
};

export default function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  accent = "indigo",
  isCurrency = true,
}: StatCardProps) {
  const display =
    typeof value === "number" && isCurrency
      ? formatCurrency(value)
      : String(value);

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className={`rounded-2xl border bg-gradient-to-br p-5 shadow-card backdrop-blur-sm ${accents[accent]}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-zinc-500 dark:text-zinc-400">{title}</p>
          <p className="text-2xl font-bold mt-1 text-zinc-900 dark:text-white">{display}</p>
          {subtitle && (
            <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-2">{subtitle}</p>
          )}
        </div>
        {Icon && (
          <div className="p-2.5 rounded-xl bg-white/60 dark:bg-zinc-900/60">
            <Icon className="w-5 h-5 text-brand-600 dark:text-brand-500" />
          </div>
        )}
      </div>
    </motion.div>
  );
}
