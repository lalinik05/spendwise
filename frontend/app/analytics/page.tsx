"use client";

import { useCallback, useEffect, useState } from "react";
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
  YearlyBarChart,
} from "../../components/charts/LineBarCharts";
import SpendingHeatmap from "../../components/charts/SpendingHeatmap";
import { fetchAnalytics } from "../../lib/api";
import type { DashboardPayload } from "../../types";
import { formatCurrency } from "../../lib/utils";

const now = new Date();

export default function AnalyticsPage() {
  return (
    <ProtectedRoute>
      <AnalyticsContent />
    </ProtectedRoute>
  );
}

function AnalyticsContent() {
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [data, setData] = useState<DashboardPayload | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    setLoading(true);
    fetchAnalytics(year, month).then(setData).catch(console.error).finally(() => setLoading(false));
  }, [year, month]);

  useEffect(() => { load(); }, [load]);

  if (loading && !data) return <div className="page-container"><LoadingSkeleton rows={4} /></div>;
  if (!data) return <div className="page-container text-rose-500">Failed to load analytics.</div>;

  const bar = data.monthly_bar;

  return (
    <div className="page-container space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold">Analytics</h1>
          <p className="text-zinc-500 mt-1">Weekly, monthly & yearly intelligence</p>
        </div>
        <PeriodFilter year={year} month={month} onChange={(y, m) => { setYear(y); setMonth(m); }} />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Financial score" value={data.financial_score} isCurrency={false} accent="amber" />
        <StatCard title="Savings rate" value={`${data.savings_rate_pct ?? 0}%`} isCurrency={false} accent="emerald" />
        <StatCard title="Avg daily spend" value={data.avg_daily_spend || 0} accent="rose" />
        <StatCard title="Budget usage" value={`${Math.round(data.budget_usage_pct)}%`} isCurrency={false} accent="indigo" />
      </div>

      <FinancialHealthMeter
        score={data.financial_score}
        breakdown={data.financial_score_breakdown}
        suggestions={data.score_suggestions}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card p-5">
          <h2 className="font-semibold mb-4">6-month trend</h2>
          <ExpenseTrendChart labels={bar.labels} expenses={bar.expense} />
        </div>
        <div className="glass-card p-5">
          <h2 className="font-semibold mb-4">Income vs expense</h2>
          <IncomeExpenseChart labels={bar.labels} income={bar.income} expense={bar.expense} />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card p-5">
          <h2 className="font-semibold mb-4">Category split</h2>
          <CategoryPieChart labels={data.pie_labels} values={data.pie_values} />
          <div className="flex flex-wrap gap-2 mt-4">
            {data.pie_labels.map((l) => <CategoryBadge key={l} category={l} />)}
          </div>
        </div>
        <div className="glass-card p-5">
          <h2 className="font-semibold mb-4">Weekday spending</h2>
          <SpendingHeatmap data={data.spending_heatmap || []} />
        </div>
      </div>

      <div className="glass-card p-5">
        <h2 className="font-semibold mb-4">Yearly expenses ({data.year})</h2>
        <YearlyBarChart labels={data.yearly_line.labels} amounts={data.yearly_line.amounts} />
        {data.peak_spending_amount ? (
          <p className="text-sm text-zinc-500 mt-3">
            Peak day spend: {formatCurrency(data.peak_spending_amount)}
          </p>
        ) : null}
      </div>
    </div>
  );
}
