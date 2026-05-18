"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function SpendingHeatmap({
  data,
}: {
  data: { day: string; amount: number }[];
}) {
  return (
    <ResponsiveContainer width="100%" height={200}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#3f3f46" opacity={0.2} />
        <XAxis dataKey="day" tick={{ fill: "#a1a1aa", fontSize: 11 }} />
        <YAxis tick={{ fill: "#a1a1aa", fontSize: 11 }} />
        <Tooltip
          contentStyle={{
            background: "rgba(24,24,27,0.95)",
            border: "1px solid rgba(63,63,70,0.5)",
            borderRadius: "12px",
          }}
        />
        <Bar dataKey="amount" fill="#6366f1" radius={[6, 6, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}
