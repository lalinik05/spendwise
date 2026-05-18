"use client";

import { useCallback, useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  TrendingDown,
  TrendingUp,
  Wallet,
  Gauge,
  Sparkles,
  Calendar,
  Repeat,
} from "lucide-react";
import ProtectedRoute from "../../components/ProtectedRoute";
import StatCard from "../../components/StatCard";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PeriodFilter from "../../components/PeriodFilter";
import FinancialHealthMeter from "../../components/FinancialHealthMeter";
import CategoryBadge from "../../components/CategoryBadge";
import {
  CategoryPieChart,
  ExpenseTrendChart,
  IncomeExpenseChart,
} from "../../components/charts/LineBarCharts";
import SpendingHeatmap from "../../components/charts/SpendingHeatmap";
import { fetchDashboard, downloadExport } from "../../lib/api";
import type { DashboardPayload, Transaction } from "../../types";
import { formatCurrency, formatDate } from "../../lib/utils";

const now = new Date();

export default function DashboardPage() {
  return (
    <ProtectedRoute>
      <DashboardContent />
    </ProtectedRoute>
  );
}

function insightClass(severity?: string) {
  if (severity === "warning") return "bg-rose-500/10 border-rose-500/25 text-rose-700 dark:text-rose-300";
  if (severity === "positive") return "bg-emerald-500/10 border-emerald-500/25 text-emerald-700 dark:text-emerald-300";
  return "bg-indigo-500/10 border-indigo-500/25 text-indigo-800 dark:text-indigo-200";
}

