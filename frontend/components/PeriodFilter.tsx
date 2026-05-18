"use client";

const MONTHS = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

interface PeriodFilterProps {
  year: number;
  month: number;
  onChange: (year: number, month: number) => void;
}

export default function PeriodFilter({ year, month, onChange }: PeriodFilterProps) {
  const years = Array.from({ length: 5 }, (_, i) => new Date().getFullYear() - i);

  return (
    <div className="flex flex-wrap items-center gap-3">
      <select
        className="input-field w-auto min-w-[100px] text-sm py-2"
        value={month}
        onChange={(e) => onChange(year, Number(e.target.value))}
        aria-label="Month"
      >
        {MONTHS.map((label, i) => (
          <option key={label} value={i + 1}>{label}</option>
        ))}
      </select>
      <select
        className="input-field w-auto min-w-[90px] text-sm py-2"
        value={year}
        onChange={(e) => onChange(Number(e.target.value), month)}
        aria-label="Year"
      >
        {years.map((y) => (
          <option key={y} value={y}>{y}</option>
        ))}
      </select>
    </div>
  );
}
