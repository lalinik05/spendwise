"use client";

import { Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";

export default function ThemeToggle() {
  const { theme, setTheme, resolvedTheme } = useTheme();
  const [mounted, setMounted] = useState(false);

  useEffect(() => setMounted(true), []);

  if (!mounted) {
    return <div className="w-11 h-11 rounded-full bg-zinc-200 dark:bg-zinc-800" />;
  }

  const isDark = (resolvedTheme || theme) === "dark";

  return (
    <button
      type="button"
      onClick={() => setTheme(isDark ? "light" : "dark")}
      className="w-11 h-11 rounded-full bg-zinc-200/80 dark:bg-zinc-800/80 hover:scale-105 transition flex items-center justify-center border border-zinc-300/50 dark:border-zinc-700"
      aria-label="Toggle theme"
    >
      {isDark ? (
        <Sun size={18} className="text-amber-400" />
      ) : (
        <Moon size={18} className="text-zinc-700" />
      )}
    </button>
  );
}
