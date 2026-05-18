"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const COLORS = ["#6366f1", "#8b5cf6", "#22c55e", "#f59e0b", "#ef4444", "#06b6d4"];

const tooltipStyle = {
  contentStyle: {
    background: "rgba(24,24,27,0.95)",
    border: "1px solid rgba(63,63,70,0.5)",
    borderRadius: "12px",
  },
};

export function ExpenseTrendChart({
  labels,
  expenses,
}: {
  labels: string[];
  expenses: number[];
}) {
  const data = labels.map((name, i) => ({ name, value: expenses[i] ?? 0 }));
  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#3f3f46" opacity={0.3} />
        <XAxis dataKey="name" tick={{ fill: "#a1a1aa", fontSize: 11 }} />
        <YAxis tick={{ fill: "#a1a1aa", fontSize: 11 }} />
        <Tooltip {...tooltipStyle} />
        <Line type="monotone" dataKey="value" stroke="#6366f1" strokeWidth={2.5} dot={{ r: 3 }} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function IncomeExpenseChart({
  labels,
  income,
  expense,
}: {
  labels: string[];
  income: number[];
  expense: number[];
}) {
  const data = labels.map((name, i) => ({
    name,
    income: income[i] ?? 0,
    expense: expense[i] ?? 0,
  }));
  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#3f3f46" opacity={0.3} />
        <XAxis dataKey="name" tick={{ fill: "#a1a1aa", fontSize: 11 }} />
        <YAxis tick={{ fill: "#a1a1aa", fontSize: 11 }} />
        <Tooltip {...tooltipStyle} />
        <Legend />
        <Bar dataKey="income" fill="#22c55e" radius={[6, 6, 0, 0]} />
        <Bar dataKey="expense" fill="#f43f5e" radius={[6, 6, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function CategoryPieChart({
  labels,
  values,
}: {
  labels: string[];
  values: number[];
}) {
  const data = labels.map((name, i) => ({ name, value: values[i] ?? 0 }));
  return (
    <ResponsiveContainer width="100%" height={300}>
      <PieChart>
        <Tooltip {...tooltipStyle} />
        <Pie data={data} dataKey="value" nameKey="name" innerRadius={60} outerRadius={100} paddingAngle={3}>
          {data.map((_, i) => (
            <Cell key={i} fill={COLORS[i % COLORS.length]} />
          ))}
        </Pie>
      </PieChart>
    </ResponsiveContainer>
  );
}

export function YearlyBarChart({ labels, amounts }: { labels: string[]; amounts: number[] }) {
  const data = labels.map((name, i) => ({ name, value: amounts[i] ?? 0 }));
  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#3f3f46" opacity={0.3} />
        <XAxis dataKey="name" tick={{ fill: "#a1a1aa", fontSize: 11 }} />
        <YAxis tick={{ fill: "#a1a1aa", fontSize: 11 }} />
        <Tooltip {...tooltipStyle} />
        <Bar dataKey="value" fill="#8b5cf6" radius={[6, 6, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}