function DashboardContent() {
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [data, setData] = useState<DashboardPayload | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    setLoading(true);
    fetchDashboard(year, month)
      .then(setData)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [year, month]);

  useEffect(() => {
    load();
  }, [load]);

  if (loading && !data) {
    return (
      <div className="page-container">
        <LoadingSkeleton rows={6} />
      </div>
    );
  }

  if (!data) {
    return (
      <div className="page-container text-center text-rose-500 py-20">
        Failed to load dashboard. Ensure the API is running on port 5001.
      </div>
    );
  }

  const bar = data.monthly_bar;
  const topMerchant = data.top_merchants[0];
  const insights = data.ai_insights?.length ? data.ai_insights : data.notifications.map((n) => ({
    type: n.type,
    text: n.text || n.message || "",
    severity: n.type === "budget" ? "warning" : "info",
  }));

  return (
    <div className="page-container space-y-8">
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex flex-col lg:flex-row lg:items-end justify-between gap-4"
      >
        <div>
          <p className="text-sm font-medium text-indigo-500 mb-1">SpendWise Intelligence</p>
          <h1 className="text-3xl md:text-4xl font-bold tracking-tight">Dashboard</h1>
          <p className="text-zinc-500 dark:text-zinc-400 mt-1">
            {data.month}/{data.year} · Savings rate {data.savings_rate_pct ?? 0}%
          </p>
        </div>
        <PeriodFilter
          year={year}
          month={month}
          onChange={(y, m) => {
            setYear(y);
            setMonth(m);
          }}
        />
      </motion.div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard title="Monthly income" value={data.month_income} icon={TrendingUp} accent="emerald" subtitle={data.comparison_pct != null ? `vs last month` : undefined} />
        <StatCard title="Monthly expense" value={data.month_expense} icon={TrendingDown} accent="rose" />
        <StatCard title="Net balance" value={data.balance} icon={Wallet} accent="indigo" />
        <StatCard title="Financial score" value={data.financial_score} icon={Gauge} accent="amber" isCurrency={false} />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2">
          <FinancialHealthMeter
            score={data.financial_score}
            breakdown={data.financial_score_breakdown}
            suggestions={data.score_suggestions}
          />
        </div>
        <div className="glass-card p-5 space-y-4">
          <h2 className="font-semibold flex items-center gap-2">
            <Calendar size={18} className="text-indigo-500" /> Spending rhythm
          </h2>
          <SpendingHeatmap data={data.spending_heatmap || []} />
          <div className="grid grid-cols-2 gap-3 text-sm">
            <div className="p-3 rounded-xl bg-zinc-100/80 dark:bg-zinc-800/50">
              <p className="text-zinc-500 text-xs">Avg / day</p>
              <p className="font-semibold">{formatCurrency(data.avg_daily_spend || 0)}</p>
            </div>
            <div className="p-3 rounded-xl bg-zinc-100/80 dark:bg-zinc-800/50">
              <p className="text-zinc-500 text-xs">Peak day</p>
              <p className="font-semibold text-sm">
                {data.peak_spending_day ? formatDate(data.peak_spending_day) : "—"}
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card p-5">
          <h2 className="font-semibold mb-4">Expense trend</h2>
          <ExpenseTrendChart labels={bar.labels} expenses={bar.expense} />
        </div>
        <div className="glass-card p-5">
          <h2 className="font-semibold mb-4">Income vs expense</h2>
          <IncomeExpenseChart labels={bar.labels} income={bar.income} expense={bar.expense} />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="glass-card p-5">
          <h2 className="font-semibold mb-4">Categories</h2>
          <CategoryPieChart labels={data.pie_labels} values={data.pie_values} />
          <div className="flex flex-wrap gap-2 mt-4">
            {data.pie_labels.map((label) => (
              <CategoryBadge key={label} category={label} />
            ))}
          </div>
        </div>
        <div className="glass-card p-5 lg:col-span-2">
          <div className="flex items-center gap-2 mb-4">
            <Sparkles className="w-5 h-5 text-violet-500" />
            <h2 className="font-semibold">AI financial insights</h2>
          </div>
          <ul className="space-y-2 max-h-64 overflow-y-auto pr-1">
            {insights.length === 0 && (
              <li className="text-zinc-500 text-sm">You&apos;re on track this month.</li>
            )}
            {insights.map((n, i) => (
              <li
                key={i}
                className={`text-sm p-3 rounded-xl border ${insightClass((n as { severity?: string }).severity)}`}
              >
                {n.text}
              </li>
            ))}
          </ul>
          {(data.recurring_merchants?.length ?? 0) > 0 && (
            <div className="mt-4 pt-4 border-t border-zinc-200 dark:border-zinc-800">
              <p className="text-xs text-zinc-500 flex items-center gap-1 mb-2">
                <Repeat size={14} /> Recurring
              </p>
              <div className="flex flex-wrap gap-2">
                {data.recurring_merchants!.map((r) => (
                  <span key={r.name} className="text-xs px-2 py-1 rounded-lg bg-zinc-100 dark:bg-zinc-800">
                    {r.name} ×{r.count}
                  </span>
                ))}
              </div>
            </div>
          )}
          <div className="mt-4 flex flex-wrap gap-3">
            <button type="button" className="btn-primary text-sm" onClick={() => downloadExport("export/report.pdf", { year, month })}>
              PDF report
            </button>
            <button type="button" className="px-4 py-2 rounded-xl border border-zinc-300 dark:border-zinc-600 text-sm hover:bg-zinc-100 dark:hover:bg-zinc-800" onClick={() => downloadExport("export/expenses.csv", { year, month })}>
              Export CSV
            </button>
          </div>
        </div>
      </div>

      <div className="glass-card p-5">
        <div className="flex justify-between items-center mb-4">
          <h2 className="font-semibold">Recent transactions</h2>
          <div className="text-sm text-zinc-500">
            Top: <CategoryBadge category={data.top_category || "Other"} />
          </div>
        </div>
        <TransactionList items={data.recent_transactions} />
        {topMerchant && (
          <p className="text-xs text-zinc-500 mt-4">
            Top merchant: {topMerchant.name} · {formatCurrency(topMerchant.amount)}
          </p>
        )}
      </div>
    </div>
  );
}

function TransactionList({ items }: { items: Transaction[] }) {
  if (!items.length) {
    return <p className="text-zinc-500 text-sm">No transactions yet.</p>;
  }
  return (
    <div className="space-y-2">
      {items.map((t) => (
        <div
          key={t.expense_id}
          className="flex items-center justify-between py-3 px-3 rounded-xl hover:bg-zinc-50 dark:hover:bg-zinc-900/50 transition"
        >
          <div className="min-w-0 flex-1">
            <p className="font-medium truncate">{t.description || t.category}</p>
            <p className="text-xs text-zinc-500 mt-0.5 flex flex-wrap items-center gap-2">
              {formatDate(t.transaction_date)}
              <CategoryBadge category={t.category || "Other"} />
              {t.source === "auto" && (
                <span className="px-2 py-0.5 rounded-full bg-violet-500/20 text-violet-600 dark:text-violet-300 text-[10px]">
                  SMS
                </span>
              )}
            </p>
          </div>
          <span className={`font-semibold ml-3 ${t.transaction_type === "income" ? "text-emerald-500" : "text-rose-500"}`}>
            {t.transaction_type === "income" ? "+" : "-"}
            {formatCurrency(t.amount)}
          </span>
        </div>
      ))}
    </div>
  );
}
