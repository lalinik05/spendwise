"use client";

import { motion } from "framer-motion";

interface BreakdownItem {
  label: string;
  points: number;
  max: number;
}

interface FinancialHealthMeterProps {
  score: number;
  breakdown?: Record<string, BreakdownItem>;
  suggestions?: string[];
}

function scoreColor(score: number) {
  if (score >= 75) return "from-emerald-500 to-teal-400";
  if (score >= 50) return "from-indigo-500 to-violet-500";
  return "from-rose-500 to-orange-500";
}

export default function FinancialHealthMeter({
  score,
  breakdown = {},
  suggestions = [],
}: FinancialHealthMeterProps) {
  const items = Object.values(breakdown);
  const circumference = 327;
  const offset = circumference - (score / 100) * circumference;

  return (
    <div className="glass-card p-6">
      <h2 className="font-semibold mb-4">Financial health</h2>
      <div className="flex flex-col sm:flex-row items-center gap-6">
        <div className="relative w-36 h-36 flex-shrink-0">
          <svg className="w-full h-full -rotate-90" viewBox="0 0 120 120">
            <circle cx="60" cy="60" r="52" fill="none" stroke="currentColor" className="text-zinc-200 dark:text-zinc-800" strokeWidth="10" />
            <circle
              cx="60"
              cy="60"
              r="52"
              fill="none"
              stroke="url(#scoreGrad)"
              strokeWidth="10"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              style={{ transition: "stroke-dashoffset 1s ease-out" }}
            />
            <defs>
              <linearGradient id="scoreGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#6366f1" />
                <stop offset="100%" stopColor="#8b5cf6" />
              </linearGradient>
            </defs>
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className={`text-3xl font-bold bg-gradient-to-r ${scoreColor(score)} bg-clip-text text-transparent`}>
              {score}
            </span>
            <span className="text-xs text-zinc-500">/ 100</span>
          </div>
        </div>
        <div className="flex-1 w-full space-y-3">
          {items.map((item) => (
            <div key={item.label}>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-zinc-500">{item.label}</span>
                <span>{item.points}/{item.max}</span>
              </div>
              <div className="h-1.5 rounded-full bg-zinc-200 dark:bg-zinc-800 overflow-hidden">
                <motion.div
                  className="h-full bg-gradient-to-r from-indigo-500 to-violet-500 rounded-full"
                  initial={{ width: 0 }}
                  animate={{ width: `${item.max ? (item.points / item.max) * 100 : 0}%` }}
                  transition={{ duration: 0.8 }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
      {suggestions.length > 0 && (
        <ul className="mt-4 space-y-2 border-t border-zinc-200 dark:border-zinc-800 pt-4">
          {suggestions.map((s, i) => (
            <li key={i} className="text-sm text-zinc-600 dark:text-zinc-400 flex gap-2">
              <span className="text-indigo-500">→</span> {s}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
