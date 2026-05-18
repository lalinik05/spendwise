function initials(name: string): string {
  const parts = (name || "?").trim().split(/\s+/);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return (parts[0]?.[0] || "?").toUpperCase();
}

const COLORS = [
  "bg-indigo-500",
  "bg-violet-500",
  "bg-emerald-500",
  "bg-amber-500",
  "bg-rose-500",
  "bg-cyan-500",
];

export default function MemberAvatar({
  name,
  userId,
  size = "md",
}: {
  name: string;
  userId?: number;
  size?: "sm" | "md" | "lg";
}) {
  const sizeClass =
    size === "sm" ? "w-8 h-8 text-xs" : size === "lg" ? "w-12 h-12 text-base" : "w-10 h-10 text-sm";
  const color = COLORS[(userId ?? name.charCodeAt(0)) % COLORS.length];

  return (
    <div
      className={`${sizeClass} ${color} rounded-full flex items-center justify-center font-semibold text-white shrink-0`}
      title={name}
    >
      {initials(name)}
    </div>
  );
}
